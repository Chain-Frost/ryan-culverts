# Screen a culvert size and compare with HY-8

Screen three circular concrete pipe sizes for a synthetic crossing at one design flow.
Use the public Ryan Culverts API to calculate headwater, then compare the smallest
passing trial with an independently computed, retained HY-8 benchmark.

## Set the screening conditions

| Input | Value |
| --- | --- |
| Total flow through one barrel | 1.00 m³/s |
| Tailwater elevation, fixed at the outlet invert | 9.70 m |
| Inlet and outlet invert elevations, common datum | 10.00 m and 9.70 m |
| Barrel length and downward slope | 30.0 m and 0.010 m/m |
| Barrel material and Manning roughness | Concrete pipe, 0.012 s/m¹⁄³ |
| Inlet and entrance loss | Square edge with headwall, HDS-5 Chart 1 Scale 1 and entrance loss coefficient 0.5 |
| Trial internal diameters | 0.90 m, 1.00 m and 1.20 m |
| Maximum headwater elevation for this example | 10.80 m (0.80 m above the inlet invert) |

The example assumes there is no roadway flow or other flow path. It uses the standard
exit loss and solver profile settings. The benchmark's roadway was kept above the
calculated water level.

## Run the sizing screen

From the repository checkout, install the solver and run the
[example script](https://github.com/Chain-Frost/ryan-culverts/blob/main/scripts/culvert_sizing_example.py).

```shell
python -m pip install -e .
python -m scripts.culvert_sizing_example
```

The script uses `CulvertBarrel`, `CircularGeometry` and `solve_barrel_hydraulics` to
evaluate each trial. It requires a valid solver status, no roughness applicability
notices and a headwater elevation at or below 10.80 m.

| Diameter (m) | Headwater elevation (m) | Result |
| ---: | ---: | --- |
| 0.90 | 10.926 | Above the limit |
| 1.00 | 10.855 | Above the limit |
| 1.20 | 10.768 | Meets the screen |

All three runs return valid results with unsubmerged inlet control. The 1.20 m pipe is
the smallest passing **trial**. It has 0.768 m of upstream water depth above the inlet
invert, with about 0.032 m between the calculated elevation and the illustrative limit.

## Compare the selected trial

The script reads the `cc-mid-q-low-tw` row of the
[retained validation matrix](validation_data/hy8_8_0_1_2_matrix.csv). That row was produced
using FHWA HY-8 `8.0.1.2` with `run-hy8 2026.9.8.1`. The
[benchmark record](validation.md#initial-hy-8-executable-comparison-2026-09-07)
gives the capture revisions, wheel hash and comparison procedure. The input geometry,
material, inlet, roughness, elevations, flow and tailwater for the 1.20 m trial match
that case. The other two trial diameters have no HY-8 comparison in this example.

| Quantity | Ryan Culverts | Retained HY-8 | Ryan Culverts minus HY-8 |
| --- | ---: | ---: | ---: |
| Headwater elevation (m) | 10.768 | 10.78 | −0.012 |
| Outlet velocity (m/s) | 2.895 | 2.88 | +0.015 |

Ryan Culverts reports unsubmerged inlet control and an S2 profile. HY-8 reports
`1-S2n`. HY-8 reports headwater and velocity to two decimal places. The retained
benchmark can be read on any supported platform without running HY-8 again.

This example screens one flow, fixed tailwater and a user-chosen headwater limit.
The observed differences describe model agreement for the matched case. Project
acceptance requires its own criteria and consideration of the relevant range of flows
and tailwater levels, blockage, outlet scour and roadway overtopping.
