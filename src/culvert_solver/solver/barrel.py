"""Single-barrel culvert hydraulic solver."""

from dataclasses import replace

from .._validation import finite
from ..constants import GRAVITATIONAL_ACCELERATION
from ..exceptions import InvalidInputError
from ..hydraulics.primitives import cross_section_velocity
from ..hydraulics.primitives import velocity_head as calculate_velocity_head
from ..inlet_control.coefficients import InletCoefficients
from ..models.barrel import CulvertBarrel
from ..models.results import BarrelHydraulicResult
from ..models.tailwater import TailwaterInput, TailwaterResolution, resolve_tailwater
from ..outlet_control.losses import EntranceLossCoefficient
from ..profiles.direct_step import InletControlProfile, WaterSurfaceProfile
from ..profiles.longitudinal import (
    LongitudinalHydraulicProfile,
    build_free_surface_longitudinal_profile,
    build_full_flow_longitudinal_profile,
    build_mixed_longitudinal_profile,
)
from ..references.models import SourceReference
from .config import SolverConfiguration
from .regime import determine_governing_regime


def _build_longitudinal_profile(
    result: BarrelHydraulicResult,
    *,
    g: float,
) -> LongitudinalHydraulicProfile | None:
    """Build a plotting-ready profile from authoritative scalar/profile results."""
    profile: WaterSurfaceProfile | InletControlProfile | None = result.profile
    length_tolerance = max(1e-9, result.barrel.length * 1e-10)

    full_barrel = profile is None and result.full_flow_length >= result.barrel.length - length_tolerance
    upstream_full_length: float | None = None
    if isinstance(profile, WaterSurfaceProfile) and profile.full_flow_length > length_tolerance:
        upstream_full_length = profile.full_flow_length
    upstream_full = upstream_full_length is not None
    downstream_full = profile is not None and result.full_flow_length > length_tolerance and not upstream_full

    if not (full_barrel or upstream_full or downstream_full):
        if profile is None:
            return None
        return build_free_surface_longitudinal_profile(
            profile,
            entrance_loss=(None if result.outlet_control_losses is None else result.outlet_control_losses.entrance),
        )

    full_losses = result.full_flow_losses
    if full_losses is None or full_losses.friction is None:
        return None

    full_velocity = cross_section_velocity(result.discharge, result.barrel.geometry.area_full)
    full_velocity_head = calculate_velocity_head(full_velocity, g=g)

    if full_barrel:
        if result.full_flow_headwater_elevation is None or full_losses.entrance is None or full_losses.exit is None:
            return None
        return build_full_flow_longitudinal_profile(
            result.barrel,
            headwater_elevation=result.full_flow_headwater_elevation,
            entrance_loss=full_losses.entrance,
            friction_loss=full_losses.friction,
            exit_loss=full_losses.exit,
            velocity=full_velocity,
            velocity_head=full_velocity_head,
        )

    if profile is None:
        return None

    entrance_loss = None if result.outlet_control_losses is None else result.outlet_control_losses.entrance

    if upstream_full_length is not None:
        return build_mixed_longitudinal_profile(
            result.barrel,
            profile,
            friction_loss=full_losses.friction,
            velocity=full_velocity,
            velocity_head=full_velocity_head,
            upstream_full_length=upstream_full_length,
            entrance_loss=entrance_loss,
        )

    return build_mixed_longitudinal_profile(
        result.barrel,
        profile,
        friction_loss=full_losses.friction,
        velocity=full_velocity,
        velocity_head=full_velocity_head,
        downstream_full_length=result.full_flow_length,
        entrance_loss=entrance_loss,
        exit_loss=full_losses.exit,
    )


def solve_barrel_hydraulics(
    barrel: CulvertBarrel,
    discharge: float,
    tailwater: TailwaterInput,
    *,
    inlet_coefficients: InletCoefficients | None = None,
    entrance_loss_coefficient: float | EntranceLossCoefficient | None = None,
    entrance_loss_source: SourceReference | None = None,
    configuration: SolverConfiguration | None = None,
    g: float = GRAVITATIONAL_ACCELERATION,
) -> BarrelHydraulicResult:
    """Solve the provisional hydraulic regimes for one barrel.

    Parameters
    ----------
    barrel : CulvertBarrel
        Prismatic barrel with inlet and outlet inverts on the common datum (m).
    discharge : float
        Positive flow through one barrel (m³/s).
    tailwater : TailwaterInput
        Absolute downstream stage (m) or a boundary evaluated at barrel discharge.
    inlet_coefficients : InletCoefficients, optional
        Inlet constants for this geometry and treatment, overriding the barrel selection.
    entrance_loss_coefficient : float | EntranceLossCoefficient, optional
        Nonnegative entrance loss factor Ke (dimensionless) for outlet control.
    entrance_loss_source : SourceReference, optional
        Provenance for a numeric entrance loss override only.
    configuration : SolverConfiguration, optional
        Project defaults used after explicit and barrel-specific selections.
    g : float, optional
        Positive gravitational acceleration (m/s²).

    Returns
    -------
    BarrelHydraulicResult
        Governing control, headwater elevation (m), depth above the inlet
        invert (m), outlet velocity (m/s) and boundary provenance. Resolved
        paths include a longitudinal hydraulic and energy grade profile.

    Raises
    ------
    InvalidInputError
        Flow or gravity is nonpositive, the boundary is invalid or the selected
        coefficients are unavailable or inapplicable.
    ConvergenceError
        A required hydraulic root cannot be resolved.

    Notes
    -----
    Use the selected regime and warnings together. The solver supports
    S1 and S2 profiles, hydraulic jumps and selected mixed free-surface and
    full-flow paths. An unresolved transition can still yield a forward
    headwater estimate. Avoid inferring capacity across that interval.
    """
    q: float = finite(discharge, "discharge")
    if q <= 0.0:
        msg = "discharge must be strictly positive."
        raise InvalidInputError(msg)
    tailwater_resolution: TailwaterResolution = resolve_tailwater(tailwater=tailwater, discharge=q, g=g)
    result: BarrelHydraulicResult = determine_governing_regime(
        barrel=barrel,
        discharge=q,
        tailwater=tailwater_resolution.elevation,
        inlet_coefficients=inlet_coefficients,
        entrance_loss_coefficient=entrance_loss_coefficient,
        entrance_loss_source=entrance_loss_source,
        configuration=configuration,
        g=g,
    )
    longitudinal_profile = _build_longitudinal_profile(result, g=g)
    return replace(
        result,
        longitudinal_profile=longitudinal_profile,
        tailwater_resolution=tailwater_resolution,
    )
