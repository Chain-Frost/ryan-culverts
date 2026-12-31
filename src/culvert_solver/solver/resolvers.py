"""Provenance-bearing resolvers for inlet and entrance-loss coefficients.

Each resolver follows the same design as ``resolve_manning_roughness`` in
``models.materials``: the resolved value is wrapped in a frozen result that
records *how* it was selected (user override, barrel-attached, or library
default), which source reference applies, and the concrete value.

The precedence is:

1. An explicit user value passed to the resolver.
2. A value already attached to the ``CulvertBarrel``.
3. A matched standard companion treatment, when available.
4. A library default inferred from barrel geometry and material.
5. An explicit error when no applicable default exists.
"""

import math
from dataclasses import dataclass

from .._validation import finite
from ..exceptions import InvalidInputError
from ..geometry.family import geometry_family
from ..geometry.pipe_arch import PipeArchGeometry
from ..inlet_control.coefficients import InletCoefficients
from ..models.barrel import CulvertBarrel
from ..models.enums import EntranceLossSelectionBasis, GeometryShape, InletSelectionBasis
from ..models.materials import (
    CONCRETE,
    CONCRETE_BOX,
    CONCRETE_PIPE,
    CORRUGATED_STEEL,
)
from ..outlet_control.losses import (
    EntranceLossCoefficient,
    validate_entrance_loss_shape,
)
from ..references.models import SourceReference
from .config import DEFAULT_SOLVER_CONFIGURATION, SolverConfiguration
from .treatments import Treatment, treatment_for

# ---------------------------------------------------------------------------
# Inlet-control coefficient selection
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class InletCoefficientSelection:
    """Resolved inlet-control coefficient set with its selection basis and source."""

    coefficients: InletCoefficients
    basis: InletSelectionBasis
    source: SourceReference

    @property
    def used_default(self) -> bool:
        """Return whether the value came from a geometry/material library default."""
        return self.basis is InletSelectionBasis.GEOMETRY_MATERIAL_DEFAULT


def _validate_inlet_shape(barrel: CulvertBarrel, coefficients: InletCoefficients) -> None:
    """Reject inlet coefficients for a different geometry family."""
    barrel_shape = geometry_family(barrel.geometry)
    if coefficients.shape not in (GeometryShape.ANY, barrel_shape):
        msg = (
            f"Inlet coefficients for {coefficients.shape.value!r} geometry cannot be used "
            f"with {barrel_shape.value!r} geometry."
        )
        raise InvalidInputError(msg)
    if coefficients.concrete_pipe_only and barrel.material not in (CONCRETE, CONCRETE_PIPE):
        msg = "Concrete ellipse inlet coefficients require a concrete pipe material."
        raise InvalidInputError(msg)
    if coefficients.applicable_materials and barrel.material not in coefficients.applicable_materials:
        materials = ", ".join(material.name for material in coefficients.applicable_materials)
        msg = f"Inlet coefficients require an applicable barrel material: {materials}."
        raise InvalidInputError(msg)
    geometry = barrel.geometry
    required_radius = coefficients.required_corner_radius
    if required_radius is not None and (
        not isinstance(geometry, PipeArchGeometry)
        or not math.isclose(geometry.corner_radius, required_radius, rel_tol=0.0, abs_tol=0.0005)
    ):
        msg = f"Inlet coefficients require a pipe arch with nominal corner radius {required_radius:g} m."
        raise InvalidInputError(msg)
    if coefficients.span_to_rise_range is not None:
        minimum, maximum = coefficients.span_to_rise_range
        ratio = geometry.span / geometry.rise
        if ratio <= minimum or (maximum is not None and ratio > maximum):
            msg = f"Inlet coefficients for {coefficients.name!r} do not apply to span-to-rise ratio {ratio:g}."
            raise InvalidInputError(msg)


def _defaults(
    barrel: CulvertBarrel, config: SolverConfiguration, *, for_inlet: bool
) -> tuple[InletCoefficients, EntranceLossCoefficient]:
    """Select both project defaults from one geometry/material classification."""
    shape = geometry_family(barrel.geometry)
    if shape is GeometryShape.CIRCULAR:
        if barrel.material == CORRUGATED_STEEL:
            return config.default_circular_cmp_inlet, config.default_circular_cmp_loss
        if barrel.material in (CONCRETE, CONCRETE_PIPE):
            return config.default_circular_concrete_inlet, config.default_circular_concrete_loss
    if shape is GeometryShape.RECTANGULAR and barrel.material in (CONCRETE, CONCRETE_BOX):
        return config.default_rectangular_inlet, config.default_rectangular_loss

    field = "inlet_coefficients" if for_inlet else "entrance_loss_coefficient"
    if shape in (GeometryShape.HORIZONTAL_ELLIPSE, GeometryShape.VERTICAL_ELLIPSE):
        treatment = "inlet" if for_inlet else "entrance"
        msg = f"Elliptical {treatment} treatment is ambiguous from geometry and material alone; provide {field} explicitly."
    else:
        missing = "inlet coefficients exist" if for_inlet else "entrance-loss coefficient exists"
        msg = f"No default {missing} for this geometry and material; provide {field} explicitly."
    raise InvalidInputError(msg)


def _matched_treatment(
    barrel: CulvertBarrel, companion: InletCoefficients | EntranceLossCoefficient | float | None
) -> Treatment | None:
    """Require compatible material and geometry before inferring a companion."""
    pair = treatment_for(companion)
    if pair is None or barrel.material not in pair.materials or pair.inlet.shape != geometry_family(barrel.geometry):
        return None
    return pair


def resolve_inlet_coefficients(
    barrel: CulvertBarrel,
    *,
    override: InletCoefficients | None = None,
    entrance_loss_override: EntranceLossCoefficient | float | None = None,
    configuration: SolverConfiguration | None = None,
) -> InletCoefficientSelection:
    """Resolve inlet-control coefficients using override > barrel > matched treatment > default.

    Parameters
    ----------
    barrel : CulvertBarrel
        Culvert barrel domain model.
    override : InletCoefficients | None, optional
        Explicit user-supplied coefficient set. Subject to shape and material checks.
    entrance_loss_override : EntranceLossCoefficient or float, optional
        Companion loss override. Only a matching standard record can identify an inlet.
    configuration : SolverConfiguration | None, optional
        Project configuration supplying defaults. Uses library defaults if None.

    Returns
    -------
    InletCoefficientSelection
        Resolved coefficients with selection basis and source provenance.

    Raises
    ------
    InvalidInputError
        The requested treatment is incompatible or no applicable default exists.

    References
    ----------
    FHWA HDS-5 (2012), Tables A.1 and A.2 for conventional and elliptical inlets.
    """
    if override is not None:
        selected = override
        basis = InletSelectionBasis.USER_OVERRIDE
    elif barrel.inlet_coefficients is not None:
        selected = barrel.inlet_coefficients
        basis = InletSelectionBasis.BARREL_ATTACHED
    else:
        loss = entrance_loss_override if entrance_loss_override is not None else barrel.entrance_loss_coefficient
        pair = _matched_treatment(barrel, loss)
        if pair is not None:
            selected = pair.inlet
            basis = InletSelectionBasis.MATCHED_TREATMENT
        else:
            selected, _ = _defaults(barrel, configuration or DEFAULT_SOLVER_CONFIGURATION, for_inlet=True)
            basis = InletSelectionBasis.GEOMETRY_MATERIAL_DEFAULT
    _validate_inlet_shape(barrel, selected)
    return InletCoefficientSelection(selected, basis, selected.reference)


# ---------------------------------------------------------------------------
# Entrance-loss coefficient selection
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class EntranceLossSelection:
    """Resolved entrance-loss coefficient with its selection basis and source."""

    ke: float
    name: str
    basis: EntranceLossSelectionBasis
    source: SourceReference | None
    shape: GeometryShape

    def __post_init__(self) -> None:
        ke_val: float = finite(self.ke, "ke")
        if ke_val < 0:
            msg = "ke must be nonnegative."
            raise InvalidInputError(msg)
        if not self.name.strip():
            msg = "name must be nonempty text."
            raise InvalidInputError(msg)
        if self.basis is EntranceLossSelectionBasis.GEOMETRY_DEFAULT and self.source is None:
            msg = "A geometry default must identify its source."
            raise InvalidInputError(msg)
        object.__setattr__(self, "ke", ke_val)

    @property
    def used_default(self) -> bool:
        """Return whether the value came from a geometry/material library default."""
        return self.basis is EntranceLossSelectionBasis.GEOMETRY_DEFAULT


def resolve_entrance_loss_coefficient(
    barrel: CulvertBarrel,
    *,
    override: float | EntranceLossCoefficient | None = None,
    override_source: SourceReference | None = None,
    inlet_override: InletCoefficients | None = None,
    configuration: SolverConfiguration | None = None,
) -> EntranceLossSelection:
    """Resolve entrance-loss coefficient using override > barrel > matched treatment > default.

    Parameters
    ----------
    barrel : CulvertBarrel
        Culvert barrel domain model.
    override : float | EntranceLossCoefficient | None, optional
        Explicit user-supplied Ke value or typed coefficient. Ke is dimensionless and nonnegative.
    override_source : SourceReference | None, optional
        Source provenance for a numeric override. Only valid with a numeric override.
    inlet_override : InletCoefficients, optional
        Companion inlet override. Only a matching standard record can identify a loss.
    configuration : SolverConfiguration | None, optional
        Project configuration supplying defaults. Uses library defaults if None.

    Returns
    -------
    EntranceLossSelection
        Resolved Ke with selection basis and source provenance.

    Raises
    ------
    InvalidInputError
        The factor or its source is invalid, the treatment is incompatible or
        no applicable default exists.

    References
    ----------
    FHWA HDS-5 (2012), Table C.2 for entrance losses.
    """
    selection, _ = resolve_loss_record(barrel, override, override_source, inlet_override, configuration)
    return selection


def resolve_loss_record(
    barrel: CulvertBarrel,
    override: float | EntranceLossCoefficient | None,
    override_source: SourceReference | None,
    inlet_override: InletCoefficients | None,
    configuration: SolverConfiguration | None,
) -> tuple[EntranceLossSelection, EntranceLossCoefficient | None]:
    """Keep the typed record for treatment checks without changing inventory parameter keys."""
    if override_source is not None:
        if override is None:
            msg = "override_source requires an override value."
            raise InvalidInputError(msg)
        if isinstance(override, EntranceLossCoefficient):
            msg = "override_source is not used when override is an EntranceLossCoefficient (it carries its own reference)."
            raise InvalidInputError(msg)

    if override is not None:
        selected = override
        basis = EntranceLossSelectionBasis.USER_OVERRIDE
    elif barrel.entrance_loss_coefficient is not None:
        selected = barrel.entrance_loss_coefficient
        basis = EntranceLossSelectionBasis.BARREL_ATTACHED
    else:
        pair = _matched_treatment(barrel, inlet_override if inlet_override is not None else barrel.inlet_coefficients)
        if pair is not None:
            selected = pair.loss
            basis = EntranceLossSelectionBasis.MATCHED_TREATMENT
        else:
            _, selected = _defaults(barrel, configuration or DEFAULT_SOLVER_CONFIGURATION, for_inlet=False)
            basis = EntranceLossSelectionBasis.GEOMETRY_DEFAULT

    if isinstance(selected, EntranceLossCoefficient):
        validate_entrance_loss_shape(barrel, selected)
        return EntranceLossSelection(selected.ke, selected.name, basis, selected.reference, selected.shape), selected
    ke = finite(selected, "override" if override is not None else "entrance_loss_coefficient")
    if ke < 0:
        msg = "entrance_loss_coefficient must be nonnegative."
        raise InvalidInputError(msg)
    name = "User-specified Ke" if override is not None else "Barrel-attached Ke"
    return EntranceLossSelection(ke, name, basis, override_source, GeometryShape.ANY), None
