"""Inverse-capacity regressions at and away from the inlet hydraulic-jump transition."""

from dataclasses import replace

import pytest

import culvert_solver as cs
from culvert_solver.solver import crossing as crossing_solver


def _barrel() -> cs.CulvertBarrel:
    return cs.CulvertBarrel(
        geometry=cs.CircularGeometry(diameter=1.0),
        material=cs.CONCRETE_PIPE,
        length=25.0,
        inlet_invert=50.0,
        outlet_invert=49.5,
        roughness=0.012,
    )


@pytest.mark.parametrize(
    ("flow", "tailwater"),
    [(0.30, 50.4), (0.31, 50.4), (0.47, 50.5), (0.48, 50.5), (1.06, 50.7), (1.07, 50.7)],
)
def test_inverse_rejects_overlapping_control_branches(flow: float, tailwater: float) -> None:
    barrel = _barrel()
    target = cs.solve_barrel_hydraulics(barrel, flow, tailwater).headwater_elevation
    with pytest.raises(cs.ConvergenceError, match="Ambiguous inverse"):
        cs.solve_barrel_discharge_for_headwater(barrel, target, tailwater)


def test_transition_refusal_propagates_through_capacity_helpers() -> None:
    barrel = _barrel()
    target = cs.solve_barrel_hydraulics(barrel, 0.31, 50.4).headwater_elevation
    group = cs.CulvertGroup(barrel, quantity=2)
    crossing = cs.CulvertCrossing((group,))
    with pytest.raises(cs.ConvergenceError, match="Ambiguous inverse"):
        cs.solve_barrel_discharge_for_headwater_ratio(barrel, (target - 50.0) / barrel.geometry.rise, 50.4)
    with pytest.raises(cs.ConvergenceError, match="Ambiguous inverse"):
        cs.solve_group_discharge_for_headwater(group, target, cs.TailwaterCondition(50.4))
    with pytest.raises(cs.ConvergenceError, match="Ambiguous inverse"):
        cs.solve_crossing_discharge_for_headwater(crossing, target, 50.4)


@pytest.mark.parametrize("flow", [0.1, 0.6])
def test_unique_capacity_away_from_transition(flow: float) -> None:
    barrel = _barrel()
    target = cs.solve_barrel_hydraulics(barrel, flow, 50.4).headwater_elevation
    recovered = cs.solve_barrel_discharge_for_headwater(barrel, target, 50.4)
    replay = cs.solve_barrel_hydraulics(barrel, recovered, 50.4)
    assert recovered == pytest.approx(flow, abs=1e-5)
    assert replay.headwater_elevation == pytest.approx(target, abs=1e-6)


def test_inverse_rejects_small_discharge_bracket_with_unresolved_headwater(monkeypatch: pytest.MonkeyPatch) -> None:
    barrel = _barrel()
    reference = cs.solve_barrel_hydraulics(barrel, 1.0, 49.5)

    def discontinuous(*, discharge: float, **_kwargs: object) -> cs.BarrelHydraulicResult:
        return replace(reference, headwater_elevation=50.8 if discharge < 1.0 else 51.0)

    monkeypatch.setattr(crossing_solver, "solve_barrel_hydraulics", discontinuous)
    with pytest.raises(cs.ConvergenceError):
        cs.solve_barrel_discharge_for_headwater(barrel, 50.9, 49.5)


@pytest.mark.parametrize("flow", [0.002, 0.005, 0.02])
@pytest.mark.parametrize("tailwater", [50.4, 50.7])
def test_low_flow_s1_round_trip_is_stable(flow: float, tailwater: float) -> None:
    barrel = _barrel()
    result = cs.solve_barrel_hydraulics(barrel, flow, tailwater)
    assert result.profile_curve is cs.ProfileCurve.S1
    assert result.headwater_elevation > tailwater
    recovered = cs.solve_barrel_discharge_for_headwater(barrel, result.headwater_elevation, tailwater)
    assert recovered == pytest.approx(flow, rel=1e-4)


def test_constant_stage_curve_checks_ambiguity_and_respects_zero_lower_endpoint() -> None:
    barrel = _barrel()
    boundary = cs.TailwaterRatingCurve(
        points=(cs.TailwaterRatingPoint(0.0, 50.4), cs.TailwaterRatingPoint(2.0, 50.4)),
        rating_curve_source=cs.SourceReference("RC-03", "Audit", "1", "Constant stage", None, "Test only"),
    )
    target = cs.solve_barrel_hydraulics(barrel, 0.002, boundary).headwater_elevation
    recovered = cs.solve_barrel_discharge_for_headwater(barrel, target, boundary)
    assert recovered == pytest.approx(0.002, rel=1e-4)
    ambiguous_target = cs.solve_barrel_hydraulics(barrel, 0.31, boundary).headwater_elevation
    with pytest.raises(cs.ConvergenceError, match="Ambiguous inverse"):
        cs.solve_barrel_discharge_for_headwater(barrel, ambiguous_target, boundary)
