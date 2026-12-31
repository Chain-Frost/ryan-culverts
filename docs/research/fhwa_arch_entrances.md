# FHWA inlet and entrance-loss records for arches and metal boxes

Select a record by matching the barrel profile, material and physical entrance
details. Supply the inlet and entrance-loss records independently. Open-bottom
sections and metal boxes use project-supplied surveyed or manufacturer profile
ordinates. A user-specified material, roughness and geometry describe the barrel
and do not identify the entrance treatment.

## Inlet control

`HDS5_ARCH_INLET_COEFFICIENTS` contains the following records. The chart number
and scale refer to the original charts. A chart series is identified in the
record name and source locator.

| Barrel | HDS-5, Third Edition (2012) | Applicability |
| --- | --- | --- |
| Corrugated metal pipe-arch | Table A.2, PDF p. 198, Charts 34–36, scales 1–3 | Chart 34 identifies the 90° headwall, mitered and projecting treatments. Charts 35 and 36 distinguish projecting and headwalls with or without a 33.7° bevel. The catalogue applies the table's 18-inch or 31-inch nominal corner radius and accepts SI inputs rounded to the nearest millimetre. |
| Corrugated metal box | Table A.2, PDF p. 198, Charts 16–19, scales 2, 3, 5 | Match a 90° headwall, thick-wall projection or thin-wall projection. The published series covers all four rise-to-span classes. |
| Corrugated metal open-bottom, low-profile or high-profile arch | Table A.2, PDF p. 198, Charts 41–43, scales 1–3 | Match a 90° headwall, mitered entrance or thin-wall projection. The published series covers rise-to-span ratios of at least 0.3. |
| Concrete open-bottom arch | Table A.4, PDF p. 200, Chase (1999) | The 2:1 rows apply through a span-to-rise ratio of 3:1. The 4:1 rows apply above 3:1. All rows specify a 90° top edge and distinguish a mitered entrance with 0° flare, a headwall with 45° flared wingwalls, and a headwall at 90° flare. |

[HDS-5 Table A.2][a2] supplies the six named inlet treatments across the legacy
metal arch and metal box series. The original [HDS-5 chart index][legacy]
defines the dimensions covered by those series. Use the pipe-arch records only
where the named treatment and pipe series are confirmed by project evidence.
Table A.2 lists Chart 34 projecting with submerged `Y = 0.57`. Its value is
used for Chart 34. Section A.3.1 uses `Y = 0.53` in an example applying the
pipe-arch method to a horizontal structural plate ellipse.

Concrete open-bottom arch records require the generic `CONCRETE` material to
identify construction and an explicit effective Manning roughness. [Table A.4][a4]
uses unsubmerged Equation A.2. Table A.2 records use unsubmerged Equation A.1.
All records use submerged Equation A.3, with the slope correction specified in
[Section A.2][equations]. The transition calculation requires a monotonic
bridge between the two flow regimes. On a 2% slope the concrete 2:1 series
mitered row and 4:1 series headwall row fail that check. The solver rejects
the transition interval for these cases and retains the published constants
for the unsubmerged and submerged evaluations.

HDS-5 §3.6.1 and Appendix A §A.3.2 show the separate Chart 52 approach for
structural plate arches. Those curves use dimensionless profile assumptions and
borrow coefficients for some inlet edges. The records above use the tabulated
methods and preserve the published applicability of each record. A project
using a Chart 52 treatment outside these records must supply its empirical
method or project-specific coefficients explicitly. [HDS-5 §A.3.2][chart52]

## Outlet-control entrance loss

[HDS-5 Table C.2, printed p. C.6, PDF p. 216][c2] includes a corrugated metal
pipe or pipe-arch group. `HDS5_PIPE_ARCH_ENTRANCE_LOSSES` supplies its six
pipe-arch records. Select the physical entrance for the outlet calculation
using `H_e = K_e V²/(2g)`.

| Entrance treatment | Kₑ |
| --- | ---: |
| Projecting from fill without a headwall | 0.9 |
| Square-edge headwall with or without wingwalls | 0.5 |
| Mitered to the fill slope, paved or unpaved | 0.7 |
| End section conforming to the fill slope | 0.5 |
| 33.7° or 45° beveled edges | 0.2 |
| Side-tapered or slope-tapered inlet | 0.2 |

Table C.2's end-section value rests on limited hydraulic tests. A tapered
entrance requires independent selection of any applicable inlet-control
method. For metal boxes and the four open-bottom arch families, supply a
project-specific loss factor supported by the physical entrance and its source.

[a2]: https://www.fhwa.dot.gov/engineering/hydraulics/pubs/12026/hif12026.pdf#page=198
[a4]: https://www.fhwa.dot.gov/engineering/hydraulics/pubs/12026/hif12026.pdf#page=200
[c2]: https://www.fhwa.dot.gov/engineering/hydraulics/pubs/12026/hif12026.pdf#page=216
[legacy]: https://uon.sdsu.edu/fhwa/fhwa_culvert_hydraulics_hds5si.pdf#page=386
[equations]: https://www.fhwa.dot.gov/engineering/hydraulics/pubs/12026/hif12026.pdf#page=190
[chart52]: https://www.fhwa.dot.gov/engineering/hydraulics/pubs/12026/hif12026.pdf#page=194
