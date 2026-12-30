"""Check parameter coverage and return descriptions on the reviewed public API."""

from importlib import import_module

import pytest

CHECKS = {"PR01", "PR02", "PR03", "RT03"}


@pytest.mark.parametrize(
    "name",
    [
        "resolve_tailwater",
        "calculate_inlet_control_headwater",
        "calculate_full_flow_outlet_headwater",
        "solve_barrel_hydraulics",
        "solve_group_hydraulics",
        "solve_crossing_hydraulics",
        "solve_barrel_discharge_for_headwater_ratio",
        "generate_crossing_rating_curve",
    ],
)
def test_hydraulic_docstring(name: str) -> None:
    # Inspect live signatures, including keyword-only solver options.
    errors: list[tuple[str, str]] = import_module("numpydoc.validate").validate(f"culvert_solver.{name}")["errors"]
    assert not [error for error in errors if error[0] in CHECKS]
