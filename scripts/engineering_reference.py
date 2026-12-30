"""Build readable engineering parameter tables from authoritative public records."""

from culvert_solver import (
    AUSTROADS_CSP_REFERENCE,
    BOX_LOSS_FLARED_30_75,
    BOX_LOSS_PARALLEL_0,
    CAPABILITY_EVIDENCE,
    CONCRETE_BOX,
    CONCRETE_PIPE,
    CORRUGATED_STEEL,
    DEFAULT_SOLVER_CONFIGURATION,
    HORIZONTAL_ELLIPSE_LOSS_SQUARE_EDGE,
    MRWA_CSP_MANNING_TABLE,
    MRWA_CSP_REFERENCE,
    MRWA_SPEC404_REFERENCE,
    PIPE_CMP_LOSS_HEADWALL,
    PIPE_CMP_LOSS_PROJECTING,
    PIPE_LOSS_SOCKET_END,
    PIPE_LOSS_SQUARE_EDGE,
    SMOOTH_HDPE,
    STANDARD_EXIT_LOSS_SELECTION,
    STANDARD_INLET_COEFFICIENTS,
    VERTICAL_ELLIPSE_LOSS_SQUARE_EDGE,
    CspCorrugation,
    SourceReference,
    resolve_manning_roughness,
)

MARKER = "<!-- generated-engineering-parameters -->"
DEFAULTS_MARKER = "<!-- generated-standard-culvert-defaults -->"
EVIDENCE_MARKER = "<!-- generated-capability-evidence -->"


def _table(headers: tuple[str, ...], rows: list[tuple[str, ...]]) -> str:
    return "\n".join(
        [
            "| " + " | ".join(headers) + " |",
            "| " + " | ".join("---" for _ in headers) + " |",
            *("| " + " | ".join(row) + " |" for row in rows),
        ]
    )


def render_standard_culvert_defaults() -> str:
    """Render the default inlet and entrance-loss selections from the solver policy."""
    defaults = DEFAULT_SOLVER_CONFIGURATION
    rows = [
        (
            label,
            inlet.name,
            entrance.name,
            str(entrance.ke),
            f"{inlet.reference.locator}; Chart {inlet.chart}, Scale {inlet.scale}",
            entrance.reference.locator,
        )
        for label, inlet, entrance in (
            (
                "Circular `CONCRETE_PIPE`",
                defaults.default_circular_concrete_inlet,
                defaults.default_circular_concrete_loss,
            ),
            (
                "Circular `CORRUGATED_STEEL`",
                defaults.default_circular_cmp_inlet,
                defaults.default_circular_cmp_loss,
            ),
            (
                "Rectangular `CONCRETE_BOX`",
                defaults.default_rectangular_inlet,
                defaults.default_rectangular_loss,
            ),
        )
    ]
    return _table(("Geometry/material", "Inlet", "Entrance", "Ke", "Inlet source locator", "Loss source locator"), rows)


def render_capability_evidence() -> str:
    """Render the same bounded verification and source records exposed in Python."""
    evidence_rows = [
        (
            capability.capability.replace("_", " "),
            capability.applicability,
            evidence.level.value,
            evidence.coverage,
            evidence.limitation,
            "<br>".join(locator if locator.startswith("https://") else f"`{locator}`" for locator in evidence.locators),
        )
        for capability in CAPABILITY_EVIDENCE
        for evidence in capability.verification
    ]
    source_rows: list[tuple[str, ...]] = []
    for capability in CAPABILITY_EVIDENCE:
        for source in capability.sources:
            reference = source.reference
            publication = f"[{reference.publication}]({reference.url})" if reference.url else reference.publication
            source_rows.append(
                (
                    capability.capability.replace("_", " "),
                    source.role.value.replace("_", " "),
                    publication,
                    reference.edition,
                    reference.locator,
                    reference.applicability,
                )
            )
    return "\n\n".join(
        (
            _table(("Capability", "Applicability", "Level", "Evidence", "Limits", "Locator"), evidence_rows),
            "### Method and comparison sources",
            _table(("Capability", "Role", "Publication", "Edition", "Locator", "Source applicability"), source_rows),
        )
    )


def render_engineering_parameters() -> str:
    """Render parameter tables; no coefficient or roughness value is copied into documentation."""
    sources: dict[str, SourceReference] = {}

    def source_id(source: SourceReference) -> str:
        sources[source.source_id] = source
        return f"`{source.source_id}`"

    material_rows: list[tuple[str, ...]] = []
    for material in (CONCRETE_PIPE, CONCRETE_BOX, CORRUGATED_STEEL, SMOOTH_HDPE):
        selection = resolve_manning_roughness(material, allow_documented_fallback=True)
        source = selection.source
        if source is None:
            msg = f"Missing roughness source for {material.name}."
            raise ValueError(msg)
        policy = (
            "Contextual lookup; generic opt-in only"
            if material.contextual_roughness_required
            else "Manufacturer data first; opt-in laboratory fallback"
            if material.manufacturer_roughness_required
            else "Automatic unless overridden"
        )
        material_rows.append(
            (
                material.name,
                str(selection.value),
                f"{material.range_n[0]} to {material.range_n[1]}",
                policy,
                source_id(source),
                source_id(material.reference),
            )
        )

    lookup = {(row.nominal_diameter_mm, row.corrugation): row.manning_n for row in MRWA_CSP_MANNING_TABLE}
    diameters = sorted({diameter for diameter, _ in lookup})
    corrugations = tuple(CspCorrugation)
    csp_rows: list[tuple[str, ...]] = []
    for diameter in diameters:
        selection = resolve_manning_roughness(CORRUGATED_STEEL, nominal_diameter_mm=diameter)
        csp_rows.append(
            (
                str(diameter),
                *(str(lookup.get((diameter, corrugation), "—")) for corrugation in corrugations),
                str(selection.value),
            )
        )

    inlet_rows = [
        (
            coefficient.name,
            str(coefficient.chart),
            str(coefficient.scale),
            str(coefficient.form.value),
            str(coefficient.k),
            str(coefficient.m),
            str(coefficient.c),
            str(coefficient.y),
            str(coefficient.slope_correction),
            source_id(coefficient.reference),
        )
        for coefficient in STANDARD_INLET_COEFFICIENTS
    ]
    entrance_records = (
        PIPE_LOSS_SOCKET_END,
        PIPE_LOSS_SQUARE_EDGE,
        PIPE_CMP_LOSS_PROJECTING,
        PIPE_CMP_LOSS_HEADWALL,
        BOX_LOSS_FLARED_30_75,
        BOX_LOSS_PARALLEL_0,
        HORIZONTAL_ELLIPSE_LOSS_SQUARE_EDGE,
        VERTICAL_ELLIPSE_LOSS_SQUARE_EDGE,
    )
    loss_rows = [(item.name, str(item.ke), item.shape.value, source_id(item.reference)) for item in entrance_records]
    exit_selection = STANDARD_EXIT_LOSS_SELECTION
    exit_source = exit_selection.source
    if exit_source is None:
        msg = "Missing standard exit-loss source."
        raise ValueError(msg)
    sections = [
        "## Material roughness",
        "Manning roughness is in s/m^(1/3). User overrides take precedence. The typical values are not acceptance limits.",
        _table(
            (
                "Material",
                "Typical/fallback n",
                "Documented range",
                "Selection policy",
                "Typical/fallback source",
                "Range source",
            ),
            material_rows,
        ),
        "## CSP diameter and corrugation lookup",
        (
            f"Source: {source_id(MRWA_CSP_REFERENCE)}. Diameter-only values use {source_id(MRWA_SPEC404_REFERENCE)}. "
            f"Generic fallback: {source_id(AUSTROADS_CSP_REFERENCE)} (explicit opt-in only)."
        ),
        "A dash denotes an unavailable combination; see the resolver documentation for the larger-diameter row and applicability.",
        _table(
            (
                "Nominal diameter (mm)",
                *(item.value + " mm" for item in corrugations),
                "Diameter-only n",
            ),
            csp_rows,
        ),
        "## Standard inlet coefficients",
        _table(
            (
                "Inlet",
                "Chart",
                "Scale",
                "Form",
                "K",
                "M",
                "c",
                "Y",
                "Slope correction",
                "Source ID",
            ),
            inlet_rows,
        ),
        "## Entrance loss coefficients",
        _table(("Entrance", "Ke", "Shape", "Source ID"), loss_rows),
        "## Default inlet and entrance arrangements",
        render_standard_culvert_defaults(),
        "## Default exit loss",
        f"{exit_selection.name}: Ko = {exit_selection.ko}. Source: {source_id(exit_source)}.",
        "## Publication register",
        _table(
            ("Source ID", "Publication", "Edition", "Locator", "Applicability", "URL"),
            [
                (
                    f"`{key}`",
                    value.publication,
                    value.edition,
                    value.locator,
                    value.applicability,
                    value.url or "—",
                )
                for key, value in sorted(sources.items())
            ],
        ),
        "These generated tables document implemented inputs, not approval for a specific project or construction compliance.",
    ]
    return "\n\n".join(sections)


def on_page_markdown(markdown: str, **_: object) -> str:
    """Replace engineering reference markers at MkDocs build time."""
    if MARKER in markdown:
        markdown = markdown.replace(MARKER, render_engineering_parameters())
    if DEFAULTS_MARKER in markdown:
        markdown = markdown.replace(DEFAULTS_MARKER, render_standard_culvert_defaults())
    if EVIDENCE_MARKER in markdown:
        markdown = markdown.replace(EVIDENCE_MARKER, render_capability_evidence())
    return markdown
