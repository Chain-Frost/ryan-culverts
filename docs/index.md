# ryan-culverts

`ryan-culverts` is an independent Python library for SI culvert hydraulics. It is built
from primary hydraulic references and checked against analytical fixtures and published
examples.

The alpha release supports circular, horizontal and vertical elliptical, and box barrels,
mixed culvert groups, rating curves, and roadway overtopping within documented method
limits. [Release notes](releases/README.md)

## Start here

| Install | Build |
| --- | --- |
| Install a verified wheel and confirm the supported Python version. [Packaging and installation](packaging.md) | Find inputs, solver entry points, result types, and lower-level methods. [API reference](api.md) |

| Validate | Track changes |
| --- | --- |
| Understand the evidence, limitations, and provisional engineering status. [Validation boundary](validation.md) | Review compatibility policy and user-visible changes. [Public API policy](public_api.md) · [Changelog](changelog.md) |

## Engineering status

The validation guide documents the configurations and flow ranges benchmarked to date.
For design use, verify the method's applicability and check results for the proposed
crossing and flow conditions. See the [validation guide](validation.md) and the
[computational basis](computational_basis.md).
