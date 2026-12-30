"""Check that the documentation hook uses the live public parameter records."""

from dataclasses import replace
from pathlib import Path

import pytest

from culvert_solver import (
    CIRCULAR_CMP_HEADWALL,
    CORRUGATED_STEEL,
    DEFAULT_SOLVER_CONFIGURATION,
    MRWA_CSP_MANNING_TABLE,
    PIPE_CMP_LOSS_HEADWALL,
    STANDARD_INLET_COEFFICIENTS,
    CspCorrugation,
    resolve_manning_roughness,
)
from scripts import engineering_reference
from scripts.engineering_reference import (
    DEFAULTS_MARKER,
    MARKER,
    on_page_markdown,
    render_engineering_parameters,
    render_standard_culvert_defaults,
)


def test_generated_reference_preserves_authoritative_values() -> None:
    rendered = render_engineering_parameters()
    lookup = {(row.nominal_diameter_mm, row.corrugation): row.manning_n for row in MRWA_CSP_MANNING_TABLE}
    for diameter in sorted({diameter for diameter, _ in lookup}):
        n = resolve_manning_roughness(CORRUGATED_STEEL, nominal_diameter_mm=diameter).value
        values = [str(lookup.get((diameter, corrugation), "—")) for corrugation in CspCorrugation]
        assert "| " + " | ".join([str(diameter), *values, str(n)]) + " |" in rendered

    for coefficient in STANDARD_INLET_COEFFICIENTS:
        assert f"| {coefficient.name} | {coefficient.chart} | {coefficient.scale} |" in rendered
        assert coefficient.reference.source_id in rendered
    assert on_page_markdown("ordinary page") == "ordinary page"
    assert on_page_markdown(MARKER) == rendered


def test_inputs_page_and_builtins_share_live_solver_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    defaults = replace(
        DEFAULT_SOLVER_CONFIGURATION,
        default_circular_cmp_inlet=CIRCULAR_CMP_HEADWALL,
        default_circular_cmp_loss=PIPE_CMP_LOSS_HEADWALL,
    )
    monkeypatch.setattr(engineering_reference, "DEFAULT_SOLVER_CONFIGURATION", defaults)
    docs = Path(__file__).resolve().parents[1] / "docs" / "api"
    inputs_page = (docs / "inputs.md").read_text(encoding="utf-8")
    builtins_page = (docs / "builtins.md").read_text(encoding="utf-8")

    table = render_standard_culvert_defaults()
    for material, inlet, loss in (
        ("CONCRETE_PIPE", defaults.default_circular_concrete_inlet, defaults.default_circular_concrete_loss),
        ("CORRUGATED_STEEL", defaults.default_circular_cmp_inlet, defaults.default_circular_cmp_loss),
        ("CONCRETE_BOX", defaults.default_rectangular_inlet, defaults.default_rectangular_loss),
    ):
        assert f"`{material}` | {inlet.name} | {loss.name} | {loss.ke} |" in table

    assert inputs_page.count(DEFAULTS_MARKER) == 1
    assert on_page_markdown(inputs_page) == inputs_page.replace(DEFAULTS_MARKER, table)
    assert table in on_page_markdown(builtins_page)
