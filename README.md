# ryan-culverts

`ryan-culverts` calculates headwater, discharge and rating curves for culverts and road
crossings. It implements FHWA HDS-5 methods in pure Python, uses SI units and runs
independently of HY-8.

The solver has been checked against FHWA HY-8 for circular concrete pipes, circular
corrugated steel pipes and concrete box culverts across a range of flows and tailwater
levels. The [validation guide](https://chain-frost.github.io/ryan-culverts/validation/)
gives the results and documents known differences, including high-head flow in corrugated
steel pipes.

## Install

```shell
python -m pip install ryan-culverts
```

Python 3.11 through 3.15 are supported. Import the package as `culvert_solver`.

## Example

Calculate the headwater for a 1 m diameter concrete pipe carrying 1 m³/s. The pipe is
25 m long, with a square-edge headwall and tailwater at the outlet invert. Elevations
are in metres on a common datum.

```python
import culvert_solver as cs

barrel = cs.CulvertBarrel(
    geometry=cs.CircularGeometry(diameter=1.0),
    material=cs.CONCRETE_PIPE,
    length=25.0,
    inlet_invert=50.0,
    outlet_invert=49.5,
    roughness=0.012,
)
result = cs.solve_barrel_hydraulics(barrel, discharge=1.0, tailwater=49.5)
print(f"{result.headwater_elevation:.3f} m")  # 50.850 m
```

The water surface is 0.850 m above the inlet invert.

## Documentation

- [User guide and API](https://chain-frost.github.io/ryan-culverts/) covers elliptical barrels,
  mixed culvert groups, roadway overtopping and road-level inventories.
- [Computational basis](https://chain-frost.github.io/ryan-culverts/computational_basis/)
  describes the equations, assumptions and limits.
- [Release notes](https://chain-frost.github.io/ryan-culverts/releases/),
  [development and packaging](https://chain-frost.github.io/ryan-culverts/packaging/) and
  [contributor instructions](https://github.com/Chain-Frost/ryan-culverts/blob/main/AGENTS.md).

## Related workflows

Use [Run HY-8](https://github.com/Chain-Frost/run-hy8) to write projects or run the
native Windows solver. For a comparison, match the datum, inlet configuration,
roughness, tailwater, discharge and road profile before comparing headwater elevations.
[Ryan Crossings](https://github.com/Chain-Frost/ryan-crossings) covers alternatives,
uncertainty and floodways. [Ryan Tools](https://github.com/Chain-Frost/ryan-tools)
provides project scripts and reporting workflows.

## License

This project is licensed under the [Sustainable Use License v1.0](https://github.com/Chain-Frost/ryan-culverts/blob/main/LICENSE)
(`SUL-1.0`).

The software may be used and modified for personal, non-commercial, and internal
business purposes, including commercial professional and consulting work where the
software itself is not provided as a commercial product or service.

Commercial distribution, incorporation into software supplied commercially to third
parties, or provision of the software or its functionality as a paid hosted service,
SaaS, or API is not permitted under the free licence.

Separate commercial licensing may be available on request.
