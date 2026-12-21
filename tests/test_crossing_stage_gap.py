"""Regression for the 600 mm pipe and irregular crest in Ryan Tools' floodway sweep."""

import pytest

import culvert_solver as cs


def _floodway(shift: float = 0.0) -> cs.CulvertCrossing:
    pipe = cs.CulvertBarrel(
        geometry=cs.CircularGeometry(diameter=0.6),
        material=cs.CONCRETE_PIPE,
        length=30.0,
        inlet_invert=9.4 + shift,
        outlet_invert=9.2 + shift,
        roughness=0.013,
    )
    crest = cs.RoadwayCrestProfile(
        tuple(cs.RoadwayCrestPoint(x, z + shift) for x, z in ((0.0, 10.3), (10.0, 10.1), (20.0, 10.25)))
    )
    roadway = cs.RoadwayProfileWeir(profile=crest, discharge_coefficient=1.7, surface=cs.RoadwaySurface.PAVED)
    return cs.CulvertCrossing([cs.CulvertGroup(pipe)], roadway=roadway)


@pytest.mark.parametrize("shift", [0.0, 1000.0])
@pytest.mark.parametrize(
    ("requested", "profile"),
    [(0.43750756249999995, cs.ProfileCurve.S2), (0.47, cs.ProfileCurve.M2)],
)
def test_overtopping_on_either_side_of_trial_stage_gap(
    shift: float, requested: float, profile: cs.ProfileCurve
) -> None:
    crossing = _floodway(shift)
    tailwater = 9.5 + shift
    result = cs.solve_crossing_hydraulics(crossing, requested, tailwater)
    barrel = result.group_results[0].barrel_result
    assert barrel.profile_curve is profile
    assert result.status is cs.HydraulicResultStatus.VALID
    assert result.roadway_discharge > 0.0
    assert abs(result.discharge_residual) <= 1e-7 + 1e-6 * requested
    assert abs(barrel.headwater_elevation - result.headwater_elevation) <= 1e-6
    assert result.headwater_convergence is not None
    root = result.headwater_convergence.result
    assert root.bracket[0] <= result.headwater_elevation <= root.bracket[1]
    assert abs(root.residual - result.discharge_residual) <= 1e-12
    replay = cs.solve_crossing_discharge_for_headwater(crossing, result.headwater_elevation, tailwater)
    assert abs(replay - requested) <= 1e-7 + 1e-6 * requested


def test_unsupported_stage_and_flow_are_never_interpolated() -> None:
    crossing = _floodway()
    # Both the specified stage and total flow fall inside the observed S2/M2 gap.
    with pytest.raises(cs.ConvergenceError):
        cs.solve_crossing_discharge_for_headwater(crossing, 10.12, 9.5)
    with pytest.raises(cs.ConvergenceError, match="hydraulic-control stage gap") as failure:
        cs.solve_crossing_hydraulics(crossing, 0.45, 9.5)
    low, high = failure.value.bracket
    assert low < 10.12 < high
    assert cs.solve_crossing_discharge_for_headwater(crossing, low, 9.5) < 0.45
    assert cs.solve_crossing_discharge_for_headwater(crossing, high, 9.5) > 0.45
