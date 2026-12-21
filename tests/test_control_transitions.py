"""Control-transition overlap, including a submerged downstream reach."""

import pytest

import culvert_solver as cs
from culvert_solver.hydraulics.momentum import momentum_function


@pytest.fixture
def pipe() -> cs.CulvertBarrel:
    return cs.CulvertBarrel(
        geometry=cs.CircularGeometry(diameter=1.0),
        material=cs.CONCRETE_PIPE,
        length=25.0,
        inlet_invert=50.0,
        outlet_invert=49.5,
        roughness=0.012,
    )


@pytest.mark.parametrize(
    ("tailwater", "lower_flow", "upper_flow"),
    [
        (50.4, 0.30, 0.37326715),
        (50.4, 0.18972543, 0.31),
        (50.5, 0.47, 0.56600233),
        (50.5, 0.33734519, 0.48),
        (50.7, 1.06, 1.18925380),
        (50.7, 0.95816973, 1.07),
    ],
)
def test_both_branches_of_nonunique_headwater_are_unresolved(
    pipe: cs.CulvertBarrel, tailwater: float, lower_flow: float, upper_flow: float
) -> None:
    # These pairs reproduce distinct forward solutions for the same head.
    # They are regression witnesses, not accepted hydraulic reference values.
    lower = cs.solve_barrel_hydraulics(pipe, lower_flow, tailwater)
    upper = cs.solve_barrel_hydraulics(pipe, upper_flow, tailwater)
    assert lower.profile_curve is cs.ProfileCurve.S1
    assert upper.profile_curve is cs.ProfileCurve.JS1
    assert lower.headwater_depth == pytest.approx(upper.headwater_depth, abs=5e-6)
    for result in (lower, upper):
        assert result.status is cs.HydraulicResultStatus.UNRESOLVED
        assert [warning.code for warning in result.warnings] == [cs.HydraulicWarningCode.CONTROL_TRANSITION_UNRESOLVED]


def test_standard_matrix_s1_case_has_an_alternate_discharge() -> None:
    """The retained cc-mid-q-s1-tw case has a second root on the JS1 branch."""
    barrel = cs.CulvertBarrel(
        geometry=cs.CircularGeometry(diameter=1.2),
        material=cs.CONCRETE,
        length=30.0,
        inlet_invert=10.0,
        outlet_invert=9.7,
        roughness=0.012,
    )
    backwater = cs.solve_barrel_hydraulics(barrel, 1.0, 10.7)
    jump = cs.solve_barrel_hydraulics(barrel, 1.16529995, 10.7)
    assert backwater.headwater_depth == pytest.approx(jump.headwater_depth, abs=1e-6)
    assert backwater.status is jump.status is cs.HydraulicResultStatus.UNRESOLVED


@pytest.mark.parametrize("flow", [0.1, 0.6])
def test_separated_branches_remain_valid(pipe: cs.CulvertBarrel, flow: float) -> None:
    result = cs.solve_barrel_hydraulics(pipe, flow, 50.4)
    assert result.status is cs.HydraulicResultStatus.VALID


@pytest.mark.parametrize(("tailwater", "start"), [(50.4, 300), (50.5, 470), (50.7, 1060)])
def test_adjacent_flows_across_inlet_jump(pipe: cs.CulvertBarrel, tailwater: float, start: int) -> None:
    crossing = cs.CulvertCrossing((cs.CulvertGroup(pipe, quantity=2),))
    backwater: list[float] = []
    jumps: list[float] = []
    for litre_rate in range(start, start + 11):
        flow = litre_rate / 1000
        pair = cs.solve_crossing_hydraulics(crossing, 2 * flow, tailwater)
        assert pair.status is cs.HydraulicResultStatus.UNRESOLVED
        assert abs(pair.discharge_residual) < 1e-12
        result = pair.group_results[0].barrel_result
        assert result.discharge == flow
        assert result.headwater_elevation == pair.headwater_elevation
        assert (result.full_flow_length > 0) == (tailwater > 50.5)
        if result.profile_curve is cs.ProfileCurve.S1:
            assert not jumps
            assert result.hydraulic_jump_station is None
            backwater.append(result.headwater_depth)
            continue

        assert result.profile_curve is cs.ProfileCurve.JS1
        jumps.append(result.headwater_depth)
        station = result.hydraulic_jump_station
        assert station is not None
        assert 0 < station < pipe.length - result.full_flow_length
        assert result.profile is not None
        before, after = [point for point in result.profile.points if point.station == station]
        assert before.water_depth < result.critical_depth < after.water_depth
        assert before.energy_grade_elevation > after.energy_grade_elevation
        for point in (before, after):
            assert pipe.geometry.area(point.water_depth) * point.velocity == pytest.approx(flow, abs=1e-12)
        upstream = momentum_function(pipe.geometry, flow, before.water_depth)
        downstream = momentum_function(pipe.geometry, flow, after.water_depth)
        assert abs(upstream - downstream) < 1e-6

    assert backwater
    assert jumps
    # Witness the unresolved drop without pinning a particular grid's switch discharge.
    assert backwater[-1] - jumps[0] > 0.04
