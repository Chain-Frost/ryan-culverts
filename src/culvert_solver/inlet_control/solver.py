"""Inlet control headwater solver combining unsubmerged, transition, and submerged flow."""

from dataclasses import dataclass

from .._validation import finite
from ..constants import GRAVITATIONAL_ACCELERATION
from ..exceptions import InvalidInputError
from ..geometry.circular import CircularGeometry
from ..geometry.elliptical import HorizontalEllipseGeometry, VerticalEllipseGeometry
from ..geometry.filleted_rectangular import FilletedRectangularGeometry
from ..geometry.hy8_oval import Hy8ConcreteOvalGeometry
from ..geometry.rectangular import RectangularGeometry
from ..hydraulics.critical import CriticalDepthResult, calculate_critical_depth
from ..models.barrel import CulvertBarrel
from ..models.enums import GeometryShape, HydraulicWarningCode, InletEquationForm
from ..models.materials import CONCRETE, CONCRETE_BOX, CONCRETE_PIPE, CORRUGATED_STEEL
from ..models.results import FlowRegime, HydraulicWarning
from .coefficients import (
    BOX_CONCRETE_FLARED_WINGWALLS_30_75,
    CIRCULAR_CMP_HEADWALL,
    CIRCULAR_CONCRETE_SQUARE_EDGE,
    InletCoefficients,
)
from .fhwa import (
    KU_SI,
    Q_STAR_SUBMERGED_THRESHOLD,
    Q_STAR_UNSUBMERGED_LIMIT,
    flow_parameter,
    submerged_headwater,
    transition_headwater,
    unsubmerged_headwater_form_1,
    unsubmerged_headwater_form_2,
)

# HDS-5 Section 3.5.2, printed page 3.39. Values above the laboratory
# curve range use a separately fitted general-orifice extension in HY-8.
HDS5_LABORATORY_HW_D_MAX: float = 3.0

# HY-8 8.0.1.2 comparison reports show a version-specific marker near this
# ratio. The local threshold is deliberately a conservative review boundary,
# not a claim about HY-8's cross-version behaviour.
EXTREME_HEADWATER_RATIO: float = 10.0


@dataclass(frozen=True, slots=True)
class InletControlResult:
    """Inlet-control candidate for a single discharge (m³/s).

    Depth is measured above the inlet invert (m). Adding that invert gives
    the absolute headwater elevation (m). The headwater ratio divides depth
    by rise. Critical depth and specific energy (m) may be absent when the
    selected formula does not require them. Inspect warnings before using
    an extrapolated result.
    """

    headwater_depth: float
    headwater_elevation: float
    regime: FlowRegime
    discharge: float
    flow_parameter: float
    headwater_ratio: float
    critical_depth: float | None = None
    specific_energy: float | None = None
    warnings: tuple[HydraulicWarning, ...] = ()


def _high_head_warnings(headwater_ratio: float) -> tuple[HydraulicWarning, ...]:
    """Return stable review warnings for results above HDS-5's laboratory curve range."""
    if headwater_ratio <= HDS5_LABORATORY_HW_D_MAX:
        return ()

    warnings: list[HydraulicWarning] = [
        HydraulicWarning(
            code=HydraulicWarningCode.INLET_CONTROL_HIGH_HEAD_EXTENSION,
            message=(
                "Inlet-control HW/D exceeds the HDS-5 laboratory curve range of 3.0; "
                "the direct Appendix A.3 orifice relationship is an extrapolated "
                "project method and requires engineering review."
            ),
        )
    ]
    if headwater_ratio > EXTREME_HEADWATER_RATIO:
        warnings.append(
            HydraulicWarning(
                code=HydraulicWarningCode.INLET_CONTROL_EXTREME_HEADWATER,
                message=(
                    "Inlet-control HW/D exceeds the project's extreme-headwater review "
                    "threshold of 10.0; do not treat this result as ordinarily validated."
                ),
            )
        )
    return tuple(warnings)


def _default_coefficients_for_barrel(barrel: CulvertBarrel) -> InletCoefficients:
    """Select standard default inlet coefficients based on geometry and material."""
    if isinstance(barrel.geometry, CircularGeometry):
        if barrel.material == CORRUGATED_STEEL:
            return CIRCULAR_CMP_HEADWALL
        if barrel.material in {CONCRETE, CONCRETE_PIPE}:
            return CIRCULAR_CONCRETE_SQUARE_EDGE
        msg = (
            "No default inlet coefficients exist for this circular barrel material; "
            "provide inlet_coefficients explicitly."
        )
        raise InvalidInputError(msg)
    if isinstance(barrel.geometry, (HorizontalEllipseGeometry, VerticalEllipseGeometry, Hy8ConcreteOvalGeometry)):
        msg = "Elliptical inlet treatment is ambiguous; provide inlet_coefficients explicitly."
        raise InvalidInputError(msg)
    if isinstance(barrel.geometry, (RectangularGeometry, FilletedRectangularGeometry)):
        if barrel.material in {CONCRETE, CONCRETE_BOX}:
            return BOX_CONCRETE_FLARED_WINGWALLS_30_75
        msg = (
            "No default inlet coefficients exist for this rectangular barrel material; "
            "provide inlet_coefficients explicitly."
        )
        raise InvalidInputError(msg)
    msg = "No default inlet coefficients exist for this geometry; provide them explicitly."
    raise InvalidInputError(msg)


def _validate_coefficient_shape(barrel: CulvertBarrel, coefficients: InletCoefficients) -> None:
    """Reject empirical coefficients that do not apply to the barrel geometry family."""
    if isinstance(barrel.geometry, CircularGeometry):
        barrel_shape: GeometryShape = GeometryShape.CIRCULAR
    elif isinstance(barrel.geometry, (HorizontalEllipseGeometry, Hy8ConcreteOvalGeometry)):
        barrel_shape = GeometryShape.HORIZONTAL_ELLIPSE
    elif isinstance(barrel.geometry, VerticalEllipseGeometry):
        barrel_shape = GeometryShape.VERTICAL_ELLIPSE
    elif isinstance(barrel.geometry, (RectangularGeometry, FilletedRectangularGeometry)):
        barrel_shape = GeometryShape.RECTANGULAR
    else:
        barrel_shape = GeometryShape.ANY
    if coefficients.shape not in (GeometryShape.ANY, barrel_shape):
        msg = (
            f"Inlet coefficients for {coefficients.shape.value!r} geometry cannot be used "
            f"with {barrel_shape.value!r} geometry."
        )
        raise InvalidInputError(msg)
    if coefficients.concrete_pipe_only and barrel.material not in (CONCRETE, CONCRETE_PIPE):
        msg = "Concrete ellipse inlet coefficients require a concrete pipe material."
        raise InvalidInputError(msg)


def calculate_inlet_control_headwater(
    barrel: CulvertBarrel,
    discharge: float,
    *,
    coefficients: InletCoefficients | None = None,
    g: float = GRAVITATIONAL_ACCELERATION,
) -> InletControlResult:
    """Calculate the inlet-control depth and water-surface elevation.

    Parameters
    ----------
    barrel : CulvertBarrel
        Prismatic barrel with inlet and outlet inverts on the common datum (m).
    discharge : float
        Nonnegative single-barrel flow (m³/s). Zero gives zero depth.
    coefficients : InletCoefficients, optional
        Constants matching the physical entrance. These take precedence over
        barrel coefficients and then the standalone geometry and material defaults.
    g : float, optional
        Positive gravitational acceleration (m/s²).

    Returns
    -------
    InletControlResult
        Depth above the inlet invert (m), absolute elevation (m), flow parameter,
        depth-to-rise ratio, regime and any high-head warnings.

    Raises
    ------
    InvalidInputError
        The inputs or coefficient family are invalid, the inlet is ambiguous
        or the transition would decrease with increasing flow.
    ConvergenceError
        A required critical-depth calculation fails.

    Notes
    -----
    For q* up to 3.5 use the specified unsubmerged form. From 4.0 use
    the submerged equation. The intervening cubic Hermite curve matches
    both endpoint tangents. HY-8 uses a separate fitted polynomial.

    The laboratory curves cover 0.5 ≤ HW/D ≤ 3.0, where D is the rise.
    Above 3.0 the direct orifice extension carries a warning. Above 10
    a second project warning calls for review.

    For circular corrugated steel, this standalone fallback assumes a
    headwall. The default configured barrel solver assumes a projecting
    pipe. Supply matching coefficients explicitly when comparing methods.
    Ellipses require an explicit treatment and orientation.

    References
    ----------
    FHWA HDS-5 (2012), Appendix A, equations A.1-A.3 and Tables A.1 and A.2.
    See also section 3.5.2, p. 3.39, for the laboratory range.
    """
    q: float = finite(discharge, "discharge")
    if q < 0:
        msg = "discharge must be nonnegative."
        raise InvalidInputError(msg)
    accel: float = finite(g, "g")
    if accel <= 0:
        msg = "g must be strictly positive."
        raise InvalidInputError(msg)

    coeffs: InletCoefficients = coefficients or barrel.inlet_coefficients or _default_coefficients_for_barrel(barrel)
    _validate_coefficient_shape(barrel, coeffs)

    rise: float = barrel.geometry.rise
    area: float = barrel.geometry.area_full
    slope: float = barrel.slope

    q_star: float = flow_parameter(q, area, rise)

    if q == 0.0:
        return InletControlResult(
            headwater_depth=0.0,
            headwater_elevation=barrel.inlet_invert,
            regime=FlowRegime.INLET_CONTROL_UNSUBMERGED,
            discharge=0.0,
            flow_parameter=0.0,
            headwater_ratio=0.0,
            critical_depth=0.0,
            specific_energy=0.0,
        )

    # 1. Unsubmerged weir flow (q* <= 3.5)
    if q_star <= Q_STAR_UNSUBMERGED_LIMIT:
        regime: FlowRegime = FlowRegime.INLET_CONTROL_UNSUBMERGED
        if coeffs.form is InletEquationForm.SPECIFIC_HEAD:
            crit_res: CriticalDepthResult = calculate_critical_depth(barrel.geometry, q, g=accel)
            hc_d: float = crit_res.specific_energy / rise
            hwi_d: float = unsubmerged_headwater_form_1(q_star, hc_d, slope, coeffs)
            yc_val: float | None = crit_res.depth
            ec_val: float | None = crit_res.specific_energy
        else:
            hwi_d = unsubmerged_headwater_form_2(q_star, coeffs)
            yc_val = None
            ec_val = None

    # 2. Submerged orifice flow (q* >= 4.0)
    elif q_star >= Q_STAR_SUBMERGED_THRESHOLD:
        regime = FlowRegime.INLET_CONTROL_SUBMERGED
        hwi_d = submerged_headwater(q_star, slope, coeffs)
        yc_val = None
        ec_val = None

    # 3. Transition zone (3.5 < q* < 4.0)
    else:
        # Evaluate unsubmerged headwater at q* = 3.5
        if coeffs.form is InletEquationForm.SPECIFIC_HEAD:
            # Flow at q* = 3.5 in SI units
            q1: float = (3.5 * area * (rise**0.5)) / 1.811
            crit_res1: CriticalDepthResult = calculate_critical_depth(barrel.geometry, q1, g=accel)
            hwi_d1: float = unsubmerged_headwater_form_1(3.5, crit_res1.specific_energy / rise, slope, coeffs)
            critical_area: float = barrel.geometry.area(crit_res1.depth)
            discharge_per_q_star: float = area * (rise**0.5) / KU_SI
            critical_head_tangent: float = q1 * discharge_per_q_star / (accel * critical_area**2 * rise)
            unsubmerged_tangent: float = critical_head_tangent + coeffs.k * coeffs.m * (
                Q_STAR_UNSUBMERGED_LIMIT ** (coeffs.m - 1.0)
            )
        else:
            hwi_d1 = unsubmerged_headwater_form_2(3.5, coeffs)
            unsubmerged_tangent = coeffs.k * coeffs.m * (Q_STAR_UNSUBMERGED_LIMIT ** (coeffs.m - 1.0))

        # Evaluate submerged headwater at q* = 4.0
        hwi_d2: float = submerged_headwater(4.0, slope, coeffs)
        submerged_tangent: float = 2.0 * coeffs.c * Q_STAR_SUBMERGED_THRESHOLD

        hwi_d = transition_headwater(
            q_star=q_star,
            hwi_d_unsub_at_limit=hwi_d1,
            hwi_d_sub_at_threshold=hwi_d2,
            unsubmerged_tangent=unsubmerged_tangent,
            submerged_tangent=submerged_tangent,
        )
        regime = FlowRegime.INLET_CONTROL_TRANSITION
        yc_val = None
        ec_val = None

    hwi: float = hwi_d * rise
    return InletControlResult(
        headwater_depth=hwi,
        headwater_elevation=barrel.inlet_invert + hwi,
        regime=regime,
        discharge=q,
        flow_parameter=q_star,
        headwater_ratio=hwi_d,
        critical_depth=yc_val,
        specific_energy=ec_val,
        warnings=_high_head_warnings(hwi_d),
    )
