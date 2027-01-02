"""Published entrance records and fail-closed applicability for arch families."""

import math
from dataclasses import replace

import pytest

from culvert_solver import (
    CONCRETE,
    CORRUGATED_STEEL,
    GRAVITATIONAL_ACCELERATION,
    HDS5_ARCH_INLET_COEFFICIENTS,
    HDS5_PIPE_ARCH_ENTRANCE_LOSSES,
    CrossSectionGeometry,
    CulvertBarrel,
    EntranceLossSelectionBasis,
    GeometryShape,
    InletCoefficients,
    InletEquationForm,
    InletSelectionBasis,
    InvalidInputError,
    PipeArchGeometry,
    RectangularGeometry,
    TabulatedGeometry,
    calculate_full_flow_outlet_headwater,
    calculate_inlet_control_headwater,
    resolve_entrance_loss_coefficient,
    resolve_inlet_coefficients,
)


def _tabulated(shape: GeometryShape, span: float = 3.0) -> TabulatedGeometry:
    return TabulatedGeometry(
        [(0.0, 0.0, span), (0.5, 0.0, span), (1.0, span / 2, span / 2)],
        shape=shape,
        source="Synthetic test section",
    )


def _pipe_arch(radius: float) -> PipeArchGeometry:
    return PipeArchGeometry(rise=4.5 * radius, bottom_radius=6 * radius, top_radius=4.75 * radius, corner_radius=radius)


def _barrel(geometry: CrossSectionGeometry) -> CulvertBarrel:
    material = (
        CONCRETE
        if isinstance(geometry, TabulatedGeometry) and geometry.shape is GeometryShape.CONCRETE_OPEN_BOTTOM_ARCH
        else CORRUGATED_STEEL
    )
    return CulvertBarrel(
        geometry=geometry,
        length=10.0,
        inlet_invert=1.2,
        outlet_invert=1.0,
        roughness=0.025,
        material=material,
    )


@pytest.mark.parametrize("record", HDS5_ARCH_INLET_COEFFICIENTS)
def test_published_inlet_records_require_explicit_assignment(record: InletCoefficients) -> None:
    radius = record.required_corner_radius
    bounds = record.span_to_rise_range
    geometry = _pipe_arch(radius) if radius is not None else _tabulated(record.shape, 4.0 if bounds == (3, None) else 3)
    barrel = _barrel(geometry)
    with pytest.raises(InvalidInputError, match="provide inlet_coefficients explicitly"):
        resolve_inlet_coefficients(barrel)
    with pytest.raises(InvalidInputError, match="provide entrance_loss_coefficient explicitly"):
        resolve_entrance_loss_coefficient(barrel, inlet_override=record)
    selection = resolve_inlet_coefficients(barrel, override=record)
    assert selection.coefficients is record
    assert selection.source == record.reference
    assert selection.basis is InletSelectionBasis.USER_OVERRIDE

    # Compare the submerged result to HDS-5 Eq. A.3 directly.
    q = 5.0 * geometry.area_full * math.sqrt(geometry.rise) / 1.811
    result = calculate_inlet_control_headwater(barrel, q, coefficients=record)
    assert result.headwater_ratio == pytest.approx(25 * record.c + record.y + record.slope_correction * 0.02)


def test_pipe_arch_and_metal_arch_mitered_rows_differ() -> None:
    pipe = next(record for record in HDS5_ARCH_INLET_COEFFICIENTS if record.chart == 34 and record.scale == 2)
    arch = next(
        record
        for record in HDS5_ARCH_INLET_COEFFICIENTS
        if record.shape is GeometryShape.LOW_PROFILE_ARCH and record.scale == 2
    )
    assert (pipe.k, pipe.m, pipe.c, pipe.y, pipe.slope_correction) == (0.0300, 1.0, 0.0463, 0.75, 0.7)
    assert (arch.k, arch.m, arch.c, arch.y, arch.slope_correction) == (0.0300, 1.0, 0.0473, 0.75, 0.7)
    with pytest.raises(InvalidInputError, match="nominal corner radius"):
        resolve_inlet_coefficients(_barrel(_pipe_arch(31 * 0.0254)), override=pipe)
    with pytest.raises(InvalidInputError, match="span-to-rise ratio"):
        resolve_inlet_coefficients(_barrel(_tabulated(GeometryShape.LOW_PROFILE_ARCH, 3.5)), override=arch)
    with pytest.raises(InvalidInputError, match="applicable barrel material"):
        resolve_inlet_coefficients(replace(_barrel(_pipe_arch(0.457)), material=CONCRETE), override=pipe)
    assert resolve_inlet_coefficients(_barrel(_pipe_arch(0.457)), override=pipe).coefficients is pipe


def test_concrete_open_bottom_span_to_rise_boundary_and_unsubmerged_form() -> None:
    records = [
        record
        for record in HDS5_ARCH_INLET_COEFFICIENTS
        if record.shape is GeometryShape.CONCRETE_OPEN_BOTTOM_ARCH and "45°" in record.name
    ]
    low, high = records
    at_limit = _barrel(_tabulated(GeometryShape.CONCRETE_OPEN_BOTTOM_ARCH, 3.0))
    above_limit = _barrel(_tabulated(GeometryShape.CONCRETE_OPEN_BOTTOM_ARCH, math.nextafter(3.0, math.inf)))
    for barrel, matches, mismatches, expected in (
        (at_limit, low, high, 0.47),
        (above_limit, high, low, 0.69),
    ):
        assert matches.form is InletEquationForm.WEIR
        q = barrel.geometry.area_full / 1.811
        assert calculate_inlet_control_headwater(barrel, q, coefficients=matches).headwater_ratio == pytest.approx(
            expected
        )
        with pytest.raises(InvalidInputError, match="span-to-rise ratio"):
            resolve_inlet_coefficients(barrel, override=mismatches)
    with pytest.raises(InvalidInputError, match="applicable barrel material"):
        resolve_inlet_coefficients(replace(at_limit, material=CORRUGATED_STEEL), override=low)
    with pytest.raises(InvalidInputError, match="geometry cannot be used"):
        resolve_inlet_coefficients(_barrel(_tabulated(GeometryShape.OPEN_BOTTOM_ARCH)), override=low)


def test_pipe_arch_entrance_losses_require_matching_geometry_and_material() -> None:
    assert [record.ke for record in HDS5_PIPE_ARCH_ENTRANCE_LOSSES] == [0.9, 0.5, 0.7, 0.5, 0.2, 0.2]
    loss = HDS5_PIPE_ARCH_ENTRANCE_LOSSES[1]
    barrel = _barrel(_pipe_arch(0.4572))
    resolve = resolve_entrance_loss_coefficient(barrel, override=loss)
    assert resolve.ke == 0.5
    assert resolve.source == loss.reference
    assert resolve.basis is EntranceLossSelectionBasis.USER_OVERRIDE
    with pytest.raises(InvalidInputError, match="provide inlet_coefficients explicitly"):
        resolve_inlet_coefficients(barrel, entrance_loss_override=loss)
    with pytest.raises(InvalidInputError, match="applicable barrel material"):
        resolve_entrance_loss_coefficient(replace(barrel, material=CONCRETE), override=loss)
    with pytest.raises(InvalidInputError, match="geometry cannot be used"):
        resolve_entrance_loss_coefficient(_barrel(RectangularGeometry(span=3.0, rise=1.0)), override=loss)


def test_full_flow_pipe_arch_reports_explicit_loss() -> None:
    loss = HDS5_PIPE_ARCH_ENTRANCE_LOSSES[1]
    barrel = replace(_barrel(_pipe_arch(0.4572)), entrance_loss_coefficient=loss)
    result = calculate_full_flow_outlet_headwater(barrel, discharge=2.0, tailwater=4.0, entrance_loss_coefficient=loss)
    velocity = 2.0 / barrel.geometry.area_full
    assert result.entrance_loss == pytest.approx(0.5 * velocity**2 / (2 * GRAVITATIONAL_ACCELERATION))


@pytest.mark.parametrize(("span", "treatment"), [(3.0, "mitered to slope"), (4.0, "headwall, 90° flare")])
def test_concrete_open_bottom_unsupported_transition_fails_closed(span: float, treatment: str) -> None:
    barrel = _barrel(_tabulated(GeometryShape.CONCRETE_OPEN_BOTTOM_ARCH, span))
    record = next(
        record
        for record in HDS5_ARCH_INLET_COEFFICIENTS
        if record.shape is GeometryShape.CONCRETE_OPEN_BOTTOM_ARCH
        and treatment in record.name
        and record.span_to_rise_range == ((0, 3) if span <= 3 else (3, None))
    )
    q = 3.75 * barrel.geometry.area_full / 1.811
    with pytest.raises(InvalidInputError, match="monotonic cubic transition"):
        calculate_inlet_control_headwater(barrel, q, coefficients=record)
