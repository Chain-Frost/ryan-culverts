"""Culvert crossing model for multi-group road crossings."""

from collections.abc import Sequence
from dataclasses import dataclass

from ..exceptions import InvalidInputError
from .group import CulvertGroup
from .roadway import RoadwayOvertoppingInput, RoadwayProfileWeir, RoadwayWeir


@dataclass(frozen=True, slots=True)
class CulvertCrossing:
    """Culvert groups and optional roadway sharing upstream and downstream stages.

    Parameters
    ----------
    groups : Sequence[CulvertGroup]
        At least one group. Groups may differ in dimensions, materials and inverts.
    roadway : RoadwayOvertoppingInput, optional
        Constant or profiled crest on the same vertical datum as the inverts.

    Raises
    ------
    InvalidInputError
        The group sequence is empty or the roadway type is unsupported.

    Notes
    -----
    The lowest inlet or roadway crest defines the headwater depth reference.
    The lowest outlet defines the crossing tailwater depth reference.
    """

    groups: tuple[CulvertGroup, ...]
    roadway: RoadwayOvertoppingInput | None

    def __init__(
        self,
        groups: Sequence[CulvertGroup],
        roadway: RoadwayOvertoppingInput | None = None,
    ) -> None:
        if not groups:
            msg = "A crossing must contain at least one culvert group."
            raise InvalidInputError(msg)
        if roadway is not None and not isinstance(  # pyright: ignore[reportUnnecessaryIsInstance]
            roadway,
            (RoadwayWeir, RoadwayProfileWeir),
        ):
            msg = "roadway must be a RoadwayWeir, RoadwayProfileWeir, or None."
            raise InvalidInputError(msg)
        object.__setattr__(self, "groups", tuple(groups))
        object.__setattr__(self, "roadway", roadway)

    @property
    def num_groups(self) -> int:
        """Total number of culvert groups in the crossing."""
        return len(self.groups)

    @property
    def total_barrels(self) -> int:
        """Total number of individual culvert barrels across all groups."""
        return sum(g.quantity for g in self.groups)

    @property
    def total_full_area(self) -> float:
        """Total full cross-sectional flow area of all barrels in square metres."""
        return sum(g.total_full_area for g in self.groups)

    @property
    def min_inlet_invert(self) -> float:
        """Lowest inlet invert elevation among all groups in metres."""
        return min(g.barrel.inlet_invert for g in self.groups)

    @property
    def max_inlet_invert(self) -> float:
        """Highest inlet invert elevation among all groups in metres."""
        return max(g.barrel.inlet_invert for g in self.groups)

    @property
    def min_outlet_invert(self) -> float:
        """Lowest outlet invert elevation among all groups in metres."""
        return min(g.barrel.outlet_invert for g in self.groups)

    @property
    def max_outlet_invert(self) -> float:
        """Highest outlet invert elevation among all groups in metres."""
        return max(g.barrel.outlet_invert for g in self.groups)

    @property
    def min_headwater_reference_elevation(self) -> float:
        """Lowest inlet or roadway crest that can begin conveying upstream flow."""
        if self.roadway is None:
            return self.min_inlet_invert
        return min(self.min_inlet_invert, self.roadway.minimum_crest_elevation)
