"""Independent geometry, depth and hydraulic branch checks on tabulated profiles."""

import math

import pytest

from culvert_solver import (
    GRAVITATIONAL_ACCELERATION,
    GeometryShape,
    InvalidInputError,
    TabulatedGeometry,
    calculate_critical_depth,
    calculate_normal_depth,
    field_units,
)

FAMILIES = (
    GeometryShape.CONCRETE_OPEN_BOTTOM_ARCH,
    GeometryShape.OPEN_BOTTOM_ARCH,
    GeometryShape.HIGH_PROFILE_ARCH,
    GeometryShape.LOW_PROFILE_ARCH,
    GeometryShape.METAL_BOX,
)


@pytest.mark.parametrize("family", FAMILIES)
def test_asymmetric_roof_and_flat_bed(family: GeometryShape) -> None:
    # Vertical walls to 1 m and a triangular roof with its apex off centre.
    g = TabulatedGeometry([(0, 0, 4), (1, 0, 4), (4, 1, 1)], shape=family, source="drawing 1")
    assert g.shape == family
    assert g.source == "drawing 1"
    assert field_units(TabulatedGeometry)["stations"] == "m"
    assert (g.span, g.rise, g.area_full) == (4, 4, 10)
    assert g.wetted_perimeter_full == pytest.approx(6 + math.sqrt(10) + math.sqrt(18))
    assert g.area(2.5) == pytest.approx(8.5)
    assert g.top_width(2.5) == pytest.approx(2)
    assert g.wetted_perimeter(2.5) == pytest.approx(6 + (math.sqrt(10) + math.sqrt(18)) / 2)
    assert g.hydraulic_depth(2.5) == pytest.approx(4.25)
    assert g.hydrostatic_pressure_moment(4) == pytest.approx(4 * 3.5 + 6 * 2)
    assert g.top_width(0) == g.wetted_perimeter(0) == g.area(0) == 0
    assert g.top_width(4) == 0
    assert g.area(5) == g.area_full
    for y in (0.4, 1.0, 2.5):
        q = math.sqrt(GRAVITATIONAL_ACCELERATION * g.area(y) ** 3 / g.top_width(y))
        assert calculate_critical_depth(g, q).depth == pytest.approx(y, abs=2e-7)
        flow = g.area(y) * g.hydraulic_radius(y) ** (2 / 3) * math.sqrt(0.01) / 0.02
        assert calculate_normal_depth(g, flow, 0.01, 0.02).depth == pytest.approx(y, abs=2e-7)


def test_flat_roof_is_only_wetted_at_crown() -> None:
    g = TabulatedGeometry([(0, 0, 4), (2, 0, 4)], shape=GeometryShape.METAL_BOX, source="flat roof")
    assert g.wetted_perimeter(2) == 12
    assert g.wetted_perimeter(1.99) == pytest.approx(7.98)
    q = 7.96 * (7.96 / 7.98) ** (2 / 3)
    assert q > g.area_full * g.hydraulic_radius_full ** (2 / 3)
    result = calculate_normal_depth(g, q, 0.0004, 0.02)
    assert result.depth == pytest.approx(1.99)
    assert not result.capacity_exceeded
    assert calculate_normal_depth(g, 10, 0.0004, 0.02).capacity_exceeded


def test_normal_depth_selects_shallow_solution_before_interior_peak() -> None:
    g = TabulatedGeometry([(0, -2, 2), (2, 0, 0)], shape=GeometryShape.OPEN_BOTTOM_ARCH, source="triangle")
    y = 1.65
    area = 4 * y - y**2
    q = area * (area / (4 + 2 * math.sqrt(2) * y)) ** (2 / 3)
    assert q > g.area_full * g.hydraulic_radius_full ** (2 / 3)
    assert calculate_normal_depth(g, q, 0.0004, 0.02).depth == pytest.approx(y)


def test_paired_envelopes_preserve_side_offsets_and_bed() -> None:
    g = TabulatedGeometry.from_envelopes(
        [(0, 1), (1, 3), (2, 4), (4, 3), (5, 2)],
        [(0, 1), (1, 0), (2, 0), (4, 0), (5, 2)],
        shape=GeometryShape.HIGH_PROFILE_ARCH,
        source="polygon",
    )
    assert g.stations[0] == (0, 1, 4)
    assert g.span == pytest.approx(4.5)
    assert g.area_full == pytest.approx(2 + 3.5 + 7 + 2.5 - 1.5)
    assert g.wetted_perimeter_full == pytest.approx(3 + 3 * math.sqrt(2) + 3 * math.sqrt(5))
    assert g.top_width(0.5) == pytest.approx(3.75)


def test_zero_height_tails_are_outside_the_wetted_opening() -> None:
    g = TabulatedGeometry.from_envelopes(
        [(0, 0), (1, 0), (2, 1), (3, 0), (4, 0)],
        [(x, 0) for x in range(5)],
        shape=GeometryShape.CONCRETE_OPEN_BOTTOM_ARCH,
        source="survey",
    )
    assert g.span == 2
    assert g.area_full == 1
    assert g.wetted_perimeter_full == pytest.approx(2 + 2 * math.sqrt(2))


@pytest.mark.parametrize(
    "stations",
    [
        [],
        [(0, 0, 1)],
        [(1, 0, 1), (2, 0, 1)],
        [(0, 0, 1), (0, 0, 2)],
        [(0, 0, 1), (1, 0, 0), (2, 0, 1)],
        [(0, 0, 2), (1, 1, 0)],
        [(0, 0, 1), (1, 0, math.nan)],
        [(0, 0, 1), (1, 0, 1), (1.1, 0, 5)],
    ],
)
def test_invalid_stations(stations: list[tuple[float, float, float]]) -> None:
    with pytest.raises(InvalidInputError):
        TabulatedGeometry(stations, shape=GeometryShape.METAL_BOX, source="invalid")


def test_envelope_and_input_limits() -> None:
    for roof in ([(0, 0), (1, 1), (1, 0)], [(0, 2), (1, 1), (2, 2)]):
        with pytest.raises(InvalidInputError):
            TabulatedGeometry.from_envelopes(
                roof, [(0, 0), (1, 0), (2, 0)], shape=GeometryShape.METAL_BOX, source="test"
            )
    stations = [(0.0, 0.0, 2.0), (1.0, 0.0, 1.0)]
    with pytest.raises(InvalidInputError):
        TabulatedGeometry(stations, shape=GeometryShape.RECTANGULAR, source="test")
    with pytest.raises(InvalidInputError):
        TabulatedGeometry(stations, shape=GeometryShape.METAL_BOX, source=" ")
    g = TabulatedGeometry(stations, shape=GeometryShape.METAL_BOX, source="manual")
    for y in (-1.0, math.inf, math.nan):
        with pytest.raises(InvalidInputError):
            g.area(y)
    with pytest.raises(InvalidInputError):
        g.hydrostatic_pressure_moment(1.01)
