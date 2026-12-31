# Computational basis

Status: Phase 0 research basis closed 2026-09-09. HDS-5 equation and table
transcriptions used by the current code have been checked. Research completion does not
make the combined solver engineering-validated; the remaining validation and external
comparison tasks are tracked separately.

## Source hierarchy and scope

Use FHWA HDS-5 (third edition, April 2012) as the starting culvert reference.
Evaluate refinements against the publications in [references](references.md).
External software is an implementation comparison, not the definition of truth.

The completed source review adopts the following method dispositions:

- Bodhaine's six types define physical classification evidence, not production equations
  or a one-to-one mapping to every extended HY-8 profile label.
- Corrected FHWA-HRT-06-138 coefficients apply only to their recorded box inlet geometry,
  barrel count, span-to-rise range, fillets, bevels, and skew. CS-013 implements that
  context and fails closed on unmatched Figure 93 configurations. Its Table 12 polynomial
  is limited to approximately
  `0.4 < HW/D < 2.3`; it is not HY-8's recomputed South Dakota-box curve.
- NCHRP 734 supports the current representative-barrel total-flow architecture within its
  tested limitations. Its Borda-Carnot outlet refinement is deferred because the initial
  reservoir/pool boundary has no downstream channel area. Slipline, buried-invert,
  depth-varying, and composite roughness are separated into CS-030 through CS-033. Original
  NCHRP embedded-
  culvert coefficients are rejected for implementation because the HY-8-bundled correction
  documents a dimensionless-discharge error and false 50% embedded beveled data. The
  correction's synthetic high-flow extension is also not adopted as primary evidence.
- Austroads AGRD05B-23 supplies Australian design context, including allowable
  headwater, blockage, outlet velocity, scour, multiple-event checking, and reporting.
  Austroads AGRD05A-24 edition 2.2 Table 6.4 also supplies the generic CSP roughness
  fallback of `n = 0.024` for plain or unpaved small-corrugation corrugated metal pipe
  or pipe-arch. The more-specific MRWA diameter/corrugation table takes precedence.
  For diameter-only standard MRWA CSP, Specification 404 supplies the standard corrugation
  needed to use that table. Austroads does not displace the HDS-5 computational
  baseline. Its convention of assigning a
  near-crown Froude number to full flow is rejected for the computational core: Froude
  number remains undefined for a pressurised closed section.
- HY-8 v8.0 method documentation and executable 8.0.1.2 results are pinned comparison
  evidence. They do not define a local coefficient, transition, or acceptance tolerance.

Fixture-ready source records and the limits of their use are in
[`research/fixture_candidates.md`](research/fixture_candidates.md).

The first hydraulic scope was steady, forward flow through straight, prismatic
circular and rectangular barrels with specified absolute headwater/tailwater elevations
in a common datum. Negligible reservoir approach and receiving-water velocity remain
explicit simplifications; channel approach sections and their energy correction require a
later contract. Roadway overtopping was outside that first solver release and has since
been added under CS-028 with explicit applicability limits. Adverse-slope solutions,
reverse flow and barrel junctions remain outside the supported scope. Models may represent
a horizontal barrel; normal depth at zero slope must not be invented for positive discharge.

These are project decisions, not claims that the excluded cases lack solutions.
An unsupported case must raise a structured error rather than silently selecting
a different hydraulic model. NCHRP 734 supports representative-barrel
superposition for most total-flow calculations, but reports nonuniform-approach
differences up to 10%, depressed-barrel average-flow differences up to about 4%,
and individual-barrel differences up to about 7%. These limitations matter where
local barrel performance is the design criterion.

## SI hydraulic primitives to implement after geometry

With flow area A, wetted perimeter P, free-surface top width T, discharge Q,
gravity g and Manning roughness n:

```text
R = A / P
V = Q / A
hydraulic_depth = A / T
velocity_head = V^2 / (2*g)
Fr^2 = Q^2*T / (g*A^3)                 [uniform velocity distribution]
E = y + Q^2 / (2*g*A^2)               [alpha = 1]
Q_normal = A*R^(2/3)*sqrt(S0) / n     [SI Manning, uniform flow]
Sf = (n*Q / (A*R^(2/3)))^2
hf = L*Sf                             [constant area/roughness]
h_local = K*V_reference^2 / (2*g)
M(y) = Q^2/(g*A(y)) + integral(A(z), z=0..y) [momentum function]
```

HDS-5 section 3.1.4, printed pages 3.9–3.12 (local PDF pages 91–94), provides
velocity, entrance/friction/exit losses and energy balance, equations 3.1–3.7.
Critical depth is the stationary-specific-energy solution, equivalently Fr = 1
under the assumptions above; it must be solved from geometry and discharge.
Normal-depth solvers must identify admissible branches rather than assuming
the circular Manning conveyance curve is monotone up to the crown.

For a circle of radius r at depth y, the segment angle is
`theta = 2*acos((r-y)/r)`, area is `r^2*(theta-sin(theta))/2`, wetted perimeter
is `r*theta`, and surface chord is `2*sqrt(y*(2*r-y))` for `0 < y < 2*r`.
These analytical geometry identities need cancellation/limiting-case tests.

For an ellipse with semi-span `a`, semi-rise `b`, and normalized vertical coordinate
`eta = 2y/D - 1`, the partial area is
`A = ab*(eta*sqrt(1-eta^2) + asin(eta) + pi/2)` and top width is
`T = 2a*sqrt(1-eta^2)`. The incomplete ellipse perimeter has no elementary closed form;
the implementation integrates the exact arc-length integrand with deterministic composite
Simpson quadrature. Horizontal and vertical classes are distinct so empirical inlet
applicability cannot silently cross orientations.

Geometry conventions are a Phase 2 gate: distinguish a surface approaching the
crown from a pressurised closed section. Do not reuse the old circular top width
of one diameter at full depth. Hydraulic depth and Froude number are undefined
for a pressurised section and should not be manufactured from full-barrel radius.

## Outlet losses and profile requirements

HDS-5 equation 3.4b lists friction prefactors 29 in English units and 19.63 in SI.
The new solver will use the direct SI Manning friction slope above instead of
transplanting a prefactor from an English-unit implementation.

Exit loss requires an explicitly identified downstream velocity/reference area.
HDS-5 equations 3.4c–3.4e describe different assumptions. Do not derive barrel
outlet velocity merely by dividing flow by the tailwater-wetted barrel area.

HDS-5 describes the effective outlet depth `(dc + D)/2` as an approximation;
section 3.1.4 states that backwater calculations are required for low headwater.
Therefore it does not replace a free-surface profile in the production solver.

Direct step is the adopted production method for monotonic S1, S2, M1, M2, and H2
profiles in the currently supported prismatic circular, elliptical, and rectangular barrels. Depth is a
stable integration coordinate for those branches and directly locates normal-depth and
crown limits. Standard step is reserved as an independent spatial-coordinate validation
method and for future non-prismatic geometry; it is not currently a second production
solver. Hydraulic jumps use momentum matching between independently routed S1 and S2
branches rather than attempting to integrate through the discontinuity.

HEC-RAS's [outlet-control energy formulation][hec-outlet] is an independent
methodology reference for boundary energy accounting and candidate conditions.

## Empirical relationships and transition policy

The implemented inlet constants were checked against HDS-5 Appendix A, Table A.1
(local PDF page 197), with horizontal/vertical concrete ellipse constants taken from
Table A.2 discontinued Charts 29 and 30, and the implemented entrance-loss constants
against Appendix C,
Table C.2 (local PDF page 216). Equation form, unit conversion, chart/scale, entrance
geometry, locator and shape applicability are represented in typed records. The box-report
(FHWA-HRT-06-138) and NCHRP 734 coefficients have been extracted into `docs/research/`, providing
expanded parameters for slip-lined culverts and modern box geometries. Transcription is not
the same as engineering acceptance; assess applicability before adding these to the catalogue.

HDS-5 Appendix A, printed page A.1 (local PDF page 190), describes the transition as a
smooth curve drawn between and tangent to the unsubmerged and submerged curves. Printed
page A.6 states that the nomograph transition was drawn by hand, so no reproducible digital
algorithm is prescribed. The adopted project method is a cubic Hermite bridge over
`3.5 <= q* <= 4.0`, using the value and first derivative of each bounding curve. For Form
1, the lower tangent includes the exact critical-specific-energy derivative. It is C1
continuous when supported. The exact minimum of the cubic derivative is checked;
nonmonotonic bridges fail closed without altering published constants or endpoint slopes.
For example, Chart 30 Scale 3 (vertical concrete ellipse, groove end projecting) fails
this check for a 1.2 m span and 2.4 m rise. Its empirical unsubmerged and submerged
branches remain evaluable, but the transition requires a separately justified method.
This is a deterministic implementation of the HDS-5 tangency requirement, not a claim of
exact HY-8 polynomial or hand-drawn-nomograph equivalence.

HDS-5 Section 3.5.2, printed page 3.39 (local PDF page 121), states that its laboratory
inlet-control curves cover `0.5 <= HW/D <= 3.0`. Below `0.5`, a general weir equation is
fitted at the boundary; above `3.0`, a general orifice equation is fitted at the boundary.
The project evaluates the direct Appendix A Equation A.3 relationship above that range but
marks every such result with `inlet_control_high_head_extension`. Results above `HW/D =
10` receive the additional `inlet_control_extreme_headwater` review warning. These numeric
extensions are available for sensitivity and comparison work; the warnings prevent them
from appearing ordinarily validated. HY-8's version-specific `**` report marker motivated
the conservative extreme-review threshold but is not the source of the `HW/D = 3`
applicability boundary.

The [HEC-RAS inlet page][hec-inlet] renders the submerged slope term with an
apparent equality-sign error. Verify the typeset primary equation before use.
SWMM's inlet transition is an implementation choice to investigate, not an
automatically adopted continuous-regime model.

## Current implementation boundary

Default selection follows the typed-context policy in CS-002. Current MRWA Design
Procedure version 2E, Table 2.1 supplies distinct smooth reinforced-concrete pipe and box
ranges; Table 2.2 supplies diameter/corrugation-specific CSP values. The MRWA Part 5B
supplement requires plastic-pipe Manning roughness from the applicable manufacturer.
Accordingly, generic concrete roughness and missing material context fail explicitly,
while a plastic HDS-5 laboratory value is available only through a deliberate fallback
flag with structured applicability notices. Elliptical inlet-control and entrance-loss
records are source-backed catalogue choices, not geometry/material defaults: the actual
ellipse inlet treatment must be supplied explicitly because square-edge, groove-ended,
and projecting configurations are hydraulically distinct. Hydraulic defaults and
construction compliance remain separate decisions. No HY-8 fallback value has been adopted.

The repository implements circular, horizontal/vertical elliptical, and rectangular geometry,
hydraulic primitives,
critical and normal depth, selected HDS-5 inlet and loss coefficients, provisional
inlet/outlet control, direct-step profiles, barrel/group/crossing solvers, rating curves,
and roadway overtopping for both constant and piecewise-linear irregular crests. Roadway
flow follows HDS-5 Section 3.1.5 Equation 3.9 in SI units:

```text
Q_roadway = C_d L H_wr^1.5
```

The caller must supply the SI coefficient selected for the actual roadway geometry and
overtopping depth. Constant crests use the direct equation. Irregular profiles are split at
hydraulic-level crossings and integrated horizontally using the four-point Gaussian
procedure documented in FHWA HY8; each weighted contribution retains its source interval,
integration station, effective length, crest elevation, local heads, discharge and source
provenance. The crossing solver adds roadway flow to the independently calculated
culvert-group flows at a common headwater.

When downstream water is above a local roadway crest, paved or gravel submergence uses the
source-traceable digital ordinates attributed to FHWA/RD-86/108 and recorded by EPA SWMM.
The implemented interpolation is deliberately bounded to
`downstream_head / upstream_head <= 0.99`. The source digitisation also contains an
ordinate at ratio `1.00`, but applying its nonzero factor in this static capacity solver
would imply positive discharge when the upstream and downstream water levels are equal.
That ordinate is therefore not used. Ratios between `0.99` and equal stage fail closed
rather than extrapolating or inventing a decay relation; exactly equal upstream and
downstream water levels return zero roadway flow. A submerged roadway requires an explicit
`RoadwaySurface.PAVED` or `RoadwaySurface.GRAVEL`. Reverse roadway flow is not supported.

The initial discharge-dependent tailwater option is a prismatic-channel normal-depth
boundary. For bottom width `b`, left and right horizontal-to-vertical side slopes `zL`
and `zR`, and depth `y`, it uses:

```text
A = b y + 0.5 (zL + zR) y^2
P = b + y sqrt(1 + zL^2) + y sqrt(1 + zR^2)
T = b + (zL + zR) y
Q = (1/n) A (A/P)^(2/3) sqrt(Sf)
```

The solver brackets and solves `Q(y) - Qtarget = 0` with Brent's method, then returns
`tailwater elevation = channel invert elevation + y`. `Sf` remains explicitly the
friction/energy slope; using bed slope estimates it only under uniform flow. Consistent
with HDS-5 Section 1.4.4, this is an approximation for a downstream channel without a
controlling backwater influence. It is not valid as a general reach model for downstream
impoundment, constriction, junction, tidal, or other backwater controls.

The boundary's `method_source` records HDS-5 as the basis for using a normal-depth
approximation. It does not attribute the caller's Manning roughness, friction slope,
surveyed geometry, or channel invert to HDS-5; those inputs have separate optional source
fields. Likewise, `TailwaterResolution.depth` is normal depth above the downstream channel
invert. `RatingCurvePoint.tailwater_depth` retains the older culvert-relative reporting
meaning: depth above the barrel outlet for a barrel curve or above the lowest outlet invert
for a crossing curve. These values differ whenever the channel and culvert inverts differ.

A user-supplied tailwater rating curve is a separate empirical boundary, not a Manning
calculation. It contains at least two finite `(Q, WSE)` points, with nonnegative strictly
increasing discharge and nondecreasing absolute water-surface elevation. At a supplied
discharge the exact elevation is returned. Between adjacent points the implementation uses
only linear interpolation:

```text
WSE(Q) = WSE1 + (Q - Q1) (WSE2 - WSE1) / (Q2 - Q1)
```

Discharge outside the supplied closed range fails explicitly; there is no implicit clamp
or extrapolation. The caller's `rating_curve_source`, complete curve, requested discharge,
resolved elevation, and exact-versus-linear interpolation decision are retained in the
tailwater resolution. The curve is resolved from barrel flow for a standalone barrel,
total group flow for a standalone group, and total crossing flow before allocation for a
crossing. Every generated rating point performs an independent boundary resolution.

Inverse capacity with a discharge-dependent tailwater solves the coupled residual

```text
f(Q) = HWforward(Q, TW(Q)) - HWtarget
```

using the same forward barrel, group, or crossing solver that defines the corresponding
rating calculation. `TW(Q)` is therefore recalculated for every bracket expansion and root
evaluation using barrel discharge, total group discharge, or total crossing discharge as
applicable. The crossing path retains mixed-group allocation and supported roadway flow,
including irregular-profile integration and bounded paved/gravel submergence, inside each
evaluation. Fixed-stage inputs retain the earlier direct inverse path. For a bounded user
rating curve, the supplied discharge endpoints are hard root bounds; a target outside them
fails rather than freezing, clamping, or extrapolating stage.

### Crossing continuity and inverse capacity

Identical active barrels, including barrels with different asset labels, share
discharge equally when the road is absent or dry. With uniform approach conditions
the solver can test the lowest identical barrels at the known total flow. It
accepts this allocation with higher inlets only if headwater exceeds tailwater
and the lowest invert, both stages are below every higher inlet and the road
is dry. Higher groups retain an inactive record at zero discharge. A direct
allocation has no inverse roots. A failed trial falls back to the common-stage
solve when other groups may carry flow.

This forward balance does not establish a unique capacity at a specified
stage. For the 1.2 m pipes in the Ryan Tools mixed example at tailwater
10.05 m, both 0.00000175 m³/s (M1) and 0.000140564 m³/s (JS1) give headwater
near 10.10104344 m. If the JS1 critical entrance probe reaches the mild branch,
check the outlet head at that smaller flow. A head at or above the JS1 target
flags a possible reversal and prevents acceptance of that inverse root.

Other crossings
solve for head above a local lower bound so that moving the elevation datum does
not scale the convergence tolerance. The reported stage and bracket remain absolute.

With requested discharge `Q` in m³/s, the final absolute flow imbalance must be at
most `min(1e-7 + 1e-6 * Q, 0.001 * Q)` m³/s. The low-flow cap prevents accepting a
dry result for a small positive request. The independent check sums all group flows
and roadway overflow. A supported submergence endpoint within this budget retains
the actual residual. A smaller discharge outside that budget remains unsupported.
These are numerical checks. They do not describe accuracy against measured flows.

Inverse roots require a headwater residual within 1e-6 m as well as discharge
bracket convergence. A crossing can sample trial stages on different sides of a
transition. The accepted inverse solution must pass the ambiguity check. A sampled
reversal across the target or an unresolved control transition at the solution
raises `ConvergenceError`. A finite set of samples cannot establish global uniqueness.

At a trial crossing stage an upward jump in barrel headwater between adjacent
representable discharges can prevent an inverse solution. If that happens
inside the stage bracket, the solver evaluates the crossing at the two
limiting stages. When both convey too much flow, it searches below the gap.
When both convey too little, it searches above. An exact endpoint can be a
solution. A requested flow strictly between these capacities remains unresolved.
The final bracket and iteration count describe the accepted stage solve.
All accepted allocations still undergo the same inverse, ambiguity and flow
checks. This procedure does not fill the gap or establish the physical validity
of the transition.

### Steep control transitions

For HDS-5 Section 3.5 steep-slope inlet-control cases, the solver routes an S2 profile
downstream from immediately below critical depth toward normal depth. Tailwater no higher
than normal depth directly implies a swept-out jump. For higher sub-crown tailwater, the
solver compares the boundary depth with the conjugate depth of the S2 outlet section,
found by equating momentum functions. If tailwater cannot sustain that conjugate depth,
the S2 outlet depth and velocity remain valid. HDS-5 printed pages 3.36-3.37 (local PDF
pages 118-119) describe this momentum comparison and swept-out-jump result.

When the S1 and S2 conjugate-depth profiles intersect, the solver records a `JS1` profile,
the jump station, and both depths at that duplicated station. If S1 instead reaches the
inlet, its free-surface outlet-control headwater remains a physical candidate. The solver
still does not resolve all mixed free-surface/pressurised Type 6/7 cases, so the combined
solver remains provisional rather than engineering accepted. See [progress](progress.md)
and [validation](validation.md) for the remaining gates.

At a fixed tailwater the empirical inlet curve can overlap the inlet-reaching
S1 backwater curve. At the critical inlet limit the entrance balance gives
`yc + (1 + Ke) * Vc² / (2g)`. The solver screens S1 points using the discharge
at the same empirical inlet head. For JS1 points it probes the corresponding
critical entrance balance. It recomputes the free reach at the probe discharge
and checks whether the backwater reaches the inlet. A possible overlap or a
failed probe sets `control_transition_unresolved`. Forward results preserve the
calculated head and profile for inspection. Do not interpolate a capacity through
this interval. Independent evidence is still needed to select the physical branch.

A near-horizontal discharge versus head response makes low-flow inversion
sensitive to small errors in inlet depth. S1 inlet depth uses a separate absolute
root tolerance of 1e-10 m. To evaluate the free reach just below a submerged crown,
the clearance is four times the larger floating-point spacing of crown elevation
and barrel rise. A geometric offset proportional to rise could exceed the entire
driving head at low flow.

For outlet-controlled M2 flow that reaches the crown before the inlet, the upstream
remainder is continued as a full-section reach. Its headwater is the transition-section
energy plus full-flow Manning friction over the reported `full_flow_length` and the inlet
loss. This represents a mixed free-surface/pressurised Type 7 path without treating the
whole barrel as full. An explicit Type 6 comparison now exercises nearly full-length
pressurisation, but its high-head inlet result does not yet agree sufficiently with HY-8
and remains unsupported.

For a submerged outlet whose full-flow HGL intersects the crown inside the barrel, the
intersection defines a downstream pressurised length and an upstream free-surface reach.
The upstream reach is routed from immediately below the crown using the same backward S1
and S1/S2 momentum-intersection methods as sub-crown tailwater cases. This distinguishes
S1f from JS1f while retaining the full length and jump station in the result.

Supported calculations that retain a known approximation expose stable
`HydraulicWarningCode` values rather than relying on prose or inferred regimes. Current
codes identify the inlet-control outlet-depth approximation and unresolved mixed flow.
Candidate headwaters and these warnings are calculation evidence; they do not make an
unsupported flow state valid.

### Circular pipe transition checks

[Issue 50](https://github.com/Chain-Frost/ryan-culverts/issues/50) concerns two
different failures of inverse capacity. The following calculations use metres,
seconds and gravity 9.80665 m/s². Head depths are relative to the inlet invert.

For the 1 m square-edge concrete pipe (length 25 m, inverts 50 and 49.5 m,
Manning n = 0.012), compare the inlet-reaching S1 limit with the empirical
inlet calculation. [FHWA HDS-5, third edition](https://www.fhwa.dot.gov/engineering/hydraulics/pubs/12026/hif12026.pdf),
section 3.5, distinguishes a backwater reaching the entrance from a profile
reaching critical depth inside the barrel. Use the latter condition to locate
the limiting discharge independently of the production depth steps.

| Tailwater (m) | Limiting Q (m³/s) | Critical depth (m) | Velocity head (m) | S1 limit (m) | Inlet head (m) | Drop (mm) |
| --- | --- | --- | --- | --- | --- | --- |
| 50.4 | 0.303921 | 0.308137 | 0.111351 | 0.475163 | 0.414301 | 60.9 |
| 50.5 | 0.477352 | 0.389369 | 0.145085 | 0.606997 | 0.536327 | 70.7 |
| 50.7 | 1.059772 | 0.590725 | 0.245538 | 0.959031 | 0.884783 | 74.2 |

To reproduce the free-surface length check with independent quadrature
(SciPy 1.17, optional for this calculation), integrate distance with depth
as the independent variable. The last term adds the downstream full length
from the crown intersection. Integrating to the crown uses the limiting
free-surface geometry. The empirical column uses the solver's inlet calculation
at the resulting discharge. The S1 column uses the entrance balance with Ke = 0.5.

```python
from math import acos, sin
from scipy.integrate import quad
from scipy.optimize import brentq


def section(y, q):
    angle = 2 * acos(1 - 2 * y)
    area = (angle - sin(angle)) / 8
    radius = 2 * area / angle
    velocity = q / area
    return (
        velocity**2 * sin(angle / 2) / (9.80665 * area),
        (0.012 * velocity / radius ** (2 / 3)) ** 2,
        velocity**2 / (2 * 9.80665),
    )


def critical(q):
    return brentq(lambda y: section(y, q)[0] - 1, 0.01, 1)


def distance(q, tw):
    def gradient(y):
        fr2, sf, _ = section(y, q)
        return (1 - fr2) / (0.02 - sf)

    free = quad(gradient, critical(q), min(tw - 49.5, 1))[0]
    return free + max(tw - 50.5, 0) / (0.02 - section(1, q)[1])


for tw, low, high in [(50.4, 0.30, 0.31), (50.5, 0.47, 0.48), (50.7, 1.05, 1.07)]:
    q = brentq(lambda flow: distance(flow, tw) - 25, low, high)
    yc = critical(q)
    hv = section(yc, q)[2]
    print(tw, q, yc, hv, yc + 1.5 * hv)
```

The continuous limit at 50.7 m falls below 1.060 m³/s, where the 25-step
calculation still gives S1. Refinement can move the switch. The two entrance
relations still give different heads at the same limiting discharge.
The paired-barrel regressions sample every 0.001 m³/s per barrel across
each switch and check mass, specific force and energy loss at the jump.
Those checks constrain the internal jump only. They cannot select a unique
upstream entrance condition for two discharges giving the same head.
A physical selection would require a consistent entrance loss and control
section location through the transition, including the invert drop to that
section. Retain both candidates as unresolved.

For the 0.6 m floodway pipe in `tests/test_crossing_stage_gap.py`, solving
`Fr² = 1` and `Sf = 0.2 / 30` simultaneously with n = 0.013 gives critical
depth 0.433469 m at 0.43700312 m³/s. The critical entrance balance gives
0.738754 m, within 0.051 mm of the M2 calculation. The S2 headwater
depth is 0.712398 m. Here the upward step leaves a stage gap. Road
flow increases across it, so 0.45 m³/s total cannot be justified by taking
a smaller inverse bracket. Preserve refusal inside the gap and require
a checked balance for solutions on either side.

[hec-outlet]: https://www.hec.usace.army.mil/confluence/rasdocs/ras1dtechref/latest/modeling-culverts/culvert-hydraulics/computing-outlet-control-headwater
[hec-inlet]: https://www.hec.usace.army.mil/confluence/rasdocs/ras1dtechref/latest/modeling-culverts/culvert-hydraulics/computing-inlet-control-headwater

## Three-radius pipe arch

For [issue 3](https://github.com/Chain-Frost/ryan-culverts/issues/3), prioritise
the three-radius pipe arch because its internal profile can be specified without
assuming a manufacturer size or an inlet chart. See Pettersson and Sundquist,
[Design of soil steel composite bridges, 5th ed., Fig. 1.3 D](https://www.diva-portal.org/smash/get/diva2%3A761594/FULLTEXT01.pdf#page=23)
for the geometric family. This section calculation makes no structural design
assessment. Four-radius profiles and open bottoms are outside its scope.

Supply internal rise and bottom, top and corner radii in metres. The bottom
and top centres lie at elevations Rb and H − Rt above invert. Their distances
to the right corner centre are Rb − Rc and Rt − Rc by internal tangency.
Intersect these two circles, taking the positive horizontal offset. Require
the corner centre to lie strictly between the axial centres in elevation.
Reflect the right side about the vertical axis. On each arc integrate twice
the half-width with respect to depth for area and twice the arc length for
wetted perimeter. The span follows from the offset and corner radius.

For example, `PipeArchGeometry(rise=4.5, bottom_radius=6.0, top_radius=4.75,
corner_radius=1.0)` has an 8 m span. Use explicit surveyed or design dimensions.
No automatic HY-8 catalogue conversion, inlet chart, loss or material default
is established. Verify nominal span and area independently for a real product.

### Offline catalogue comparison

Treating ShapeDB Br, Tr and Cr as internal radii and using its nominal rise
gives the following screening results. The calculation derives the corner
centre by tangency and does not use or infer the meaning of B. The 0.5%
limit follows the existing oval data reconciliation screen. It establishes
neither a design tolerance nor agreement with the HY-8 executable.

| ShapeDB material | Rows | Within supported profile | Both span and area within 0.5% |
| --- | ---: | ---: | ---: |
| Concrete | 17 | 17 | 17 |
| Steel or Aluminum | 51 | 49 | 22 |
| Steel Structural Plate | 66 | 66 | 63 |
| Aluminum Structural Plate | 92 | 92 | 71 |

Of 226 rows, 51 exceed the screen and two fall outside this implementation's
geometry. Even close span agreement can conceal a substantial area difference.
For Steel Structural Plate, Category 1, Sub Category 1, zero-based row 17,
the absolute differences are 0.037% in span and 11.83% in area. Retain
the source values and investigate the profile before any catalogue mapping.

To reproduce, use the [pinned size export](https://github.com/Chain-Frost/run-hy8/blob/1870f4337c6fe4babeaab64ca87884f90a49f7de/reference_docs/catalogue/catalogue_sizes.csv)
as `catalogue_sizes.csv` alongside an installed development wheel. Lengths
in these tables are inches and areas are square feet.

```python
import csv
from collections import defaultdict

from culvert_solver import InvalidInputError, PipeArchGeometry

counts = defaultdict(lambda: [0, 0, 0])
with open("catalogue_sizes.csv", encoding="utf-8", newline="") as source:
    for row in csv.DictReader(source):
        path = row["table_path"]
        if not path.startswith("/Pipe Arch/"):
            continue
        totals = counts[path.split("/")[2]]
        totals[0] += 1
        try:
            section = PipeArchGeometry(
                rise=float(row["Rise"]) * 0.0254,
                bottom_radius=float(row["Br"]) * 0.0254,
                top_radius=float(row["Tr"]) * 0.0254,
                corner_radius=float(row["Cr"]) * 0.0254,
            )
        except InvalidInputError:
            print(path, row["row_index_zero_based"], "outside supported profile")
            continue
        totals[1] += 1
        span_error = section.span / (float(row["Span"]) * 0.0254) - 1
        area_error = section.area_full / (float(row["Area"]) * 0.09290304) - 1
        if max(abs(span_error), abs(area_error)) <= 0.005:
            totals[2] += 1
        else:
            print(path, row["row_index_zero_based"], span_error, area_error)
print(dict(counts))
```

### Pending native checks

Keep this change in draft until independent Windows checks are complete.
Use HY-8 8.0.1.2 to save a concrete 18 × 11 inch example, the steel
structural plate discrepancy above and both 73 × 55 inch Steel or Aluminum
rows. Record the selected table, row, units, geometry cards including B,
inlet, material, Manning n, inverts, length, flow and tailwater.
Retain the original project, report and result database. Compare physical
section properties first. Investigate differing profiles and inlet
applicability before comparing headwater. A successful run alone cannot
validate a coefficient or justify fitting the geometry to the software.

## Tabulated arches and metal boxes

Use `TabulatedGeometry` for a single opening with surveyed or specified wall
breaks. Each triple gives depth above the bed, left offset and right offset
in metres. A common horizontal origin is required. The widest opening need
not be at the bed. For a corrugated steel arch, for example, use the
appropriate `OPEN_BOTTOM_ARCH`, `HIGH_PROFILE_ARCH` or `LOW_PROFILE_ARCH`
family. The other supported families are `CONCRETE_OPEN_BOTTOM_ARCH` and
`METAL_BOX`. Confirm the physical family separately from the dimensions.

```python
from culvert_solver import GeometryShape, TabulatedGeometry, calculate_normal_depth

arch = TabulatedGeometry(
    [(0.0, 0.0, 4.0), (1.0, 0.0, 4.0), (1.8, 1.0, 3.0), (2.0, 2.0, 2.0)],
    shape=GeometryShape.CONCRETE_OPEN_BOTTOM_ARCH,
    source="Illustrative section, metres above stream bed",
)
result = calculate_normal_depth(arch, discharge=2.0, slope=0.005, roughness=0.025)
```

Alternatively, `TabulatedGeometry.from_envelopes` accepts paired upper and
lower (offset, depth) points with strictly increasing horizontal stations.
It removes coincident zero-height bed extensions, retains the sloping sides
of the lower envelope and connects the end points vertically. The bed must
be level and continuous. A flat crown is allowed. Interior horizontal
benches and multiple openings require another representation.

Within a layer, opening width T varies linearly with depth. Integrating T
gives area A, and integrating A gives the hydrostatic pressure moment.
The wetted perimeter P includes the bed and the submerged length of each
wall. A horizontal roof enters P only at full depth. Use an effective
Manning n for the whole wetted perimeter. No composite bed roughness,
sediment embedment or structural thickness is inferred.

The critical-flow calculation requires a unique root. At each widening,
the solver checks that 3T² exceeds A times the width gradient. Within
such a layer their difference increases with depth. Manning conveyance can
have multiple peaks. Its derivative has the sign of 5TP − 2A dP/dy.
The solver checks each wall break and each internal turning point of this
quadratic, then solves for the shallowest rising-branch root. At a flat
roof it uses the free-surface limit immediately below the crown.

For [inlet and loss selection](research/fhwa_arch_entrances.md), supply the
actual treatment, dimensions and material. No arch-specific default is
inferred. Do not substitute a nominal ShapeDB size for a confirmed profile.
The [companion geometry audit](https://github.com/Chain-Frost/run-hy8/pull/36)
records shape discrepancies and the limitations of linear interpolation.
