"""Control-transition overlap, including a submerged downstream reach."""

import pytest

import culvert_solver as cs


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
