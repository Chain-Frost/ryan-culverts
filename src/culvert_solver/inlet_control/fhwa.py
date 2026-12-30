"""Pure SI implementations of FHWA HDS-5 inlet-control equations."""

import math

from .._validation import finite
from ..exceptions import InvalidInputError
from .coefficients import InletCoefficients

# SI unit conversion constant from FHWA HDS-5 Appendix A, printed page A.2.
KU_SI: float = 1.811

# Dimensionless discharge thresholds defining the transition zone in HDS-5 Appendix A
Q_STAR_UNSUBMERGED_LIMIT: float = 3.5
Q_STAR_SUBMERGED_THRESHOLD: float = 4.0


def flow_parameter(discharge: float, area: float, rise: float, ku: float = KU_SI) -> float:
    """Compute the HDS-5 inlet flow parameter.

    Parameters
    ----------
    discharge : float
        Nonnegative single-barrel flow Q (m³/s).
    area : float
        Positive full opening area A (m²).
    rise : float
        Positive internal rise D (m).
    ku : float, optional
        Source conversion factor, 1.811 for SI inputs.

    Returns
    -------
    float
        Normalised q* = Ku Q / (A √D) for the Appendix A coefficients.

    Raises
    ------
    InvalidInputError
        A value is nonfinite, discharge is negative or a dimension is nonpositive.

    References
    ----------
    FHWA HDS-5 (2012), Appendix A, p. A.2.
    """
    q: float = finite(discharge, "discharge")
    if q < 0:
        msg = "discharge must be nonnegative."
        raise InvalidInputError(msg)
    a: float = finite(area, "area")
    if a <= 0:
        msg = "area must be strictly positive."
        raise InvalidInputError(msg)
    d: float = finite(rise, "rise")
    if d <= 0:
        msg = "rise must be strictly positive."
        raise InvalidInputError(msg)
    ku_val: float = finite(ku, "ku")

    if q == 0.0:
        return 0.0
    return (ku_val * q) / (a * math.sqrt(d))


def unsubmerged_headwater_form_1(
    q_star: float,
    hc_over_d: float,
    slope: float,
    coefficients: InletCoefficients,
) -> float:
    """Compute the unsubmerged Form 1 headwater ratio.

    Parameters
    ----------
    q_star : float
        Nonnegative HDS-5 flow parameter. The solver uses this branch up to 3.5.
    hc_over_d : float
        Critical specific energy divided by rise, including velocity head.
    slope : float
        Nonnegative barrel gradient S (m/m).
    coefficients : InletCoefficients
        Constants for the applicable inlet geometry and equation form.

    Returns
    -------
    float
        Nonnegative headwater depth divided by rise (dimensionless).

    Raises
    ------
    InvalidInputError
        A numeric argument is nonfinite or a nonnegative input is negative.

    Notes
    -----
    For the selected branch, `HW/D = Hc/D + K (q*)^M + Ks S`. The caller
    selects the applicable branch and checks the coefficient family.

    References
    ----------
    FHWA HDS-5 (2012), equation A.1, Tables A.1 and A.2.
    """
    qs: float = finite(q_star, "q_star")
    if qs < 0:
        msg = "q_star must be nonnegative."
        raise InvalidInputError(msg)
    hc_d: float = finite(hc_over_d, "hc_over_d")
    s: float = finite(slope, "slope")
    if s < 0:
        msg = "slope must be nonnegative."
        raise InvalidInputError(msg)

    if qs == 0.0:
        return 0.0
    val: float = hc_d + coefficients.k * (qs**coefficients.m) + coefficients.slope_correction * s
    return max(0.0, val)


def unsubmerged_headwater_form_2(
    q_star: float,
    coefficients: InletCoefficients,
) -> float:
    """Compute the unsubmerged Form 2 headwater ratio.

    Parameters
    ----------
    q_star : float
        Nonnegative HDS-5 flow parameter. The solver uses this branch up to 3.5.
    coefficients : InletCoefficients
        Constants for the applicable inlet geometry and equation form.

    Returns
    -------
    float
        Nonnegative headwater depth divided by rise (dimensionless).

    Raises
    ------
    InvalidInputError
        A numeric argument is nonfinite or a nonnegative input is negative.

    Notes
    -----
    For the selected branch, `HW/D = K (q*)^M`. The caller
    selects the applicable branch and checks the coefficient family.

    References
    ----------
    FHWA HDS-5 (2012), equation A.2, Tables A.1 and A.2.
    """
    qs: float = finite(q_star, "q_star")
    if qs < 0:
        msg = "q_star must be nonnegative."
        raise InvalidInputError(msg)

    if qs == 0.0:
        return 0.0
    val: float = coefficients.k * (qs**coefficients.m)
    return max(0.0, val)


def submerged_headwater(
    q_star: float,
    slope: float,
    coefficients: InletCoefficients,
) -> float:
    """Compute the submerged orifice headwater ratio.

    Parameters
    ----------
    q_star : float
        Nonnegative HDS-5 flow parameter. The solver uses this branch from 4.0.
    slope : float
        Nonnegative barrel gradient S (m/m).
    coefficients : InletCoefficients
        Constants for the applicable inlet geometry and equation form.

    Returns
    -------
    float
        Nonnegative headwater depth divided by rise (dimensionless).

    Raises
    ------
    InvalidInputError
        A numeric argument is nonfinite or a nonnegative input is negative.

    Notes
    -----
    For the selected branch, `HW/D = c (q*)² + Y + Ks S`. The caller
    selects the applicable branch and checks the coefficient family.

    References
    ----------
    FHWA HDS-5 (2012), equation A.3, Tables A.1 and A.2.
    """
    qs: float = finite(q_star, "q_star")
    if qs < 0:
        msg = "q_star must be nonnegative."
        raise InvalidInputError(msg)
    s: float = finite(slope, "slope")
    if s < 0:
        msg = "slope must be nonnegative."
        raise InvalidInputError(msg)

    val: float = coefficients.c * (qs * qs) + coefficients.y + coefficients.slope_correction * s
    return max(0.0, val)


def transition_headwater(
    q_star: float,
    hwi_d_unsub_at_limit: float,
    hwi_d_sub_at_threshold: float,
    unsubmerged_tangent: float,
    submerged_tangent: float,
    q_star_low: float = Q_STAR_UNSUBMERGED_LIMIT,
    q_star_high: float = Q_STAR_SUBMERGED_THRESHOLD,
) -> float:
    """Join inlet-control branches with a cubic tangent at both endpoints.

    Parameters
    ----------
    q_star : float
        Normalised HDS-5 flow within the closed transition interval.
    hwi_d_unsub_at_limit : float
        Depth-to-rise ratio at the lower endpoint.
    hwi_d_sub_at_threshold : float
        Depth-to-rise ratio at the upper endpoint.
    unsubmerged_tangent : float
        Derivative of the unsubmerged ratio with respect to q* at the lower endpoint.
    submerged_tangent : float
        Derivative of the submerged ratio with respect to q* at the upper endpoint.
    q_star_low : float, optional
        Lower flow parameter, normally 3.5.
    q_star_high : float, optional
        Upper flow parameter, normally 4.0.

    Returns
    -------
    float
        Interpolated headwater depth divided by rise (dimensionless).

    Raises
    ------
    InvalidInputError
        Inputs are nonfinite, bounds are unordered, flow is outside the interval
        or the cubic derivative is negative anywhere in it.

    Notes
    -----
    The original nomograph transition was drawn by hand. The project
    uses cubic Hermite interpolation to preserve both tangents without
    adjusting the published constants. HY-8 uses a separate polynomial fit.

    References
    ----------
    FHWA HDS-5 (2012), Appendix A, pp. A.1 and A.6.
    """
    qs: float = finite(q_star, "q_star")
    h1: float = finite(hwi_d_unsub_at_limit, "hwi_d_unsub_at_limit")
    h2: float = finite(hwi_d_sub_at_threshold, "hwi_d_sub_at_threshold")
    q1: float = finite(q_star_low, "q_star_low")
    q2: float = finite(q_star_high, "q_star_high")
    tangent1: float = finite(unsubmerged_tangent, "unsubmerged_tangent")
    tangent2: float = finite(submerged_tangent, "submerged_tangent")

    if q2 <= q1:
        msg = "q_star_high must be strictly greater than q_star_low."
        raise InvalidInputError(msg)
    if not q1 <= qs <= q2:
        msg = "q_star must lie within the transition interval."
        raise InvalidInputError(msg)

    interval: float = q2 - q1
    # The derivative with respect to normalized position is quadratic. Check
    # its exact minimum, rather than accepting a bridge that decreases between
    # increasing empirical branches or sampling only selected discharge values.
    delta = h2 - h1
    linear = 6.0 * delta - interval * (4.0 * tangent1 + 2.0 * tangent2)
    quadratic = -6.0 * delta + 3.0 * interval * (tangent1 + tangent2)
    minimum = min(interval * tangent1, interval * tangent2)
    if quadratic > 0.0:
        vertex = -linear / (2.0 * quadratic)
        if 0.0 < vertex < 1.0:
            minimum = min(minimum, interval * tangent1 + linear * vertex + quadratic * vertex**2)
    if minimum < 0.0:
        msg = (
            "The supplied inlet branches do not admit a monotonic cubic transition; "
            "a source-backed alternative transition method is required."
        )
        raise InvalidInputError(msg)
    ratio: float = (qs - q1) / interval
    h00: float = 2.0 * ratio**3 - 3.0 * ratio**2 + 1.0
    h10: float = ratio**3 - 2.0 * ratio**2 + ratio
    h01: float = -2.0 * ratio**3 + 3.0 * ratio**2
    h11: float = ratio**3 - ratio**2
    return h00 * h1 + h10 * interval * tangent1 + h01 * h2 + h11 * interval * tangent2
