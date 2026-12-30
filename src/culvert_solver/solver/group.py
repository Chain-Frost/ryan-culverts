"""Culvert group hydraulic solver for parallel identical barrels."""

from dataclasses import replace

from .._validation import finite
from ..constants import GRAVITATIONAL_ACCELERATION
from ..exceptions import InvalidInputError
from ..inlet_control.coefficients import InletCoefficients
from ..models.group import CulvertGroup
from ..models.results import BarrelHydraulicResult, GroupHydraulicResult
from ..models.tailwater import TailwaterInput, TailwaterResolution, resolve_tailwater
from ..outlet_control.losses import EntranceLossCoefficient
from ..references.models import SourceReference
from .barrel import solve_barrel_hydraulics
from .config import SolverConfiguration


def solve_group_hydraulics(
    group: CulvertGroup,
    total_discharge: float,
    tailwater: TailwaterInput,
    *,
    inlet_coefficients: InletCoefficients | None = None,
    entrance_loss_coefficient: float | EntranceLossCoefficient | None = None,
    entrance_loss_source: SourceReference | None = None,
    configuration: SolverConfiguration | None = None,
    g: float = GRAVITATIONAL_ACCELERATION,
) -> GroupHydraulicResult:
    """Solve a group of identical parallel barrels at a specified total flow.

    Parameters
    ----------
    group : CulvertGroup
        Identical parallel barrels sharing water levels.
    total_discharge : float
        Positive group flow (m³/s) before division among barrels.
    tailwater : TailwaterInput
        Absolute downstream stage (m) or a boundary evaluated at total group discharge.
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
    GroupHydraulicResult
        Total and representative flows (m³/s), shared stage (m), barrel
        solution and any equal-flow applicability notice.

    Raises
    ------
    InvalidInputError
        Flow or gravity is nonpositive, the boundary is invalid or the selected
        coefficients are unavailable or inapplicable.
    ConvergenceError
        A required hydraulic root cannot be resolved.

    Notes
    -----
    Resolve tailwater once, then solve one barrel at Q/N for N barrels.
    For N greater than one, the equal split assumes sufficiently uniform
    approach flow. Individual velocities may differ with a skewed approach
    or depressed barrels.

    References
    ----------
    NCHRP Report 734 (2012), chapter 5, p. 49.
    """
    if not isinstance(group, CulvertGroup):  # pyright: ignore[reportUnnecessaryIsInstance]
        msg = "group must be an instance of CulvertGroup."
        raise InvalidInputError(msg)

    q_tot: float = finite(total_discharge, "total_discharge")
    if q_tot <= 0:
        msg = "total_discharge must be strictly positive."
        raise InvalidInputError(msg)

    tailwater_resolution: TailwaterResolution = resolve_tailwater(tailwater, q_tot, g=g)
    q_barrel: float = q_tot / float(group.quantity)

    barrel_res: BarrelHydraulicResult = solve_barrel_hydraulics(
        barrel=group.barrel,
        discharge=q_barrel,
        tailwater=tailwater_resolution.elevation,
        inlet_coefficients=inlet_coefficients,
        entrance_loss_coefficient=entrance_loss_coefficient,
        entrance_loss_source=entrance_loss_source,
        configuration=configuration,
        g=g,
    )
    barrel_res = replace(barrel_res, tailwater_resolution=tailwater_resolution)

    return GroupHydraulicResult(
        group=group,
        total_discharge=q_tot,
        barrel_discharge=q_barrel,
        barrel_result=barrel_res,
        tailwater_resolution=tailwater_resolution,
    )
