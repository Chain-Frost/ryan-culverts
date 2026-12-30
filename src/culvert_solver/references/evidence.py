"""Structured engineering evidence for selected culvert capabilities."""

from dataclasses import dataclass
from enum import StrEnum

from ..inlet_control.coefficients import CIRCULAR_CONCRETE_SQUARE_EDGE
from ..inlet_control.modern_box import FHWA_HRT_06_138_REFERENCE
from ..models.materials import AUSTROADS_CSP_REFERENCE, MRWA_CSP_REFERENCE, MRWA_SPEC404_REFERENCE
from ..models.results import NCHRP_734_REPRESENTATIVE_BARREL
from ..models.roadway import (
    EPA_SWMM_ROADWAY_SUBMERGENCE_DIGITISATION,
    FHWA_BRIDGE_WATERWAYS_ROADWAY_SUBMERGENCE,
    FHWA_HDS5_ROADWAY_OVERTOPPING,
    FHWA_HY8_ROADWAY_PROFILE_INTEGRATION,
)
from ..models.tailwater import FHWA_HDS5_NORMAL_DEPTH_TAILWATER
from ..outlet_control.losses import PIPE_CONCRETE_SQUARE_EDGE
from .models import SourceReference


class SourceRole(StrEnum):
    """The role of a publication in the adopted method or comparison."""

    PRIMARY_METHOD = "primary_method"
    JURISDICTIONAL_GUIDANCE = "jurisdictional_guidance"
    PROJECT_METHOD = "project_method"
    SECONDARY_TRANSCRIPTION = "secondary_transcription"
    IMPLEMENTATION_COMPARISON = "implementation_comparison"


class VerificationLevel(StrEnum):
    """Kind of evidence held for a particular behaviour and stated domain."""

    V0 = "V0"  # Experimental or unresolved
    V1 = "V1"  # Regression, implementation consistency or internal invariants
    V2 = "V2"  # Independent analytical or numerical benchmark
    V3 = "V3"  # Published or version-pinned external comparison
    V4 = "V4"  # Project-specific validation and acceptance


@dataclass(frozen=True, slots=True)
class MethodSource:
    """Existing or specifically located source and the role it serves."""

    reference: SourceReference
    role: SourceRole


@dataclass(frozen=True, slots=True)
class VerificationEvidence:
    """Bounded evidence with an executable test path or an issue locator."""

    level: VerificationLevel
    locators: tuple[str, ...]
    coverage: str
    limitation: str


@dataclass(frozen=True, slots=True)
class CapabilityEvidence:
    """Method sources, evidence and applicability for one public capability."""

    capability: str
    applicability: str
    sources: tuple[MethodSource, ...]
    verification: tuple[VerificationEvidence, ...]


_HDS5_CRITICAL_DEPTH = SourceReference(
    source_id="FHWA-HDS5-2012-EQ-1.1",
    publication="Hydraulic Design of Highway Culverts",
    edition="Third Edition, April 2012",
    locator="Equation 1.1, printed page 1.15",
    url=CIRCULAR_CONCRETE_SQUARE_EDGE.reference.url,
    applicability="Critical free-surface flow in terms of discharge, flow area and free-surface top width.",
)
_HDS5_PROFILES = SourceReference(
    source_id="FHWA-HDS5-2012-PROFILES",
    publication=_HDS5_CRITICAL_DEPTH.publication,
    edition=_HDS5_CRITICAL_DEPTH.edition,
    locator="Sections 3.1.4 and 3.5, printed pages 3.9-3.12 and 3.36-3.43",
    url=_HDS5_CRITICAL_DEPTH.url,
    applicability="Forward culvert energy balance, profile types and hydraulic control.",
)
_HDS5_CROSSING = SourceReference(
    source_id="FHWA-HDS5-2012-CROSSING-PERFORMANCE",
    publication=_HDS5_CRITICAL_DEPTH.publication,
    edition=_HDS5_CRITICAL_DEPTH.edition,
    locator="Sections 3.2 and 3.3, performance curves and multiple barrels (printed pages 3.20 and 3.26)",
    url=_HDS5_CRITICAL_DEPTH.url,
    applicability=(
        "Performance curves evaluate headwater over a range of discharges. "
        "Identical barrels can share flow equally. Unequal barrel properties or elevations require a coupled solution."
    ),
)
_HERMITE_BRIDGE = SourceReference(
    source_id="RYAN-CULVERTS-INLET-TRANSITION",
    publication="Ryan Culverts computational basis",
    edition="Project method",
    locator="Empirical relationships and transition policy",
    url="https://chain-frost.github.io/ryan-culverts/computational_basis/#empirical-relationships-and-transition-policy",
    applicability="Cubic Hermite interpolation between the supported HDS-5 unsubmerged and submerged curves.",
)
_HY8_CROSSING = SourceReference(
    source_id="HY8-8.0.1.2-HETEROGENEOUS-CROSSING",
    publication="FHWA HY-8 retained comparison",
    edition="8.0.1.2, captured with run-hy8 2026.9.8.1",
    locator="docs/validation_data/hy8_8_0_1_2_heterogeneous_crossing.csv",
    url=None,
    applicability="Six SI discharges in the retained heterogeneous crossing with constant tailwater and no roadway flow.",
)

CAPABILITY_EVIDENCE = (
    CapabilityEvidence(
        capability="critical_depth",
        applicability="Steady forward flow in a supported section, with a free surface for the critical condition.",
        sources=(MethodSource(_HDS5_CRITICAL_DEPTH, SourceRole.PRIMARY_METHOD),),
        verification=(
            VerificationEvidence(
                VerificationLevel.V2,
                ("tests/test_engineering_evidence.py::test_elliptical_quarter_depth_critical_flow",),
                "Analytical quarter-depth ellipse, checked through the numerical solve at three similarity scales.",
                "Interior free-surface solution. Crown and dry limits have separate tests.",
            ),
        ),
    ),
    CapabilityEvidence(
        capability="inlet_control",
        applicability="Match the physical entrance, geometry and coefficient case before adopting an empirical relationship.",
        sources=(
            MethodSource(CIRCULAR_CONCRETE_SQUARE_EDGE.reference, SourceRole.PRIMARY_METHOD),
            MethodSource(FHWA_HRT_06_138_REFERENCE, SourceRole.PRIMARY_METHOD),
            MethodSource(_HERMITE_BRIDGE, SourceRole.PROJECT_METHOD),
        ),
        verification=(
            VerificationEvidence(
                VerificationLevel.V3,
                ("tests/test_inlet_control.py::test_hds5_appendix_a_worked_example_benchmarks",),
                "Published HDS-5 Appendix A dimensionless benchmarks.",
                "The published branch values do not verify the project transition or the high-head extension.",
            ),
            VerificationEvidence(
                VerificationLevel.V1,
                ("tests/test_inlet_control.py::test_standard_inlet_transitions_are_monotonic_and_tangent",),
                "Transition checks across the standard coefficient catalogue.",
                "Chart 30 Scale 3 exposes a decreasing transition that the solver refuses.",
            ),
        ),
    ),
    CapabilityEvidence(
        capability="entrance_and_roughness_defaults",
        applicability="Geometry, entrance treatment, material, and applicable roughness context govern default selection.",
        sources=(
            MethodSource(PIPE_CONCRETE_SQUARE_EDGE.reference, SourceRole.PRIMARY_METHOD),
            MethodSource(MRWA_SPEC404_REFERENCE, SourceRole.JURISDICTIONAL_GUIDANCE),
            MethodSource(MRWA_CSP_REFERENCE, SourceRole.JURISDICTIONAL_GUIDANCE),
            MethodSource(AUSTROADS_CSP_REFERENCE, SourceRole.JURISDICTIONAL_GUIDANCE),
        ),
        verification=(
            VerificationEvidence(
                VerificationLevel.V1,
                ("tests/test_entrance_defaults.py", "tests/test_resolvers.py"),
                "Entrance matching, missing and overridden fields, CSP schedule and explicit fallback policy.",
                "The tests verify resolver behaviour. Confirm that the installed material and entrance match the case.",
            ),
        ),
    ),
    CapabilityEvidence(
        capability="outlet_control_and_profiles",
        applicability="Steady, forward flow in supported straight, prismatic barrels.",
        sources=(MethodSource(_HDS5_PROFILES, SourceRole.PRIMARY_METHOD),),
        verification=(
            VerificationEvidence(
                VerificationLevel.V2,
                ("tests/test_profiles.py",),
                "Independently integrated prismatic profiles and momentum-matched jump fixture.",
                "Numerical acceptance applies to the specific fixture regimes and boundaries.",
            ),
            VerificationEvidence(
                VerificationLevel.V0,
                ("https://github.com/Chain-Frost/ryan-culverts/issues/50",),
                "Unresolved control overlaps and gaps are screened in forward and inverse calculations.",
                "Physical branch selection remains unresolved for the reported boundary cases.",
            ),
        ),
    ),
    CapabilityEvidence(
        capability="crossing_and_rating",
        applicability="Parallel barrel groups sharing headwater and the applicable downstream boundary.",
        sources=(
            MethodSource(_HDS5_CROSSING, SourceRole.PRIMARY_METHOD),
            MethodSource(NCHRP_734_REPRESENTATIVE_BARREL, SourceRole.PRIMARY_METHOD),
            MethodSource(_HY8_CROSSING, SourceRole.IMPLEMENTATION_COMPARISON),
        ),
        verification=(
            VerificationEvidence(
                VerificationLevel.V3,
                ("tests/test_external_crossing_validation.py",),
                "Offline replay of version-pinned HY-8 headwater, flow split and outlet velocity.",
                "Six fixed-tailwater cases. The comparison uses the retained report precision and model-specific regimes.",
            ),
        ),
    ),
    CapabilityEvidence(
        capability="roadway_overtopping",
        applicability="Supported constant or irregular broad crests with an explicit discharge coefficient.",
        sources=(
            MethodSource(FHWA_HDS5_ROADWAY_OVERTOPPING, SourceRole.PRIMARY_METHOD),
            MethodSource(FHWA_HY8_ROADWAY_PROFILE_INTEGRATION, SourceRole.PRIMARY_METHOD),
            MethodSource(FHWA_BRIDGE_WATERWAYS_ROADWAY_SUBMERGENCE, SourceRole.PRIMARY_METHOD),
            MethodSource(EPA_SWMM_ROADWAY_SUBMERGENCE_DIGITISATION, SourceRole.SECONDARY_TRANSCRIPTION),
        ),
        verification=(
            VerificationEvidence(
                VerificationLevel.V2,
                (
                    "tests/test_roadway.py",
                    "tests/test_external_roadway_validation.py::test_free_roadway_precision_disposition_and_independent_integral",
                ),
                "Free-weir equation and independent integration of the irregular crest fixtures.",
                "Submerged comparisons remain unsupported where the external model cannot match the selected coefficient.",
            ),
        ),
    ),
    CapabilityEvidence(
        capability="manning_channel_tailwater",
        applicability="Prismatic, steady uniform-flow receiving channel without controls requiring a backwater solution.",
        sources=(MethodSource(FHWA_HDS5_NORMAL_DEPTH_TAILWATER, SourceRole.PRIMARY_METHOD),),
        verification=(
            VerificationEvidence(
                VerificationLevel.V3,
                ("tests/test_external_manning_validation.py",),
                "HEC-RAS 7.0.1 offline normal-depth comparison across four section shapes and two flow scales.",
                "Uniform-flow normal depth only, without comparison of coupled crossing hydraulics or backwater.",
            ),
        ),
    ),
)
