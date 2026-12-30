"""Partial-flow outlet control hydraulic solver using backwater profiles."""

from dataclasses import dataclass

from .._validation import finite
from ..constants import GRAVITATIONAL_ACCELERATION
from ..exceptions import InvalidInputError
from ..hydraulics.critical import calculate_critical_depth
from ..hydraulics.normal import calculate_normal_depth
from ..hydraulics.primitives import minor_head_loss, velocity_head
from ..models.barrel import CulvertBarrel
from ..models.tailwater import TailwaterCondition
from ..profiles.direct_step import WaterSurfaceProfile, compute_backwater_profile
from .losses import EntranceLossCoefficient, validate_entrance_loss_shape


@dataclass(frozen=True, slots=True)
class PartialFlowOutletResult:
    """Hydraulic outcome for a culvert barrel operating under partial-flow outlet control."""

    headwater_depth: float
    headwater_elevation: float
    tailwater_elevation: float
    tailwater_depth: float
    critical_depth: float
    normal_depth: float | None
    barrel_rise: float
    inlet_depth: float
    outlet_depth: float
    entrance_loss: float
    profile: WaterSurfaceProfile
    full_flow_length: float = 0.0


def calculate_partial_flow_outlet_headwater(
    barrel: CulvertBarrel,
    discharge: float,
    tailwater: TailwaterCondition | float,
    entrance_loss_coefficient: float | EntranceLossCoefficient,
    num_steps: int = 50,
    g: float = GRAVITATIONAL_ACCELERATION,
) -> PartialFlowOutletResult:
    """Calculate the outlet-control candidate by routing a backwater profile.

    Parameters
    ----------
    barrel : CulvertBarrel
        Prismatic barrel with inlet and outlet inverts on the common datum (m).
    discharge : float
        Positive flow through one barrel (m³/s).
    tailwater : TailwaterCondition | float
        Fixed downstream water-surface elevation (m) on the barrel datum.
    entrance_loss_coefficient : float | EntranceLossCoefficient
        Nonnegative Ke (dimensionless) for the actual entrance treatment.
    num_steps : int, optional
        Number of direct-step depth increments, at least five.
    g : float, optional
        Positive gravitational acceleration (m/s²).

    Returns
    -------
    PartialFlowOutletResult
        Headwater elevation and inlet-relative depth (m), entrance loss (m),
        profile and length of any upstream full reach (m).

    Raises
    ------
    InvalidInputError
        Inputs are invalid or the downstream stage reaches the outlet crown.
    ConvergenceError
        The profile or a required hydraulic root cannot be resolved.

    Notes
    -----
    Start at the greater of critical depth and tailwater depth above
    the outlet invert. An M2 profile can reach the crown upstream. Use
    `determine_governing_regime` for a submerged outlet or competing controls.

    References
    ----------
    FHWA HDS-5 (2012), section 3.1.4, equations 3.1-3.7 and Table C.2.
    """
    q: float = finite(discharge, "discharge")
    if q <= 0:
        msg = "discharge must be strictly positive."
        raise InvalidInputError(msg)

    tw_elev: float
    tw_elev = tailwater.elevation if isinstance(tailwater, TailwaterCondition) else finite(tailwater, "tailwater")

    tw_depth: float = max(0.0, tw_elev - barrel.outlet_invert)

    ke: float
    if isinstance(entrance_loss_coefficient, EntranceLossCoefficient):
        validate_entrance_loss_shape(barrel, entrance_loss_coefficient)
        ke = entrance_loss_coefficient.ke
    else:
        ke = finite(entrance_loss_coefficient, "entrance_loss_coefficient")

    profile: WaterSurfaceProfile = compute_backwater_profile(
        barrel=barrel,
        discharge=q,
        tailwater=tw_elev,
        entrance_loss_coefficient=ke,
        num_steps=num_steps,
        g=g,
    )

    crit_res = calculate_critical_depth(barrel.geometry, q, g=g)
    dc: float = crit_res.depth

    yn: float | None = None
    if not barrel.is_horizontal:
        norm_res = calculate_normal_depth(barrel.geometry, q, barrel.slope, barrel.roughness, g=g)
        if not norm_res.capacity_exceeded:
            yn = norm_res.depth

    hv_in = velocity_head(profile.inlet_velocity, g=g)
    he = minor_head_loss(ke, hv_in)

    return PartialFlowOutletResult(
        headwater_depth=profile.inlet_headwater_depth,
        headwater_elevation=profile.inlet_headwater_elevation,
        tailwater_elevation=tw_elev,
        tailwater_depth=tw_depth,
        critical_depth=dc,
        normal_depth=yn,
        barrel_rise=barrel.geometry.rise,
        inlet_depth=profile.inlet_depth,
        outlet_depth=profile.outlet_depth,
        entrance_loss=he,
        profile=profile,
        full_flow_length=profile.full_flow_length,
    )
