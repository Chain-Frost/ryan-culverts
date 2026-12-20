"""Shared single-barrel cases and local calculations for offline replay and HY-8 comparisons."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from culvert_solver import (
    BOX_CONCRETE_FLARED_WINGWALLS_30_75,
    BOX_LOSS_FLARED_30_75,
    CIRCULAR_CMP_HEADWALL,
    CIRCULAR_CONCRETE_SQUARE_EDGE,
    CONCRETE,
    CONCRETE_PIPE,
    CORRUGATED_STEEL,
    HORIZONTAL_ELLIPSE_CONCRETE_SQUARE_EDGE,
    HORIZONTAL_ELLIPSE_LOSS_SQUARE_EDGE,
    PIPE_CMP_LOSS_HEADWALL,
    PIPE_LOSS_SQUARE_EDGE,
    CircularGeometry,
    CulvertBarrel,
    Hy8ConcreteOvalGeometry,
    RectangularGeometry,
    solve_barrel_hydraulics,
)


@dataclass(frozen=True, slots=True)
class ComparisonCase:
    """One deliberately matched single-group calculation case."""

    case_id: str
    kind: CaseKind
    span: float
    rise: float
    length: float
    inlet_invert: float
    outlet_invert: float
    roughness: float
    tailwater: float
    discharge: float


@dataclass(frozen=True, slots=True)
class LocalComparisonResult:
    """Local fields retained for direct comparison with HY-8 diagnostics."""

    headwater: float
    velocity: float
    outlet_depth: float
    inlet_control_depth: float
    outlet_control_depth: float | None
    control: str
    regime: str
    profile_curve: str
    hydraulic_jump_station: float | None
    full_flow_length: float
    warning_codes: str


class CaseKind(StrEnum):
    """Shape/material combinations supported by this initial matrix."""

    CIRCULAR_CONCRETE = "circular_concrete"
    CIRCULAR_CSP = "circular_csp"
    CONCRETE_BOX = "concrete_box"
    CONCRETE_HORIZONTAL_ELLIPSE = "concrete_horizontal_ellipse"


CASES: tuple[ComparisonCase, ...] = (
    ComparisonCase(
        "cc-low-q-low-tw",
        CaseKind.CIRCULAR_CONCRETE,
        1.2,
        1.2,
        30.0,
        10.0,
        9.7,
        0.012,
        9.7,
        0.25,
    ),
    ComparisonCase(
        "cc-mid-q-low-tw",
        CaseKind.CIRCULAR_CONCRETE,
        1.2,
        1.2,
        30.0,
        10.0,
        9.7,
        0.012,
        9.7,
        1.00,
    ),
    ComparisonCase(
        "cc-high-q-low-tw",
        CaseKind.CIRCULAR_CONCRETE,
        1.2,
        1.2,
        30.0,
        10.0,
        9.7,
        0.012,
        9.7,
        2.00,
    ),
    ComparisonCase(
        "cc-transition-low-tw",
        CaseKind.CIRCULAR_CONCRETE,
        1.2,
        1.2,
        30.0,
        10.0,
        9.7,
        0.012,
        9.7,
        2.565404273733758,
    ),
    ComparisonCase(
        "cc-mid-q-mid-tw",
        CaseKind.CIRCULAR_CONCRETE,
        1.2,
        1.2,
        30.0,
        10.0,
        9.7,
        0.012,
        10.3,
        1.00,
    ),
    ComparisonCase(
        "cc-mid-q-jump-tw",
        CaseKind.CIRCULAR_CONCRETE,
        1.2,
        1.2,
        30.0,
        10.0,
        9.7,
        0.012,
        10.45,
        1.00,
    ),
    ComparisonCase(
        "cc-mid-q-s1-tw",
        CaseKind.CIRCULAR_CONCRETE,
        1.2,
        1.2,
        30.0,
        10.0,
        9.7,
        0.012,
        10.70,
        1.00,
    ),
    ComparisonCase(
        "cc-long-high-q-low-tw",
        CaseKind.CIRCULAR_CONCRETE,
        1.2,
        1.2,
        100.0,
        10.0,
        9.9,
        0.012,
        9.9,
        3.00,
    ),
    ComparisonCase(
        "cc-high-q-high-tw",
        CaseKind.CIRCULAR_CONCRETE,
        1.2,
        1.2,
        30.0,
        10.0,
        9.7,
        0.012,
        11.2,
        2.00,
    ),
    ComparisonCase(
        "cc-mid-q-shallow-submerged-tw",
        CaseKind.CIRCULAR_CONCRETE,
        1.2,
        1.2,
        30.0,
        10.0,
        9.7,
        0.012,
        10.901,
        1.00,
    ),
    ComparisonCase(
        "cc-high-q-shallow-submerged-tw",
        CaseKind.CIRCULAR_CONCRETE,
        1.2,
        1.2,
        30.0,
        10.0,
        9.7,
        0.012,
        10.901,
        3.00,
    ),
    ComparisonCase(
        "csp-mid-q-low-tw",
        CaseKind.CIRCULAR_CSP,
        1.2,
        1.2,
        30.0,
        10.0,
        9.7,
        0.020,
        9.7,
        1.00,
    ),
    ComparisonCase(
        "csp-high-q-low-tw",
        CaseKind.CIRCULAR_CSP,
        1.2,
        1.2,
        30.0,
        10.0,
        9.7,
        0.020,
        9.7,
        2.00,
    ),
    ComparisonCase(
        "csp-high-q-high-tw",
        CaseKind.CIRCULAR_CSP,
        1.2,
        1.2,
        30.0,
        10.0,
        9.7,
        0.020,
        11.2,
        2.00,
    ),
    ComparisonCase(
        "csp-type6-free-outfall",
        CaseKind.CIRCULAR_CSP,
        0.9,
        0.9,
        10.0,
        100.2,
        100.0,
        0.020,
        100.1,
        4.63,
    ),
    ComparisonCase(
        "box-low-q-low-tw",
        CaseKind.CONCRETE_BOX,
        2.4,
        1.2,
        25.0,
        20.0,
        19.75,
        0.012,
        19.75,
        0.50,
    ),
    ComparisonCase(
        "box-mid-q-low-tw",
        CaseKind.CONCRETE_BOX,
        2.4,
        1.2,
        25.0,
        20.0,
        19.75,
        0.012,
        19.75,
        3.00,
    ),
    ComparisonCase(
        "box-high-q-low-tw",
        CaseKind.CONCRETE_BOX,
        2.4,
        1.2,
        25.0,
        20.0,
        19.75,
        0.012,
        19.75,
        6.00,
    ),
    ComparisonCase(
        "box-transition-low-tw",
        CaseKind.CONCRETE_BOX,
        2.4,
        1.2,
        25.0,
        20.0,
        19.75,
        0.012,
        19.75,
        6.532748339100821,
    ),
    ComparisonCase(
        "box-high-q-high-tw",
        CaseKind.CONCRETE_BOX,
        2.4,
        1.2,
        25.0,
        20.0,
        19.75,
        0.012,
        21.2,
        6.00,
    ),
    # HY-8 8.0.1.2 Concrete ShapeDB catalogue sizes, not arbitrary ellipses.
    # Reconstructed circular-arc sections must pass independent span/area gates.
    ComparisonCase(
        "ellipse-83x53-low",
        CaseKind.CONCRETE_HORIZONTAL_ELLIPSE,
        2.1082,
        1.3462,
        30.0,
        10.0,
        9.5,
        0.012,
        9.7,
        0.5,
    ),
    ComparisonCase(
        "ellipse-83x53-mid",
        CaseKind.CONCRETE_HORIZONTAL_ELLIPSE,
        2.1082,
        1.3462,
        30.0,
        10.0,
        9.5,
        0.012,
        9.7,
        1.0,
    ),
    ComparisonCase(
        "ellipse-83x53-high",
        CaseKind.CONCRETE_HORIZONTAL_ELLIPSE,
        2.1082,
        1.3462,
        30.0,
        10.0,
        9.5,
        0.012,
        9.7,
        2.0,
    ),
    ComparisonCase(
        "ellipse-128x82-low",
        CaseKind.CONCRETE_HORIZONTAL_ELLIPSE,
        3.2512,
        2.0828,
        30.0,
        10.0,
        9.5,
        0.012,
        9.7,
        0.5,
    ),
    ComparisonCase(
        "ellipse-128x82-mid",
        CaseKind.CONCRETE_HORIZONTAL_ELLIPSE,
        3.2512,
        2.0828,
        30.0,
        10.0,
        9.5,
        0.012,
        9.7,
        1.0,
    ),
    ComparisonCase(
        "ellipse-128x82-high",
        CaseKind.CONCRETE_HORIZONTAL_ELLIPSE,
        3.2512,
        2.0828,
        30.0,
        10.0,
        9.5,
        0.012,
        9.7,
        2.0,
    ),
)

STANDARD_CASES = tuple(case for case in CASES if case.kind is not CaseKind.CONCRETE_HORIZONTAL_ELLIPSE)


def local_result(case: ComparisonCase) -> LocalComparisonResult:
    """Run the local solver with coefficient choices matched to HY-8."""
    if case.kind is CaseKind.CIRCULAR_CONCRETE:
        geometry = CircularGeometry(diameter=case.span)
        material = CONCRETE
        inlet = CIRCULAR_CONCRETE_SQUARE_EDGE
        entrance_loss = PIPE_LOSS_SQUARE_EDGE
    elif case.kind is CaseKind.CIRCULAR_CSP:
        geometry = CircularGeometry(diameter=case.span)
        material = CORRUGATED_STEEL
        inlet = CIRCULAR_CMP_HEADWALL
        entrance_loss = PIPE_CMP_LOSS_HEADWALL
    elif case.kind is CaseKind.CONCRETE_HORIZONTAL_ELLIPSE:
        geometry = Hy8ConcreteOvalGeometry.from_mm(span_mm=case.span * 1000.0, rise_mm=case.rise * 1000.0)
        material = CONCRETE_PIPE
        inlet = HORIZONTAL_ELLIPSE_CONCRETE_SQUARE_EDGE
        entrance_loss = HORIZONTAL_ELLIPSE_LOSS_SQUARE_EDGE
    else:
        geometry = RectangularGeometry(span=case.span, rise=case.rise)
        material = CONCRETE
        inlet = BOX_CONCRETE_FLARED_WINGWALLS_30_75
        entrance_loss = BOX_LOSS_FLARED_30_75
    barrel = CulvertBarrel(
        geometry=geometry,
        length=case.length,
        inlet_invert=case.inlet_invert,
        outlet_invert=case.outlet_invert,
        roughness=case.roughness,
        material=material,
        inlet_coefficients=inlet,
        entrance_loss_coefficient=entrance_loss,
    )
    result = solve_barrel_hydraulics(barrel, case.discharge, case.tailwater)
    if result.inlet_control_headwater_elevation is None:
        msg = f"Local solver omitted inlet-control depth for {case.case_id}."
        raise RuntimeError(msg)
    outlet_control_depth = (
        result.outlet_control_headwater_elevation - case.inlet_invert
        if result.outlet_control_headwater_elevation is not None
        else None
    )
    return LocalComparisonResult(
        headwater=result.headwater_elevation,
        velocity=result.velocity_outlet,
        outlet_depth=result.outlet_depth,
        inlet_control_depth=result.inlet_control_headwater_elevation - case.inlet_invert,
        outlet_control_depth=outlet_control_depth,
        control=result.control_type.value,
        regime=result.regime.value,
        profile_curve=result.profile_curve.value if result.profile_curve is not None else "",
        hydraulic_jump_station=result.hydraulic_jump_station,
        full_flow_length=result.full_flow_length,
        warning_codes=";".join(warning.code.value for warning in result.warnings),
    )
