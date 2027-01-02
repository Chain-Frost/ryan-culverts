"""Single-opening culvert sections defined by two piecewise linear walls."""

from __future__ import annotations

import math
from bisect import bisect_right
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise
from typing import Self

from .._validation import finite
from ..exceptions import InvalidInputError
from .base import CrossSectionGeometry, GeometryShape


@dataclass(frozen=True, slots=True)
class _Layer:
    """Cumulative properties at a wall break and gradients to the next break."""

    depth: float
    width: float
    area: float
    perimeter: float
    moment: float
    width_slope: float
    perimeter_slope: float

    def properties(self, depth: float) -> tuple[float, float, float]:
        h = depth - self.depth
        area = self.area + h * (self.width + 0.5 * h * self.width_slope)
        moment = self.moment + h * (self.area + h * (self.width / 2 + h * self.width_slope / 6))
        return area, self.perimeter + h * self.perimeter_slope, moment

    def turning_points(self, upper: float) -> list[float]:
        # Manning K' has the sign of 5 T P - 2 A P', quadratic within a layer.
        m, p = self.width_slope, self.perimeter_slope
        a = 4 * m * p
        b = 3 * self.width * p + 5 * m * self.perimeter
        c = 5 * self.width * self.perimeter - 2 * self.area * p
        if a == 0:
            roots = [-c / b] if b else []
        else:
            discriminant = b * b - 4 * a * c
            if discriminant <= 0:
                return []
            q = -0.5 * (b + math.copysign(math.sqrt(discriminant), b))
            roots = [q / a, c / q]
        return sorted(self.depth + h for h in roots if self.depth < self.depth + h < upper)


class TabulatedGeometry(CrossSectionGeometry):
    """A single opening bounded by straight wall segments and a level bed.

    Parameters
    ----------
    stations : sequence of triples
        Depth above bed, left offset and right offset, all in metres. Start
        at zero and end at the crown. Include every break on either wall.
    shape : GeometryShape
        Concrete or metal open-bottom arch, high- or low-profile arch, or metal box.
    source : str
        Drawing, survey or other reference identifying this profile and datum.

    Notes
    -----
    The bed contributes to wetted perimeter, including for open-bottom arches.
    A flat roof contributes only when full. Supply one effective Manning n.
    No automatic lookup from nominal dimensions or software catalogue codes.
    """

    def __init__(self, stations: Sequence[tuple[float, float, float]], *, shape: GeometryShape, source: str) -> None:
        if type(shape) is not GeometryShape or shape not in (
            GeometryShape.CONCRETE_OPEN_BOTTOM_ARCH,
            GeometryShape.OPEN_BOTTOM_ARCH,
            GeometryShape.HIGH_PROFILE_ARCH,
            GeometryShape.LOW_PROFILE_ARCH,
            GeometryShape.METAL_BOX,
        ):
            msg = "An explicit supported tabulated arch or metal box family is required."
            raise InvalidInputError(msg)
        if type(source) is not str or not source.strip():
            msg = "Provide a nonempty profile source."
            raise InvalidInputError(msg)
        if len(stations) < 2:
            msg = "Provide at least bed and crown stations."
            raise InvalidInputError(msg)
        points: list[tuple[float, float, float]] = []
        for index, row in enumerate(stations):
            if len(row) != 3:
                msg = "Each station requires depth, left offset and right offset."
                raise InvalidInputError(msg)
            y, left, right = (finite(value, "station coordinate") for value in row)
            if (not points and y != 0) or (points and y <= points[-1][0]):
                msg = "Station depths must start at zero and increase strictly."
                raise InvalidInputError(msg)
            if right < left or (index < len(stations) - 1 and right == left):
                msg = "Station widths must be positive except at the crown."
                raise InvalidInputError(msg)
            points.append((y, left, right))

        self._stations = tuple(points)
        self._shape = shape
        self._source = source.strip()
        self._depths = tuple(row[0] for row in points)
        self._span = max(right - left for _, left, right in points)
        area = moment = 0.0
        perimeter = points[0][2] - points[0][1]
        layers: list[_Layer] = []
        breaks: list[float] = []
        for (y, left, right), (top, x1, x2) in pairwise(points):
            h = top - y
            width = right - left
            slope = ((x2 - x1) - width) / h
            wall = (math.hypot(h, x1 - left) + math.hypot(h, x2 - right)) / h
            # Require A³/T to increase so the critical-depth root is unique.
            if not math.isfinite(wall + abs(slope)) or (slope > 0 and 3 * width**2 <= area * slope):
                msg = "Unresolved wall slopes or ambiguous critical depth at a widening."
                raise InvalidInputError(msg)
            layer = _Layer(y, width, area, perimeter, moment, slope, wall)
            layers.append(layer)
            breaks.extend(layer.turning_points(top))
            breaks.append(top)
            area, perimeter, moment = layer.properties(top)
        self._layers = tuple(layers)
        self._area = area
        self._perimeter = perimeter + (points[-1][2] - points[-1][1])
        self._moment = moment
        self._breaks = tuple(breaks)

    @classmethod
    def from_envelopes(
        cls,
        upper: Sequence[tuple[float, float]],
        lower: Sequence[tuple[float, float]],
        *,
        shape: GeometryShape,
        source: str,
    ) -> Self:
        """Build from paired (offset, depth) points in metres, ordered left to right.

        The lower boundary includes the bed at zero. Vertical end segments
        connect the envelopes. Reject interior benches, disjoint openings
        and overhanging contours that intersect a waterline more than twice.
        """
        if len(upper) < 2 or len(upper) != len(lower):
            msg = "Provide paired upper and lower points at two or more offsets."
            raise InvalidInputError(msg)
        roof: list[tuple[float, float]] = []
        floor: list[tuple[float, float]] = []
        for (raw_x, raw_y), (base_x, raw_z) in zip(upper, lower, strict=True):
            x = finite(raw_x, "offset")
            y = finite(raw_y, "upper depth")
            z = finite(raw_z, "lower depth")
            if x != finite(base_x, "lower offset") or (roof and x <= roof[-1][0]) or not 0 <= z <= y:
                msg = "Require matching, increasing offsets and ordered, nonnegative depths."
                raise InvalidInputError(msg)
            roof.append((x, y))
            floor.append((x, z))

        # Some surveys include coincident bed and roof extensions outside
        # the opening. They have no flow area or wetted boundary.
        first, last = 0, len(roof) - 1
        while first < last and roof[first][1] == roof[first + 1][1] == 0:
            first += 1
        while first < last and roof[last][1] == roof[last - 1][1] == 0:
            last -= 1
        roof, floor = roof[first : last + 1], floor[first : last + 1]
        crown = max(y for _, y in roof)
        bed = [i for i, (_, y) in enumerate(floor) if y == 0]
        peak = [i for i, (_, y) in enumerate(roof) if y == crown]
        if len(bed) < 2 or bed[-1] - bed[0] + 1 != len(bed) or peak[-1] - peak[0] + 1 != len(peak):
            msg = "Require one continuous level bed and a single crown."
            raise InvalidInputError(msg)
        left = _wall(floor[: bed[0] + 1][::-1], roof[: peak[0] + 1])
        right = _wall(floor[bed[-1] :], roof[peak[-1] :][::-1])
        depths = sorted({y for _, y in left + right})
        stations = [(y, _offset(left, y), _offset(right, y)) for y in depths]
        return cls(stations, shape=shape, source=source)

    @property
    def shape(self) -> GeometryShape:
        """Return the specified family for coefficient checks."""
        return self._shape

    @property
    def source(self) -> str:
        """Return the profile reference."""
        return self._source

    @property
    def stations(self) -> tuple[tuple[float, float, float], ...]:
        """Return immutable depth and wall offsets in metres."""
        return self._stations

    @property
    def rise(self) -> float:
        """Return bed-to-crown height in metres."""
        return self._depths[-1]

    @property
    def span(self) -> float:
        """Return greatest horizontal opening width in metres."""
        return self._span

    @property
    def area_full(self) -> float:
        """Return full area in square metres."""
        return self._area

    @property
    def wetted_perimeter_full(self) -> float:
        """Return full perimeter including any flat roof in metres."""
        return self._perimeter

    def _layer(self, depth: float) -> _Layer:
        return self._layers[bisect_right(self._depths, depth) - 1]

    def _properties(self, depth: float) -> tuple[float, float, float]:
        if self.is_full(depth):
            return self._area, self._perimeter, self._moment
        if depth == 0:
            return 0.0, 0.0, 0.0
        return self._layer(depth).properties(depth)

    def area(self, depth: float) -> float:
        """Return wetted area in square metres."""
        return self._properties(depth)[0]

    def wetted_perimeter(self, depth: float) -> float:
        """Return submerged bed and wall length in metres."""
        return self._properties(depth)[1]

    def top_width(self, depth: float) -> float:
        """Return free-surface width in metres, zero when dry or full."""
        if self.is_full(depth) or depth == 0:
            return 0.0
        layer = self._layer(depth)
        return layer.width + (depth - layer.depth) * layer.width_slope

    def hydrostatic_pressure_moment(self, depth: float) -> float:
        """Return the exact integral of area over depth in cubic metres."""
        if self.is_full(depth) and depth > self.rise:
            msg = "Pressure moment depth exceeds the crown."
            raise InvalidInputError(msg)
        return self._properties(depth)[2]

    def conveyance_breaks(self) -> tuple[float, ...]:
        """Return wall breaks and stationary depths up to just below the roof."""
        return (*self._breaks[:-1], math.nextafter(self.rise, 0.0))


def _wall(floor: list[tuple[float, float]], roof: list[tuple[float, float]]) -> list[tuple[float, float]]:
    points = floor + (roof[1:] if floor[-1] == roof[0] else roof)
    if any(b <= a for (_, a), (_, b) in pairwise(points)):
        msg = "Each side wall must rise strictly from bed to crown."
        raise InvalidInputError(msg)
    return points


def _offset(wall: list[tuple[float, float]], depth: float) -> float:
    index = bisect_right(wall, depth, key=lambda point: point[1]) - 1
    x, y = wall[index]
    if y == depth:
        return x
    end, top = wall[index + 1]
    return x + (end - x) * ((depth - y) / (top - y))
