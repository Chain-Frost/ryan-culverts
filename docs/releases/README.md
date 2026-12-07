# Release notes

## Published package

`ryan-culverts` is an alpha release for integration testing. PyPI lists the current
version, Python requirement, release history, and installable pure-Python wheel.
Versioned release records are also available on GitHub. [PyPI](https://pypi.org/project/ryan-culverts/) |
[GitHub Releases](https://github.com/Chain-Frost/ryan-culverts/releases)

Python 3.11 through 3.14 are supported. The published wheel carries its own release
version. The source checkout declares a baseline version, and [release automation](../pypi_publishing.md)
stamps the release tag into a temporary build checkout.

## Installation

```powershell
python -m pip install ryan-culverts
```

The Python import is `culvert_solver`. See the [packaging guide](../packaging.md) for
development installs and local wheel builds. The Sustainable Use License 1.0 applies.
See the packaged `LICENSE` file.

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
