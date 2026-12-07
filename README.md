# ryan-culverts

`ryan-culverts` is an independent Python library for culvert hydraulics in SI units.
It supports circular, horizontal and vertical elliptical, and box culverts, mixed-barrel
crossings, rating curves, roadway overtopping, and road-level inventories. Its methods draw
on primary hydraulic references and are checked against analytical solutions and published
examples. The package is available as an alpha release for integration testing.

The validation guide documents the configurations and flow ranges benchmarked to date.
For design use, verify the method's applicability and check results for the proposed
crossing and flow conditions. [Validation guide](https://chain-frost.github.io/ryan-culverts/validation/)

## Install from PyPI

The distribution supports Python 3.11 through 3.14 and imports as `culvert_solver`.

```powershell
python -m pip install ryan-culverts
```

[Documentation site](https://chain-frost.github.io/ryan-culverts/) |
[Release notes](https://chain-frost.github.io/ryan-culverts/releases/) |
[PyPI](https://pypi.org/project/ryan-culverts/)

## Development

The [long-term development plan](docs/work/long-term-development-plan.md) defines the scope
and development sequence. Use [GitHub Issues](https://github.com/Chain-Frost/ryan-culverts/issues)
for current work. The [work index](docs/work/README.md) links engineering handoffs and
historical evidence. Coding agents should follow the [repository instructions](AGENTS.md).

The previous `culvertflow` prototype has been retired. See the
[cleanup review](docs/legacy/README.md) for retained evidence, potential reuse from
the preserved scenarios, and decisions made before implementation.

Additional implementation references are recorded in the
[reference register](docs/references.md).

Development records: [progress](docs/progress.md),
[computational basis](docs/computational_basis.md),
[architecture](docs/architecture.md), [validation](docs/validation.md) and
[HY-8 capability matrix](docs/hy8_feature_parity.md).

From a source checkout, use the Python interpreter you selected for development.
See the [Python support policy](docs/packaging.md#python-support-policy) for CI coverage.

```powershell
python -m pip install --user -e ".[dev]"
python -m pytest -q
python -m ruff check .
python -m pyright
python -m pymarkdown -d MD013 scan -r README.md docs
```

The Markdown check allows long lines for tables and source URLs. Heading rules,
including MD025, remain enabled.

The `dev` extra supports offline tests and CI without `run-hy8` or HY-8. Local executable
comparisons use the separate `external-validation` extra and require the separately
installed Windows HY-8 executable. The hydraulic library has no runtime dependency on either.

```powershell
python -m pip install --user -e ".[dev,external-validation]"
python -m pyright --project pyright-external.json
```

The ordinary Pyright check excludes those optional harnesses; GitHub CI installs only `dev`
and runs all offline tests against retained comparison evidence.

Dependencies and build metadata live in `pyproject.toml`; there is no separate
`requirements.txt`. Pip installs the package and its `dev` extra, while Hatchling
builds the universal wheel through `python -m build --wheel`. See the
[packaging workflow](docs/packaging.md) for install and build commands.

On Windows, `.\package.bat` increments the calendar version, builds and verifies the
universal wheel, then replaces the previous project wheel only after success.
`.\install-latest-wheel.bat` installs the newest local wheel, and
`.\package_and_install.bat` performs both steps with fail-fast exit handling. Use
`.\force-reinstall.bat` for the existing wheel or `.\package_and_force_install.bat` to
rebuild before forcing replacement of the installed package.

For PyPI release setup and automation, see [publishing](docs/pypi_publishing.md).

## License

This project is licensed under the [Sustainable Use License v1.0](LICENSE)
(`SUL-1.0`).

The software may be used and modified for personal, non-commercial, and internal
business purposes, including commercial professional and consulting work where the
software itself is not provided as a commercial product or service.

Commercial distribution, incorporation into software supplied commercially to third
parties, or provision of the software or its functionality as a paid hosted service,
SaaS, or API is not permitted under the free licence.

Separate commercial licensing may be available on request.

Python compatibility evidence: [24 November 2026 record](docs/work/2026-11-24-python311-compatibility.md).
