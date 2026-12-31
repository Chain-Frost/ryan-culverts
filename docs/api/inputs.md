# Inputs and configuration

Public types used to describe culverts, crossings, boundaries, and solver policy.

`TailwaterInput` is the public input contract for forward barrel, group, crossing, and
rating-curve solvers. It accepts either an absolute water-surface elevation in metres or a
`TailwaterBoundary` that resolves elevation and provenance for the applicable discharge.
`TailwaterRatingCurve` accepts at least two `TailwaterRatingPoint` values with strictly
increasing discharge and nondecreasing absolute elevation. It returns exact tabulated
stages or linear interpolation inside the supplied range and rejects extrapolation.

## Engineering field units

For a reporting or integration schema, use `field_units` on the public type
rather than copying a unit string into each individual result record:

```python
from culvert_solver import BarrelHydraulicResult, CulvertBarrel, field_units

assert field_units(CulvertBarrel)["length"] == "m"
assert field_units(CulvertBarrel)["roughness"] == "s/m^(1/3)"
assert field_units(BarrelHydraulicResult)["discharge"] == "m3/s"
```

The mapping is immutable and describes the numerical fields and physical
properties of the exact public type, including optional fields and homogeneous
tuples. It does not contain values, source declarations, or per-instance data.
A type without a fixed-unit mapping raises `KeyError`. An absent field is not
assumed dimensionless: nested records have separate schemas, counts and
indices are not physical units, and some values have context-dependent units.

Unit labels alone do not establish equivalence between quantities. Elevations
must use a common datum; head, depth, and differences are not absolute
elevations. Longitudinal gradients use `m/m`, and channel side slopes are
horizontal-to-vertical ratios (`1`). Neither is a percentage input.
Manning roughness and roadway weir coefficients are dimensional, not ordinary
dimensionless multipliers. Empirical inlet constants and their dimensionless
flow parameters and loss coefficients remain tied to their equations,
applicability and original sources. For example, HDS-5 q* uses the source's
SI normalisation Ku = 1.811 for Q/(A sqrt(D)); the modern-box flow parameter
uses Q/(A sqrt(g D)). Both are treated as dimensionless by their respective
equations, not interchangeable quantities. Where `entrance_loss_coefficient` is an
object, the unit applies to its numeric coefficient only.

The API retains the original SI-float contract, with documented source units
for catalogue records (e.g. HY-8 oval source inches and square feet, CSP
nominal diameter millimetres), a percent difference diagnostic, and headwall
skew degrees. These are labels for existing values, not a change in units.
There is no general conversion or unit-library dependency. Project/file import
conversion and original/adopted unit evidence remain the responsibility of
the consumer at its input boundary.

## Standard culvert defaults

When inlet-control coefficients and entrance-loss coefficients are omitted, the default
solver configuration resolves the following common physical arrangements from geometry and
material:

<!-- generated-standard-culvert-defaults -->

Generic `CONCRETE` selects the pipe or box arrangement by geometry. Boxes
with corner fillets use the same defaults as rectangular boxes.

### Selecting a physical entrance

See [FHWA arch and metal box entrances](../research/fhwa_arch_entrances.md) for the treatment-specific records and their limits.

A function argument takes precedence over the corresponding barrel value.
If one field is missing, the solver first looks for a matching standard
record in FHWA HDS-5 Tables A.1 and C.2. It uses the configured default
when no applicable match exists. The standalone inlet calculation uses
the same resolver with the library configuration.

The supported pairs are projecting, headwall and mitered CSP, square-edge
and groove-end concrete pipe with a headwall, and concrete boxes with
parallel or 30–75° flared wingwalls. Both directions use the complete
catalogue record. Numeric loss factors, including zero, and custom records
remain independent. Supply both values for nonstandard treatments.

For example, specifying only `CIRCULAR_CMP_HEADWALL` on a circular CSP
now selects `PIPE_CMP_LOSS_HEADWALL` with `Ke = 0.5`. Earlier versions
used the projecting loss of `0.9` in this case. Conversely, the typed
headwall loss selects the headwall inlet. A numeric `0.5` alone leaves
the projecting inlet in place. Inspect `matched_treatment` in the inferred
selection's basis and its source reference to audit the choice.

`SolverConfiguration(default_circular_cmp_inlet=CIRCULAR_CMP_HEADWALL)`
sets the project default pair. Solves using those defaults report their
geometry-based selection basis. A configuration stores both fields.
When using `dataclasses.replace`, change both fields together because
it passes through the previous value of every unchanged field.

Explicit records remain in effect if they disagree. Check the
`entrance_treatment_conflict` advisory on the hydraulic result when
catalogue materials disagree or the selected records have no confirmed
pairing. Shape violations and incompatible concrete ellipse materials
remain errors. A custom record still needs a separate applicability review.

### Roughness and applicability

For CSP roughness, an explicit
project/manufacturer value wins; otherwise an explicit diameter/corrugation pair uses the
MRWA table. Diameter-only standard MRWA CSP uses the Specification 404 corrugation before
the MRWA table. Other unresolved CSP context fails closed unless `allow_documented_fallback=True`
explicitly accepts Austroads `n = 0.024` for plain or unpaved small-corrugation
corrugated metal pipe; the selection then carries an applicability notice.
HDPE does not receive an automatic inlet/loss arrangement.

For a [three-radius pipe arch](../computational_basis.md#three-radius-pipe-arch), supply the internal rise and all three radii in metres. No pipe-arch inlet or entrance-loss defaults are available.

For horizontal and vertical ellipses, including HY-8 source-reconstructed concrete
ovals, the inlet and entrance-loss treatments must be specified explicitly.
The built-in `HORIZONTAL_ELLIPSE_CONCRETE_*` and
`VERTICAL_ELLIPSE_CONCRETE_*` coefficient records apply only to
`CONCRETE` and `CONCRETE_PIPE`. These records carry
`concrete_pipe_only=True`; the resolver and direct inlet-control API reject them
for steel, concrete-box or otherwise incompatible material specifications.
A project-sourced custom coefficient can instead be supplied explicitly with
its own provenance and documented material applicability. Shape matching
alone does not establish that an empirical coefficient is suitable.

### Default audit

Read the [generated parameter and publication register](builtins.md) alongside
the default entrance table above. The entrance table is generated from
`DEFAULT_SOLVER_CONFIGURATION` and includes the source locators, chart and scale.
After a solve, use the selection records on `BarrelHydraulicResult` to inspect
the selected values, basis, provenance, and applicability notices.

| Input | When omitted or unresolved | Audit evidence |
| --- | --- | --- |
| Inlet and entrance loss | Resolve an applicable paired treatment or use the configured geometry/material defaults. Explicit values take precedence and a numeric loss by itself establishes no entrance geometry. | Inlet and entrance-loss selections and the treatment advisory on the result |
| Barrel roughness | Supply roughness to the barrel or first run the appropriate material/CSP resolver. CSP and HDPE generic fallbacks require opt-in. | Roughness selection with applicable source and notices when attached to the barrel |
| Outlet exit loss | Use HDS-5 Equation 3.4c's standard reservoir/pool coefficient when the downstream receiving velocity is negligible. | `STANDARD_EXIT_LOSS_SELECTION` and the resolved exit-loss selection |
| Tailwater | Supply stage or an explicit downstream boundary, using the receiving flow and a common elevation datum. | Tailwater method, source and input-specific provenance on the result |
| Roadway discharge coefficient | Supply an explicit coefficient when modelling roadway flow. | Selected crest/surface input and coefficient provenance where supplied |

See the [capability evidence](../validation.md#capability-evidence) for the
applicability and verification boundaries.

### Canonical CSP barrel construction

`CulvertBarrel.roughness` remains an explicit SI input. The core barrel dataclass does
not silently resolve material roughness because the selected value, source, and
applicability notices are part of the engineering input record. Resolve the roughness
first, then attach the complete selection to the barrel:

```python
roughness = resolve_manning_roughness(
    CORRUGATED_STEEL,
    nominal_diameter_mm=1200,
)

barrel = CulvertBarrel(
    geometry=CircularGeometry.from_mm(1200),
    length=20.0,
    inlet_invert=10.0,
    outlet_invert=9.8,
    roughness=roughness.value,
    material=CORRUGATED_STEEL,
    roughness_selection=roughness,
)

result = solve_barrel_hydraulics(
    barrel,
    discharge=1.0,
    tailwater=9.8,
)
```

For the adopted MRWA schedule in this release, the example resolves to `n = 0.020`
and retains both the MRWA roughness source and the notice that the standard
Specification 404 corrugation was assumed. Explicit project/manufacturer roughness or
an explicit corrugation takes precedence. Broader CSP product schedules and presets are
outside this PR and can be added separately.

Roadway overtopping accepts either a constant-elevation `RoadwayWeir` or an irregular
`RoadwayProfileWeir`. Irregular profiles use a `RoadwayCrestProfile` of strictly increasing
`RoadwayCrestPoint` station/elevation coordinates. Free overflow does not require a surface
class. Downstream-submerged roadway flow requires `RoadwaySurface.PAVED` or
`RoadwaySurface.GRAVEL`, because the implemented correction is limited to those sourced
FHWA relationships. The correction is bounded to a local downstream/upstream head ratio of
0.99. Ratios between 0.99 and equal stage fail closed rather than extrapolating the sourced
curve; exactly equal upstream and downstream water levels produce zero roadway flow. For a
crossing, the common-headwater solve is bounded to this same supported domain and rejects a
requested discharge below the minimum evaluable submerged-roadway capacity.

::: culvert_solver
    options:
      members:
        - field_units
        - CircularGeometry
        - HorizontalEllipseGeometry
        - PipeArchGeometry
        - TabulatedGeometry
        - Hy8ConcreteOvalGeometry
        - HY8_CONCRETE_OVALS
        - Hy8ConcreteOvalSize
        - VerticalEllipseGeometry
        - RectangularGeometry
        - FilletedRectangularGeometry
        - CrossSectionGeometry
        - CulvertBarrel
        - CulvertGroup
        - CulvertCrossing
        - CulvertInventory
        - CulvertInventoryItem
        - RoadwayWeir
        - RoadwayProfileWeir
        - RoadwayCrestProfile
        - RoadwayCrestPoint
        - RoadwaySurface
        - RoadwayOvertoppingInput
        - TailwaterBoundary
        - TailwaterCondition
        - TailwaterInput
        - ManningChannelTailwater
        - TailwaterRatingCurve
        - TailwaterRatingPoint
        - OpenChannelSection
        - RectangularChannel
        - TrapezoidalChannel
        - CulvertMaterial
        - InletCoefficients
        - HDS5_ARCH_INLET_COEFFICIENTS
        - HDS5_PIPE_ARCH_ENTRANCE_LOSSES
        - EntranceLossCoefficient
        - ModernBoxInlet
        - SolverConfiguration
        - RootTolerances
        - SourceReference
        - ControlType
        - GeometryShape
        - CspCorrugation
        - InletEquationForm
        - BoxCrownTreatment
        - BoxWingwallTreatment
      show_root_heading: false
      heading_level: 2
