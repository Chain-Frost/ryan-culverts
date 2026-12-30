# Solvers and rating curves

Use these functions for ordinary barrel, group, crossing, capacity, and rating-curve work.

Forward solvers accept the public `TailwaterInput` contract. Discharge-dependent boundaries
are resolved using barrel discharge, total group discharge, or total crossing discharge as
documented by each function; rating curves resolve the boundary again at every point.
Inverse discharge-for-headwater helpers accept the same contract and solve the coupled
`HW(Q, TW(Q))` problem by resolving tailwater again at every candidate discharge. A bounded
tailwater rating curve also bounds the admissible inverse-flow search; the solver never
clamps or extrapolates that boundary.

## Choosing the boundary and reference level

Supply all stages and inverts in metres on one vertical datum. The
example in `resolve_tailwater` below shows how to recover
depth at an individual outlet. The same water level produces different
depths for barrels at different elevations.

| Calculation | Flow used to resolve tailwater (m³/s) | Reference for headwater depth |
| --- | --- | --- |
| Single barrel | Barrel discharge | Inlet invert |
| Identical group | Group total before the equal split | Representative inlet invert |
| Crossing rating point | Crossing total including roadway overflow | Lowest inlet invert or roadway crest |

For a crossing rating point, tailwater depth uses the lowest outlet invert.
A Manning boundary separately reports normal depth above the receiving channel
bed. See [profile and result conventions](results.md#longitudinal-hydraulic-profile-convention).

Check [crossing continuity and inverse capacity](../computational_basis.md#crossing-continuity-and-inverse-capacity)
before using a rating to infer discharge. A forward solution can carry a
[control transition warning](../computational_basis.md#steep-control-transitions)
even when the numerical flow balance closes.

## Checking a crossing rating

A crossing point reports the requested discharge and a signed `discharge_residual`
in m³/s. A positive value means the culverts and roadway together convey more than
requested. A numerical convergence failure raises `ConvergenceError` with a note
identifying the requested flow. The function returns no partial curve. Inspect the
status and warnings separately for hydraulic limitations even when flow balances.

Pass `retain_results=True` to keep each original solution with the sorted point.
This uses additional memory for profiles and requires no additional solves. For
example, given a configured `crossing` and a tailwater elevation on its datum:

```python
from culvert_solver import generate_crossing_rating_curve

curve = generate_crossing_rating_curve(crossing, discharges=[0.2, 0.62], tailwater=50.4, retain_results=True)
for point in curve.points:
    print(point.discharge, point.discharge_residual, point.status, point.warnings)
    result = point.crossing_result
    if result is None:
        continue
    print(result.headwater_convergence, result.applicability_notices)
    for group in result.group_results:
        barrel = group.barrel_result
        print(group.discharge_convergence, barrel.convergence)
        print(barrel.inlet_coefficient_selection, barrel.entrance_loss_selection)
        print(barrel.exit_loss_selection, barrel.adopted_roughness, barrel.roughness_source)
```

By default `crossing_result` is `None`. Standalone barrel points also leave
`discharge_residual` unset. Direct equal splits have no numerical crossing or
group root record. Inactive groups can lack adopted coefficients.

## Functions

::: culvert_solver
    options:
      members:
        - solve_barrel_hydraulics
        - solve_group_hydraulics
        - solve_crossing_hydraulics
        - solve_barrel_discharge_for_headwater
        - solve_barrel_discharge_for_headwater_ratio
        - solve_group_discharge_for_headwater
        - solve_crossing_discharge_for_headwater
        - generate_barrel_rating_curve
        - generate_crossing_rating_curve
        - generate_discharge_range
        - determine_governing_regime
        - resolve_tailwater
      show_root_heading: false
      heading_level: 2
