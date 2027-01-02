"""Discoverable units for public engineering records; independent of solver arithmetic."""

from collections.abc import Mapping
from types import MappingProxyType

from ..channel.geometry import RectangularChannel, TrapezoidalChannel
from ..channel.uniform import ChannelNormalDepthResult
from ..geometry.base import CrossSectionGeometry
from ..geometry.circular import CircularGeometry
from ..geometry.elliptical import HorizontalEllipseGeometry, VerticalEllipseGeometry
from ..geometry.filleted_rectangular import FilletedRectangularGeometry
from ..geometry.hy8_oval import Hy8ConcreteOvalGeometry
from ..geometry.hy8_oval_catalogue import Hy8ConcreteOvalSize
from ..geometry.pipe_arch import PipeArchGeometry
from ..geometry.rectangular import RectangularGeometry
from ..geometry.tabulated import TabulatedGeometry
from ..hydraulics.critical import CriticalDepthResult
from ..hydraulics.normal import NormalDepthResult
from ..inlet_control.coefficients import InletCoefficients
from ..inlet_control.modern_box import ModernBoxInlet, ModernBoxInletCoefficients, ModernBoxInletResult
from ..inlet_control.solver import InletControlResult
from ..models.barrel import CulvertBarrel
from ..models.collection import AdoptedParameterSet, CrossingSummary, GroupSummary
from ..models.crossing import CulvertCrossing
from ..models.group import CulvertGroup
from ..models.materials import CspManningEntry, CulvertMaterial, ManningRoughnessSelection
from ..models.results import BarrelHydraulicResult, CrossingHydraulicResult, GroupHydraulicResult, HeadLossComponents
from ..models.roadway import RoadwayCrestPoint, RoadwayCrestProfile, RoadwayProfileWeir, RoadwayWeir
from ..models.tailwater import (
    ManningChannelTailwater,
    TailwaterCondition,
    TailwaterRatingCurve,
    TailwaterRatingPoint,
    TailwaterResolution,
)
from ..numerical.tolerances import RootTolerances
from ..outlet_control.full_flow import FullFlowOutletResult
from ..outlet_control.losses import EntranceLossCoefficient, ExitLossSelection
from ..outlet_control.partial_flow import PartialFlowOutletResult
from ..profiles.direct_step import InletControlProfile, ProfilePoint, WaterSurfaceProfile
from ..profiles.longitudinal import HydraulicProfilePoint, LongitudinalHydraulicProfile
from ..roadway.overtopping import (
    RoadwayOvertoppingResult,
    RoadwayOvertoppingSegmentResult,
    RoadwaySubmergenceCorrection,
)
from ..solver.rating_curve import RatingCurvePoint, RatingCurveResult
from ..solver.resolvers import EntranceLossSelection
from ..uncertainty import HydraulicUncertaintyUnit

_M = "m"
_AREA = "m2"
_DISCHARGE = HydraulicUncertaintyUnit.CUBIC_METRE_PER_SECOND.value
_VELOCITY = "m/s"
_SLOPE = "m/m"
_ONE = HydraulicUncertaintyUnit.DIMENSIONLESS.value
_MANNING = HydraulicUncertaintyUnit.SECOND_PER_METRE_ONE_THIRD.value
_WEIR = "m^(1/2)/s"
_SECTION_FACTOR = "m^(8/3)"


def _schema(*groups: tuple[str, tuple[str, ...]]) -> Mapping[str, str]:
    return MappingProxyType({name: unit for unit, names in groups for name in names})


_GEOMETRY = (_M, ("span", "rise", "wetted_perimeter_full", "hydraulic_radius_full"))
_GEOMETRY_AREA = (_AREA, ("area_full",))

_FIELD_UNITS: dict[type[object], Mapping[str, str]] = {
    # Geometry dimensions and properties (including source catalogue exceptions).
    CrossSectionGeometry: _schema(_GEOMETRY, _GEOMETRY_AREA),
    CircularGeometry: _schema(_GEOMETRY, _GEOMETRY_AREA, (_M, ("diameter",))),
    RectangularGeometry: _schema(_GEOMETRY, _GEOMETRY_AREA),
    HorizontalEllipseGeometry: _schema(_GEOMETRY, _GEOMETRY_AREA),
    PipeArchGeometry: _schema(_GEOMETRY, _GEOMETRY_AREA, (_M, ("bottom_radius", "top_radius", "corner_radius"))),
    TabulatedGeometry: _schema(_GEOMETRY, _GEOMETRY_AREA, (_M, ("stations",))),
    VerticalEllipseGeometry: _schema(_GEOMETRY, _GEOMETRY_AREA),
    FilletedRectangularGeometry: _schema(_GEOMETRY, _GEOMETRY_AREA, (_M, ("fillet",))),
    Hy8ConcreteOvalGeometry: _schema(
        _GEOMETRY, _GEOMETRY_AREA, (_AREA, ("shape_db_area_full",)), ("%", ("shape_db_area_difference_percent",))
    ),
    Hy8ConcreteOvalSize: _schema(
        ("in", ("span_in", "rise_in", "bottom_radius_in", "top_radius_in", "corner_radius_in", "half_rise_in")),
        ("ft2", ("area_ft2",)),
        (_MANNING, ("manning_n",)),
    ),
    RectangularChannel: _schema((_M, ("bottom_width",))),
    TrapezoidalChannel: _schema((_M, ("bottom_width",)), (_ONE, ("left_side_slope", "right_side_slope"))),
    # Public configuration and resolved engineering parameters.
    CulvertBarrel: _schema(
        (_M, ("length", "inlet_invert", "outlet_invert", "inlet_crown", "outlet_crown", "drop")),
        (_SLOPE, ("slope",)),
        (_MANNING, ("roughness",)),
        (_ONE, ("entrance_loss_coefficient",)),
    ),
    CulvertGroup: _schema((_M, ("total_span",)), (_AREA, ("total_full_area",))),
    CulvertCrossing: _schema(
        (
            _M,
            (
                "max_inlet_invert",
                "max_outlet_invert",
                "min_headwater_reference_elevation",
                "min_inlet_invert",
                "min_outlet_invert",
            ),
        ),
        (_AREA, ("total_full_area",)),
    ),
    CulvertMaterial: _schema((_MANNING, ("typical_n", "range_n"))),
    CspManningEntry: _schema(("mm", ("nominal_diameter_mm",)), (_MANNING, ("manning_n",))),
    ManningRoughnessSelection: _schema((_MANNING, ("value",))),
    AdoptedParameterSet: _schema((_MANNING, ("roughness",))),
    EntranceLossCoefficient: _schema((_ONE, ("ke",))),
    EntranceLossSelection: _schema((_ONE, ("ke",))),
    ExitLossSelection: _schema((_ONE, ("ko",))),
    # Empirical inlet constants remain tied to their adopted equation/source;
    # the recorded values are not transferable physical measurements.
    InletCoefficients: _schema(
        (_ONE, ("k", "m", "c", "y", "slope_correction", "span_to_rise_range")), (_M, ("required_corner_radius",))
    ),
    ModernBoxInlet: _schema(
        ("degree", ("headwall_skew_degrees",)),
        (_M, ("corner_fillet",)),
        (_AREA, ("net_opening_area",)),
        (_ONE, ("span_to_rise_ratio",)),
    ),
    ModernBoxInletCoefficients: _schema((_ONE, ("ke", "k1", "m1", "k2", "m2", "c", "y", "polynomial"))),
    RoadwayCrestPoint: _schema((_M, ("station", "elevation"))),
    RoadwayCrestProfile: _schema((_M, ("crest_length", "minimum_crest_elevation"))),
    RoadwayWeir: _schema(
        (_M, ("crest_elevation", "crest_length", "minimum_crest_elevation")),
        (_WEIR, ("discharge_coefficient",)),
    ),
    RoadwayProfileWeir: _schema(
        (_M, ("crest_elevation", "crest_length", "minimum_crest_elevation")),
        (_WEIR, ("discharge_coefficient",)),
    ),
    TailwaterCondition: _schema((_M, ("elevation",))),
    TailwaterRatingPoint: _schema((_M, ("elevation",)), (_DISCHARGE, ("discharge",))),
    TailwaterRatingCurve: _schema((_DISCHARGE, ("min_discharge", "max_discharge"))),
    ManningChannelTailwater: _schema(
        (_M, ("channel_invert_elevation",)),
        (_MANNING, ("roughness",)),
        (_SLOPE, ("friction_slope",)),
    ),
    TailwaterResolution: _schema(
        (_M, ("elevation", "channel_invert_elevation", "depth")),
        (_DISCHARGE, ("discharge",)),
        (_MANNING, ("roughness",)),
        (_SLOPE, ("friction_slope",)),
    ),
    # Root x_abs, residual_abs and root/bracket/residual are calculation-specific.
    RootTolerances: _schema((_ONE, ("x_rel",))),
    # Public hydraulic outputs, including optional values and profile coordinates.
    CriticalDepthResult: _schema((_M, ("depth", "specific_energy")), (_ONE, ("froude_number",))),
    NormalDepthResult: _schema(
        (_M, ("depth",)),
        (_VELOCITY, ("velocity",)),
        (_ONE, ("froude_number",)),
        (_SECTION_FACTOR, ("conveyance",)),
    ),
    ChannelNormalDepthResult: _schema(
        (_M, ("depth", "wetted_perimeter", "top_width", "hydraulic_radius")),
        (_AREA, ("area",)),
        (_VELOCITY, ("velocity",)),
        (_ONE, ("froude_number",)),
        (_SECTION_FACTOR, ("section_factor",)),
        (_DISCHARGE, ("conveyance",)),
    ),
    InletControlResult: _schema(
        (_M, ("headwater_depth", "headwater_elevation", "critical_depth", "specific_energy")),
        (_DISCHARGE, ("discharge",)),
        (_ONE, ("flow_parameter", "headwater_ratio")),
    ),
    ModernBoxInletResult: _schema(
        (_M, ("headwater_depth",)),
        (_DISCHARGE, ("discharge",)),
        (_ONE, ("flow_parameter", "headwater_ratio")),
    ),
    FullFlowOutletResult: _schema(
        (
            _M,
            (
                "headwater_depth",
                "headwater_elevation",
                "tailwater_elevation",
                "tailwater_depth",
                "critical_depth",
                "barrel_rise",
                "effective_tailwater_depth",
                "hydraulic_grade_elevation_outlet",
                "entrance_loss",
                "friction_loss",
                "exit_loss",
                "total_head_loss",
                "velocity_head",
                "energy_grade_elevation_inlet",
            ),
        ),
        (_VELOCITY, ("velocity",)),
    ),
    PartialFlowOutletResult: _schema(
        (
            _M,
            (
                "headwater_depth",
                "headwater_elevation",
                "tailwater_elevation",
                "tailwater_depth",
                "critical_depth",
                "normal_depth",
                "barrel_rise",
                "inlet_depth",
                "outlet_depth",
                "entrance_loss",
                "full_flow_length",
            ),
        ),
    ),
    BarrelHydraulicResult: _schema(
        (
            _M,
            (
                "headwater_elevation",
                "headwater_depth",
                "tailwater_elevation",
                "tailwater_depth",
                "outlet_depth",
                "critical_depth",
                "normal_depth",
                "outlet_sequent_depth",
                "hydraulic_jump_station",
                "full_flow_length",
                "inlet_control_headwater_elevation",
                "outlet_control_headwater_elevation",
                "full_flow_headwater_elevation",
            ),
        ),
        (_DISCHARGE, ("discharge",)),
        (_VELOCITY, ("velocity_outlet",)),
        (_MANNING, ("adopted_roughness",)),
    ),
    GroupHydraulicResult: _schema((_DISCHARGE, ("total_discharge", "barrel_discharge"))),
    CrossingHydraulicResult: _schema(
        (_M, ("headwater_elevation", "tailwater_elevation")),
        (_DISCHARGE, ("total_discharge", "culvert_discharge", "roadway_discharge", "discharge_residual")),
    ),
    HeadLossComponents: _schema((_M, ("entrance", "friction", "exit", "total"))),
    RoadwayOvertoppingResult: _schema(
        (_M, ("headwater_elevation", "tailwater_elevation", "upstream_head")),
        (_DISCHARGE, ("discharge",)),
    ),
    RoadwayOvertoppingSegmentResult: _schema(
        (
            _M,
            (
                "interval_start_station",
                "interval_end_station",
                "integration_station",
                "effective_length",
                "crest_elevation",
                "upstream_head",
                "downstream_head",
                "physical_interval_length",
            ),
        ),
        (_DISCHARGE, ("discharge",)),
        ("m2/s", ("unit_discharge",)),
        (_WEIR, ("effective_discharge_coefficient",)),
        (_ONE, ("submergence_factor", "submergence_ratio")),
    ),
    RoadwaySubmergenceCorrection: _schema((_ONE, ("ratio", "factor"))),
    ProfilePoint: _schema(
        (
            _M,
            (
                "station",
                "invert_elevation",
                "crown_elevation",
                "water_depth",
                "water_surface_elevation",
                "velocity_head",
                "energy_grade_elevation",
            ),
        ),
        (_VELOCITY, ("velocity",)),
        (_SLOPE, ("friction_slope",)),
        (_ONE, ("froude_number",)),
    ),
    WaterSurfaceProfile: _schema(
        (
            _M,
            (
                "inlet_depth",
                "inlet_headwater_depth",
                "inlet_headwater_elevation",
                "outlet_depth",
                "profile_limit_station",
                "full_flow_length",
            ),
        ),
        (_VELOCITY, ("inlet_velocity",)),
    ),
    InletControlProfile: _schema(
        (_M, ("inlet_depth", "outlet_depth", "outlet_sequent_depth", "hydraulic_jump_station"))
    ),
    HydraulicProfilePoint: _schema(
        (
            _M,
            (
                "station",
                "invert_elevation",
                "crown_elevation",
                "water_surface_elevation",
                "hydraulic_grade_elevation",
                "energy_grade_elevation",
                "velocity_head",
                "cumulative_friction_loss",
            ),
        ),
        (_VELOCITY, ("velocity",)),
        (_SLOPE, ("friction_slope",)),
    ),
    LongitudinalHydraulicProfile: _schema((_M, ("transition_stations", "entrance_loss", "friction_loss", "exit_loss"))),
    RatingCurvePoint: _schema(
        (_M, ("headwater_elevation", "headwater_depth", "tailwater_elevation", "tailwater_depth")),
        (_DISCHARGE, ("discharge", "discharge_residual")),
        (_VELOCITY, ("outlet_velocity",)),
    ),
    RatingCurveResult: _schema((_DISCHARGE, ("min_discharge", "max_discharge"))),
    CrossingSummary: _schema(
        (_M, ("headwater_elevation", "tailwater_elevation", "roadway_crest_elevation")),
        (_AREA, ("total_full_area",)),
        (_DISCHARGE, ("total_discharge", "roadway_discharge")),
    ),
    GroupSummary: _schema(
        (_M, ("headwater_elevation", "hydraulic_jump_station", "full_flow_length")),
        (_DISCHARGE, ("total_discharge", "barrel_discharge")),
        (_VELOCITY, ("outlet_velocity",)),
    ),
}


def field_units(model_type: type[object]) -> Mapping[str, str]:
    """Return immutable canonical unit labels for a supported public engineering type.

    The mapping contains named numerical fields and selected public properties,
    not instance values or inferred units. Tuple-valued physical fields use the
    stated unit for every element. A missing field does not imply dimensionless
    data: units may be dynamic or the field may carry no engineering quantity.
    Types without a registered fixed-unit schema raise KeyError.

    These are native field units, normally SI, with explicitly documented
    source-catalogue and degree exceptions. Labels describe units only, not
    conversion, datum identity, semantic equivalence or empirical applicability.
    """
    return _FIELD_UNITS[model_type]
