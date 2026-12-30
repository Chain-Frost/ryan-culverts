"""Rating curve generator for culvert barrels, groups, and crossings."""

from collections.abc import Sequence
from dataclasses import dataclass

from .._validation import finite, positive_integer
from ..constants import GRAVITATIONAL_ACCELERATION
from ..exceptions import ConvergenceError, InvalidInputError
from ..inlet_control.coefficients import InletCoefficients
from ..models.barrel import CulvertBarrel
from ..models.crossing import CulvertCrossing
from ..models.enums import ControlType, HydraulicResultStatus
from ..models.results import (
    BarrelHydraulicResult,
    CrossingHydraulicResult,
    FlowRegime,
    GroupHydraulicResult,
    HydraulicWarning,
)
from ..models.tailwater import TailwaterInput, TailwaterResolution
from ..outlet_control.losses import EntranceLossCoefficient
from .barrel import solve_barrel_hydraulics
from .config import SolverConfiguration
from .crossing import solve_crossing_hydraulics


@dataclass(frozen=True, slots=True)
class RatingCurvePoint:
    """Hydraulic performance metrics at a single operating discharge.

    Headwater depth (m) is relative to the inlet invert for a barrel or
    the lowest inlet or roadway crest for a crossing. Elevations (m) share
    the project datum. Outlet velocity is in m/s and discharge in m³/s.

    `tailwater_depth` is measured above the barrel outlet invert for a barrel
    curve, or above the lowest outlet invert for a crossing curve. A Manning
    boundary's channel normal depth is separately retained as
    `tailwater_resolution.depth` relative to its channel invert.
    Crossing points report the signed flow balance in m³/s. The optional
    crossing result retains the exact per-group evidence from that solve.
    Both fields are absent (None) on standalone barrel points.
    """

    discharge: float
    headwater_elevation: float
    headwater_depth: float
    tailwater_elevation: float
    tailwater_depth: float
    outlet_velocity: float
    control_type: ControlType
    regime: FlowRegime
    warnings: tuple[HydraulicWarning, ...] = ()
    tailwater_resolution: TailwaterResolution | None = None
    status: HydraulicResultStatus = HydraulicResultStatus.VALID
    discharge_residual: float | None = None
    crossing_result: CrossingHydraulicResult | None = None


@dataclass(frozen=True, slots=True)
class RatingCurveResult:
    """Rating points sorted by discharge with minimum and maximum requested flow (m³/s)."""

    points: tuple[RatingCurvePoint, ...]
    min_discharge: float
    max_discharge: float


def generate_discharge_range(
    min_discharge: float,
    max_discharge: float,
    num_points: int = 11,
) -> tuple[float, ...]:
    """Generate linearly spaced positive discharges for rating curve evaluation.

    Parameters
    ----------
    min_discharge : float
        Minimum discharge Q_min (m³/s), strictly positive.
    max_discharge : float
        Maximum discharge Q_max (m³/s), strictly greater than min_discharge.
    num_points : int, default=11
        Number of points in sequence, must be at least 2.

    Returns
    -------
    tuple[float, ...]
        Linearly spaced sequence of discharges.

    Raises
    ------
    InvalidInputError
        The bounds are nonfinite, nonpositive or unordered, or fewer than two
        points are requested.
    """
    q_min: float = finite(min_discharge, "min_discharge")
    if q_min <= 0:
        msg = "min_discharge must be strictly positive."
        raise InvalidInputError(msg)

    q_max: float = finite(max_discharge, "max_discharge")
    if q_max <= q_min:
        msg = "max_discharge must be strictly greater than min_discharge."
        raise InvalidInputError(msg)

    n: int = positive_integer(num_points, "num_points")
    if n < 2:
        msg = "num_points must be at least 2."
        raise InvalidInputError(msg)

    step: float = (q_max - q_min) / float(n - 1)
    return tuple(q_min + i * step for i in range(n))


def generate_barrel_rating_curve(
    barrel: CulvertBarrel,
    discharges: Sequence[float],
    tailwater: TailwaterInput,
    *,
    inlet_coefficients: InletCoefficients | None = None,
    entrance_loss_coefficient: float | EntranceLossCoefficient | None = None,
    configuration: SolverConfiguration | None = None,
    g: float = GRAVITATIONAL_ACCELERATION,
) -> RatingCurveResult:
    """Evaluate a barrel rating curve at the requested flows.

    Parameters
    ----------
    barrel : CulvertBarrel
        Prismatic barrel with inlet and outlet inverts on the common datum (m).
    discharges : Sequence[float]
        One or more positive single-barrel flows (m³/s), in any order.
    tailwater : TailwaterInput
        Absolute downstream stage (m) or a boundary evaluated at each single-barrel flow.
    inlet_coefficients : InletCoefficients, optional
        Inlet constants for this geometry and treatment, overriding the barrel selection.
    entrance_loss_coefficient : float | EntranceLossCoefficient, optional
        Nonnegative entrance loss factor Ke (dimensionless) for outlet control.
    configuration : SolverConfiguration, optional
        Project defaults used after explicit and barrel-specific selections.
    g : float, optional
        Positive gravitational acceleration (m/s²).

    Returns
    -------
    RatingCurveResult
        Points sorted by increasing discharge, including repeated requests,
        with stages (m), velocities (m/s), status and warnings.

    Raises
    ------
    InvalidInputError
        The flow sequence is empty or a point lies outside the supported domain.
    ConvergenceError
        A required solve fails. No partial curve is returned.

    Notes
    -----
    Review warnings before interpolation. Sorting by flow does not establish
    that headwater is continuous or monotonic across a change of control.
    """
    if not discharges:
        msg = "discharges must contain at least one value."
        raise InvalidInputError(msg)

    pts: list[RatingCurvePoint] = []
    for q_raw in discharges:
        q: float = finite(q_raw, "discharge")
        if q <= 0:
            msg = "all discharge values must be strictly positive."
            raise InvalidInputError(msg)

        res: BarrelHydraulicResult = solve_barrel_hydraulics(
            barrel=barrel,
            discharge=q,
            tailwater=tailwater,
            inlet_coefficients=inlet_coefficients,
            entrance_loss_coefficient=entrance_loss_coefficient,
            configuration=configuration,
            g=g,
        )

        pt = RatingCurvePoint(
            discharge=q,
            headwater_elevation=res.headwater_elevation,
            headwater_depth=res.headwater_depth,
            tailwater_elevation=res.tailwater_elevation,
            tailwater_depth=res.tailwater_depth,
            outlet_velocity=res.velocity_outlet,
            control_type=res.control_type,
            regime=res.regime,
            warnings=res.warnings,
            tailwater_resolution=res.tailwater_resolution,
            status=res.status,
        )
        pts.append(pt)

    sorted_pts: tuple[RatingCurvePoint, ...] = tuple(sorted(pts, key=lambda p: p.discharge))
    return RatingCurveResult(
        points=sorted_pts,
        min_discharge=sorted_pts[0].discharge,
        max_discharge=sorted_pts[-1].discharge,
    )


def generate_crossing_rating_curve(
    crossing: CulvertCrossing,
    discharges: Sequence[float],
    tailwater: TailwaterInput,
    *,
    configuration: SolverConfiguration | None = None,
    g: float = GRAVITATIONAL_ACCELERATION,
    retain_results: bool = False,
) -> RatingCurveResult:
    """Evaluate a crossing rating curve at the requested flows.

    Parameters
    ----------
    crossing : CulvertCrossing
        One or more groups with common stages and an optional roadway.
    discharges : Sequence[float]
        One or more positive total crossing flows (m³/s), in any order.
    tailwater : TailwaterInput
        Absolute downstream stage (m) or a boundary evaluated at each total crossing flow.
    configuration : SolverConfiguration, optional
        Project defaults used after explicit and barrel-specific selections.
    g : float, optional
        Positive gravitational acceleration (m/s²).
    retain_results : bool, optional
        Keep the full solution with each point for profile, coefficient and
        convergence review. This uses extra memory without additional solves.

    Returns
    -------
    RatingCurveResult
        Points sorted by increasing discharge, including repeated requests,
        with stages (m), velocities (m/s), status and warnings.

    Raises
    ------
    InvalidInputError
        The flow sequence is empty or a point lies outside the supported domain.
    ConvergenceError
        A required solve fails. No partial curve is returned.

    Notes
    -----
    The reported velocity is the maximum across active barrel outlets or
    zero for roadway-only flow. Each point records the signed difference
    between conveyed and requested flow (m³/s).
    """
    if type(retain_results) is not bool:
        msg = "retain_results must be a boolean."
        raise InvalidInputError(msg)
    if not discharges:
        msg = "discharges must contain at least one value."
        raise InvalidInputError(msg)

    pts: list[RatingCurvePoint] = []
    for q_raw in discharges:
        q: float = finite(q_raw, "discharge")
        if q <= 0:
            msg = "all discharge values must be strictly positive."
            raise InvalidInputError(msg)

        try:
            c_res: CrossingHydraulicResult = solve_crossing_hydraulics(
                crossing=crossing,
                total_discharge=q,
                tailwater=tailwater,
                configuration=configuration,
                g=g,
            )
        except ConvergenceError as exc:
            exc.add_note(f"Crossing rating curve failed at total discharge {q} m³/s.")
            raise

        # Report the maximum active outlet velocity. A multi-group point is explicitly
        # mixed when active groups do not share one control or regime.
        active_results: tuple[GroupHydraulicResult, ...] = tuple(
            group_result for group_result in c_res.group_results if group_result.barrel_discharge > 0.0
        )
        v_out_max: float = max(
            (group_result.barrel_result.velocity_outlet for group_result in active_results),
            default=0.0,
        )
        control_types: set[ControlType] = {result.barrel_result.control_type for result in active_results}
        regimes: set[FlowRegime] = {result.barrel_result.regime for result in active_results}
        control_type: ControlType = next(iter(control_types)) if len(control_types) == 1 else ControlType.MIXED
        regime: FlowRegime = next(iter(regimes)) if len(regimes) == 1 else FlowRegime.MIXED
        if c_res.roadway_discharge > 0.0:
            if active_results:
                control_type = ControlType.MIXED
                regime = FlowRegime.MIXED
            else:
                control_type = ControlType.ROADWAY
                regime = FlowRegime.ROADWAY_OVERTOPPING
        point_warnings: tuple[HydraulicWarning, ...] = tuple(
            dict.fromkeys(warning for group_result in active_results for warning in group_result.barrel_result.warnings)
        )

        hw_depth: float = c_res.headwater_elevation - crossing.min_headwater_reference_elevation
        tw_depth = max(0.0, c_res.tailwater_elevation - crossing.min_outlet_invert)

        pt = RatingCurvePoint(
            discharge=q,
            headwater_elevation=c_res.headwater_elevation,
            headwater_depth=hw_depth,
            tailwater_elevation=c_res.tailwater_elevation,
            tailwater_depth=tw_depth,
            outlet_velocity=v_out_max,
            control_type=control_type,
            regime=regime,
            warnings=point_warnings,
            tailwater_resolution=c_res.tailwater_resolution,
            status=c_res.status,
            discharge_residual=c_res.discharge_residual,
            crossing_result=c_res if retain_results else None,
        )
        pts.append(pt)

    sorted_pts: tuple[RatingCurvePoint, ...] = tuple(sorted(pts, key=lambda p: p.discharge))
    return RatingCurveResult(
        points=sorted_pts,
        min_discharge=sorted_pts[0].discharge,
        max_discharge=sorted_pts[-1].discharge,
    )
