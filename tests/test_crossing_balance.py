"""Flow conservation and independence of grouping and vertical datum."""

from dataclasses import replace

import pytest

import culvert_solver as cs


def _pipe(invert: float, diameter: float = 1.0) -> cs.CulvertBarrel:
    return cs.CulvertBarrel(
        geometry=cs.CircularGeometry(diameter=diameter),
        material=cs.CONCRETE_PIPE,
        length=25.0,
        inlet_invert=invert,
        outlet_invert=invert - 0.5,
        roughness=0.012,
    )


@pytest.mark.parametrize("discharge", [0.04, 0.62])
@pytest.mark.parametrize("invert", [0.0, 50.0, 1000.0, 2000.0])
def test_identical_pipes_match_one_group_at_any_datum(invert: float, discharge: float) -> None:
    merged = cs.CulvertCrossing([cs.CulvertGroup(_pipe(0.0), quantity=2)])
    split = cs.CulvertCrossing([cs.CulvertGroup(_pipe(invert)), cs.CulvertGroup(_pipe(invert))])
    reference = cs.solve_crossing_hydraulics(merged, discharge, tailwater=0.4)
    result = cs.solve_crossing_hydraulics(split, discharge, tailwater=invert + 0.4)

    assert result.headwater_elevation - invert == pytest.approx(reference.headwater_elevation, abs=1e-8)
    assert result.discharge_residual == 0.0
    assert result.applicability_notices == reference.applicability_notices
    for group, calculated in zip(split.groups, result.group_results, strict=True):
        assert calculated.group is group
        assert calculated.barrel_result.barrel is group.barrel
        assert calculated.total_discharge == discharge / 2
        assert calculated.barrel_result.headwater_elevation == result.headwater_elevation


def test_unequal_pipes_conserve_low_flow_after_datum_translation() -> None:
    # Both barrels are submerged. The small driving head makes this sensitive
    # to premature convergence if numerical precision scales with elevation.
    def solve(invert: float) -> cs.CrossingHydraulicResult:
        crossing = cs.CulvertCrossing([cs.CulvertGroup(_pipe(invert, d)) for d in (0.8, 1.0)])
        return cs.solve_crossing_hydraulics(crossing, 0.04, tailwater=invert + 1.2)

    reference = solve(0.0)
    translated = solve(2000.0)
    assert translated.headwater_elevation - 2000.0 == pytest.approx(reference.headwater_elevation, abs=1e-8)
    for result in (reference, translated):
        assert abs(result.discharge_residual) <= 1.4e-7
        assert result.headwater_convergence is not None
        root = result.headwater_convergence.result
        assert root.bracket[0] <= result.headwater_elevation <= root.bracket[1]
        assert root.residual == pytest.approx(result.discharge_residual, abs=1e-12)


def test_identical_pipes_with_overtopping_require_coupled_solution() -> None:
    road = cs.RoadwayWeir(crest_elevation=51.2, crest_length=10.0, discharge_coefficient=1.6)
    group = cs.CulvertGroup(_pipe(50.0))
    crossing = cs.CulvertCrossing([group, group], roadway=road)
    result = cs.solve_crossing_hydraulics(crossing, 6.0, tailwater=50.0)
    assert result.headwater_convergence is not None
    assert result.roadway_discharge > 0
    assert result.culvert_discharge > 0
    assert result.culvert_discharge + result.roadway_discharge == pytest.approx(6.0, abs=6.1e-6)
    assert abs(result.discharge_residual) <= 6.1e-6


def test_reject_independent_reconstruction_that_disagrees_with_root(monkeypatch: pytest.MonkeyPatch) -> None:
    # Simulate a trial capacity calculation that reports a spurious branch.
    # Its own root has no residual, but reconstructing the groups must fail.
    def false_capacity(_crossing: cs.CulvertCrossing, headwater_elevation: float, **_kwargs: object) -> float:
        return headwater_elevation - 51.2

    monkeypatch.setattr("culvert_solver.solver.crossing._crossing_discharge_at_stage", false_capacity)
    crossing = cs.CulvertCrossing([cs.CulvertGroup(_pipe(50.0, d)) for d in (0.8, 1.0)])
    with pytest.raises(cs.ConvergenceError, match="Crossing flow imbalance"):
        cs.solve_crossing_hydraulics(crossing, 0.1, tailwater=51.2)


def test_dry_roadway_preserves_direct_equal_split() -> None:
    road = cs.RoadwayWeir(crest_elevation=51.2, crest_length=10.0, discharge_coefficient=1.6)
    group = cs.CulvertGroup(_pipe(50.0))
    crossing = cs.CulvertCrossing([group, group], roadway=road)
    direct = cs.solve_barrel_hydraulics(group.barrel, 0.31, tailwater=50.4)
    result = cs.solve_crossing_hydraulics(crossing, 0.62, tailwater=50.4)
    assert result.headwater_elevation == direct.headwater_elevation
    assert result.headwater_convergence is None
    assert result.roadway_result is not None
    assert result.roadway_discharge == 0.0
    assert result.discharge_residual == 0.0


def test_distinct_pipe_labels_preserve_identity_and_equal_flow() -> None:
    barrels = [replace(_pipe(50.0), label=name) for name in ("west", "east")]
    crossing = cs.CulvertCrossing([cs.CulvertGroup(barrel) for barrel in barrels])
    result = cs.solve_crossing_hydraulics(crossing, 0.62, tailwater=50.4)
    assert result.headwater_convergence is None
    for group, barrel in zip(result.group_results, barrels, strict=True):
        assert group.barrel_result.barrel is barrel
        assert group.group.barrel is barrel
        assert group.barrel_discharge == 0.31
