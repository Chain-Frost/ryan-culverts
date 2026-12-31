"""Three-radius pipe arch as defined in Pettersson and Sundquist, Fig. 1.3 D."""

import math
from dataclasses import dataclass

from .._validation import finite
from ..exceptions import InvalidInputError
from .base import CrossSectionGeometry


@dataclass(frozen=True, slots=True)
class _Arc:
    """Right wall between two tangencies or a tangency and an axis."""

    lower: float
    upper: float
    x: float
    y: float
    radius: float

    def half_chord(self, depth: float) -> float:
        if self.x == 0:
            cap = depth if self.lower == 0 else self.upper - depth
            return math.sqrt(cap * (2 * self.radius - cap))
        offset = abs(depth - self.y)
        return math.sqrt(max(0.0, self.radius - offset) * (self.radius + offset))

    def angle(self, depth: float) -> float:
        return math.atan2(depth - self.y, self.half_chord(depth))

    def properties(self, depth: float) -> tuple[float, float]:
        """Integrate both walls from the lower endpoint to the waterline."""
        start = self.angle(self.lower)
        end = self.angle(depth)
        delta = end - start
        # Integral of 2 r² cos²(theta). Avoid cancellation near either pole.
        segment = delta - math.sin(delta)
        if delta < 0.01:
            segment = delta**3 * (1 / 6 - delta**2 / 120 + delta**4 / 5040)
        area = 2 * self.x * (depth - self.lower) + self.radius**2 * (
            segment + 2 * math.cos((start + end) / 2) ** 2 * math.sin(delta)
        )
        return area, 2 * self.radius * delta


class PipeArchGeometry(CrossSectionGeometry):
    """Closed three-radius section with two internally tangent corner arcs.

    Parameters
    ----------
    rise, bottom_radius, top_radius, corner_radius : float
        Internal height and radii in metres. The corner centres must lie
        between the axial centres in elevation. Span is derived, never fitted.

    Notes
    -----
    No standard inlet or entrance treatment is inferred for this family.
    """

    __slots__ = ("_arcs", "_rise", "_span")

    def __init__(self, *, rise: float, bottom_radius: float, top_radius: float, corner_radius: float) -> None:
        height = finite(rise, "rise")
        bottom = finite(bottom_radius, "bottom_radius")
        top = finite(top_radius, "top_radius")
        corner = finite(corner_radius, "corner_radius")
        separation = bottom + top - height
        if not (0 < corner < min(bottom, top) and 2 * corner < height and 0 < separation < math.inf):
            msg = "Pipe arch requires positive, nondegenerate tangent arcs."
            raise InvalidInputError(msg)

        # Project the two centre-to-centre distances onto the vertical axis.
        below = bottom - corner
        above = top - corner
        drop = (separation + (below - above) * (below + above) / separation) / 2
        lift = separation - drop
        if not (0 < drop < below and 0 < lift < above):
            msg = "Pipe arch corner centres must lie strictly between the axial centres in elevation."
            raise InvalidInputError(msg)

        offset = math.sqrt((below - drop) * (below + drop))
        centre = bottom - drop
        low = centre - corner * drop / below
        high = centre + corner * lift / above
        if not (0 < low < centre < high < height and 0 < offset < math.inf):
            msg = "Pipe arch junctions cannot be resolved with these dimensions."
            raise InvalidInputError(msg)
        self._rise = height
        self._span = 2 * (offset + corner)
        self._arcs = (
            _Arc(0.0, low, 0.0, bottom, bottom),
            _Arc(low, high, offset, centre, corner),
            _Arc(high, height, 0.0, height - top, top),
        )

    @property
    def bottom_radius(self) -> float:
        """Return invert arc radius in metres."""
        return self._arcs[0].radius

    @property
    def corner_radius(self) -> float:
        """Return the common corner radius in metres."""
        return self._arcs[1].radius

    @property
    def top_radius(self) -> float:
        """Return crown arc radius in metres."""
        return self._arcs[2].radius

    @property
    def rise(self) -> float:
        """Return internal height in metres."""
        return self._rise

    @property
    def span(self) -> float:
        """Return maximum width in metres at the corner centres."""
        return self._span

    @property
    def area_full(self) -> float:
        """Return full flow area in square metres."""
        return self.area(self.rise)

    @property
    def wetted_perimeter_full(self) -> float:
        """Return full internal perimeter in metres."""
        return self.wetted_perimeter(self.rise)

    def _depth(self, depth: float) -> float:
        y = finite(depth, "depth")
        if y < 0:
            msg = "depth must be nonnegative."
            raise InvalidInputError(msg)
        return min(y, self.rise)

    def _properties(self, depth: float) -> tuple[float, float]:
        y = self._depth(depth)
        area = perimeter = 0.0
        for arc in self._arcs:
            if y <= arc.lower:
                break
            strip, length = arc.properties(min(y, arc.upper))
            area += strip
            perimeter += length
        return area, perimeter

    def area(self, depth: float) -> float:
        """Return wetted area in square metres."""
        return self._properties(depth)[0]

    def wetted_perimeter(self, depth: float) -> float:
        """Return wetted perimeter in metres."""
        return self._properties(depth)[1]

    def top_width(self, depth: float) -> float:
        """Return free-surface width in metres, zero when dry or full."""
        y = self._depth(depth)
        if y == 0 or y == self.rise:
            return 0.0
        arc = next(part for part in self._arcs if y <= part.upper)
        return 2 * (arc.x + arc.half_chord(y))
