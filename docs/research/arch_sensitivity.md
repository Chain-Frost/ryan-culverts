# ShapeDB arch geometry and hydraulic sensitivity

This offline study covers the 53 pipe-arch tangent exceptions and the five
additional arch and metal box families from HY-8 8.0.1.2. It uses the
[ShapeDB audit at the pinned run-hy8 revision](https://github.com/Chain-Frost/run-hy8/blob/ec9e28fdecf7978fb50b1b8c42a92b377226f7f9/docs/shapedb_geometry_audit.md).
The database SHA-256 is
`2479e9444feaff529313e18a1b26fc2de4f6b6c541db58477da6bebc602164a7`.
The audit normalizes the export to CRLF before verifying its separate SHA-256
`fe8b9d7b8bd5c0ae8c6ae84a94ac0f37512e9c60561d7052146194cd0abc5ab2`.
Table path and zero-based row identify a source record. Equal nominal spans
and rises can identify different profiles.

## Pipe-arch exception investigation

Let `H` be rise, `W` span, `C` corner radius and `B` the source ordinate.
The nominal corner centre is `(W/2 − C, B)` measured from the invert axis.
Of the 53 exceptions, 52 have all four sampled sidepoint ordinates within
1 µm of B. The outlier is Steel or Aluminum Category 1/Sub Category 3 row 7,
with a maximum endpoint residual of 36.89 mm. The sampled points in 48 rows
are within 0.1 mm of at least one of the three nominal circles, but the test
compares complete circles. A close residual can occur on a part of the
circle outside the usable arc.

The nominal bottom-to-corner tangency gap ranges from −73.83 to +27.27 mm.
The nominal top-to-corner gap ranges from −252.71 to +137.86 mm and exceeds
0.1 mm in magnitude in all 53 rows. Thus joining the circles at nominal
internal tangencies cannot directly explain the samples.

A second tangent construction preserves `H`, `W`, `B` and `C` and derives
both axial radii. For axial radius `R`, axial-to-sidepoint elevation `d`
and corner offset `x = W/2 − C`, internal tangency gives
`x² + (R − d)² = (R − C)²`. Thus
`R = (x² + d² − C²) / (2(d − C))`. Use `d = B` for the bottom and
`d = H − B` for the top. After checking positive finite radii, apply the
same geometric domain checks as the existing tangent model. This is a
parameter sensitivity experiment with no change to production geometry.

| Result | Rows |
| --- | ---: |
| Finite tangent geometry within the solver's domain | 50 |
| Singular radius because B equals Cr | 1 |
| Corner centre outside the allowed axial interval | 2 |
| Full area within 0.5% of the source area among the 50 feasible fits | 15 |
| Improved maximum half-width residual among the 50 feasible fits | 37 |
| Maximum half-width residual at or below 0.1 mm among the 50 feasible fits | 0 |

For the 50 feasible fits, bottom radius changes by −18.77% to +212.53%,
top radius by −8.76% to +61.51% and catalogue area residual spans
−11.88% to +9.23%. Maximum half-width residuals at the sampled elevations
range from 17.59 to 349.98 mm. The leading discrepancies are:

- Aluminum Structural Plate Category 2/Sub Category 1 row 0 has B equal
  to Cr, so the radius formula is singular. Its sampled linear area
  is 27.28% larger than the nominal area.
- Steel or Aluminum Category 1/Sub Category 1 rows 0 and 2 fail
  the supported corner-centre interval with the source radii and with the
  B-constrained radii.
- Steel Structural Plate Category 1/Sub Category 1 row 17 retains an area
  discrepancy of −11.83% with the source radii and −11.88% with the
  B-constrained radii. The sampled polygon differs by −12.24%.
- Steel Structural Plate Category 2/Sub Category 1 row 22 repeats a source
  station and has a maximum nominal-circle residual of 80.30 mm. Its
  B-constrained fit changes Br by −18.77% and Tr by −8.76%.

The compact nominal-circle residuals and large tangent-wall residuals
justify retaining the raw geometry and all exception flags. Selecting
a model from nominal dimensions or B alone would hide material differences
in wall location and area.

## Fixed-discharge sweep

The pipe-arch comparison uses the tangent shape from the named radii as
reference, against the B-constrained tangent shape. For each other family
the reference is the source polygon with straight segments. Its alternative
rescales that polygon horizontally and vertically to the catalogue span and
rise. It preserves the dimensionless profile and makes no independent fit
to the named area or, where present, to the named bottom span. There are 777
usable non-pipe polygons. The 11 exclusions and reasons are retained in the
output.

All runs use SI, a 0.01 bed slope and a single effective Manning n of 0.024
for a controlled comparison, including the open-bottom bed. For each
reference, the flow grid is 0.05, 0.25, 0.50, 0.75, 0.95, 1.00, 1.05,
1.15 and 1.25 times that reference's full-section Manning discharge.
Both models then use the same absolute discharge. Across the catalogue this
spans about 0.00687 to 623.77 m³/s. The full-section reference discharge
also serves as a scale when the maximum open-channel discharge occurs
below the crown. The sweep uses the solver's rising-branch normal depth
and preserves open-channel capacity flags. Comparisons omit any
unavailable normal depth or velocity. Critical-depth deltas require
both solutions below the crown.

| Shape | Profiles | Largest full-section Q change magnitude | Max critical depth delta magnitude (m) | Max normal depth delta magnitude (m) | Max normal velocity delta magnitude (m/s) | Cases changing normal capacity flag |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pipe Arch | 50 | 16.91% | 0.1419 | 0.3642 | 0.1059 | 9 |
| Arch, Open Bottom | 120 | 25.01% | 0.0286 | 0.2303 | 0.1822 | 2 |
| Concrete Open-Bottom Arch | 319 | 0.04% | 0.0007 | 0.0031 | 0.0022 | 0 |
| High-Profile Arch | 72 | 0.07% | 0.0005 | 0.0024 | 0.0015 | 0 |
| Low-Profile Arch | 52 | 0.72% | 0.0133 | 0.0595 | 0.0235 | 0 |
| Metal Box | 214 | 6.79% | 0.0254 | 0.0990 | 0.1367 | 7 |

| Flow/reference full Q | Largest pipe-arch normal depth change (m) | Largest other normal depth change (m) | Cases changing normal capacity flag |
| --- | ---: | ---: | ---: |
| 0.05 | 0.0281 | 0.0024 | 0 |
| 0.25 | 0.0739 | 0.0081 | 0 |
| 0.50 | 0.1281 | 0.0162 | 0 |
| 0.75 | 0.1991 | 0.0451 | 0 |
| 0.95 | 0.3642 | 0.1133 | 0 |
| 1.00 | 0.1973 | 0.1495 | 1 |
| 1.05 | 0.2481 | 0.2303 | 7 |
| 1.15 | — | 0.0030 | 8 |
| 1.25 | — | — | 2 |

The largest normal-depth difference is +0.3642 m at 0.95 of reference
full-section flow for the pipe arch with a repeated source station.
For generic open-bottom arches the largest change is −0.2303 m for
Corrugated Steel Category 1/Sub Category 1 row 39, where the nominal
rise is 8 ft 11 in and the sampled rise is 7 ft 8 in. For concrete
and high-profile arches the small changes reflect close span and rise
agreement between the two members of this particular comparison. The
study establishes no bound on the hydraulic effect of interpolating
between sample points, replacing the sampled bed, or correcting the
full area discrepancy.

These are section calculations at a fixed slope and effective roughness.
Headwater, inlet applicability, outlet velocity, composite bed/wall
roughness and pressurisation require their own boundary and treatment
evidence. The sweep used the independent solver on Linux. Native HY-8
comparison remains pending.

## Reproduce

Use the source checkouts for both projects and the existing development
environment. For an exact replay, use run-hy8 commit
`ec9e28fdecf7978fb50b1b8c42a92b377226f7f9` and the hydraulic
implementation from ryan-culverts commit
`ca8d1a0f28c53178e61bd3b8cfda24b59cbb4f4c`. Run these commands
on Linux from the parent of the two checkouts.

```bash
(cd run-hy8 && PYTHONPATH=src python scripts/audit_shapedb_profiles.py --output ../arch-audit --ryan-culverts ../ryan-culverts)
(cd ryan-culverts && PYTHONPATH=src python scripts/arch_sensitivity.py --audit ../arch-audit --output ../arch-sensitivity)
(cd ryan-culverts && python -m pytest -q tests/test_arch_sensitivity.py)
```

The generator writes `pipe_arch_b_screen.csv` for all 53 exceptions, joining
the two audit inputs by exact table path and row. It retains the original
source-circle, endpoint and tangent geometry diagnostics, along with the
new radius, area and sampled-wall residuals. It writes
`arch_box_exclusions.csv` with the excluded polygons and
`arch_sensitivity.csv` with 7,443 fixed-flow records. Each hydraulic record
contains the reference and alternative values, signed deltas and capacity
status. The largest values in the tables above are absolute maxima computed
over the indicated family or discharge multiplier.

On Linux CPython 3.12.16, all 959 tests passed, including 40 focused
sensitivity, pipe-arch and tabulated-section tests. Ruff lint and formatting,
Pyright for the new Python files, Markdown lint, strict MkDocs with
`PYTHONPATH=src` and Git whitespace checks passed. The local AnyIO pytest
plugin emitted a deprecation warning.
