"""Check that the documentation hook uses the live public parameter records."""

from culvert_solver import (
    CORRUGATED_STEEL,
    MRWA_CSP_MANNING_TABLE,
    STANDARD_INLET_COEFFICIENTS,
    CspCorrugation,
    resolve_manning_roughness,
)
from scripts.engineering_reference import (
    MARKER,
    on_page_markdown,
    render_engineering_parameters,
)


def test_generated_reference_preserves_authoritative_values() -> None:
    rendered = render_engineering_parameters()
    lookup = {
        (row.nominal_diameter_mm, row.corrugation): row.manning_n
        for row in MRWA_CSP_MANNING_TABLE
    }
    for diameter in sorted({diameter for diameter, _ in lookup}):
        n = resolve_manning_roughness(
            CORRUGATED_STEEL, nominal_diameter_mm=diameter
        ).value
        values = [
            str(lookup.get((diameter, corrugation), "—"))
            for corrugation in CspCorrugation
        ]
        assert "| " + " | ".join([str(diameter), *values, str(n)]) + " |" in rendered

    for coefficient in STANDARD_INLET_COEFFICIENTS:
        assert (
            f"| {coefficient.name} | {coefficient.chart} | {coefficient.scale} |"
            in rendered
        )
        assert coefficient.reference.source_id in rendered
    assert on_page_markdown("ordinary page") == "ordinary page"
    assert on_page_markdown(MARKER) == rendered
