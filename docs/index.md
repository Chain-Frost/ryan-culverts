# ryan-culverts

`ryan-culverts` calculates culvert headwater, discharge and rating curves in SI units
using FHWA HDS-5 methods. You can model individual barrels, mixed culvert groups and
roadway overtopping.

## HY-8 comparisons

The 20 single-barrel benchmarks against FHWA HY-8 8.0.1.2 cover circular concrete pipes,
circular corrugated steel pipes and concrete box culverts. The largest headwater
differences were 0.012 m across the 11 circular concrete cases and 0.057 m across
the five concrete box cases. High-head corrugated steel cases showed larger differences.
The [validation guide](validation.md) gives the tested flows, tailwaters and results.

## Using the library

- [Installation](packaging.md) and [release notes](releases/README.md).
- [Culvert sizing example](culvert-sizing-example.md) screens three diameters and compares
  the selected trial against a retained HY-8 run.
- [API reference](api.md) for inputs, solvers and results.
- [Computational basis](computational_basis.md) for the methods and their limits.
