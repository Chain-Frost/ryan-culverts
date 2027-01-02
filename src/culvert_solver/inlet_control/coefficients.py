"""Inlet control coefficient sets and metadata from FHWA HDS-5."""

from dataclasses import dataclass

from .._validation import finite, positive_integer
from ..exceptions import InvalidInputError
from ..models.enums import GeometryShape, InletEquationForm
from ..models.materials import CONCRETE, CORRUGATED_STEEL, CulvertMaterial
from ..references.models import SourceReference

_HDS5_TABLE_A1_INLET_REF = SourceReference(
    source_id="FHWA-HDS5-2012-TABLE-A1",
    publication="Hydraulic Design of Highway Culverts",
    edition="Third Edition, April 2012",
    locator="Appendix A, Table A.1: Constants for Inlet Control Equations",
    url="https://www.fhwa.dot.gov/engineering/hydraulics/pubs/12026/hif12026.pdf",
    applicability=("Empirical constants K, M, c, Y and equation forms for conventional culvert inlets."),
    notes="Adopted from NBS research (French, Bossy) and published in FHWA HDS-5 Appendix A.",
)

_HDS5_TABLE_A2_INLET_REF = SourceReference(
    source_id="FHWA-HDS5-2012-TABLE-A2",
    publication="Hydraulic Design of Highway Culverts",
    edition="Third Edition, April 2012",
    locator="Appendix A, Table A.2: Constants for Inlet Control Equations for Discontinued Charts",
    url="https://www.fhwa.dot.gov/engineering/hydraulics/pubs/12026/hif12026.pdf",
    applicability=(
        "Empirical constants K, M, c, Y for horizontal- and vertical-ellipse concrete "
        "inlet configurations from discontinued Charts 29 and 30."
    ),
    notes="Table A.2 cites FHWA 1974 for the horizontal- and vertical-ellipse entries.",
)


_HDS5_TABLE_A2_ARCH_REF = SourceReference(
    source_id="FHWA-HDS5-2012-TABLE-A2-ARCH",
    publication="Hydraulic Design of Highway Culverts",
    edition="Third Edition, April 2012",
    locator="Appendix A, Table A.2 (PDF page 198), Charts 16-19, 34-36 and 41-43",
    url="https://www.fhwa.dot.gov/engineering/hydraulics/pubs/12026/hif12026.pdf#page=198",
    applicability="Named corrugated metal box, pipe-arch and arch entrances in the discontinued charts.",
    notes="The table cites FHWA 1974 and Bossy 1963. Section A.2 supplies the slope correction.",
)

_HDS5_TABLE_A4_REF = SourceReference(
    source_id="FHWA-HDS5-2012-TABLE-A4",
    publication="Hydraulic Design of Highway Culverts",
    edition="Third Edition, April 2012",
    locator="Appendix A, Table A.4 (PDF page 200), Concrete Open-Bottom Arch (Chase 1999)",
    url="https://www.fhwa.dot.gov/engineering/hydraulics/pubs/12026/hif12026.pdf#page=200",
    applicability="Concrete open-bottom arches for the listed flare, top edge and span-to-rise class.",
    notes="Table A.4 footnote 1 assigns the 2:1 series through 3:1 and the 4:1 series above 3:1.",
)


@dataclass(frozen=True, slots=True)
class InletCoefficients:
    """Empirical inlet-control constants for a single entrance treatment.

    Keep the equation form, shape, chart, scale and source together. Use K
    and M for the unsubmerged equation and c and Y for the submerged one.
    The slope correction multiplies the barrel gradient (m/m) in forms A.1
    and A.3. A compatible shape alone cannot establish that the material,
    edge treatment and orientation match the published row.

    References
    ----------
    FHWA HDS-5 (2012), Appendix A, equations A.1-A.3 and Tables A.1 and A.2.
    For records with geometry restrictions, the corner radius is in metres and
    the span-to-rise interval has an exclusive lower bound and an inclusive upper
    bound. An empty material tuple leaves the material unrestricted.
    """

    name: str
    chart: int | None
    scale: int | None
    form: InletEquationForm
    k: float
    m: float
    c: float
    y: float
    slope_correction: float = -0.5
    shape: GeometryShape = GeometryShape.ANY
    reference: SourceReference = _HDS5_TABLE_A1_INLET_REF
    concrete_pipe_only: bool = False
    applicable_materials: tuple[CulvertMaterial, ...] = ()
    required_corner_radius: float | None = None
    span_to_rise_range: tuple[float, float | None] | None = None

    def __post_init__(self) -> None:
        if not self.name.strip():
            msg = "name must be nonempty text."
            raise InvalidInputError(msg)
        chart_val: int | None = None if self.chart is None else positive_integer(self.chart, "chart")
        scale_val: int | None = None if self.scale is None else positive_integer(self.scale, "scale")
        try:
            form_val = InletEquationForm(self.form)
        except (TypeError, ValueError) as exc:
            msg = "form must be InletEquationForm.SPECIFIC_HEAD or WEIR."
            raise InvalidInputError(msg) from exc
        k_val: float = finite(self.k, "k")
        if k_val <= 0:
            msg = "k must be strictly positive."
            raise InvalidInputError(msg)
        m_val: float = finite(self.m, "m")
        if m_val <= 0:
            msg = "m must be strictly positive."
            raise InvalidInputError(msg)
        c_val: float = finite(self.c, "c")
        if c_val <= 0:
            msg = "c must be strictly positive."
            raise InvalidInputError(msg)
        y_val: float = finite(self.y, "y")
        if y_val <= 0:
            msg = "y must be strictly positive."
            raise InvalidInputError(msg)
        ks_val: float = finite(self.slope_correction, "slope_correction")
        try:
            shape_val = GeometryShape(self.shape)
        except (TypeError, ValueError) as exc:
            msg = "shape must be a recognized GeometryShape value."
            raise InvalidInputError(msg) from exc

        radius = self.required_corner_radius
        if radius is not None:
            radius = finite(radius, "required_corner_radius")
            if radius <= 0:
                msg = "required_corner_radius must be strictly positive."
                raise InvalidInputError(msg)
        span_to_rise_range = self.span_to_rise_range
        if span_to_rise_range is not None:
            minimum, maximum = span_to_rise_range
            minimum = finite(minimum, "minimum span-to-rise ratio")
            maximum = None if maximum is None else finite(maximum, "maximum span-to-rise ratio")
            if minimum < 0 or (maximum is not None and maximum <= minimum):
                msg = "span_to_rise_range requires nonnegative, increasing bounds."
                raise InvalidInputError(msg)
            span_to_rise_range = (minimum, maximum)

        object.__setattr__(self, "required_corner_radius", radius)
        object.__setattr__(self, "span_to_rise_range", span_to_rise_range)
        object.__setattr__(self, "chart", chart_val)
        object.__setattr__(self, "scale", scale_val)
        object.__setattr__(self, "form", form_val)
        object.__setattr__(self, "k", k_val)
        object.__setattr__(self, "m", m_val)
        object.__setattr__(self, "c", c_val)
        object.__setattr__(self, "y", y_val)
        object.__setattr__(self, "slope_correction", ks_val)
        object.__setattr__(self, "shape", shape_val)


# Predefined coefficients from FHWA HDS-5 Table A.1
CIRCULAR_CONCRETE_SQUARE_EDGE = InletCoefficients(
    name="Circular Concrete, Square edge with headwall",
    chart=1,
    scale=1,
    form=InletEquationForm.SPECIFIC_HEAD,
    k=0.0098,
    m=2.0,
    c=0.0398,
    y=0.67,
    shape=GeometryShape.CIRCULAR,
)

CIRCULAR_CONCRETE_GROOVE_END = InletCoefficients(
    name="Circular Concrete, Groove end with headwall",
    chart=1,
    scale=2,
    form=InletEquationForm.SPECIFIC_HEAD,
    k=0.0018,
    m=2.0,
    c=0.0292,
    y=0.74,
    shape=GeometryShape.CIRCULAR,
)

CIRCULAR_CMP_HEADWALL = InletCoefficients(
    name="Circular Corrugated Metal, Headwall",
    chart=2,
    scale=1,
    form=InletEquationForm.SPECIFIC_HEAD,
    k=0.0078,
    m=2.0,
    c=0.0379,
    y=0.69,
    shape=GeometryShape.CIRCULAR,
)

CIRCULAR_CMP_MITERED = InletCoefficients(
    name="Circular Corrugated Metal, Mitered to slope",
    chart=2,
    scale=2,
    form=InletEquationForm.SPECIFIC_HEAD,
    k=0.0210,
    m=1.33,
    c=0.0463,
    y=0.75,
    slope_correction=0.7,
    shape=GeometryShape.CIRCULAR,
)

CIRCULAR_CMP_PROJECTING = InletCoefficients(
    name="Circular Corrugated Metal, Projecting",
    chart=2,
    scale=3,
    form=InletEquationForm.SPECIFIC_HEAD,
    k=0.0340,
    m=1.50,
    c=0.0553,
    y=0.54,
    shape=GeometryShape.CIRCULAR,
)

BOX_CONCRETE_FLARED_WINGWALLS_30_75 = InletCoefficients(
    name="Box Concrete, 30° to 75° wingwall flares",
    chart=8,
    scale=1,
    form=InletEquationForm.SPECIFIC_HEAD,
    k=0.026,
    m=1.0,
    c=0.0347,
    y=0.81,
    shape=GeometryShape.RECTANGULAR,
)

BOX_CONCRETE_PARALLEL_WINGWALLS_0 = InletCoefficients(
    name="Box Concrete, 0° wingwall flares (parallel wingwalls)",
    chart=8,
    scale=3,
    form=InletEquationForm.SPECIFIC_HEAD,
    k=0.061,
    m=0.75,
    c=0.0423,
    y=0.82,
    shape=GeometryShape.RECTANGULAR,
)

BOX_CONCRETE_CHAMFER_90_HEADWALL = InletCoefficients(
    name='Box Concrete, 90° headwall with 3/4" chamfers',
    chart=10,
    scale=1,
    form=InletEquationForm.WEIR,
    k=0.515,
    m=0.667,
    c=0.0375,
    y=0.79,
    shape=GeometryShape.RECTANGULAR,
)

BOX_CONCRETE_BEVEL_45_HEADWALL = InletCoefficients(
    name="Box Concrete, 90° headwall with 45° bevels",
    chart=10,
    scale=2,
    form=InletEquationForm.WEIR,
    k=0.495,
    m=0.667,
    c=0.0314,
    y=0.82,
    shape=GeometryShape.RECTANGULAR,
)

# Concrete ellipse coefficients from FHWA HDS-5 Table A.2 (Charts 29 and 30)
HORIZONTAL_ELLIPSE_CONCRETE_SQUARE_EDGE = InletCoefficients(
    name="Horizontal Ellipse Concrete, Square edge with headwall",
    chart=29,
    scale=1,
    form=InletEquationForm.SPECIFIC_HEAD,
    k=0.0100,
    m=2.0,
    c=0.0398,
    y=0.67,
    shape=GeometryShape.HORIZONTAL_ELLIPSE,
    reference=_HDS5_TABLE_A2_INLET_REF,
    concrete_pipe_only=True,
)

HORIZONTAL_ELLIPSE_CONCRETE_GROOVE_END = InletCoefficients(
    name="Horizontal Ellipse Concrete, Groove end with headwall",
    chart=29,
    scale=2,
    form=InletEquationForm.SPECIFIC_HEAD,
    k=0.0018,
    m=2.5,
    c=0.0292,
    y=0.74,
    shape=GeometryShape.HORIZONTAL_ELLIPSE,
    reference=_HDS5_TABLE_A2_INLET_REF,
    concrete_pipe_only=True,
)

HORIZONTAL_ELLIPSE_CONCRETE_GROOVE_PROJECTING = InletCoefficients(
    name="Horizontal Ellipse Concrete, Groove end projecting",
    chart=29,
    scale=3,
    form=InletEquationForm.SPECIFIC_HEAD,
    k=0.0045,
    m=2.0,
    c=0.0317,
    y=0.69,
    shape=GeometryShape.HORIZONTAL_ELLIPSE,
    reference=_HDS5_TABLE_A2_INLET_REF,
    concrete_pipe_only=True,
)

VERTICAL_ELLIPSE_CONCRETE_SQUARE_EDGE = InletCoefficients(
    name="Vertical Ellipse Concrete, Square edge with headwall",
    chart=30,
    scale=1,
    form=InletEquationForm.SPECIFIC_HEAD,
    k=0.0100,
    m=2.0,
    c=0.0398,
    y=0.67,
    shape=GeometryShape.VERTICAL_ELLIPSE,
    reference=_HDS5_TABLE_A2_INLET_REF,
    concrete_pipe_only=True,
)

VERTICAL_ELLIPSE_CONCRETE_GROOVE_END = InletCoefficients(
    name="Vertical Ellipse Concrete, Groove end with headwall",
    chart=30,
    scale=2,
    form=InletEquationForm.SPECIFIC_HEAD,
    k=0.0018,
    m=2.5,
    c=0.0292,
    y=0.74,
    shape=GeometryShape.VERTICAL_ELLIPSE,
    reference=_HDS5_TABLE_A2_INLET_REF,
    concrete_pipe_only=True,
)

VERTICAL_ELLIPSE_CONCRETE_GROOVE_PROJECTING = InletCoefficients(
    name="Vertical Ellipse Concrete, Groove end projecting",
    chart=30,
    scale=3,
    form=InletEquationForm.SPECIFIC_HEAD,
    k=0.0095,
    m=2.0,
    c=0.0317,
    y=0.69,
    shape=GeometryShape.VERTICAL_ELLIPSE,
    reference=_HDS5_TABLE_A2_INLET_REF,
    concrete_pipe_only=True,
)

STANDARD_INLET_COEFFICIENTS: tuple[InletCoefficients, ...] = (
    CIRCULAR_CONCRETE_SQUARE_EDGE,
    CIRCULAR_CONCRETE_GROOVE_END,
    CIRCULAR_CMP_HEADWALL,
    CIRCULAR_CMP_MITERED,
    CIRCULAR_CMP_PROJECTING,
    HORIZONTAL_ELLIPSE_CONCRETE_SQUARE_EDGE,
    HORIZONTAL_ELLIPSE_CONCRETE_GROOVE_END,
    HORIZONTAL_ELLIPSE_CONCRETE_GROOVE_PROJECTING,
    VERTICAL_ELLIPSE_CONCRETE_SQUARE_EDGE,
    VERTICAL_ELLIPSE_CONCRETE_GROOVE_END,
    VERTICAL_ELLIPSE_CONCRETE_GROOVE_PROJECTING,
    BOX_CONCRETE_FLARED_WINGWALLS_30_75,
    BOX_CONCRETE_PARALLEL_WINGWALLS_0,
    BOX_CONCRETE_CHAMFER_90_HEADWALL,
    BOX_CONCRETE_BEVEL_45_HEADWALL,
)


# Use the named Table A.2 entrances and original chart scales explicitly. The
# grouped chart numbers remain in the name and source locator.
_HDS5_PIPE_ARCH_INLETS = tuple(
    InletCoefficients(
        name=f"Corrugated metal pipe-arch, {corner_inches}-inch corner radius, Chart {chart}, {name}",
        chart=chart,
        scale=scale,
        form=InletEquationForm.SPECIFIC_HEAD,
        k=k,
        m=m,
        c=c,
        y=y,
        slope_correction=ks,
        shape=GeometryShape.PIPE_ARCH,
        reference=_HDS5_TABLE_A2_ARCH_REF,
        applicable_materials=(CORRUGATED_STEEL,),
        required_corner_radius=corner_inches * 0.0254,
    )
    for chart, corner_inches, scale, name, k, m, c, y, ks in (
        (34, 18, 1, "90° headwall", 0.0083, 2.0, 0.0379, 0.69, -0.5),
        (34, 18, 2, "mitered to slope", 0.0300, 1.0, 0.0463, 0.75, 0.7),
        (34, 18, 3, "projecting", 0.0340, 1.5, 0.0496, 0.57, -0.5),
        (35, 18, 1, "projecting", 0.0300, 1.5, 0.0496, 0.57, -0.5),
        (35, 18, 2, "headwall without bevels", 0.0088, 2.0, 0.0368, 0.68, -0.5),
        (35, 18, 3, "headwall with 33.7° bevels", 0.0030, 2.0, 0.0269, 0.77, -0.5),
        (36, 31, 1, "projecting", 0.0300, 1.5, 0.0496, 0.57, -0.5),
        (36, 31, 2, "headwall without bevels", 0.0088, 2.0, 0.0368, 0.68, -0.5),
        (36, 31, 3, "headwall with 33.7° bevels", 0.0030, 2.0, 0.0269, 0.77, -0.5),
    )
)

_HDS5_METAL_BOX_INLETS = tuple(
    InletCoefficients(
        name=f"Corrugated metal box, Charts 16-19, {name}",
        chart=None,
        scale=scale,
        form=InletEquationForm.SPECIFIC_HEAD,
        k=k,
        m=m,
        c=c,
        y=y,
        shape=GeometryShape.METAL_BOX,
        reference=_HDS5_TABLE_A2_ARCH_REF,
        applicable_materials=(CORRUGATED_STEEL,),
    )
    for scale, name, k, m, c, y in (
        (2, "90° headwall", 0.0083, 2.0, 0.0379, 0.69),
        (3, "thick wall projecting", 0.0145, 1.75, 0.0419, 0.64),
        (5, "thin wall projecting", 0.0340, 1.5, 0.0496, 0.57),
    )
)

_HDS5_METAL_ARCH_INLETS = tuple(
    InletCoefficients(
        name=f"Corrugated metal {shape.value.replace('_', ' ')}, Charts 41-43, {name}",
        chart=None,
        scale=scale,
        form=InletEquationForm.SPECIFIC_HEAD,
        k=k,
        m=m,
        c=c,
        y=y,
        slope_correction=ks,
        shape=shape,
        reference=_HDS5_TABLE_A2_ARCH_REF,
        applicable_materials=(CORRUGATED_STEEL,),
        span_to_rise_range=(0.0, 1 / 0.3),
    )
    for shape in (GeometryShape.OPEN_BOTTOM_ARCH, GeometryShape.LOW_PROFILE_ARCH, GeometryShape.HIGH_PROFILE_ARCH)
    for scale, name, k, m, c, y, ks in (
        (1, "90° headwall", 0.0083, 2.0, 0.0379, 0.69, -0.5),
        (2, "mitered to slope", 0.0300, 1.0, 0.0473, 0.75, 0.7),
        (3, "thin wall projecting", 0.0340, 1.5, 0.0496, 0.57, -0.5),
    )
)

_HDS5_CONCRETE_OPEN_BOTTOM_ARCH_INLETS = tuple(
    InletCoefficients(
        name=f"Concrete open-bottom arch, {ratio}:1 series, 90° top edge, {name}",
        chart=None,
        scale=None,
        form=InletEquationForm.WEIR,
        k=k,
        m=m,
        c=c,
        y=y,
        slope_correction=ks,
        shape=GeometryShape.CONCRETE_OPEN_BOTTOM_ARCH,
        reference=_HDS5_TABLE_A4_REF,
        applicable_materials=(CONCRETE,),
        span_to_rise_range=(0.0, 3.0) if ratio == 2 else (3.0, None),
    )
    for ratio, name, k, m, c, y, ks in (
        (2, "mitered to slope, 0° flare", 0.44, 0.74, 0.040, 0.48, 0.7),
        (2, "45° flared wingwalls", 0.47, 0.68, 0.040, 0.62, -0.5),
        (2, "headwall, 90° flare", 0.48, 0.65, 0.041, 0.57, -0.5),
        (4, "mitered to slope, 0° flare", 0.69, 0.49, 0.029, 0.95, 0.7),
        (4, "45° flared wingwalls", 0.69, 0.49, 0.027, 1.02, -0.5),
        (4, "headwall, 90° flare", 0.56, 0.62, 0.045, 0.55, -0.5),
    )
)

HDS5_ARCH_INLET_COEFFICIENTS: tuple[InletCoefficients, ...] = (
    *_HDS5_PIPE_ARCH_INLETS,
    *_HDS5_METAL_BOX_INLETS,
    *_HDS5_METAL_ARCH_INLETS,
    *_HDS5_CONCRETE_OPEN_BOTTOM_ARCH_INLETS,
)
