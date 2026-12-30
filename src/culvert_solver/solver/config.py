"""Configuration policies for hydraulic solvers and coefficient resolution."""

from dataclasses import dataclass

from ..inlet_control.coefficients import InletCoefficients
from ..outlet_control.losses import EntranceLossCoefficient
from .treatments import FLARED, PROJECTING, SQUARE_EDGE, Treatment, treatment_for


def _configured_pair(
    standard: Treatment, inlet: InletCoefficients | None, loss: EntranceLossCoefficient | None
) -> tuple[InletCoefficients, EntranceLossCoefficient]:
    """Fill a single omitted field only from an applicable catalogue treatment."""
    match = treatment_for(inlet or loss)
    if match is None or match.materials != standard.materials:
        match = standard
    return inlet or match.inlet, loss or match.loss


@dataclass(frozen=True, slots=True, init=False)
class SolverConfiguration:
    """Project defaults for matching geometry and material combinations.

    Parameters
    ----------
    default_circular_concrete_inlet : InletCoefficients, optional
        Concrete pipe inlet treatment, square edge by default.
    default_circular_cmp_inlet : InletCoefficients, optional
        Corrugated steel pipe treatment, projecting by default.
    default_rectangular_inlet : InletCoefficients, optional
        Concrete box treatment, flared wingwalls by default.
    default_circular_concrete_loss : EntranceLossCoefficient, optional
        Concrete pipe entrance loss factor and source.
    default_circular_cmp_loss : EntranceLossCoefficient, optional
        Corrugated steel entrance loss factor and source.
    default_rectangular_loss : EntranceLossCoefficient, optional
        Concrete box entrance loss factor and source.

    Notes
    -----
    Explicit overrides take precedence over barrel selections, followed by
    these defaults. Keep each inlet treatment and loss factor consistent
    with the constructed entrance. Ellipses require explicit selections.
    """

    default_circular_concrete_inlet: InletCoefficients
    default_circular_cmp_inlet: InletCoefficients
    default_rectangular_inlet: InletCoefficients
    default_circular_concrete_loss: EntranceLossCoefficient
    default_circular_cmp_loss: EntranceLossCoefficient
    default_rectangular_loss: EntranceLossCoefficient

    def __init__(
        self,
        default_circular_concrete_inlet: InletCoefficients | None = None,
        default_circular_cmp_inlet: InletCoefficients | None = None,
        default_rectangular_inlet: InletCoefficients | None = None,
        default_circular_concrete_loss: EntranceLossCoefficient | None = None,
        default_circular_cmp_loss: EntranceLossCoefficient | None = None,
        default_rectangular_loss: EntranceLossCoefficient | None = None,
    ) -> None:
        concrete = _configured_pair(SQUARE_EDGE, default_circular_concrete_inlet, default_circular_concrete_loss)
        cmp = _configured_pair(PROJECTING, default_circular_cmp_inlet, default_circular_cmp_loss)
        box = _configured_pair(FLARED, default_rectangular_inlet, default_rectangular_loss)
        object.__setattr__(self, "default_circular_concrete_inlet", concrete[0])
        object.__setattr__(self, "default_circular_concrete_loss", concrete[1])
        object.__setattr__(self, "default_circular_cmp_inlet", cmp[0])
        object.__setattr__(self, "default_circular_cmp_loss", cmp[1])
        object.__setattr__(self, "default_rectangular_inlet", box[0])
        object.__setattr__(self, "default_rectangular_loss", box[1])


DEFAULT_SOLVER_CONFIGURATION = SolverConfiguration()
