"""Physical entrance correspondences between HDS-5 Tables A.1 and C.2."""

from dataclasses import dataclass

from ..inlet_control import coefficients as inlet
from ..models.enums import HydraulicWarningCode
from ..models.materials import CONCRETE, CONCRETE_BOX, CONCRETE_PIPE, CORRUGATED_STEEL, CulvertMaterial
from ..models.results import HydraulicWarning
from ..outlet_control import losses as loss


@dataclass(frozen=True, slots=True)
class Treatment:
    """Two catalogue records describing the same physical entrance."""

    inlet: inlet.InletCoefficients
    loss: loss.EntranceLossCoefficient
    materials: tuple[CulvertMaterial, ...]


_PIPE = (CONCRETE, CONCRETE_PIPE)
_BOX = (CONCRETE, CONCRETE_BOX)
_STEEL = (CORRUGATED_STEEL,)

SQUARE_EDGE = Treatment(inlet.CIRCULAR_CONCRETE_SQUARE_EDGE, loss.PIPE_CONCRETE_SQUARE_EDGE, _PIPE)
PROJECTING = Treatment(inlet.CIRCULAR_CMP_PROJECTING, loss.PIPE_CMP_PROJECTING, _STEEL)
FLARED = Treatment(inlet.BOX_CONCRETE_FLARED_WINGWALLS_30_75, loss.BOX_CONCRETE_FLARED_WINGWALLS_30_75, _BOX)

# Match complete records, never a name, chart number or numeric Ke alone.
TREATMENTS = (
    SQUARE_EDGE,
    PROJECTING,
    FLARED,
    Treatment(inlet.CIRCULAR_CONCRETE_GROOVE_END, loss.PIPE_CONCRETE_SOCKET_END, _PIPE),
    Treatment(inlet.CIRCULAR_CMP_HEADWALL, loss.PIPE_CMP_HEADWALL, _STEEL),
    Treatment(inlet.CIRCULAR_CMP_MITERED, loss.PIPE_CMP_MITERED, _STEEL),
    Treatment(inlet.BOX_CONCRETE_PARALLEL_WINGWALLS_0, loss.BOX_CONCRETE_PARALLEL_WINGWALLS_0, _BOX),
)


# Ellipse records must be explicitly selected on both sides, including HY-8 ovals.
_EXPLICIT_PAIRS = (
    Treatment(inlet.HORIZONTAL_ELLIPSE_CONCRETE_SQUARE_EDGE, loss.HORIZONTAL_ELLIPSE_CONCRETE_SQUARE_EDGE, _PIPE),
    Treatment(inlet.VERTICAL_ELLIPSE_CONCRETE_SQUARE_EDGE, loss.VERTICAL_ELLIPSE_CONCRETE_SQUARE_EDGE, _PIPE),
)


def treatment_for(
    record: inlet.InletCoefficients | loss.EntranceLossCoefficient | float | None, *, review: bool = False
) -> Treatment | None:
    """Look up an exact catalogue record. Numeric and project coefficients do not identify a treatment."""
    records = TREATMENTS + _EXPLICIT_PAIRS if review else TREATMENTS
    if isinstance(record, inlet.InletCoefficients):
        return next((pair for pair in records if pair.inlet == record), None)
    if isinstance(record, loss.EntranceLossCoefficient):
        return next((pair for pair in records if pair.loss == record), None)
    return None


def _conflict(message: str) -> tuple[HydraulicWarning, ...]:
    """Keep explicit inputs and make their applicability visible to callers."""
    return (HydraulicWarning(HydraulicWarningCode.ENTRANCE_TREATMENT_CONFLICT, message),)


# These catalogue records have no unique corresponding record in the other
# table. They can establish material applicability, never an inferred value.
_UNPAIRED = (
    (_STEEL, (loss.PIPE_CMP_END_SECTION, loss.PIPE_CMP_BEVELED)),
    (
        _PIPE,
        (
            inlet.HORIZONTAL_ELLIPSE_CONCRETE_GROOVE_END,
            inlet.HORIZONTAL_ELLIPSE_CONCRETE_GROOVE_PROJECTING,
            inlet.VERTICAL_ELLIPSE_CONCRETE_GROOVE_END,
            inlet.VERTICAL_ELLIPSE_CONCRETE_GROOVE_PROJECTING,
            loss.PIPE_CONCRETE_ROUNDED,
            loss.PIPE_CONCRETE_PROJECTING_SQUARE,
            loss.PIPE_CONCRETE_PROJECTING_SOCKET,
            loss.PIPE_CONCRETE_MITERED,
            loss.PIPE_CONCRETE_BEVELED,
        ),
    ),
    (
        _BOX,
        (
            inlet.BOX_CONCRETE_CHAMFER_90_HEADWALL,
            inlet.BOX_CONCRETE_BEVEL_45_HEADWALL,
            loss.BOX_CONCRETE_FLARED_WINGWALLS_ROUNDED,
            loss.BOX_CONCRETE_WINGWALLS_10_25,
            loss.BOX_CONCRETE_HEADWALL_SQUARE,
            loss.BOX_CONCRETE_HEADWALL_ROUNDED,
        ),
    ),
)


def _materials(
    record: inlet.InletCoefficients | loss.EntranceLossCoefficient, pair: Treatment | None
) -> tuple[CulvertMaterial, ...]:
    if pair is not None:
        return pair.materials
    return next((materials for materials, records in _UNPAIRED if record in records), ())


def treatment_warnings(
    material: CulvertMaterial | None,
    coefficients: inlet.InletCoefficients,
    entrance: loss.EntranceLossCoefficient | float | None,
) -> tuple[HydraulicWarning, ...]:
    """Review the effective records without guessing the meaning of a numeric or custom input."""
    inlet_pair = treatment_for(coefficients, review=True)
    inlet_materials = _materials(coefficients, inlet_pair)
    if material is not None and inlet_materials and material not in inlet_materials:
        return _conflict(
            f"Inlet '{coefficients.name}' does not match material '{material.name}'. Review the explicit selection."
        )
    if not isinstance(entrance, loss.EntranceLossCoefficient):
        return ()
    pair = treatment_for(entrance, review=True)
    loss_materials = _materials(entrance, pair)
    if material is not None and loss_materials and material not in loss_materials:
        return _conflict(
            f"Entrance loss '{entrance.name}' does not match material '{material.name}'. Review the explicit selection."
        )
    if inlet_materials and loss_materials and (pair is None or pair is not inlet_pair):
        return _conflict(
            f"Inlet '{coefficients.name}' and loss '{entrance.name}' have no confirmed catalogue pairing. Review both selections."
        )
    return ()
