"""Culvert crossing hydraulic solver aggregating multiple culvert groups."""

import math
from collections.abc import Callable
from dataclasses import replace

from .._validation import finite
from ..constants import GRAVITATIONAL_ACCELERATION
from ..exceptions import ConvergenceError, InvalidInputError
from ..inlet_control.coefficients import InletCoefficients
from ..models.barrel import CulvertBarrel
from ..models.crossing import CulvertCrossing
from ..models.enums import ControlType, ConvergenceCalculation, HydraulicWarningCode
from ..models.group import CulvertGroup
from ..models.results import (
    BarrelHydraulicResult,
    ConvergenceRecord,
    CrossingHydraulicResult,
    FlowRegime,
    GroupHydraulicResult,
)
from ..models.tailwater import (
    TailwaterCondition,
    TailwaterInput,
    TailwaterRatingCurve,
    TailwaterResolution,
    resolve_tailwater,
)
from ..numerical.roots import RootResult, solve_brent
from ..numerical.tolerances import RootTolerances
from ..outlet_control.losses import EntranceLossCoefficient
from ..references.models import SourceReference
from ..roadway.overtopping import (
    RoadwayOvertoppingResult,
    calculate_roadway_overtopping,
    minimum_supported_roadway_headwater,
)
from .barrel import solve_barrel_hydraulics
from .config import SolverConfiguration
from .group import solve_group_hydraulics

_HW_ROOT_TOLERANCES = RootTolerances(x_abs=1e-8, x_rel=1e-9)
# A small discharge bracket alone can straddle a jump in headwater.
_HEADWATER_RESIDUAL_LIMIT = 1e-6  # metres
_DISCHARGE_ROOT_TOLERANCES = RootTolerances(x_abs=1e-9, x_rel=1e-9, residual_abs=_HEADWATER_RESIDUAL_LIMIT)


def solve_barrel_discharge_for_headwater(
    barrel: CulvertBarrel,
    headwater_elevation: float,
    tailwater: TailwaterInput,
    *,
    inlet_coefficients: InletCoefficients | None = None,
    entrance_loss_coefficient: float | EntranceLossCoefficient | None = None,
    entrance_loss_source: SourceReference | None = None,
    configuration: SolverConfiguration | None = None,
    g: float = GRAVITATIONAL_ACCELERATION,
) -> float:
    """Solve barrel capacity at a specified upstream elevation.

    Parameters
    ----------
    barrel : CulvertBarrel
        Prismatic barrel with inlet and outlet inverts on the common datum (m).
    headwater_elevation : float
        Target upstream water-surface elevation (m) on the common datum.
    tailwater : TailwaterInput
        Absolute downstream stage (m) or a boundary evaluated at each trial barrel discharge.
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
    float
        Flow through one barrel (m³/s), zero for an inactive barrel.

    Raises
    ------
    InvalidInputError
        The inputs are invalid or a root cannot be bracketed within the
        supported boundary range.
    ConvergenceError
        The headwater residual fails its tolerance or the solver detects
        an ambiguous control transition.

    Notes
    -----
    Depths up to 1e-6 m above the inlet give zero flow, as does a fixed
    tailwater at or above the target stage.
    A tabulated boundary limits the search to its discharge range.
    The coupled solve re-evaluates stage at each trial barrel discharge.
    """
    discharge, _ = _solve_barrel_discharge_for_headwater(
        barrel,
        headwater_elevation,
        tailwater,
        inlet_coefficients=inlet_coefficients,
        entrance_loss_coefficient=entrance_loss_coefficient,
        entrance_loss_source=entrance_loss_source,
        configuration=configuration,
        g=g,
    )
    return discharge


def solve_barrel_discharge_for_headwater_ratio(
    barrel: CulvertBarrel,
    headwater_ratio: float,
    tailwater: TailwaterInput,
    *,
    inlet_coefficients: InletCoefficients | None = None,
    entrance_loss_coefficient: float | EntranceLossCoefficient | None = None,
    entrance_loss_source: SourceReference | None = None,
    configuration: SolverConfiguration | None = None,
    g: float = GRAVITATIONAL_ACCELERATION,
) -> float:
    """Solve single-barrel capacity for a specified headwater depth ratio.

    Parameters
    ----------
    barrel : CulvertBarrel
        Prismatic barrel with inlet and outlet inverts on the common datum (m).
    headwater_ratio : float
        Nonnegative ratio of upstream depth above the inlet to barrel rise.
    tailwater : TailwaterInput
        Absolute downstream stage (m) or a boundary evaluated at each trial barrel discharge.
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
    float
        Flow through one barrel (m³/s), zero for an inactive barrel.

    Raises
    ------
    InvalidInputError
        The inputs are invalid or a root cannot be bracketed within the
        supported boundary range.
    ConvergenceError
        The headwater residual fails its tolerance or the solver detects
        an ambiguous control transition.

    Notes
    -----
    The target stage equals inlet invert plus the ratio times barrel rise.
    The ratio is dimensionless. Each trial flow resolves its own tailwater.
    A tabulated boundary limits the search to its discharge range.
    """
    ratio: float = finite(headwater_ratio, "headwater_ratio")
    if ratio < 0.0:
        msg = "headwater_ratio must be nonnegative."
        raise InvalidInputError(msg)
    return solve_barrel_discharge_for_headwater(
        barrel,
        headwater_elevation=barrel.inlet_invert + ratio * barrel.geometry.rise,
        tailwater=tailwater,
        inlet_coefficients=inlet_coefficients,
        entrance_loss_coefficient=entrance_loss_coefficient,
        entrance_loss_source=entrance_loss_source,
        configuration=configuration,
        g=g,
    )


def solve_group_discharge_for_headwater(
    group: CulvertGroup,
    headwater_elevation: float,
    tailwater: TailwaterInput,
    *,
    configuration: SolverConfiguration | None = None,
    g: float = GRAVITATIONAL_ACCELERATION,
) -> float:
    """Solve group capacity at a specified upstream elevation.

    Parameters
    ----------
    group : CulvertGroup
        Identical parallel barrels sharing water levels.
    headwater_elevation : float
        Target upstream water-surface elevation (m) on the common datum.
    tailwater : TailwaterInput
        Absolute downstream stage (m) or a boundary evaluated at each trial total group discharge.
    configuration : SolverConfiguration, optional
        Project defaults used after explicit and barrel-specific selections.
    g : float, optional
        Positive gravitational acceleration (m/s²).

    Returns
    -------
    float
        Total group flow (m³/s), zero for an inactive group.

    Raises
    ------
    InvalidInputError
        The inputs are invalid or a root cannot be bracketed within the
        supported boundary range.
    ConvergenceError
        The headwater residual fails its tolerance or the solver detects
        an ambiguous control transition.

    Notes
    -----
    At fixed tailwater the group conveys N times the representative barrel
    flow. For a varying boundary evaluate the stage at each trial group flow.
    A tabulated boundary limits the search to its discharge range.
    """
    if not isinstance(group, CulvertGroup):  # pyright: ignore[reportUnnecessaryIsInstance]
        msg = "group must be an instance of CulvertGroup."
        raise InvalidInputError(msg)
    hw_elev: float = finite(headwater_elevation, "headwater_elevation")
    if _is_fixed_tailwater(tailwater):
        barrel_discharge: float = solve_barrel_discharge_for_headwater(
            barrel=group.barrel,
            headwater_elevation=hw_elev,
            tailwater=tailwater,
            configuration=configuration,
            g=g,
        )
        return float(group.quantity) * barrel_discharge
    if hw_elev <= group.barrel.inlet_invert:
        return 0.0

    def forward(discharge: float) -> BarrelHydraulicResult:
        return solve_group_hydraulics(
            group,
            total_discharge=discharge,
            tailwater=tailwater,
            configuration=configuration,
            g=g,
        ).barrel_result

    q_scale: float = float(group.quantity) * _barrel_discharge_scale(group.barrel, hw_elev, g)
    return _solve_inverse_discharge(
        target_headwater=hw_elev,
        tailwater=tailwater,
        initial_scale=q_scale,
        forward=forward,
    ).root


def solve_crossing_discharge_for_headwater(
    crossing: CulvertCrossing,
    headwater_elevation: float,
    tailwater: TailwaterInput,
    *,
    configuration: SolverConfiguration | None = None,
    g: float = GRAVITATIONAL_ACCELERATION,
) -> float:
    """Solve crossing capacity at a specified upstream elevation.

    Parameters
    ----------
    crossing : CulvertCrossing
        One or more groups with common stages and an optional roadway.
    headwater_elevation : float
        Target upstream water-surface elevation (m) on the common datum.
    tailwater : TailwaterInput
        Absolute downstream stage (m) or a boundary evaluated at each trial total crossing discharge.
    configuration : SolverConfiguration, optional
        Project defaults used after explicit and barrel-specific selections.
    g : float, optional
        Positive gravitational acceleration (m/s²).

    Returns
    -------
    float
        Total flow through all groups and any roadway (m³/s), zero for an inactive crossing.

    Raises
    ------
    InvalidInputError
        The inputs are invalid or a root cannot be bracketed within the
        supported boundary range.
    ConvergenceError
        The headwater residual fails its tolerance or the solver detects
        an ambiguous control transition.

    Notes
    -----
    Fixed-stage solutions sum the group and roadway contributions. A varying
    boundary requires a crossing solve at each trial total discharge.
    A tabulated boundary limits the search to its discharge range.
    """
    if not isinstance(crossing, CulvertCrossing):  # pyright: ignore[reportUnnecessaryIsInstance]
        msg = "crossing must be an instance of CulvertCrossing."
        raise InvalidInputError(msg)
    hw_elev: float = finite(headwater_elevation, "headwater_elevation")
    if not _is_fixed_tailwater(tailwater):
        if hw_elev <= crossing.min_headwater_reference_elevation:
            return 0.0

        def forward(discharge: float) -> CrossingHydraulicResult:
            return solve_crossing_hydraulics(
                crossing,
                total_discharge=discharge,
                tailwater=tailwater,
                configuration=configuration,
                g=g,
            )

        q_scale: float = sum(
            float(group.quantity) * _barrel_discharge_scale(group.barrel, hw_elev, g) for group in crossing.groups
        )
        return _solve_inverse_discharge(
            target_headwater=hw_elev,
            tailwater=tailwater,
            initial_scale=q_scale,
            forward=forward,
        ).root

    tw_elev: float = (
        tailwater.elevation if isinstance(tailwater, TailwaterCondition) else finite(tailwater, "tailwater")
    )
    return _crossing_discharge_at_stage(
        crossing, hw_elev, tw_elev, configuration=configuration, g=g, check_ambiguity=True
    )


def _crossing_discharge_at_stage(
    crossing: CulvertCrossing,
    headwater_elevation: float,
    tailwater: float,
    *,
    configuration: SolverConfiguration | None,
    g: float,
    check_ambiguity: bool,
) -> float:
    """Allow trial stages to span transitions, but check each accepted solution."""
    total_discharge = 0.0
    for group in crossing.groups:
        discharge, _ = _solve_barrel_discharge_for_headwater(
            group.barrel,
            headwater_elevation,
            tailwater,
            configuration=configuration,
            g=g,
            check_ambiguity=check_ambiguity,
        )
        total_discharge += group.quantity * discharge
    if crossing.roadway is not None:
        total_discharge += calculate_roadway_overtopping(
            roadway=crossing.roadway,
            headwater_elevation=headwater_elevation,
            tailwater_elevation=tailwater,
        ).discharge
    return total_discharge


def _solve_barrel_discharge_for_headwater(
    barrel: CulvertBarrel,
    headwater_elevation: float,
    tailwater: TailwaterInput,
    *,
    inlet_coefficients: InletCoefficients | None = None,
    entrance_loss_coefficient: float | EntranceLossCoefficient | None = None,
    entrance_loss_source: SourceReference | None = None,
    configuration: SolverConfiguration | None = None,
    g: float = GRAVITATIONAL_ACCELERATION,
    check_ambiguity: bool = True,
) -> tuple[float, RootResult | None]:
    """Return discharge and its root diagnostics for crossing aggregation."""
    hw_elev: float = finite(headwater_elevation, "headwater_elevation")
    if hw_elev <= barrel.inlet_invert:
        return 0.0, None

    hw_depth: float = hw_elev - barrel.inlet_invert
    if hw_depth <= 1e-6:
        return 0.0, None

    q_scale: float = _barrel_discharge_scale(barrel, hw_elev, g)

    if _is_fixed_tailwater(tailwater):
        tw = tailwater.elevation if isinstance(tailwater, TailwaterCondition) else finite(tailwater, "tailwater")
        if hw_elev <= tw:
            return 0.0, None

    def forward(discharge: float) -> BarrelHydraulicResult:
        return solve_barrel_hydraulics(
            barrel=barrel,
            discharge=discharge,
            tailwater=tailwater,
            inlet_coefficients=inlet_coefficients,
            entrance_loss_coefficient=entrance_loss_coefficient,
            entrance_loss_source=entrance_loss_source,
            configuration=configuration,
            g=g,
        )

    root_result = _solve_inverse_discharge(
        target_headwater=hw_elev,
        tailwater=tailwater,
        initial_scale=q_scale,
        forward=forward,
        check_ambiguity=check_ambiguity,
    )
    return root_result.root, root_result


def _is_fixed_tailwater(tailwater: TailwaterInput) -> bool:
    return isinstance(tailwater, TailwaterCondition) or (
        isinstance(tailwater, (float, int)) and not isinstance(tailwater, bool)
    )


def _barrel_discharge_scale(barrel: CulvertBarrel, headwater_elevation: float, g: float) -> float:
    accel: float = finite(g, "g")
    if accel <= 0.0:
        msg = "g must be strictly positive."
        raise InvalidInputError(msg)
    hw_depth: float = max(0.0, headwater_elevation - barrel.inlet_invert)
    return max(0.01, barrel.geometry.area_full * math.sqrt(accel * min(barrel.geometry.rise, hw_depth)))


class _TrialStageGapError(ConvergenceError):
    """Adjacent barrel flows skip a trial stage. Bracket units are absolute metres."""


def _solve_stage_depth(
    residual: Callable[[float], float], lower_stage: float, upper_stage: float, flow_limit: float
) -> RootResult:
    """Restrict the crossing search to a supported side of a trial-stage gap.

    A steep-to-mild profile switch can leave an interval with no barrel
    inverse. Test the actual crossing capacities at the two limiting heads.
    Never interpolate a capacity in the gap or return one of its edges
    unless the original flow balance is satisfied.
    """
    lower = 0.0
    upper = upper_stage - lower_stage
    tolerances = replace(_HW_ROOT_TOLERANCES, residual_abs=flow_limit)
    while True:
        try:
            return solve_brent(function=residual, lower=lower, upper=upper, tolerances=tolerances)
        except _TrialStageGapError as gap:
            low, high = (stage - lower_stage for stage in gap.bracket)
            if not lower < low < high < upper:
                raise
            low_balance = residual(low)
            high_balance = residual(high)
            if low_balance >= 0.0 and high_balance > 0.0:
                upper = low
            elif low_balance < 0.0 and high_balance <= 0.0:
                lower = high
            else:
                msg = "No unique supported crossing allocation across a hydraulic-control stage gap."
                raise ConvergenceError(msg, bracket=gap.bracket, iterations=gap.iterations) from gap


def _solve_inverse_discharge(
    *,
    target_headwater: float,
    tailwater: TailwaterInput,
    initial_scale: float,
    forward: Callable[[float], BarrelHydraulicResult | CrossingHydraulicResult],
    check_ambiguity: bool = True,
) -> RootResult:
    """Solve ``HW(Q, TW(Q)) - target`` over the boundary's supported flow range."""
    q_scale: float = max(0.01, finite(initial_scale, "initial_scale"))
    # Start above the numerical dry limit and contract only for small targets.
    q_lo: float = min(0.01, q_scale * 0.01)
    q_hi: float = max(q_scale, 0.01)
    maximum: float | None = None
    if isinstance(tailwater, TailwaterRatingCurve):
        maximum = tailwater.max_discharge
        q_lo = tailwater.min_discharge or min(q_lo, maximum / 2.0)
        q_hi = min(max(q_hi, q_lo * 2.0), maximum)

    samples: dict[float, float] = {}
    ambiguous: set[float] = set()

    def residual(discharge: float) -> float:
        if discharge not in samples:
            solution = forward(discharge)
            samples[discharge] = solution.headwater_elevation - target_headwater
            if check_ambiguity and _has_transition_warning(solution):
                ambiguous.add(discharge)
        return samples[discharge]

    residual_lo: float = residual(q_lo)
    if residual_lo > 0.0:
        if isinstance(tailwater, TailwaterRatingCurve) and tailwater.min_discharge > 0.0:
            msg = "Target headwater requires discharge below the tailwater rating-curve range."
            raise InvalidInputError(msg)
        for _ in range(40):
            q_hi = q_lo
            q_lo *= 0.1
            residual_lo = residual(q_lo)
            if residual_lo <= 0.0:
                break
        else:
            msg = "Unable to bracket a coupled inverse solution at low discharge."
            raise InvalidInputError(msg)

    residual_hi: float = residual(q_hi)
    for _ in range(40):
        if residual_hi >= 0.0:
            break
        if maximum is not None and q_hi >= maximum:
            msg = "Target headwater requires discharge above the tailwater rating-curve range."
            raise InvalidInputError(msg)
        q_hi = min(q_hi * 2.0, maximum) if maximum is not None else q_hi * 2.0
        residual_hi = residual(q_hi)
    else:
        msg = "Unable to bracket a coupled inverse solution at high discharge."
        raise InvalidInputError(msg)

    try:
        result = solve_brent(
            function=residual,
            lower=q_lo,
            upper=q_hi,
            tolerances=_DISCHARGE_ROOT_TOLERANCES,
        )
    except ConvergenceError as exc:
        low, high = exc.bracket
        # Restrict this signal to an observed upward jump between adjacent
        # representable flows in this trial. Public and final inverses stay strict.
        if (
            not check_ambiguity
            and math.nextafter(low, math.inf) == high
            and low in samples
            and high in samples
            and samples[low] < 0.0 < samples[high]
        ):
            heads = (target_headwater + samples[low], target_headwater + samples[high])
            msg = "Trial headwater lies in a gap between adjacent barrel flows."
            raise _TrialStageGapError(msg, bracket=heads, iterations=exc.iterations) from exc
        raise
    if check_ambiguity:
        _check_inverse_solution(result, samples, ambiguous)
    return result


def _has_transition_warning(solution: BarrelHydraulicResult | CrossingHydraulicResult) -> bool:
    """Check the adopted profile of each active barrel at a candidate flow."""
    barrels = (
        (solution,)
        if isinstance(solution, BarrelHydraulicResult)
        else tuple(group.barrel_result for group in solution.group_results if group.barrel_discharge > 0.0)
    )
    return any(
        warning.code is HydraulicWarningCode.CONTROL_TRANSITION_UNRESOLVED
        for barrel in barrels
        for warning in barrel.warnings
    )


def _check_inverse_solution(result: RootResult, samples: dict[float, float], ambiguous: set[float]) -> None:
    """Reject sampled reversals across the target on either side of the root."""
    tolerance = _HEADWATER_RESIDUAL_LIMIT
    if result.root in ambiguous or any(
        (q < result.root and r > tolerance) or (q > result.root and r < -tolerance) for q, r in samples.items()
    ):
        msg = "Ambiguous inverse discharge at a hydraulic-control transition."
        raise ConvergenceError(msg, bracket=result.bracket, iterations=result.iterations)


def _inactive_barrel(
    barrel: CulvertBarrel, gov_hw_elev: float, tw_elev: float, tailwater_resolution: TailwaterResolution
) -> BarrelHydraulicResult:
    return BarrelHydraulicResult(
        barrel=barrel,
        discharge=0.0,
        headwater_elevation=gov_hw_elev,
        headwater_depth=max(0.0, gov_hw_elev - barrel.inlet_invert),
        tailwater_elevation=tw_elev,
        tailwater_depth=max(0.0, tw_elev - barrel.outlet_invert),
        regime=FlowRegime.INACTIVE,
        control_type=ControlType.NONE,
        velocity_outlet=0.0,
        outlet_depth=0.0,
        critical_depth=0.0,
        normal_depth=None,
        profile_curve=None,
        tailwater_resolution=tailwater_resolution,
    )


def solve_crossing_hydraulics(  # noqa: C901
    crossing: CulvertCrossing,
    total_discharge: float,
    tailwater: TailwaterInput,
    *,
    configuration: SolverConfiguration | None = None,
    g: float = GRAVITATIONAL_ACCELERATION,
) -> CrossingHydraulicResult:
    """Balance culvert and roadway flow at a common upstream elevation.

    Parameters
    ----------
    crossing : CulvertCrossing
        One or more groups with common stages and an optional roadway.
    total_discharge : float
        Positive requested flow (m³/s), including any roadway overflow.
    tailwater : TailwaterInput
        Absolute downstream stage (m) or a boundary evaluated at total crossing discharge.
    configuration : SolverConfiguration, optional
        Project defaults used after explicit and barrel-specific selections.
    g : float, optional
        Positive gravitational acceleration (m/s²).

    Returns
    -------
    CrossingHydraulicResult
        Common stages (m), group allocations and roadway flow (m³/s), signed
        flow residual, applicability notices and available root diagnostics.

    Raises
    ------
    InvalidInputError
        Inputs are invalid or the boundary or roadway lies outside its supported range.
    ConvergenceError
        The common stage, a group allocation or the final flow balance cannot be resolved.

    Notes
    -----
    The sum of group and roadway discharges must match the request. A
    positive residual denotes excess capacity. Identical active barrels
    can use a direct equal split when the road is dry and higher inlets are
    above both stages. That path has no allocation or common-stage roots.
    The iterative path solves relative to a local lower bound and reports
    the stage and bracket on the original datum.
    """
    if not isinstance(crossing, CulvertCrossing):  # pyright: ignore[reportUnnecessaryIsInstance]
        msg = "crossing must be an instance of CulvertCrossing."
        raise InvalidInputError(msg)

    q_tot: float = finite(total_discharge, "total_discharge")
    if q_tot <= 0:
        msg = "total_discharge must be strictly positive."
        raise InvalidInputError(msg)

    tailwater_resolution: TailwaterResolution = resolve_tailwater(tailwater=tailwater, discharge=q_tot, g=g)
    tw_elev: float = tailwater_resolution.elevation

    # The absolute term is in m³/s. Cap the allowance for very small flows so
    # even a dry crossing cannot be accepted merely because Q is tiny.
    flow_limit = min(1e-7 + 1e-6 * q_tot, 1e-3 * q_tot)

    def checked_result(result: CrossingHydraulicResult) -> CrossingHydraulicResult:
        residual = result.discharge_residual
        if not math.isfinite(residual) or abs(residual) > flow_limit:
            root = result.headwater_convergence
            stage = result.headwater_elevation
            msg = f"Crossing flow imbalance {residual:g} m³/s exceeds tolerance {flow_limit:g} m³/s."
            raise ConvergenceError(
                msg,
                bracket=(stage, stage) if root is None else root.result.bracket,
                iterations=0 if root is None else root.result.iterations,
            )
        return result

    # If the lowest barrels take all flow below the next inlet and road,
    # continuity fixes their discharge without an ambiguous inverse solve.
    invert = crossing.min_inlet_invert
    lowest = tuple(group for group in crossing.groups if group.barrel.inlet_invert == invert)
    first = lowest[0]
    all_lowest = len(lowest) == crossing.num_groups
    next_invert = min(
        (group.barrel.inlet_invert for group in crossing.groups if group.barrel.inlet_invert > invert),
        default=math.inf,
    )
    road = crossing.roadway
    can_be_dry = road is None or max(invert, tw_elev) <= road.minimum_crest_elevation
    # Labels identify assets, but coefficients and their provenance must match.
    if (
        can_be_dry
        and tw_elev < next_invert
        and all(replace(group.barrel, label=first.barrel.label) == first.barrel for group in lowest[1:])
    ):
        # A trial with all flow in the lowest barrels may exceed their
        # supported range even when a shared allocation is valid.
        try:
            representative = solve_group_hydraulics(
                group=CulvertGroup(first.barrel, sum(group.quantity for group in lowest)),
                total_discharge=q_tot,
                tailwater=tw_elev,
                configuration=configuration,
                g=g,
            )
        except (ConvergenceError, InvalidInputError):
            if all_lowest:
                raise
        else:
            direct_hw = representative.barrel_result.headwater_elevation
            dry_road = road is None or direct_hw <= road.minimum_crest_elevation
            isolated = max(invert, tw_elev) < direct_hw < next_invert
            if dry_road and (all_lowest or isolated):
                direct_groups = tuple(
                    replace(
                        representative,
                        group=group,
                        total_discharge=q_tot if len(lowest) == 1 else representative.barrel_discharge * group.quantity,
                        barrel_result=replace(
                            representative.barrel_result,
                            barrel=group.barrel,
                            tailwater_resolution=tailwater_resolution,
                        ),
                        tailwater_resolution=tailwater_resolution,
                    )
                    if group.barrel.inlet_invert == invert
                    else GroupHydraulicResult(
                        group=group,
                        total_discharge=0.0,
                        barrel_discharge=0.0,
                        barrel_result=_inactive_barrel(group.barrel, direct_hw, tw_elev, tailwater_resolution),
                        tailwater_resolution=tailwater_resolution,
                    )
                    for group in crossing.groups
                )
                return checked_result(
                    CrossingHydraulicResult(
                        headwater_elevation=direct_hw,
                        roadway_result=None
                        if road is None
                        else calculate_roadway_overtopping(road, direct_hw, tw_elev),
                        total_discharge=q_tot,
                        tailwater_elevation=tw_elev,
                        group_results=direct_groups,
                        tailwater_resolution=tailwater_resolution,
                    )
                )

    # Multi-group crossing: solve common HW elevation
    def crossing_discharge_at_hw(hw: float) -> float:
        return _crossing_discharge_at_stage(
            crossing,
            check_ambiguity=False,
            headwater_elevation=hw,
            tailwater=tw_elev,
            configuration=configuration,
            g=g,
        )

    # Bracket HW elevation without entering unsupported near-equal roadway submergence.
    min_bound: float = max(crossing.min_headwater_reference_elevation, tw_elev)
    roadway_lower_bound: float | None = None
    if crossing.roadway is not None and tw_elev > crossing.roadway.minimum_crest_elevation:
        roadway_lower_bound = minimum_supported_roadway_headwater(
            crossing.roadway,
            tw_elev,
        )
    hw_lo: float = max(min_bound, roadway_lower_bound) if roadway_lower_bound is not None else min_bound
    hw_hi: float = max(max(crossing.max_inlet_invert, tw_elev) + 1.0, hw_lo + 1.0)

    # A relative tolerance on absolute elevation would depend on the choice
    # of vertical datum. Work in metres above the lower bound instead.
    def hw_residual(depth: float) -> float:
        return crossing_discharge_at_hw(hw_lo + depth) - q_tot

    lower_residual = hw_residual(0.0)
    if lower_residual > flow_limit:
        msg = (
            "Requested crossing discharge would require roadway submergence outside "
            "the supported FHWA correction range."
        )
        raise InvalidInputError(msg)
    if lower_residual >= 0.0:
        # At the supported submergence limit, rounding may leave a positive
        # residual within the continuity budget. Never step outside that limit.
        hw_root = RootResult(root=hw_lo, residual=lower_residual, bracket=(hw_lo, hw_lo), iterations=0)
    else:
        for _ in range(40):
            if crossing_discharge_at_hw(hw_hi) >= q_tot:
                break
            hw_hi += 1.0

        depth_root = _solve_stage_depth(hw_residual, hw_lo, hw_hi, flow_limit)
        hw_root = replace(
            depth_root,
            root=hw_lo + depth_root.root,
            bracket=(hw_lo + depth_root.bracket[0], hw_lo + depth_root.bracket[1]),
        )
    gov_hw_elev = hw_root.root

    # Build group results at solved headwater elevation
    group_results: list[GroupHydraulicResult] = []
    for grp in crossing.groups:
        q_b, discharge_root = _solve_barrel_discharge_for_headwater(
            barrel=grp.barrel,
            headwater_elevation=gov_hw_elev,
            tailwater=tw_elev,
            configuration=configuration,
            g=g,
        )
        q_grp: float = float(grp.quantity) * q_b
        if q_b > 0:
            b_res: BarrelHydraulicResult = solve_barrel_hydraulics(
                barrel=grp.barrel,
                discharge=q_b,
                tailwater=tw_elev,
                configuration=configuration,
                g=g,
            )
            b_res = replace(b_res, tailwater_resolution=tailwater_resolution)
        else:
            # Preserve an exact dry/inactive result instead of fabricating a tiny flow.
            b_res = _inactive_barrel(grp.barrel, gov_hw_elev, tw_elev, tailwater_resolution)

        g_res = GroupHydraulicResult(
            group=grp,
            total_discharge=q_grp,
            barrel_discharge=q_b,
            barrel_result=b_res,
            discharge_convergence=(
                None
                if discharge_root is None
                else ConvergenceRecord(
                    calculation=ConvergenceCalculation.BARREL_DISCHARGE,
                    result=discharge_root,
                )
            ),
            tailwater_resolution=tailwater_resolution,
        )
        group_results.append(g_res)

    roadway_result: RoadwayOvertoppingResult | None = (
        None
        if crossing.roadway is None
        else calculate_roadway_overtopping(
            roadway=crossing.roadway,
            headwater_elevation=gov_hw_elev,
            tailwater_elevation=tw_elev,
        )
    )

    return checked_result(
        CrossingHydraulicResult(
            headwater_elevation=gov_hw_elev,
            total_discharge=q_tot,
            tailwater_elevation=tw_elev,
            group_results=tuple(group_results),
            headwater_convergence=ConvergenceRecord(
                calculation=ConvergenceCalculation.CROSSING_HEADWATER,
                result=hw_root,
            ),
            roadway_result=roadway_result,
            tailwater_resolution=tailwater_resolution,
        )
    )
