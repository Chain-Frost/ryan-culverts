"""Geometry families for empirical coefficient applicability."""

from ..models.enums import GeometryShape
from .base import CrossSectionGeometry
from .circular import CircularGeometry
from .elliptical import HorizontalEllipseGeometry, VerticalEllipseGeometry
from .filleted_rectangular import FilletedRectangularGeometry
from .hy8_oval import Hy8ConcreteOvalGeometry
from .pipe_arch import PipeArchGeometry
from .rectangular import RectangularGeometry
from .tabulated import TabulatedGeometry


def geometry_family(geometry: CrossSectionGeometry) -> GeometryShape:
    """Classify a barrel for chart and loss records, leaving unknown sections unclassified."""
    if isinstance(geometry, CircularGeometry):
        return GeometryShape.CIRCULAR
    if isinstance(geometry, (HorizontalEllipseGeometry, Hy8ConcreteOvalGeometry)):
        return GeometryShape.HORIZONTAL_ELLIPSE
    if isinstance(geometry, VerticalEllipseGeometry):
        return GeometryShape.VERTICAL_ELLIPSE
    if isinstance(geometry, (RectangularGeometry, FilletedRectangularGeometry)):
        return GeometryShape.RECTANGULAR
    if isinstance(geometry, PipeArchGeometry):
        return GeometryShape.PIPE_ARCH
    if isinstance(geometry, TabulatedGeometry):
        return geometry.shape
    return GeometryShape.ANY
