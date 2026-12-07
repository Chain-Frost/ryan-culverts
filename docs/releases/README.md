# Release notes

## Installation

```shell
python -m pip install ryan-culverts
```

Use Python 3.11 through 3.15 and import `culvert_solver`.

[PyPI releases](https://pypi.org/project/ryan-culverts/#history) ·
[GitHub releases](https://github.com/Chain-Frost/ryan-culverts/releases) ·
[Changelog](../changelog.md)

## Included capability

- Typed SI geometry and hydraulic primitives for circular, elliptical, rectangular,
  and filleted rectangular culverts.
- Critical depth, normal depth, HDS-5 inlet control, full-flow losses, and supported
  direct-step outlet-control profiles.
- Barrel, identical-barrel group, and mixed-group crossing calculations, including rating
  curves, inverse capacity, and road-level inventories.
- Constant and irregular roadway crest profiles, supported surface-dependent submergence
  corrections, and per-segment results.
- Fixed stage, Manning normal depth, and user-supplied rating curves for tailwater.
- Structured convergence records, provenance, hydraulic warnings, and applicability notices.
- Parameter-sampling and single-barrel evaluation primitives for uncertainty analysis.

## Validation and applicability

Primary references and independently calculated fixtures support the implemented methods.
The [validation guide](../validation.md) records the scope of the analytical checks and
external comparisons, including the HY-8 8.0.1.2 cases. For design use, verify that the
documented shapes, inlets, materials, and flow regimes apply to the proposed crossing and
check the resulting headwater, flow distribution, and outlet conditions.
