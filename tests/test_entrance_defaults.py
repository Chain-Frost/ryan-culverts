"""Regression coverage for standard entrance defaults and paired treatments."""

from dataclasses import replace

import pytest

from culvert_solver import (
    BOX_CONCRETE_FLARED_WINGWALLS_30_75,
    BOX_CONCRETE_PARALLEL_WINGWALLS_0,
    BOX_LOSS_FLARED_30_75,
    BOX_LOSS_PARALLEL_0,
    CIRCULAR_CMP_HEADWALL,
    CIRCULAR_CMP_MITERED,
    CIRCULAR_CMP_PROJECTING,
    CIRCULAR_CONCRETE_GROOVE_END,
    CIRCULAR_CONCRETE_SQUARE_EDGE,
    CONCRETE,
    CONCRETE_BOX,
    CONCRETE_PIPE,
    CORRUGATED_STEEL,
    GRAVITATIONAL_ACCELERATION,
    HORIZONTAL_ELLIPSE_CONCRETE_GROOVE_END,
    HORIZONTAL_ELLIPSE_CONCRETE_SQUARE_EDGE,
    HORIZONTAL_ELLIPSE_LOSS_SQUARE_EDGE,
    PIPE_CMP_LOSS_HEADWALL,
    PIPE_CMP_LOSS_PROJECTING,
    PIPE_LOSS_SOCKET_END,
    PIPE_LOSS_SQUARE_EDGE,
    SMOOTH_HDPE,
    VERTICAL_ELLIPSE_CONCRETE_GROOVE_END,
    VERTICAL_ELLIPSE_CONCRETE_SQUARE_EDGE,
    VERTICAL_ELLIPSE_LOSS_SQUARE_EDGE,
    CircularGeometry,
    CrossSectionGeometry,
    CulvertBarrel,
    CulvertMaterial,
    EntranceLossCoefficient,
    EntranceLossSelectionBasis,
    FilletedRectangularGeometry,
    HorizontalEllipseGeometry,
    Hy8ConcreteOvalGeometry,
    InletCoefficients,
    InletSelectionBasis,
    InvalidInputError,
    RectangularGeometry,
    SolverConfiguration,
    SourceReference,
    VerticalEllipseGeometry,
    calculate_inlet_control_headwater,
    resolve_entrance_loss_coefficient,
    resolve_inlet_coefficients,
    solve_barrel_hydraulics,
)
from culvert_solver.outlet_control import PIPE_CMP_MITERED
from culvert_solver.solver.treatments import TREATMENTS

_DISCHARGE = 1.5
_TAILWATER = 101.5

_CIRCULAR = CircularGeometry(diameter=1.0)
_RECTANGULAR = RectangularGeometry(span=1.4, rise=1.0)


def _barrel(geometry: CrossSectionGeometry, material: CulvertMaterial | None) -> CulvertBarrel:
    return CulvertBarrel(
        geometry=geometry,
        length=30.0,
        inlet_invert=100.0,
        outlet_invert=99.7,
        roughness=0.013,
        material=material,
    )


@pytest.mark.parametrize(
    "geometry",
    [
        pytest.param(_CIRCULAR, id="circular"),
        pytest.param(_RECTANGULAR, id="rectangular"),
        pytest.param(FilletedRectangularGeometry(1.4, 1.0, 0.1), id="filleted_rectangular"),
        pytest.param(HorizontalEllipseGeometry(span=1.4, rise=1.0), id="horizontal_ellipse"),
        pytest.param(VerticalEllipseGeometry(span=1.0, rise=1.4), id="vertical_ellipse"),
        pytest.param(Hy8ConcreteOvalGeometry(3), id="hy8_concrete_oval"),
    ],
)
@pytest.mark.parametrize(
    "material",
    [
        pytest.param(CONCRETE, id="concrete"),
        pytest.param(CONCRETE_PIPE, id="concrete_pipe"),
        pytest.param(CONCRETE_BOX, id="concrete_box"),
        pytest.param(CORRUGATED_STEEL, id="corrugated_steel"),
        pytest.param(SMOOTH_HDPE, id="smooth_hdpe"),
        pytest.param(None, id="unspecified"),
    ],
)
def test_standard_entrance_defaults_match_standalone_and_configured_solver(
    geometry: CrossSectionGeometry,
    material: CulvertMaterial | None,
) -> None:
    """The supported defaults and their sources agree across public entry points."""
    barrel = _barrel(geometry, material)
    configuration = SolverConfiguration()
    inlet: InletCoefficients
    loss: EntranceLossCoefficient
    if isinstance(geometry, CircularGeometry) and material in (CONCRETE, CONCRETE_PIPE):
        inlet, loss = CIRCULAR_CONCRETE_SQUARE_EDGE, PIPE_LOSS_SQUARE_EDGE
    elif isinstance(geometry, CircularGeometry) and material == CORRUGATED_STEEL:
        inlet, loss = CIRCULAR_CMP_PROJECTING, PIPE_CMP_LOSS_PROJECTING
    elif isinstance(geometry, (RectangularGeometry, FilletedRectangularGeometry)) and material in (
        CONCRETE,
        CONCRETE_BOX,
    ):
        inlet, loss = BOX_CONCRETE_FLARED_WINGWALLS_30_75, BOX_LOSS_FLARED_30_75
    else:
        with pytest.raises(InvalidInputError, match=r"inlet (coefficients|treatment)"):
            calculate_inlet_control_headwater(barrel, _DISCHARGE)
        with pytest.raises(InvalidInputError, match=r"inlet (coefficients|treatment)"):
            resolve_inlet_coefficients(barrel, configuration=configuration)
        with pytest.raises(InvalidInputError, match=r"entrance(-loss coefficient| treatment)"):
            resolve_entrance_loss_coefficient(barrel, configuration=configuration)
        with pytest.raises(InvalidInputError, match=r"inlet (coefficients|treatment)"):
            solve_barrel_hydraulics(barrel, _DISCHARGE, _TAILWATER, configuration=configuration)
        return

    standalone = calculate_inlet_control_headwater(barrel, _DISCHARGE)
    explicit = calculate_inlet_control_headwater(barrel, _DISCHARGE, coefficients=inlet)
    solved = solve_barrel_hydraulics(barrel, _DISCHARGE, _TAILWATER, configuration=configuration)
    inlet_selection = resolve_inlet_coefficients(barrel, configuration=configuration)
    loss_selection = resolve_entrance_loss_coefficient(barrel, configuration=configuration)

    assert standalone == explicit
    assert solved.inlet_control_headwater_elevation == pytest.approx(standalone.headwater_elevation)
    assert solved.inlet_coefficient_selection == inlet_selection
    assert solved.entrance_loss_selection == loss_selection
    assert inlet_selection.coefficients is inlet
    assert inlet_selection.basis is InletSelectionBasis.GEOMETRY_MATERIAL_DEFAULT
    assert inlet_selection.source == inlet.reference
    assert loss_selection.ke == loss.ke
    assert loss_selection.name == loss.name
    assert loss_selection.basis is EntranceLossSelectionBasis.GEOMETRY_DEFAULT
    assert loss_selection.source == loss.reference


@pytest.mark.parametrize(
    ("geometry", "material", "inlet", "loss"),
    [
        pytest.param(
            _CIRCULAR, CORRUGATED_STEEL, CIRCULAR_CMP_PROJECTING, PIPE_CMP_LOSS_PROJECTING, id="csp_projecting"
        ),
        pytest.param(_CIRCULAR, CORRUGATED_STEEL, CIRCULAR_CMP_HEADWALL, PIPE_CMP_LOSS_HEADWALL, id="csp_headwall"),
        pytest.param(_CIRCULAR, CORRUGATED_STEEL, CIRCULAR_CMP_MITERED, PIPE_CMP_MITERED, id="csp_mitered"),
        pytest.param(
            _CIRCULAR, CONCRETE_PIPE, CIRCULAR_CONCRETE_GROOVE_END, PIPE_LOSS_SOCKET_END, id="concrete_pipe_socket"
        ),
        pytest.param(
            _RECTANGULAR, CONCRETE_BOX, BOX_CONCRETE_PARALLEL_WINGWALLS_0, BOX_LOSS_PARALLEL_0, id="box_parallel"
        ),
    ],
)
@pytest.mark.parametrize("at_solver", [False, True], ids=["barrel", "solver_argument"])
@pytest.mark.parametrize("supplies_inlet", [True, False], ids=["inlet_to_loss", "loss_to_inlet"])
def test_one_sided_standard_entrances_resolve_the_documented_pair(
    geometry: CrossSectionGeometry,
    material: CulvertMaterial,
    inlet: InletCoefficients,
    loss: EntranceLossCoefficient,
    *,
    at_solver: bool,
    supplies_inlet: bool,
) -> None:
    """The explicitly selected treatment supplies its counterpart and source."""
    barrel = _barrel(geometry, material)
    explicit_inlet = calculate_inlet_control_headwater(barrel, _DISCHARGE, coefficients=inlet)
    inlet_input = inlet if supplies_inlet else None
    loss_input = None if supplies_inlet else loss
    if at_solver:
        solved = solve_barrel_hydraulics(
            barrel,
            _DISCHARGE,
            _TAILWATER,
            inlet_coefficients=inlet_input,
            entrance_loss_coefficient=loss_input,
        )
        explicit_basis = "user_override"
    else:
        barrel = replace(barrel, inlet_coefficients=inlet_input, entrance_loss_coefficient=loss_input)
        solved = solve_barrel_hydraulics(barrel, _DISCHARGE, _TAILWATER)
        standalone = calculate_inlet_control_headwater(barrel, _DISCHARGE)
        assert standalone == explicit_inlet
        explicit_basis = "barrel_attached"

    inlet_selection = solved.inlet_coefficient_selection
    loss_selection = solved.entrance_loss_selection
    assert inlet_selection is not None
    assert loss_selection is not None
    assert inlet_selection.coefficients is inlet
    assert inlet_selection.source == inlet.reference
    assert loss_selection.ke == loss.ke
    assert loss_selection.name == loss.name
    assert loss_selection.source == loss.reference
    assert inlet_selection.basis.value == (explicit_basis if supplies_inlet else "matched_treatment")
    assert loss_selection.basis.value == ("matched_treatment" if supplies_inlet else explicit_basis)

    assert solved.inlet_control_headwater_elevation == pytest.approx(explicit_inlet.headwater_elevation)
    assert solved.full_flow_losses is not None
    velocity_head = (_DISCHARGE / geometry.area_full) ** 2 / (2 * GRAVITATIONAL_ACCELERATION)
    assert solved.full_flow_losses.entrance == pytest.approx(loss.ke * velocity_head)


@pytest.mark.parametrize("ke", [0.0, PIPE_CMP_LOSS_HEADWALL.ke])
@pytest.mark.parametrize("at_solver", [False, True], ids=["barrel", "solver_argument"])
def test_numeric_entrance_loss_remains_explicit_without_implying_an_inlet(
    ke: float,
    *,
    at_solver: bool,
) -> None:
    """Ke keeps its precedence and cannot identify an inlet treatment by value."""
    barrel = _barrel(_CIRCULAR, CORRUGATED_STEEL)
    if at_solver:
        barrel = replace(barrel, entrance_loss_coefficient=PIPE_CMP_LOSS_HEADWALL)
        source = SourceReference(
            source_id="project_entrance_loss",
            publication="Project entrance loss assessment",
            edition="Revision 1",
            locator="Table 1",
            url=None,
            applicability="Entrance loss for the assessed culvert",
        )
        solved = solve_barrel_hydraulics(
            barrel, _DISCHARGE, _TAILWATER, entrance_loss_coefficient=ke, entrance_loss_source=source
        )
        basis = EntranceLossSelectionBasis.USER_OVERRIDE
    else:
        barrel = replace(barrel, entrance_loss_coefficient=ke)
        source = None
        solved = solve_barrel_hydraulics(barrel, _DISCHARGE, _TAILWATER)
        basis = EntranceLossSelectionBasis.BARREL_ATTACHED

    inlet_selection = solved.inlet_coefficient_selection
    loss_selection = solved.entrance_loss_selection
    assert inlet_selection is not None
    assert loss_selection is not None
    assert inlet_selection.coefficients is CIRCULAR_CMP_PROJECTING
    assert inlet_selection.basis is InletSelectionBasis.GEOMETRY_MATERIAL_DEFAULT
    assert loss_selection.ke == ke
    assert loss_selection.basis is basis
    assert loss_selection.source == source


def test_numeric_solver_override_wins_over_inferred_loss() -> None:
    """An explicit zero loss takes precedence even when the inlet has a known pair."""
    barrel = replace(_barrel(_CIRCULAR, CORRUGATED_STEEL), inlet_coefficients=CIRCULAR_CMP_MITERED)

    solved = solve_barrel_hydraulics(barrel, _DISCHARGE, _TAILWATER, entrance_loss_coefficient=0.0)

    assert solved.inlet_coefficient_selection is not None
    assert solved.inlet_coefficient_selection.coefficients is CIRCULAR_CMP_MITERED
    assert solved.entrance_loss_selection is not None
    assert solved.entrance_loss_selection.ke == 0.0
    assert solved.entrance_loss_selection.basis is EntranceLossSelectionBasis.USER_OVERRIDE
    assert solved.full_flow_losses is not None
    assert solved.full_flow_losses.entrance == 0.0


@pytest.mark.parametrize("from_inlet", [True, False])
def test_project_configuration_completes_a_standard_pair(*, from_inlet: bool) -> None:
    config = (
        SolverConfiguration(default_circular_cmp_inlet=CIRCULAR_CMP_HEADWALL)
        if from_inlet
        else SolverConfiguration(default_circular_cmp_loss=PIPE_CMP_LOSS_HEADWALL)
    )
    assert config.default_circular_cmp_inlet is CIRCULAR_CMP_HEADWALL
    assert config.default_circular_cmp_loss is PIPE_CMP_LOSS_HEADWALL
    barrel = _barrel(_CIRCULAR, CORRUGATED_STEEL)
    resolved = solve_barrel_hydraulics(barrel, _DISCHARGE, _TAILWATER, configuration=config)
    assert resolved.inlet_coefficient_selection == resolve_inlet_coefficients(barrel, configuration=config)
    assert resolved.entrance_loss_selection == resolve_entrance_loss_coefficient(barrel, configuration=config)
    assert resolved.entrance_loss_selection is not None
    assert resolved.inlet_coefficient_selection is not None
    assert resolved.entrance_loss_selection.used_default
    assert resolved.inlet_coefficient_selection.used_default
    assert not resolved.warnings


def test_conflicting_records_are_retained_and_only_effective_records_are_checked() -> None:
    barrel = replace(
        _barrel(_CIRCULAR, CORRUGATED_STEEL),
        inlet_coefficients=CIRCULAR_CMP_HEADWALL,
        entrance_loss_coefficient=PIPE_CMP_LOSS_PROJECTING,
    )
    standalone = calculate_inlet_control_headwater(barrel, _DISCHARGE)
    solved = solve_barrel_hydraulics(barrel, _DISCHARGE, _TAILWATER)
    assert solved.inlet_coefficient_selection is not None
    assert solved.inlet_coefficient_selection.coefficients is CIRCULAR_CMP_HEADWALL
    assert solved.entrance_loss_selection is not None
    assert solved.entrance_loss_selection.ke == PIPE_CMP_LOSS_PROJECTING.ke
    assert tuple(w.code.value for w in standalone.warnings) == ("entrance_treatment_conflict",)
    assert solved.warnings == standalone.warnings
    assert solved.status.value == "valid_with_advisory"
    for loss in (PIPE_CMP_LOSS_HEADWALL, 0.0):
        corrected = solve_barrel_hydraulics(barrel, _DISCHARGE, _TAILWATER, entrance_loss_coefficient=loss)
        assert not corrected.warnings


def test_configured_mismatch_preserves_both_fields_with_advisory() -> None:
    config = replace(SolverConfiguration(), default_circular_cmp_inlet=CIRCULAR_CMP_HEADWALL)
    result = solve_barrel_hydraulics(_barrel(_CIRCULAR, CORRUGATED_STEEL), _DISCHARGE, _TAILWATER, configuration=config)
    assert config.default_circular_cmp_loss is PIPE_CMP_LOSS_PROJECTING
    assert tuple(w.code.value for w in result.warnings) == ("entrance_treatment_conflict",)


@pytest.mark.parametrize("inlet", [CIRCULAR_CMP_HEADWALL, CIRCULAR_CONCRETE_SQUARE_EDGE])
def test_incompatible_material_is_reported_without_inferring_another_wrong_record(inlet: InletCoefficients) -> None:
    barrel = _barrel(_CIRCULAR, CONCRETE_PIPE)
    result = solve_barrel_hydraulics(
        barrel,
        _DISCHARGE,
        _TAILWATER,
        inlet_coefficients=inlet,
        entrance_loss_coefficient=PIPE_CMP_LOSS_HEADWALL if inlet is CIRCULAR_CONCRETE_SQUARE_EDGE else None,
    )
    assert len(result.warnings) == 1
    assert result.warnings[0].code.value == "entrance_treatment_conflict"
    assert "material" in result.warnings[0].message
    assert result.entrance_loss_selection is not None
    if inlet is CIRCULAR_CMP_HEADWALL:
        assert result.entrance_loss_selection.name == PIPE_LOSS_SQUARE_EDGE.name


def test_project_coefficients_do_not_trigger_name_or_chart_matching() -> None:
    barrel = _barrel(_CIRCULAR, CORRUGATED_STEEL)
    custom_inlet = replace(CIRCULAR_CMP_HEADWALL, k=0.01)
    custom_loss = replace(PIPE_CMP_LOSS_HEADWALL, name="Project Ke")
    assert resolve_inlet_coefficients(replace(barrel, entrance_loss_coefficient=custom_loss)).used_default
    assert resolve_entrance_loss_coefficient(replace(barrel, inlet_coefficients=custom_inlet)).used_default


def test_catalogue_pairs_have_unique_records_and_matching_shapes() -> None:
    assert len({p.inlet for p in TREATMENTS}) == len({p.loss for p in TREATMENTS}) == len(TREATMENTS)
    assert all(p.inlet.shape is p.loss.shape for p in TREATMENTS)


@pytest.mark.parametrize(
    ("geometry", "square", "groove", "loss"),
    [
        (
            HorizontalEllipseGeometry(2, 1),
            HORIZONTAL_ELLIPSE_CONCRETE_SQUARE_EDGE,
            HORIZONTAL_ELLIPSE_CONCRETE_GROOVE_END,
            HORIZONTAL_ELLIPSE_LOSS_SQUARE_EDGE,
        ),
        (
            Hy8ConcreteOvalGeometry(3),
            HORIZONTAL_ELLIPSE_CONCRETE_SQUARE_EDGE,
            HORIZONTAL_ELLIPSE_CONCRETE_GROOVE_END,
            HORIZONTAL_ELLIPSE_LOSS_SQUARE_EDGE,
        ),
        (
            VerticalEllipseGeometry(1, 2),
            VERTICAL_ELLIPSE_CONCRETE_SQUARE_EDGE,
            VERTICAL_ELLIPSE_CONCRETE_GROOVE_END,
            VERTICAL_ELLIPSE_LOSS_SQUARE_EDGE,
        ),
    ],
)
def test_ellipse_pairs_are_checked_but_never_inferred(
    geometry: CrossSectionGeometry, square: InletCoefficients, groove: InletCoefficients, loss: EntranceLossCoefficient
) -> None:
    barrel = replace(_barrel(geometry, CONCRETE_PIPE), entrance_loss_coefficient=loss)
    with pytest.raises(InvalidInputError, match="Elliptical inlet"):
        calculate_inlet_control_headwater(barrel, 0.5)
    with pytest.raises(InvalidInputError, match="Elliptical entrance"):
        resolve_entrance_loss_coefficient(replace(barrel, entrance_loss_coefficient=None, inlet_coefficients=square))
    assert not calculate_inlet_control_headwater(barrel, 0.5, coefficients=square).warnings
    result = calculate_inlet_control_headwater(barrel, 0.5, coefficients=groove)
    assert tuple(w.code.value for w in result.warnings) == ("entrance_treatment_conflict",)
