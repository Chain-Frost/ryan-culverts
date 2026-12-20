"""Crossing ratings retain flow balance and optional evidence from a single solve."""

from dataclasses import replace
from unittest.mock import patch

import pytest

import culvert_solver as cs
from culvert_solver.solver import rating_curve


def _crossing() -> cs.CulvertCrossing:
    barrel = cs.CulvertBarrel(
        geometry=cs.CircularGeometry(diameter=1.0),
        material=cs.CONCRETE_PIPE,
        length=25.0,
        inlet_invert=50.0,
        outlet_invert=49.5,
        roughness=0.012,
    )
    return cs.CulvertCrossing([cs.CulvertGroup(barrel), cs.CulvertGroup(barrel)])


def test_crossing_rating_has_optional_original_results() -> None:
    """Sorting must preserve each point's identity and the original adopted parameters."""
    crossing = _crossing()
    flows = [0.62, 0.2]
    compact = cs.generate_crossing_rating_curve(crossing, flows, 50.4)
    results = [cs.solve_crossing_hydraulics(crossing, q, 50.4) for q in flows]
    with patch.object(rating_curve, "solve_crossing_hydraulics", side_effect=results) as solve:
        detailed = cs.generate_crossing_rating_curve(crossing, flows, 50.4, retain_results=True)
    assert solve.call_count == len(flows)
    assert compact.points[-1].status is cs.HydraulicResultStatus.UNRESOLVED
    assert [w.code for w in compact.points[-1].warnings] == [cs.HydraulicWarningCode.CONTROL_TRANSITION_UNRESOLVED]
    assert tuple(replace(p, crossing_result=None) for p in detailed.points) == compact.points
    for point, original in zip(detailed.points, reversed(results), strict=True):
        assert point.crossing_result is original
        assert point.discharge == original.total_discharge
        assert point.discharge_residual == original.discharge_residual == 0.0
        assert point.status == original.status
        for group in original.group_results:
            barrel = group.barrel_result
            assert barrel.inlet_coefficient_selection is not None
            assert barrel.entrance_loss_selection is not None
            assert barrel.exit_loss_selection is not None
            assert barrel.adopted_roughness == 0.012


def test_crossing_rating_fails_with_discharge_and_original_diagnostics() -> None:
    """An unresolved numerical balance must never produce a partial rating."""
    crossing = _crossing()
    solved = cs.solve_crossing_hydraulics(crossing, 0.2, 49.5)
    failure = cs.ConvergenceError("continuity failure", bracket=(50.4, 50.5), iterations=12)
    with (
        patch.object(rating_curve, "solve_crossing_hydraulics", side_effect=[solved, failure]),
        pytest.raises(cs.ConvergenceError) as caught,
    ):
        cs.generate_crossing_rating_curve(crossing, [0.2, 0.62], 49.5)
    assert caught.value is failure
    assert "0.62 m³/s" in caught.value.__notes__[0]


def test_retain_results_requires_boolean() -> None:
    """Reject truthy strings instead of unexpectedly retaining full profiles."""
    with pytest.raises(cs.InvalidInputError, match="retain_results"):
        cs.generate_crossing_rating_curve(_crossing(), [1.0], 49.5, retain_results="false")  # type: ignore[arg-type]
