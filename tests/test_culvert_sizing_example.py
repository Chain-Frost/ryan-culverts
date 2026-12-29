"""Check the synthetic sizing screen and retained benchmark comparison."""

from dataclasses import replace

import pytest

import culvert_solver as cs
from scripts import culvert_sizing_example as example
from scripts.hy8_local_cases import CaseKind, local_result


@pytest.mark.parametrize(
    ("diameter_m", "headwater_m", "passes"),
    [(0.9, 10.9258608, False), (1.0, 10.8554607, False), (1.2, 10.7683777, True)],
)
def test_sizing_screen(diameter_m: float, headwater_m: float, *, passes: bool) -> None:
    result = example.solve_trial(diameter_m)

    assert result.headwater_elevation == pytest.approx(headwater_m, abs=1e-6)
    assert result.status is cs.HydraulicResultStatus.VALID
    assert example.passes_screen(result) is passes


def test_screen_rejects_result_with_unresolved_control() -> None:
    result = example.solve_trial(1.2)
    warning = cs.HydraulicWarning(cs.HydraulicWarningCode.CONTROL_TRANSITION_UNRESOLVED, "Test warning")

    assert result.headwater_elevation < example.HEADWATER_LIMIT_M
    assert not example.passes_screen(replace(result, warnings=(warning,)))


def test_selected_trial_matches_retained_hy8_case(capsys: pytest.CaptureFixture[str]) -> None:
    case = example.CASE
    result = example.solve_trial(1.2)
    benchmark = local_result(case)

    assert case.kind is CaseKind.CIRCULAR_CONCRETE
    assert case.rise == case.span == 1.2
    assert result.headwater_elevation == pytest.approx(benchmark.headwater, abs=1e-6)
    assert result.velocity_outlet == pytest.approx(benchmark.velocity, abs=1e-6)
    assert result.regime is cs.FlowRegime.INLET_CONTROL_UNSUBMERGED
    assert result.profile_curve is cs.ProfileCurve.S2

    example.main()

    output = capsys.readouterr().out
    assert "Smallest passing trial: 1.20 m" in output
    assert "Retained HY-8 8.0.1.2 row: cc-mid-q-low-tw, 1-S2n" in output
    assert "10.768 m vs 10.78 m (local minus HY-8 -0.012 m)" in output
    assert "2.895 m/s vs 2.88 m/s (local minus HY-8 +0.015 m/s)" in output
