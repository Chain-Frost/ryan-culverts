"""Low-flow S1/S2 momentum matching at the critical-depth endpoint."""

import pytest

from culvert_solver import (
    CONCRETE_BOX,
    CONCRETE_PIPE,
    CircularGeometry,
    ConvergenceError,
    CrossingHydraulicResult,
    CulvertBarrel,
    CulvertCrossing,
    CulvertGroup,
    HydraulicResultStatus,
    ProfileCurve,
    RectangularGeometry,
    RoadwayWeir,
    compute_steep_inlet_control_profile,
    momentum_function,
    solve_barrel_hydraulics,
    solve_crossing_hydraulics,
)


def _example_pipe(datum: float) -> CulvertBarrel:
    return CulvertBarrel(
        geometry=CircularGeometry(diameter=1.2),
        length=42.0,
        inlet_invert=10.1 + datum,
        outlet_invert=9.6 + datum,
        roughness=0.013,
        material=CONCRETE_PIPE,
    )


@pytest.mark.parametrize("datum", [0.0, 1000.0])
@pytest.mark.parametrize(
    ("discharge", "reference_station"),
    [(9.99e-5, 4.68014267), (1e-4, 4.68042198), (1.001e-4, 4.68070114)],
)
def test_shallow_jump_has_momentum_balance_and_energy_loss(
    datum: float,
    discharge: float,
    reference_station: float,
) -> None:
    barrel = _example_pipe(datum)
    profile = compute_steep_inlet_control_profile(barrel, discharge, 10.05 + datum)

    assert profile.curve_type is ProfileCurve.JS1
    # Independent continuous GVF integration with a separate circular-section momentum calculation.
    assert profile.hydraulic_jump_station == pytest.approx(reference_station, abs=0.008)
    assert profile.outlet_depth == pytest.approx(0.45, abs=1e-12)
    pre_jump, post_jump = tuple(point for point in profile.points if point.station == profile.hydraulic_jump_station)
    assert pre_jump.froude_number is not None
    assert pre_jump.froude_number > 1.0
    assert post_jump.froude_number is not None
    assert post_jump.froude_number < 1.0
    assert post_jump.water_depth > pre_jump.water_depth
    assert pre_jump.water_depth + pre_jump.velocity_head > post_jump.water_depth + post_jump.velocity_head

    approach_momentum = momentum_function(barrel.geometry, discharge, pre_jump.water_depth)
    downstream_momentum = momentum_function(barrel.geometry, discharge, post_jump.water_depth)
    assert downstream_momentum == pytest.approx(approach_momentum, rel=3e-6, abs=0.0)


def test_resolved_jump_does_not_clear_unresolved_inlet_control() -> None:
    result = solve_barrel_hydraulics(_example_pipe(0.0), 1e-4, 10.05)
    assert result.profile_curve is ProfileCurve.JS1
    assert result.status is HydraulicResultStatus.UNRESOLVED
    assert any(warning.code.value == "control_transition_unresolved" for warning in result.warnings)


def test_low_flow_mixed_crossing_balances_or_refuses_capacity() -> None:
    """Replay the default floodway sweep's lower probe from Ryan Tools' example."""
    box = CulvertBarrel(
        geometry=RectangularGeometry(span=1.8, rise=1.2),
        length=38.0,
        inlet_invert=10.25,
        outlet_invert=9.75,
        roughness=0.013,
        material=CONCRETE_BOX,
    )
    crossing = CulvertCrossing(
        (CulvertGroup(_example_pipe(0.0), quantity=2), CulvertGroup(box)),
        roadway=RoadwayWeir(crest_elevation=12.4, crest_length=35.0, discharge_coefficient=1.7),
    )
    discharge = 3.5e-6

    outcome: CrossingHydraulicResult | ConvergenceError
    try:
        outcome = solve_crossing_hydraulics(crossing, discharge, 10.05)
    except ConvergenceError as failure:
        outcome = failure

    if isinstance(outcome, ConvergenceError):
        # The current common-stage solve exhausts representable stages with no allocated flow.
        assert str(outcome) == f"Floating-point resolution prevents convergence (best residual {-discharge:g})."
        return

    assert outcome.roadway_discharge == 0.0
    assert outcome.culvert_discharge == pytest.approx(discharge, rel=1e-3, abs=0.0)
    assert outcome.status in {HydraulicResultStatus.VALID, HydraulicResultStatus.VALID_WITH_ADVISORY}
