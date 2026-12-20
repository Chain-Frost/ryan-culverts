"""Replay the local side of the retained HY-8 matrix without importing the Windows adapter."""

import csv
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import pytest

from culvert_solver import CulvertBarrel
from scripts.hy8_local_cases import STANDARD_CASES, ComparisonCase, LocalComparisonResult, local_result

MATRIX = Path(__file__).resolve().parents[1] / "docs" / "validation_data" / "hy8_8_0_1_2_matrix.csv"


@pytest.fixture(scope="module")
def retained_rows() -> dict[str, dict[str, str]]:
    """Require complete, unique coverage of the native harness's standard cases."""
    with MATRIX.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    by_id = {row["case_id"]: row for row in rows}
    assert len(STANDARD_CASES) == len(rows) == len(by_id) == 20
    assert by_id.keys() == {case.case_id for case in STANDARD_CASES}
    return by_id


def _replay_clearance(case: ComparisonCase, relative_clearance: float) -> LocalComparisonResult:
    """Independently reconstruct the saved mixed-flow boundary for comparison."""

    def free_reach(barrel: CulvertBarrel, full: float) -> tuple[CulvertBarrel, float]:
        reach = replace(barrel, length=barrel.length - full, outlet_invert=barrel.outlet_invert + barrel.slope * full)
        return reach, reach.outlet_crown - relative_clearance * reach.geometry.rise

    with patch("culvert_solver.solver.regime._free_reach", free_reach):
        return local_result(case)


@pytest.mark.parametrize("case", STANDARD_CASES, ids=[case.case_id for case in STANDARD_CASES])
def test_standard_matrix_replay(case: ComparisonCase, retained_rows: dict[str, dict[str, str]]) -> None:
    row = retained_rows[case.case_id]
    assert case.discharge == float(row["discharge_m3s"])
    assert case.tailwater == float(row["tailwater_m"])
    actual = local_result(case)
    assert actual.control == row["local_control"]
    assert actual.regime == row["local_regime"]
    assert actual.profile_curve == row["local_profile_curve"]
    if case.case_id == "cc-mid-q-s1-tw":
        # The retained run predates the S1/JS1 overlap screen. Replay all
        # hydraulic values unchanged and require the new diagnosis explicitly.
        assert row["local_warning_codes"] == ""
        assert actual.warning_codes == "control_transition_unresolved"
    else:
        assert actual.warning_codes == row["local_warning_codes"]

    if case.case_id in {"cc-mid-q-shallow-submerged-tw", "cc-high-q-shallow-submerged-tw"}:
        # The historical sub-crown offset affected the S1 head and the JS1
        # station. Check the current solution against an independent near-crown
        # evaluation, then replay the original offset against all saved fields.
        near = _replay_clearance(case, 1e-12)
        assert actual.headwater == pytest.approx(near.headwater, abs=1e-8)
        assert actual.hydraulic_jump_station == pytest.approx(near.hydraulic_jump_station, abs=1e-6)
        assert actual.outlet_control_depth == pytest.approx(near.outlet_control_depth, abs=1e-8)
        historical = _replay_clearance(case, 1e-6)
    else:
        historical = actual

    # Numerical regression allowances in SI units, independent of HY-8's report rounding.
    for column, value in (
        ("local_headwater_m", historical.headwater),
        ("local_velocity_ms", actual.velocity),
        ("local_outlet_depth_m", actual.outlet_depth),
        ("local_inlet_control_depth_m", actual.inlet_control_depth),
        ("local_outlet_control_depth_m", historical.outlet_control_depth),
        ("local_hydraulic_jump_station_m", historical.hydraulic_jump_station),
        ("local_full_flow_length_m", actual.full_flow_length),
    ):
        if row[column] == "":
            assert value is None, column
        else:
            assert value == pytest.approx(float(row[column]), abs=1e-6), column
