"""Configuration policies for hydraulic solvers and coefficient resolution."""

from dataclasses import dataclass

from ..inlet_control.coefficients import (
    BOX_CONCRETE_FLARED_WINGWALLS_30_75 as INLET_BOX_FLARED,
)
from ..inlet_control.coefficients import (
    CIRCULAR_CMP_PROJECTING as INLET_CMP_PROJECTING,
)
from ..inlet_control.coefficients import (
    CIRCULAR_CONCRETE_SQUARE_EDGE as INLET_CONCRETE_SQUARE,
)
from ..inlet_control.coefficients import InletCoefficients
from ..outlet_control.losses import (
    BOX_CONCRETE_FLARED_WINGWALLS_30_75 as LOSS_BOX_FLARED,
)
from ..outlet_control.losses import (
    PIPE_CMP_PROJECTING as LOSS_CMP_PROJECTING,
)
from ..outlet_control.losses import (
    PIPE_CONCRETE_SQUARE_EDGE as LOSS_CONCRETE_SQUARE,
)
from ..outlet_control.losses import EntranceLossCoefficient


@dataclass(frozen=True, slots=True)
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

    default_circular_concrete_inlet: InletCoefficients = INLET_CONCRETE_SQUARE
    default_circular_cmp_inlet: InletCoefficients = INLET_CMP_PROJECTING
    default_rectangular_inlet: InletCoefficients = INLET_BOX_FLARED
    default_circular_concrete_loss: EntranceLossCoefficient = LOSS_CONCRETE_SQUARE
    default_circular_cmp_loss: EntranceLossCoefficient = LOSS_CMP_PROJECTING
    default_rectangular_loss: EntranceLossCoefficient = LOSS_BOX_FLARED


DEFAULT_SOLVER_CONFIGURATION = SolverConfiguration()
