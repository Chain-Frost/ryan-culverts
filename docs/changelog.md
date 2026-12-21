# Changelog

This file records user-visible changes. Detailed validation evidence remains in
[progress](progress.md) and the maintained [release notes](releases/README.md).

## Unreleased

- Crossing searches can recover balanced allocations on either side of an
  unsupported trial headwater interval. A flow inside the S2 to M2 gap in
  the [floodway regression](validation.md#crossing-continuity-and-control-transitions)
  still raises `ConvergenceError`.
- Crossings check flow balance across all culverts and the roadway. Identical
  barrels share flow directly when there is no roadway overflow. This path has no
  iterative crossing or group root records.
- Forward results flag possible overlap between steep backwater and inlet-control
  branches as `unresolved`. Inverse helpers raise `ConvergenceError` for detected
  ambiguity. Review the [transition limits](computational_basis.md#steep-control-transitions)
  before inferring capacity.
- Crossing rating points include the signed flow balance. Pass `retain_results=True`
  to [inspect each original crossing solution](api/solvers.md#checking-a-crossing-rating).

## 2026-12-08

- Added Python 3.15 support. All 658 tests passed on CPython 3.15.2 on Windows and
  Linux. The same wheel installed on Linux with Python 3.11 through 3.15 and
  reproduced the README headwater of 50.850 m on each version.
  [Windows 3.15 test and installed-wheel results](https://github.com/Chain-Frost/ryan-culverts/actions/runs/47883776902/job/146855240335)
- Updated the PyPI description with a runnable headwater example and the scope of the
  HY-8 comparisons for circular pipes and concrete boxes.
- Removed the optional development-status classifier from the wheel metadata.

## 26.11.24.1 - 2026-11-24

Highlights since the previous documented release. The published wheel and release
metadata are available on [PyPI](https://pypi.org/project/ryan-culverts/26.11.24.1/).

- Expanded supported Python versions to 3.11 through 3.14 and aligned the minimum-version
  tooling targets with Python 3.11. See [Python support policy](packaging.md#python-support-policy)
  for current CI coverage.
- Added source-backed horizontal and vertical elliptical sections and separate
  ShapeDB concrete-oval profiles. See the [ellipse hydraulic review](work/2026-10-18-pr29-hydraulic-review.md)
  for the executable comparison scope and near-crown discrepancy.
- Added irregular roadway crest profiles, sourced submergence corrections for supported
  surfaces, and per-segment hydraulic results.
- Added reusable parameter-sampling and single-barrel evaluation primitives for
  [uncertainty analysis](uncertainty.md).

- Changed the default circular CSP inlet/entrance arrangement to projecting ends. CSP
  roughness now prefers explicit values, then the MRWA diameter/corrugation table; with
  diameter alone it applies the standard Specification 404 corrugation. The sourced
  Austroads `n = 0.024` generic value is available only as an explicit documented fallback.

- Exported the `TailwaterInput` contract, corrected forward-solver tailwater and supported
  profile documentation, and added public API documentation drift checks.
- Synchronized packaged-release documentation with authoritative project metadata and
  strengthened retained-wheel consistency verification.
- Added a source-backed representative-barrel/equal-flow applicability notice to
  multi-barrel group and crossing results and propagated it through inventory summaries.
- Added machine-readable hydraulic result status with conservative group/crossing
  aggregation and propagation into rating-curve points and inventory summaries.
- Added a typed, source-traceable user-supplied tailwater rating curve with monotonic point
  validation, exact or linear in-range resolution, fail-closed extrapolation, and forward
  barrel/group/crossing integration.
- Extended barrel, HW/D, group, and crossing inverse-capacity helpers to solve against the
  public `TailwaterInput` contract, including total-flow coupling for mixed crossings and
  supported roadway overtopping.
- Added a version-pinned six-point HY-8 comparison for a heterogeneous circular/box
  crossing, covering raised-group activation, unequal flow allocation, differing group
  regimes, and a rating transition.
- Made `culvert_solver.__version__` package-local so vendored copies cannot report an
  unrelated standalone distribution's version, with synchronized transactional packaging
  and standalone/vendored wheel smoke coverage.
- Added a reproducible, version-pinned HEC-RAS 7.0.1 comparison for eight Manning
  normal-depth cases across rectangular, symmetric/asymmetric trapezoidal, and triangular
  channels, including independent geometry-parity checks.

## 26.9.10.2 - 2026-09-10

- Added rectangular and asymmetric trapezoidal/triangular open-channel geometry and a
  source-traceable Manning normal-depth tailwater boundary that uses receiving flow at the
  barrel, group, or crossing boundary and recalculates stage at each rating point.
- Replaced the ambiguous Manning `source` field with explicit method and project-parameter
  provenance, documented the two tailwater depth datums, and added a public open-channel
  `hydraulic_radius()` utility.
- Added public barrel, group, and crossing discharge-for-headwater helpers, including a
  single-barrel HW/D convenience and forward/inverse round-trip coverage.
- Added filleted rectangular box geometry and a fail-closed corrected FHWA-HRT-06-138
  modern-box inlet catalogue with bounded Table 12 evaluation and an Appendix D fixture.
- Added constant-elevation, unsubmerged roadway overtopping using FHWA HDS-5 Equation 3.9
  and combined culvert-roadway flow allocation.
- Added `culvert_solver.__version__` and documented the top-level public API boundary.
- Restricted package metadata to the tested Python 3.14 baseline and added portable
  installed-wheel CI on Windows, Linux, and macOS.
- Added a strictly validated MkDocs site and gated GitHub Pages workflow.

## 26.9.9.2 - 2026-09-09

- Added fail-safe calendar-version packaging and retained a single verified wheel.

## 26.9.9.1 - 2026-09-09

- Created the first packaged alpha handoff for integration testing.
