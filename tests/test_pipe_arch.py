"""Analytical geometry and hydraulic applicability tests for pipe arches."""

import math

import pytest

from culvert_solver import (
    CIRCULAR_CMP_HEADWALL,
    CONCRETE_PIPE,
    CORRUGATED_STEEL,
    GRAVITATIONAL_ACCELERATION,
    HORIZONTAL_ELLIPSE_CONCRETE_SQUARE_EDGE,
    HORIZONTAL_ELLIPSE_LOSS_SQUARE_EDGE,
    PIPE_CMP_LOSS_HEADWALL,
    CrossSectionGeometry,
    CulvertBarrel,
    CulvertMaterial,
    InvalidInputError,
    PipeArchGeometry,
    calculate_critical_depth,
    calculate_inlet_control_headwater,
    calculate_normal_depth,
    field_units,
    resolve_entrance_loss_coefficient,
)


@pytest.fixture
def pipe_arch() -> PipeArchGeometry:
    return PipeArchGeometry(rise=4.5, bottom_radius=6.0, top_radius=4.75, corner_radius=1.0)


# The circle centres on the right half are (0, 6), (3, 2), and (0, -0.25).
# The tangent points are (3.6, 1.2) and (3.8, 2.6).
_BOTTOM_CAP_AREA = 36.0 * math.acos(0.8) - 4.8 * 3.6
_BOTTOM_CAP_PERIMETER = 12.0 * math.acos(0.8)
_CORNERS_AREA = 9.36 + math.pi / 2.0
_TOP_CAP_AREA = 4.75**2 * math.acos(0.6) - 2.85 * 3.8
_FULL_AREA = _BOTTOM_CAP_AREA + _CORNERS_AREA + _TOP_CAP_AREA
_FULL_PERIMETER = _BOTTOM_CAP_PERIMETER + math.pi + 9.5 * math.acos(0.6)
_AREA_AT_SPAN = _BOTTOM_CAP_AREA + 4.8 + 0.48 + math.asin(0.8)


def test_pipe_arch_joins_and_full_section(pipe_arch: PipeArchGeometry) -> None:
    assert isinstance(pipe_arch, CrossSectionGeometry)
    assert (pipe_arch.bottom_radius, pipe_arch.top_radius, pipe_arch.corner_radius) == (6.0, 4.75, 1.0)
    units = field_units(PipeArchGeometry)
    assert all(units[field] == "m" for field in ("rise", "span", "bottom_radius", "top_radius", "corner_radius"))
    assert pipe_arch.span == pytest.approx(8.0)
    assert pipe_arch.top_width(2.0) == pytest.approx(8.0)

    assert pipe_arch.top_width(1.2) == pytest.approx(7.2)
    assert pipe_arch.area(1.2) == pytest.approx(_BOTTOM_CAP_AREA)
    assert pipe_arch.wetted_perimeter(1.2) == pytest.approx(_BOTTOM_CAP_PERIMETER)

    assert pipe_arch.top_width(2.6) == pytest.approx(7.6)
    assert pipe_arch.area(2.6) == pytest.approx(_BOTTOM_CAP_AREA + _CORNERS_AREA)
    assert pipe_arch.wetted_perimeter(2.6) == pytest.approx(_BOTTOM_CAP_PERIMETER + math.pi)

    assert pipe_arch.area_full == pytest.approx(_FULL_AREA)
    assert pipe_arch.wetted_perimeter_full == pytest.approx(_FULL_PERIMETER)
    assert pipe_arch.hydraulic_radius_full == pytest.approx(_FULL_AREA / _FULL_PERIMETER)


@pytest.mark.parametrize("depth", [0.5, 1.2, 2.0, 2.6, 3.8])
def test_pipe_arch_top_width_is_area_derivative(pipe_arch: PipeArchGeometry, depth: float) -> None:
    delta = 1e-5
    area_gradient = (pipe_arch.area(depth + delta) - pipe_arch.area(depth - delta)) / (2.0 * delta)
    assert area_gradient == pytest.approx(pipe_arch.top_width(depth), rel=1e-8)


def test_pipe_arch_dry_and_full_depths(pipe_arch: PipeArchGeometry) -> None:
    assert pipe_arch.area(0.0) == 0.0
    assert pipe_arch.wetted_perimeter(0.0) == 0.0
    assert pipe_arch.top_width(0.0) == 0.0
    for depth in (pipe_arch.rise, pipe_arch.rise + 1.0):
        assert pipe_arch.is_full(depth)
        assert pipe_arch.area(depth) == pytest.approx(_FULL_AREA)
        assert pipe_arch.wetted_perimeter(depth) == pytest.approx(_FULL_PERIMETER)
        assert pipe_arch.top_width(depth) == 0.0
        with pytest.raises(InvalidInputError):
            pipe_arch.hydraulic_depth(depth)

    for depth in (-0.1, math.nan, math.inf):
        for property_at_depth in (pipe_arch.area, pipe_arch.wetted_perimeter, pipe_arch.top_width):
            with pytest.raises(InvalidInputError):
                property_at_depth(depth)


@pytest.mark.parametrize(
    ("rise", "bottom_radius", "top_radius", "corner_radius"),
    [
        (math.nan, 6.0, 4.75, 1.0),
        (4.5, math.inf, 4.75, 1.0),
        (4.5, 6.0, -4.75, 1.0),
        (4.5, 6.0, 4.75, 0.0),
        (4.5, 6.0, 4.75, 4.75),  # coincident top and corner radii
        (1.5, 6.0, 4.75, 1.0),  # corner centre cannot satisfy both tangencies
        (2.0, 6.0, 4.75, 1.0),  # corner centre has zero horizontal offset
        (8.0, 6.0, 4.75, 1.0),  # corner centre lies outside the two axis centres
    ],
)
def test_pipe_arch_rejects_unsupported_dimensions(
    rise: float,
    bottom_radius: float,
    top_radius: float,
    corner_radius: float,
) -> None:
    with pytest.raises(InvalidInputError):
        PipeArchGeometry(rise=rise, bottom_radius=bottom_radius, top_radius=top_radius, corner_radius=corner_radius)


def test_pipe_arch_critical_depth_at_maximum_span(pipe_arch: PipeArchGeometry) -> None:
    discharge = math.sqrt(GRAVITATIONAL_ACCELERATION * _AREA_AT_SPAN**3 / 8.0)
    result = calculate_critical_depth(pipe_arch, discharge=discharge)

    assert result.depth == pytest.approx(2.0, abs=1e-7)
    assert result.froude_number == pytest.approx(1.0, rel=1e-7)
    assert not result.is_submerged


def test_pipe_arch_normal_depth_above_full_section_conveyance(pipe_arch: PipeArchGeometry) -> None:
    target_depth = 4.14
    top_radius = 4.75
    depth_from_top_centre = target_depth + 0.25
    angle = math.acos(depth_from_top_centre / top_radius)
    dry_cap_area = top_radius**2 * (angle - math.sin(angle) * math.cos(angle))
    area = _FULL_AREA - dry_cap_area
    perimeter = _FULL_PERIMETER - 2.0 * top_radius * angle
    conveyance = area * (area / perimeter) ** (2.0 / 3.0)
    assert conveyance > _FULL_AREA * (_FULL_AREA / _FULL_PERIMETER) ** (2.0 / 3.0)

    slope = 0.005
    roughness = 0.024
    discharge = conveyance * math.sqrt(slope) / roughness
    result = calculate_normal_depth(pipe_arch, discharge=discharge, slope=slope, roughness=roughness)

    assert result.depth == pytest.approx(target_depth, abs=1e-7)
    assert not result.is_full
    assert not result.capacity_exceeded


@pytest.mark.parametrize("material", [CORRUGATED_STEEL, CONCRETE_PIPE])
def test_pipe_arch_entrance_defaults_fail_closed(
    pipe_arch: PipeArchGeometry,
    material: CulvertMaterial,
) -> None:
    barrel = CulvertBarrel(
        geometry=pipe_arch, length=30.0, inlet_invert=100.0, outlet_invert=99.5, roughness=0.024, material=material
    )

    with pytest.raises(InvalidInputError, match="inlet_coefficients"):
        calculate_inlet_control_headwater(barrel, discharge=1.0)
    with pytest.raises(InvalidInputError, match="entrance_loss_coefficient"):
        resolve_entrance_loss_coefficient(barrel)

    for inlet in (CIRCULAR_CMP_HEADWALL, HORIZONTAL_ELLIPSE_CONCRETE_SQUARE_EDGE):
        with pytest.raises(InvalidInputError, match="pipe_arch"):
            calculate_inlet_control_headwater(barrel, discharge=1.0, coefficients=inlet)
    for loss in (PIPE_CMP_LOSS_HEADWALL, HORIZONTAL_ELLIPSE_LOSS_SQUARE_EDGE):
        with pytest.raises(InvalidInputError, match="pipe_arch"):
            resolve_entrance_loss_coefficient(barrel, override=loss)
