"""Entrance, friction, and exit loss definitions and calculations for outlet control."""

from dataclasses import dataclass

from .._validation import finite
from ..exceptions import InvalidInputError
from ..geometry.family import geometry_family
from ..hydraulics.primitives import friction_head_loss, minor_head_loss
from ..models.barrel import CulvertBarrel
from ..models.enums import ExitLossSelectionBasis, GeometryShape
from ..models.materials import CONCRETE, CONCRETE_PIPE, CORRUGATED_STEEL, CulvertMaterial
from ..references.models import SourceReference

_HDS5_TABLE_C2_REF = SourceReference(
    source_id="FHWA-HDS5-2012-TABLE-C2",
    publication="Hydraulic Design of Highway Culverts",
    edition="Third Edition, April 2012",
    locator="Appendix C, Table C.2: Entrance Loss Coefficients (also Table 3.2)",
    url="https://www.fhwa.dot.gov/engineering/hydraulics/pubs/12026/hif12026.pdf",
    applicability="Entrance loss coefficient Ke for pipe and box culverts in outlet control.",
    notes="Adopted from FHWA / Bureau of Public Roads design guidance.",
)

_HDS5_SECTION_314_EXIT_REF = SourceReference(
    source_id="FHWA-HDS5-2012-EQ-3.4C",
    publication="Hydraulic Design of Highway Culverts",
    edition="Third Edition, April 2012",
    locator="Section 3.1.4, Equation 3.4c: Exit Loss",
    url="https://www.fhwa.dot.gov/engineering/hydraulics/pubs/12026/hif12026.pdf",
    applicability=("Exit loss ho = 1.0 * V^2 / (2*g) for culverts discharging into a reservoir or pool."),
    notes="Exit loss coefficient Ko = 1.0 for sudden deceleration to zero receiving velocity.",
)

STANDARD_EXIT_LOSS_COEFFICIENT: float = 1.0


@dataclass(frozen=True, slots=True)
class EntranceLossCoefficient:
    """Entrance loss factor for outlet control.

    Parameters
    ----------
    name : str
        Physical entrance treatment.
    ke : float
        Nonnegative dimensionless multiplier of barrel velocity head.
    shape : GeometryShape, optional
        Applicable cross-section family.
    reference : SourceReference, optional
        Published row or project evidence supporting the value.
    concrete_pipe_only : bool, optional
        Restrict use to concrete pipe materials when the source requires it.

    applicable_materials : tuple[CulvertMaterial, ...], optional
        Restrict use to these barrel materials when the source requires it.

    References
    ----------
    FHWA HDS-5 (2012), Table C.2.
    """

    name: str
    ke: float
    shape: GeometryShape = GeometryShape.ANY
    reference: SourceReference = _HDS5_TABLE_C2_REF
    concrete_pipe_only: bool = False
    applicable_materials: tuple[CulvertMaterial, ...] = ()

    def __post_init__(self) -> None:
        if not self.name.strip():
            msg = "name must be nonempty text."
            raise InvalidInputError(msg)
        ke_val: float = finite(self.ke, "ke")
        if ke_val < 0:
            msg = "ke must be nonnegative."
            raise InvalidInputError(msg)
        try:
            shape_val = GeometryShape(self.shape)
        except (TypeError, ValueError) as exc:
            msg = "shape must be a recognized GeometryShape value."
            raise InvalidInputError(msg) from exc
        object.__setattr__(self, "ke", ke_val)
        object.__setattr__(self, "shape", shape_val)


@dataclass(frozen=True, slots=True)
class ExitLossSelection:
    """Resolved exit-loss coefficient with selection basis and source provenance."""

    ko: float
    name: str
    basis: ExitLossSelectionBasis
    source: SourceReference | None

    def __post_init__(self) -> None:
        ko_val = finite(self.ko, "ko")
        if ko_val < 0:
            msg = "ko must be nonnegative."
            raise InvalidInputError(msg)
        if not self.name.strip():
            msg = "name must be nonempty text."
            raise InvalidInputError(msg)
        if self.basis is ExitLossSelectionBasis.HDS5_STANDARD and self.source is None:
            msg = "The HDS-5 standard exit loss must identify its source."
            raise InvalidInputError(msg)
        object.__setattr__(self, "ko", ko_val)

    @property
    def used_default(self) -> bool:
        """Return whether the HDS-5 reservoir/pool assumption supplied the value."""
        return self.basis is ExitLossSelectionBasis.HDS5_STANDARD


STANDARD_EXIT_LOSS_SELECTION = ExitLossSelection(
    ko=STANDARD_EXIT_LOSS_COEFFICIENT,
    name="HDS-5 reservoir or pool exit loss",
    basis=ExitLossSelectionBasis.HDS5_STANDARD,
    source=_HDS5_SECTION_314_EXIT_REF,
)


def resolve_exit_loss_coefficient(override: float | None = None) -> ExitLossSelection:
    """Select the outlet velocity-head loss factor.

    Parameters
    ----------
    override : float, optional
        Nonnegative dimensionless Ko. Omit only when the reservoir or pool
        assumption of negligible receiving velocity is appropriate.

    Returns
    -------
    ExitLossSelection
        Adopted factor, selection basis and default source where applicable.

    Raises
    ------
    InvalidInputError
        The override is negative or nonfinite.

    References
    ----------
    FHWA HDS-5 (2012), equation 3.4c, Ko = 1.
    """
    if override is None:
        return STANDARD_EXIT_LOSS_SELECTION
    ko: float = finite(override, "exit_loss_coefficient")
    if ko < 0:
        msg = "exit_loss_coefficient must be nonnegative."
        raise InvalidInputError(msg)
    return ExitLossSelection(
        ko=ko,
        name="User-specified Ko",
        basis=ExitLossSelectionBasis.USER_OVERRIDE,
        source=None,
    )


def validate_entrance_loss_shape(barrel: CulvertBarrel, coefficient: EntranceLossCoefficient) -> None:
    """Reject an entrance-loss coefficient for a different geometry family."""
    barrel_shape = geometry_family(barrel.geometry)
    if coefficient.shape not in (GeometryShape.ANY, barrel_shape):
        msg = (
            f"Entrance-loss coefficient for {coefficient.shape.value!r} geometry cannot be "
            f"used with {barrel_shape.value!r} geometry."
        )
        raise InvalidInputError(msg)
    if coefficient.concrete_pipe_only and barrel.material not in (CONCRETE, CONCRETE_PIPE):
        msg = "Concrete ellipse entrance-loss coefficients require a concrete pipe material."
        raise InvalidInputError(msg)
    if coefficient.applicable_materials and barrel.material not in coefficient.applicable_materials:
        materials = ", ".join(material.name for material in coefficient.applicable_materials)
        msg = f"Entrance-loss coefficient requires an applicable barrel material: {materials}."
        raise InvalidInputError(msg)


# Circular concrete pipe entrance loss coefficients (HDS-5 Table C.2)
PIPE_CONCRETE_SQUARE_EDGE = EntranceLossCoefficient(
    name="Pipe, Concrete: Headwall or headwall and wingwalls, square-edge",
    ke=0.5,
    shape=GeometryShape.CIRCULAR,
)
PIPE_CONCRETE_SOCKET_END = EntranceLossCoefficient(
    name="Pipe, Concrete: Headwall or headwall and wingwalls, socket end (groove-end)",
    ke=0.2,
    shape=GeometryShape.CIRCULAR,
)
PIPE_CONCRETE_ROUNDED = EntranceLossCoefficient(
    name="Pipe, Concrete: Headwall or headwall and wingwalls, rounded (radius = 1/12 D)",
    ke=0.2,
    shape=GeometryShape.CIRCULAR,
)
PIPE_CONCRETE_PROJECTING_SQUARE = EntranceLossCoefficient(
    name="Pipe, Concrete: Projecting from fill, square cut end",
    ke=0.5,
    shape=GeometryShape.CIRCULAR,
)
PIPE_CONCRETE_PROJECTING_SOCKET = EntranceLossCoefficient(
    name="Pipe, Concrete: Projecting from fill, socket end",
    ke=0.2,
    shape=GeometryShape.CIRCULAR,
)
PIPE_CONCRETE_MITERED = EntranceLossCoefficient(
    name="Pipe, Concrete: Mitered to conform to fill slope",
    ke=0.7,
    shape=GeometryShape.CIRCULAR,
)
PIPE_CONCRETE_BEVELED = EntranceLossCoefficient(
    name="Pipe, Concrete: Beveled edges, 33.7 deg or 45 deg bevels",
    ke=0.2,
    shape=GeometryShape.CIRCULAR,
)

# Circular corrugated metal pipe entrance loss coefficients (HDS-5 Table C.2)
PIPE_CMP_PROJECTING = EntranceLossCoefficient(
    name="Pipe, CMP: Projecting from fill (no headwall)",
    ke=0.9,
    shape=GeometryShape.CIRCULAR,
)
PIPE_CMP_HEADWALL = EntranceLossCoefficient(
    name="Pipe, CMP: Headwall or headwall and wingwalls square-edge",
    ke=0.5,
    shape=GeometryShape.CIRCULAR,
)
PIPE_CMP_MITERED = EntranceLossCoefficient(
    name="Pipe, CMP: Mitered to conform to fill slope",
    ke=0.7,
    shape=GeometryShape.CIRCULAR,
)
PIPE_CMP_END_SECTION = EntranceLossCoefficient(
    name="Pipe, CMP: End-section conforming to fill slope",
    ke=0.5,
    shape=GeometryShape.CIRCULAR,
)
PIPE_CMP_BEVELED = EntranceLossCoefficient(
    name="Pipe, CMP: Beveled edges, 33.7 deg or 45 deg bevels",
    ke=0.2,
    shape=GeometryShape.CIRCULAR,
)

_HDS5_PIPE_ARCH_ENTRANCE_LOSS_REF = SourceReference(
    source_id="FHWA-HDS5-2012-TABLE-C2-PIPE-ARCH",
    publication="Hydraulic Design of Highway Culverts",
    edition="Third Edition, April 2012",
    locator="Appendix C, Table C.2 (printed page C.6; PDF page 216), corrugated metal pipe or pipe-arch",
    url="https://www.fhwa.dot.gov/engineering/hydraulics/pubs/12026/hif12026.pdf#page=216",
    applicability="Entrance loss for the named corrugated metal pipe-arch treatment in outlet control.",
    notes="The fill-conforming end-section value is based on limited hydraulic tests.",
)

HDS5_PIPE_ARCH_ENTRANCE_LOSSES: tuple[EntranceLossCoefficient, ...] = tuple(
    EntranceLossCoefficient(
        name=f"Corrugated metal pipe-arch, {name}",
        ke=ke,
        shape=GeometryShape.PIPE_ARCH,
        reference=_HDS5_PIPE_ARCH_ENTRANCE_LOSS_REF,
        applicable_materials=(CORRUGATED_STEEL,),
    )
    for name, ke in (
        ("projecting from fill without a headwall", 0.9),
        ("square-edge headwall with or without wingwalls", 0.5),
        ("mitered to conform to fill slope, paved or unpaved", 0.7),
        ("end section conforming to fill slope", 0.5),
        ("33.7° or 45° beveled edges", 0.2),
        ("side-tapered or slope-tapered inlet", 0.2),
    )
)


# HDS-5 Table C.2 groups these values under concrete pipe, not a circular-only shape.
HORIZONTAL_ELLIPSE_CONCRETE_SQUARE_EDGE = EntranceLossCoefficient(
    name="Horizontal ellipse, concrete pipe: Headwall square-edge",
    ke=0.5,
    shape=GeometryShape.HORIZONTAL_ELLIPSE,
    concrete_pipe_only=True,
)
VERTICAL_ELLIPSE_CONCRETE_SQUARE_EDGE = EntranceLossCoefficient(
    name="Vertical ellipse, concrete pipe: Headwall square-edge",
    ke=0.5,
    shape=GeometryShape.VERTICAL_ELLIPSE,
    concrete_pipe_only=True,
)

# Reinforced concrete box culvert entrance loss coefficients (HDS-5 Table C.2)
BOX_CONCRETE_FLARED_WINGWALLS_30_75 = EntranceLossCoefficient(
    name="Box, RC: Wingwalls at 30 deg to 75 deg to barrel, square top edge",
    ke=0.4,
    shape=GeometryShape.RECTANGULAR,
)
BOX_CONCRETE_FLARED_WINGWALLS_ROUNDED = EntranceLossCoefficient(
    name="Box, RC: Wingwalls at 30 deg to 75 deg to barrel, crown edge rounded to radius = 1/12 D",
    ke=0.2,
    shape=GeometryShape.RECTANGULAR,
)
BOX_CONCRETE_PARALLEL_WINGWALLS_0 = EntranceLossCoefficient(
    name="Box, RC: Wingwalls parallel (extension of sides), square top edge",
    ke=0.7,
    shape=GeometryShape.RECTANGULAR,
)
BOX_CONCRETE_WINGWALLS_10_25 = EntranceLossCoefficient(
    name="Box, RC: Wingwalls at 10 deg to 25 deg to barrel, square top edge",
    ke=0.5,
    shape=GeometryShape.RECTANGULAR,
)
BOX_CONCRETE_HEADWALL_SQUARE = EntranceLossCoefficient(
    name="Box, RC: Headwall parallel to embankment (no wingwalls), square edges on 3 sides",
    ke=0.5,
    shape=GeometryShape.RECTANGULAR,
)
BOX_CONCRETE_HEADWALL_ROUNDED = EntranceLossCoefficient(
    name="Box, RC: Headwall parallel to embankment (no wingwalls), rounded edges (radius = 1/12 D)",
    ke=0.2,
    shape=GeometryShape.RECTANGULAR,
)


def calculate_entrance_loss(velocity_head: float, ke: float) -> float:
    """Calculate entrance loss from the barrel velocity head.

    Parameters
    ----------
    velocity_head : float
        Nonnegative V²/(2g) at the entrance (m).
    ke : float
        Nonnegative dimensionless entrance factor.

    Returns
    -------
    float
        Head loss (m) equal to the factor times the velocity head.

    Raises
    ------
    InvalidInputError
        Either input is negative or nonfinite.

    References
    ----------
    FHWA HDS-5 (2012), equation 3.4a and Table C.2.
    """
    return minor_head_loss(ke, velocity_head)


def calculate_friction_loss(length: float, friction_slope: float) -> float:
    """Calculate friction loss along a uniform reach.

    Parameters
    ----------
    length : float
        Nonnegative reach length L (m).
    friction_slope : float
        Nonnegative energy gradient Sf (m/m).

    Returns
    -------
    float
        Friction head loss L times Sf (m).

    Raises
    ------
    InvalidInputError
        Either input is negative or nonfinite.

    References
    ----------
    FHWA HDS-5 (2012), equation 3.4b, using the direct SI friction slope.
    """
    return friction_head_loss(length, friction_slope)


def calculate_exit_loss(
    velocity_head: float,
    ko: float = STANDARD_EXIT_LOSS_COEFFICIENT,
) -> float:
    """Calculate exit loss from the barrel velocity head.

    Parameters
    ----------
    velocity_head : float
        Nonnegative V²/(2g) at the exit (m).
    ko : float, optional
        Nonnegative dimensionless exit factor. The default assumes a reservoir or pool.

    Returns
    -------
    float
        Head loss (m) equal to the factor times the velocity head.

    Raises
    ------
    InvalidInputError
        Either input is negative or nonfinite.

    References
    ----------
    FHWA HDS-5 (2012), equation 3.4c.
    """
    return minor_head_loss(ko, velocity_head)


def calculate_total_head_loss(
    entrance_loss: float,
    friction_loss: float,
    exit_loss: float,
) -> float:
    """Sum the three outlet-control loss components.

    Parameters
    ----------
    entrance_loss : float
        Nonnegative entrance head loss (m).
    friction_loss : float
        Nonnegative barrel friction head loss (m).
    exit_loss : float
        Nonnegative exit head loss (m).

    Returns
    -------
    float
        Total energy loss (m) across the system.

    Raises
    ------
    InvalidInputError
        Any component is negative or nonfinite.
    """
    he: float = finite(entrance_loss, "entrance_loss")
    if he < 0:
        msg = "entrance_loss must be nonnegative."
        raise InvalidInputError(msg)
    hf: float = finite(friction_loss, "friction_loss")
    if hf < 0:
        msg = "friction_loss must be nonnegative."
        raise InvalidInputError(msg)
    ho: float = finite(exit_loss, "exit_loss")
    if ho < 0:
        msg = "exit_loss must be nonnegative."
        raise InvalidInputError(msg)
    return he + hf + ho
