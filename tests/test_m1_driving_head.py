"""Low-flow M1 precision at the Ryan Tools floodway search boundary (#56)."""

from itertools import pairwise
from math import fsum, ulp

import pytest

import culvert_solver as cs

_TRIAL_FLOW = 0.43750756249999995 * 1e-6


def _crossing(shift: float) -> cs.CulvertCrossing:
    barrel = cs.CulvertBarrel(
        geometry=cs.CircularGeometry(diameter=0.6),
        material=cs.CONCRETE_PIPE,
        length=30.0,
        inlet_invert=9.4 + shift,
        outlet_invert=9.2 + shift,
        roughness=0.013,
    )
    road = cs.RoadwayWeir(crest_elevation=10.1 + shift, crest_length=20.0, discharge_coefficient=1.7)
    return cs.CulvertCrossing([cs.CulvertGroup(barrel)], roadway=road)


@pytest.mark.parametrize("shift", [0.0, 1000.0])
@pytest.mark.parametrize("flow", [_TRIAL_FLOW, 1e-6, 2e-6, 4e-6, 8e-6, 1e-5, 2e-5])
def test_m1_low_flow_energy_and_dry_road(flow: float, shift: float) -> None:
    tailwater = 9.5 + shift
    result = cs.solve_crossing_hydraulics(_crossing(shift), flow, tailwater)
    assert result.roadway_discharge == 0.0
    assert result.culvert_discharge == flow
    assert result.status is cs.HydraulicResultStatus.VALID
    barrel = result.group_results[0].barrel_result
    assert barrel.profile_curve is cs.ProfileCurve.M1
    profile = barrel.profile
    assert isinstance(profile, cs.WaterSurfaceProfile)
    assert profile.convergence[-1].calculation is cs.ConvergenceCalculation.PROFILE_INLET_BOUNDARY
    assert profile.convergence[-1].result.root == profile.inlet_depth
    assert barrel.outlet_control_losses is not None
    entrance = barrel.outlet_control_losses.entrance
    assert entrance is not None
    friction = fsum(
        (b.station - a.station) * (a.friction_slope + b.friction_slope) / 2 for a, b in pairwise(profile.points)
    )
    expected = entrance + friction + profile.points[-1].velocity_head
    observed = result.headwater_elevation - tailwater
    assert observed > 0.0
    assert abs(observed - expected) <= 2e-14 + 2 * ulp(tailwater)


@pytest.mark.parametrize("shift", [0.0, 1000.0])
def test_unresolvable_m1_head_is_refused(shift: float) -> None:
    with pytest.raises(cs.ConvergenceError, match="M1 driving head"):
        cs.solve_crossing_hydraulics(_crossing(shift), 1e-9, 9.5 + shift)


def test_wet_road_still_rejects_reverse_flow() -> None:
    road = _crossing(0.0).roadway
    assert road is not None
    with pytest.raises(cs.InvalidInputError, match="Reverse roadway flow"):
        cs.calculate_roadway_overtopping(road, 10.2, 10.3)
