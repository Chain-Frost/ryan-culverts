# Work tracking and background index

GitHub Issues are the authoritative source for current task scope, status, ownership,
dependencies, and acceptance criteria in `ryan-culverts`.

The detailed [Phase 0-10 remediation and forward plan](2026-09-06-phase-0-to-10-remediation.md)
and the [long-term development plan](long-term-development-plan.md) are retained as
engineering background, design rationale, research context, and historical execution
evidence. They are not a second live task tracker.

## Selecting work

Use the relevant GitHub issue to select, coordinate, and close current work. Do not claim a
migrated task by editing a legacy CS `Owner` field, and do not infer current issue status
from a CS table entry. If an issue links to a CS section, treat that section as background
context unless the issue explicitly says otherwise.

## Provider-owned discovery evidence

[Ryan Tools #640](https://github.com/Chain-Frost/ryan-tools/issues/640).
The wheel publishes tested examples for elliptical critical depth, mixed-group
crossing hydraulics and roadway overtopping. The catalogue links to the released
26.12.31.1 evidence and distinguishes analytical and retained HY-8 comparisons.
See the [qualification scopes](../validation.md#capability-evidence) for the
boundary of each case.

On Linux Python 3.12, all 886 tests passed. Ruff lint and formatting, Git
whitespace checks, wheel verification and detached wheel example replay passed.
The three examples also passed against the released 26.12.31.1 solver. The local
AnyIO plugin reported a pytest deprecation warning. Native HY-8 execution was
outside this discovery assignment.

[Ryan Tools #644](https://github.com/Chain-Frost/ryan-tools/issues/644) extends this
scope to the [Manning normal-depth tailwater example](../validation.md#manning-channel-tailwater-fixtures).
On Linux Python 3.11.18, all 886 tests passed. Ruff lint and format, Markdown lint,
strict MkDocs, wheel verification and detached installed-wheel example replay passed.
The analytical benchmark and retained HEC-RAS comparison cover uniform-flow
depth. This discovery change used the retained outputs without invoking external
hydraulic software.

## Ruff exemption audit

[Issue #81](https://github.com/Chain-Frost/ryan-culverts/issues/81). Owner at
handoff is Unassigned. The Ruff configuration drops stale constructor-docstring
and commented-out-code exemptions. The three subprocess exemptions now identify
the individual build, wheel verification and installation calls.

On Linux CPython 3.12.16, 862 tests passed. Ruff 0.16.6 lint and formatting,
Pyright for the two affected scripts, and Git whitespace checks passed.
The local AnyIO plugin emitted a pytest deprecation warning.
Native HY-8 and installed-wheel checks were not run locally.

## Hydraulic defaults and entrance selection

[Issue #75](https://github.com/Chain-Frost/ryan-culverts/issues/75), RC-D1 through
RC-D7. Owner at handoff is Unassigned. See the
[entrance selection rules](../api/inputs.md#selecting-a-physical-entrance).
The standalone and barrel calculations share the inlet resolver. The four
depth calculations share the same absolute and relative tolerances as before.

All 862 tests passed on Linux Python 3.12.16, including the 36 geometry
and material combinations and the 20 retained standard matrix replays.
Independent review reproduced 168 default solves against `a031467` with
identical heads, controls, regimes and warnings. For a 1 m CSP with
1.5 m³/s flow, the headwall-only example reduced the outlet-controlled
stage by 0.07439 m, matching the change in entrance loss computed from
the velocity head. Explicitly paired headwall results agreed.

Ruff lint and format, Pyright, Markdown lint, strict MkDocs, whitespace,
wheel verification and isolated installation smoke checks passed. The
local AnyIO plugin emitted a pytest deprecation warning. No new native
HY-8 comparison was run. Retained reference data were unchanged.

## Circular CSP inlet default

[Issue #73](https://github.com/Chain-Frost/ryan-culverts/issues/73).
Owner at handoff is Unassigned. The [standalone calculation](../api/methods.md)
now uses the projecting inlet adopted in #30. Four new cases failed before
the fix. They check agreement with the barrel solver and explicit projecting
coefficients across three flow regimes, plus headwall override precedence.

On Linux CPython 3.12.16, 94 resolver, inlet and regime tests and all 788
suite cases passed. Ruff lint and formatting, Pyright, Markdown lint, strict
MkDocs, Git whitespace, wheel verification and isolated installed-wheel smoke
checks passed. The installed wheel reproduced all three inlet comparisons.
No native HY-8 comparison was run or retained data changed.

## Hydraulic API documentation follow-up

ND-16 covers the existing eight public callables. Owner at handoff is
Unassigned. The same pytest run checks docstring presence, section names
and order (GL06–GL08),
parameter coverage and descriptions (PR01–PR10), return coverage and
descriptions (RT01–RT05), yields for generators (YD01) and descriptions in
existing See Also sections (SA02–SA04). RT01 detects value-producing returns
from source. Test fixtures demonstrate the checks and confirm that a None
return needs no Returns section. Generated constructors stay outside the
callable list.

The group and crossing results describe receiving versus allocated discharge,
convergence evidence and applicability notices. The tailwater example shows
that a fixed-stage boundary retains the requested discharge and leaves
channel depth unset. Review physical units, common datum, empirical
applicability and convergence evidence against the
[computational basis](../computational_basis.md).

## Hydraulic API documentation pilot

[Issue #71](https://github.com/Chain-Frost/ryan-culverts/issues/71).
Owner at review handoff is Unassigned. The pilot uses the existing pytest
runs. The [platform change](https://github.com/Chain-Frost/ryan-culverts/issues/70)
remains separate.

Starting from the 217 exports and the [API reference](../api.md), the review
covered all 12 [solver entries](../api/solvers.md) in `solver/barrel`, `group`,
`crossing`, `rating_curve`, `regime` and `models/tailwater`. Supporting contracts
cover barrel, group, crossing and result models, solver configuration and
resolvers, channel uniform flow, critical and normal depths, inlet and outlet
control, direct-step profiles and roadway overtopping. See the
[hydraulic methods](../api/methods.md) for source and applicability links.

Ruff checks NumPy style. The explicit list in `tests/test_hydraulic_docstrings.py`
limits numpydoc to eight public functions and PR01, PR02, PR03 and RT03.
With numpydoc 1.11.0, three functions lacked documented parameters and five
had malformed headings that appeared as unknown parameters. All eight now
pass. Temporary mutations of the tailwater docstring triggered each rule,
including a missing keyword-only argument. Removing the entire return section
escaped RT03. Retain the narrow pilot and review return semantics, units,
empirical applicability and generated constructors manually.

Local reproduction with the development extra on Linux CPython 3.12.16

```sh
python -m pytest -q tests/test_hydraulic_docstrings.py tests/test_public_api.py tests/test_tailwater*.py tests/test_inverse_tailwater.py tests/test_inlet_control.py tests/test_outlet_control.py tests/test_regime.py tests/test_crossing*.py tests/test_rating*.py src/culvert_solver/models/tailwater.py
python -m pytest --doctest-modules -q src/culvert_solver/models/tailwater.py
python -m pytest --durations=10
python -m ruff check .
python -m ruff format --check .
python -m pyright
python -m pymarkdown -d MD013 scan -r README.md docs AGENTS.md
python -m mkdocs build --strict
python scripts/build_package.py --no-bump
python scripts/verify_wheel.py
git diff --check
```

All 156 focused and 784 full-suite cases passed, including the single
tailwater doctest. The local AnyIO pytest plugin emitted one deprecation
warning. Lint, formatting, typing, Markdown, strict site, wheel, isolated
installation smoke and whitespace checks passed. Rendered parameter names
and return descriptions were checked against 12 solver and 26 method
signatures. All 62 source and 15 script syntax trees matched `e870b05` after
removing docstrings. No native HY-8 comparison was run.

## Synthetic culvert sizing example

DOC12, [issue #68](https://github.com/Chain-Frost/ryan-culverts/issues/68).
Owner at handoff is Unassigned. The [worked example](../culvert-sizing-example.md)
screens three circular concrete pipe diameters and compares the 1.20 m trial with the
retained HY-8 8.0.1.2 case. The example exercises one discharge and tailwater pair.

On Linux CPython 3.12.16, all 775 tests passed, including five example regressions.
The example ran successfully. Ruff lint and format, Pyright with the development
interpreter, Markdown lint, strict MkDocs, Git whitespace, wheel build and isolated
installed-wheel smoke checks passed. The captured reference was used as stored.

## HY-8 concrete oval catalogue reproducibility

RCX-C, related to [issue #3](https://github.com/Chain-Frost/ryan-culverts/issues/3).
Owner: Unassigned at review handoff. The generator reproduced all 23 rows from the pinned
run-hy8 source. The offline check verifies catalogue provenance and the full ordered
table against the committed manifest.

On Linux Python 3.12, all 770 tests passed. Ruff lint and format, Pyright, Markdown
lint, strict MkDocs, Git whitespace, and isolated installed-wheel smoke checks passed.
The generator's offline and explicit upstream checks both passed with only the
standard library available. No native HY-8 executable comparison was run.

## Floodway stage-gap regression

RTA-1, [issue #50](https://github.com/Chain-Frost/ryan-culverts/issues/50).
Owner at handoff is Unassigned. See the
[validation case](../validation.md#crossing-continuity-and-control-transitions).
The physical interpretation of the S2 to M2 step remains open.

On Linux CPython 3.12.16, 727 tests passed along with Ruff lint and format,
changed-file Pyright and the Git whitespace check. The candidate wheel passed
all three Ryan Tools floodway sweep tests at `a551d15` with an empty GeoPandas
import stub for an unused GIS dependency. The five standalone hydraulic
regressions need no GIS stub. Local full Pyright reported partially unknown
pytest types. Markdown lint and MkDocs were unavailable locally. See hosted
CI for Windows and documentation checks. No native HY-8 comparison was run.

## December package release

Owner: Unassigned.

PR #44 adds Python 3.15 support and removes the optional PyPI development-status
classifier. A clean CPython 3.15.2 environment installed the candidate wheel and
reproduced the README headwater of 50.850 m. All 658 tests passed on CPython 3.15.2.
The public API deprecation policy and hydraulic method limits still apply.

The PR and tag rulesets use different installed-wheel check names. The same three
platform jobs report the required PR names on Python 3.11 and the required release-tag
names on Python 3.14. Windows also tests the installed wheel on Python 3.15.

## M1 inlet precision at very low flow

[Issue #56](https://github.com/Chain-Frost/ryan-culverts/issues/56).
Owner at handoff is Unassigned. The 600 mm floodway trial at 4.375075625e-7 m³/s
and tailwater 9.5 m previously returned a negative driving head of about
−3.60e-7 m. The M1 boundary now resolves a positive head of about 1.23e-11 m.
The inlet root uses absolute depth tolerance 1e-14 m and relative tolerance
1e-14. When the head cannot be distinguished from depth and stage rounding,
the solver raises `ConvergenceError`. Other profiles retain their tolerances.

On Linux Python 3.12.16 all 744 tests passed, including integrated energy
checks and a 1,000 m datum translation. Ruff lint, format and changed-file
Pyright passed. Installed candidate and Ryan Tools wheels reproduced
overtopping onset at 0.42778422 m³/s using an upper discharge of
0.4375075625 m³/s and the automatic lower bound. This is a numerical
regression. No native HY-8 comparison was run.

## Generated engineering parameter reference

Issue [#46](https://github.com/Chain-Frost/ryan-culverts/issues/46); owner: Unassigned at review handoff.
The MkDocs hook renders the standard material, CSP, inlet and loss tables directly from public
solver records, with separate reference locators and selection/range sources. Method and API docstrings
remain generated by mkdocstrings. No solver or source constants changed.

Focused validation on Linux Python 3.12.16 against the published 26.12.8.1 wheel: Ruff lint and format,
Pyright (zero diagnostics), one generated-reference test and strict MkDocs build of the fetched baseline
navigation and linked evidence files passed. Full repository checks, Windows and HY-8 were not run.
Companion workflow reporting: [Ryan Tools #401](https://github.com/Chain-Frost/ryan-tools/pull/401).

## Documentation handoff

Documentation refresh (2026-12-08). Owner: Unassigned. Local verification complete.
Scope covers the README, packaging and release guidance, validation wording, and work index.
Checked the guidance against the PyPI release, CI workflow, and documented hydraulic limits.
On Python 3.14.6, `python -m pytest -q` passed all 658 tests.
`python -m ruff check .`, `python -m ruff format --check .` (160 files),
`python -m pyright` (zero diagnostics), `python -m pymarkdown -d MD013 scan -r README.md docs AGENTS.md`,
`python -m mkdocs build --strict`, and `git diff --check` passed.
An isolated PyPI install imported version 26.11.24.1 outside the checkout.
This earlier documentation revision used the retained HY-8 comparisons and published wheel.

The PR #44 follow-up checked the circular-pipe and concrete-box figures against the
retained 20-case HY-8 comparison. The README example printed `50.850 m` using the
published 26.11.24.1 wheel. All 658 tests passed on Python 3.12.16. Markdown lint,
the strict MkDocs build and the Git whitespace check passed.

## Historical validation handoffs

The entries below preserve dated execution evidence and the status at each handoff.
Use the linked pull requests and issues for current status. PR #29 has merged.
Its [hydraulic review](2026-10-18-pr29-hydraulic-review.md) records the scope and remaining
limits of the HY-8 comparisons.

PR #43 CI endpoint policy (2026-11-24): Owner: Unassigned.
Ordinary PR validation uses Python 3.11; main validates Python 3.11 and 3.14.
Ruleset 25174147 now requires the three version-neutral installed-wheel contexts,
with `verify`, integration IDs, strictness and all other protection unchanged.
The test-only vendored host fixture now admits Python 3.11, matching the unchanged
product support range; its former minimum of 3.13 prevented the PR wheel smoke test.
Source tests, numerical references and release workflows are unchanged. Exact-head
CI and independent review receipts are recorded on PR #43 before owner merge approval.

PR #40 CI resource efficiency (2026-11-08): Owner: Unassigned.
Status: validated locally; hosted acceptance pending.
Boundary: run inexpensive checks before development dependency installation and wheel
validation, preserve Windows acceptance and the small portable-wheel matrix, and document
batched CI updates. Continue the existing LFS checkout change on
[PR #40](https://github.com/Chain-Frost/ryan-culverts/pull/40).

The Windows `verify` job now installs only Ruff and pymarkdown before lint, formatting,
Markdown and whitespace checks. Their requirements come from the unchanged `dev` extra;
missing declarations fail before installation. Full development dependencies, typing,
solver tests, strict documentation and fresh-wheel verification follow. The three existing
Python 3.14 installed/vendored-wheel jobs depend on successful `verify`, preserving their
names and Windows/Linux/macOS coverage. PR tests stop after the first failure and PR matrix
fail-fast cancels remaining wheel jobs after a failure, on the first attempt only. Reruns
of the same revision and main keep full failure diagnostics. Main retains its existing
exact-commit release concurrency. Successful matrix jobs start later; no measured runtime
or billing saving is claimed before hosted comparison.

Whitespace checking compares the PR base or pre-push revision with the tested commit,
using complete checkout history with LFS hydration still disabled. Actual whitespace
violations fail immediately; an unavailable comparison warns and leaves full validation
enabled instead of mistaking an unknown diff for a clean or failing patch.

Validation: actionlint 1.7.12 passed; Ruff 0.16.6 check and format passed (159 files);
Pyright reported zero diagnostics; Markdown checking of README, docs and AGENTS passed;
`git diff --check` passed. Executed the dependency selector with installation intercepted:
it selects the exact two declared requirements, and rejects either missing declaration.
Executed the whitespace step against temporary Git commits: a clean patch passes, an
introduced whitespace violation fails, and missing/unknown bases warn and continue.
Compared parsed workflow structures with the prior head: trigger, permissions, concurrency,
required job names, platform matrix and installed-wheel steps remain unchanged. Confirmed
`ShapeDB.dat` remains an LFS pointer and `pyproject.toml` has no changes.

The local interpreter is Python 3.12; supported Python 3.13/3.14 source tests, PowerShell
execution, strict MkDocs and wheel smoke were not rerun here. No HY-8 comparison was run.
One local source commit is prepared for review; push and the resulting CI run remain pending.
No hydraulic code, comparison evidence, version, release or main-branch changes were made.

PR #29 CI documentation repair (2026-10-19): Owner: Unassigned. Status: fixed locally.
Boundary: repair the malformed MkDocs navigation entry behind run 39142627654,
preserving hydraulic evidence and acceptance boundaries.
Run [39142627654](https://github.com/Chain-Frost/ryan-culverts/actions/runs/39142627654)
failed strict MkDocs on head `0bdea47`: YAML interpreted the unquoted `#29` label
as a comment, leaving a nonexistent `PR` navigation target. Quoted the label.
Reproduced the exact two-warning failure before repair; strict MkDocs now passes.

Validation on Python 3.14.6: `python -m pytest -q` (658 passed in 24.43 s),
`python -m ruff check .`, `python -m ruff format --check .` (159 files),
`python -m pyright` (zero diagnostics),
`python -m pymarkdown -d MD013 scan -r README.md docs AGENTS.md`,
`python -m mkdocs build --strict`, and `git diff --check` passed.
`python scripts/build_package.py --no-bump` and `python scripts/verify_wheel.py`
also passed: version 26.10.16.1, 121975 bytes, SHA-256
`e7d5d28bcfcfd9daedf9acf65e681ba42b456c7983f4fc1fcd23ca1ab4fb7764`.
The failed hosted run passed all three installed-wheel platform jobs; whitespace
and fresh-wheel steps in `verify` were skipped after the docs failure.
Local Python 3.13, actionlint, installed/vendored-wheel smoke tests and HY-8 were
not rerun for this navigation-only fix. No hydraulic behaviour or evidence changed.
The navigation fix was committed before [PR #29](https://github.com/Chain-Frost/ryan-culverts/pull/29) merged.

Issue #3 / PR #29 hydraulic review (2026-10-18): Owner: Unassigned.
Status: **Current review round complete**; numerical parity and design acceptance
are separate decisions. No additional HY-8 cases or solver adjustments are
requested for this review round. Findings and limits are recorded in the
[standalone PR review](2026-10-18-pr29-hydraulic-review.md).
No merge or release was performed in this review.

Issue #3 / PR #29 critical-depth diagnostic (2026-10-18): Owner: Unassigned. Status: executed; independent review required.
Boundary: execute five new high-flow cases, retain native curves, compare critical
and profile depths with unchanged geometry/equations, and report independent-review limits.
Five fresh runs and the 25/35 m3/s anchors are retained separately with full native curves.
See [the targeted assessment](2026-10-07-cs-025-elliptical-culverts.md#targeted-high-flow-critical-depth-investigation-2026-10-18).
All 658 tests and ordinary quality checks pass on Python 3.14.6 after repairing
a missing test-decorator parenthesis from the concurrently advanced branch.

Issue #3 / PR #29 higher-flow executable sweep (2026-10-18): Owner: Unassigned. Status: executed; engineering review outstanding.
Boundary: execute the requested 18-case diagnostic matrix in a fresh workspace,
preserve native/version/hash evidence, and assess discrepancies without changing
solver equations, coefficients, existing baselines, or acceptance criteria.
All 18 cases completed with HY-8 8.0.1.2 and run-hy8 2026.10.18.2. Native reports,
CSV and manifest are retained separately; repeated baseline rows are unchanged.
See [the sweep assessment](2026-10-07-cs-025-elliptical-culverts.md#local-18-case-executable-sweep-2026-10-18).
This sweep preceded the final hydraulic review linked above.

Main integration (2026-10-18): Owner: Unassigned. Status: validated locally.
Merged `origin/main` at `8d442e6` into `feat/issue-3-elliptical-culverts`.
Resolved the sole conflict in this index by retaining both branches' handoff records.
Validation on Python 3.14.6: `python -m pytest -q` (648 passed),
`python -m ruff check .`, `python -m ruff format --check .` (158 files),
`python -m pyright` (zero diagnostics),
`python -m pymarkdown -d MD013 scan -r README.md docs AGENTS.md`,
`python -m mkdocs build --strict`, and `git diff --check` passed.
Python 3.13.15 pytest could not run because that interpreter lacks pytest.
No new HY-8 executable comparison, wheel build/install verification, or hosted CI
was run for this merge. Existing engineering acceptance limits remain in force.
Local merge only; no push or publication performed.

Issue #3 / PR #29 six-case executable validation (2026-10-18): Owner: Unassigned. Status: Needs review.
Boundary: preserve fresh HY-8 ellipse evidence, assess hydraulic discrepancies against
explicit comparison criteria, and record validation and review readiness.
The six positive-flow cases are retained; hydraulic differences exceed report rounding.
See [the current assessment](2026-10-07-cs-025-elliptical-culverts.md#local-six-case-executable-assessment-2026-10-18).
Engineering acceptance and final review remain gated; next review: 2026-10-19.

Issue #3 ellipse validation repair (2026-10-07): Owner: Unassigned. Status: verified locally.
Boundary: repair local test and quality-check failures in the ellipse implementation
slice without changing sourced coefficients or HY-8 baselines.
See [the implementation note](2026-10-07-cs-025-elliptical-culverts.md) for exact checks
and the remaining Chart 30 Scale 3 transition applicability limit. Changes are uncommitted
and unpushed; the broader issue remains open.
PyPI release automation (2026-10-16): Owner: ChatGPT. Status: Active.
User-selected task: consistent release preparation, verified publication and focused
CI improvements, delivered as a new PR. No hydraulic methods or comparison baselines
will change. [PR #32](https://github.com/Chain-Frost/ryan-culverts/pull/32) owns current review status; see the
[release setup handoff](2026-10-16-pypi-release-automation.md) for validation and next actions.

Python 3.13 support (2026-10-18): Owner: Unassigned. Status: CI simplification validated locally.
User-selected compatibility task within the CS-019 packaging boundary. Installation
requires Python `>=3.13`, with no upper bound. CI runs full checks once on 3.13 under the required name `verify`, plus lightweight
installed/vendored wheel checks on 3.14 across Windows, Linux, and macOS.
This reduces eight jobs to four and preserves all existing required check names.
Ruff and Pyright target 3.13. Restored exception tuple parentheses and deferred barrel
annotations for 3.13 imports; hydraulic equations and comparison baselines are unchanged.
Adjusted the invalid-date test for the different standard-library error wording on 3.13.

Verification on Windows, Python 3.13.15 and 3.14.6:

- Full `python -m pytest -q`: 560 passed on each version, no skips or deselections.
- Python 3.13: `python -m ruff check .`, `python -m ruff format --check .`
  (148 files), and `python -m pyright` (zero diagnostics) passed.
- `python -m pymarkdown -d MD013 scan -r README.md docs AGENTS.md`,
  `python -m mkdocs build --strict`, and `git diff --check` passed.
- Python 3.13: `python scripts/build_package.py --no-bump` and
  `python scripts/verify_wheel.py` passed. Rebuilt local version `26.10.16.1`,
  113181 bytes, SHA-256
  `8de9b889e79bb5af8046b24bcbdaf12187caf0c7c9f2ac5c46a7d26a0534523c`.
- Rebuilt wheel installed and passed `scripts/smoke_test_installed_wheel.py`
  outside the checkout in separate clean 3.13 and 3.14 virtual environments.
- Python 3.13 vendored fixture built, installed into a temporary target, and passed
  `scripts/smoke_test_vendored_wheel.py` outside the checkout with unrelated stale
  distribution metadata present.

The initial eight-job hosted CI run 39131100873 passed on head `fc20229`, including
Linux/macOS wheel checks. The subsequent four-job CI simplification is tracked in
[PR #39](https://github.com/Chain-Frost/ryan-culverts/pull/39). Actionlint, Markdown lint,
strict MkDocs, and whitespace were rerun locally for the workflow/documentation edits.
HY-8 executable comparisons and Python 3.15 or later were not run. Actionlint 1.7.12 passed after checksum verification. Newer interpreters are permitted by metadata;
local compatibility evidence covers 3.13/3.14. This is regression evidence, not
engineering acceptance. The compatibility change is committed on `feat/python-313-support`; no publication
was performed. The latest `main` was merged before PR validation. Its removal of the
tracked wheel is preserved; build artifacts are local validation evidence only.

PyPI release policy (2026-10-18): Owner: Unassigned. Status: Needs review.
Port run-hy8 PR #17's verified merge-only release opt-out, preserving repository-specific
builds and publisher identity. Local validation passes, including 561 tests and isolated
wheel smoke. [PR #38](https://github.com/Chain-Frost/ryan-culverts/pull/38) is open
on `ci/merge-only-release-policy`; the PR owns live CI status. No merge authorized. Next review: 2026-10-19. See the
[release handoff](2026-10-16-pypi-release-automation.md) for scope and validation.

Local and CI validation (2026-10-08): Owner: Unassigned. Status: local checks passed;
hosted CI needs the local repair committed and pushed.
Validated `fix/issue-30-csp-defaults` at `3debf677` on Python 3.14.6.
Removed one extra blank line in `docs/api/inputs.md` that caused MD012/MD022.

- `python -m pytest -q`: 511 passed in 25.12 seconds, no skips or deselections.
- `python -m ruff check .`: passed.
- `python -m ruff format --check .`: passed, 138 files already formatted.
- `python -m pyright`: zero errors, warnings or information messages.
- `python -m pymarkdown -d MD013 scan -r README.md docs AGENTS.md`: passed after repair.
- `python -m mkdocs build --strict`: passed after repair.
- `git diff --check`: passed.
- `python scripts/verify_wheel.py`: passed before and after rebuild.
- `python scripts/build_package.py --no-bump`: passed, version unchanged.
- `python scripts/smoke_test_installed_wheel.py`: passed using a temporary virtual
  environment with the rebuilt wheel installed and execution outside the checkout;
  confirmed the import resolved inside that environment.
- Vendored fixture: `python -m build --wheel --outdir <temporary-wheelhouse>
  <fixture>` and isolated installation passed.
  `python scripts/smoke_test_vendored_wheel.py --expected-root <temporary-install>
  --expected-version 26.9.10.2 --unrelated-version 1.2.3` passed outside the checkout.

Retained wheel SHA-256 after rebuild:
`a141a620a472ebfc0411f87525a7041ff7c887af818814151500cc2b4ca90734`.
The retained artifact changed from 94,209 to 112,782 bytes.

Retried failed jobs in [Python CI run 37717359615](https://github.com/Chain-Frost/ryan-culverts/actions/runs/37717359615).
All four jobs are terminal: three installed-wheel platform jobs passed; `verify`
passed lint, formatting, typing and all 511 tests on Python 3.14.7, then failed
on the same Markdown blank line in the committed PR #31 merge checkout.
Strict docs, whitespace and retained-wheel build/verification steps were skipped
in that hosted job; their local equivalents passed above.
The local fix is absent from hosted CI until committed and pushed.

HY-8 executable comparison and optional external-harness typing were not run;
ordinary CI excludes those local integration checks. GitHub Pages deployment
was not triggered. No hydraulic behaviour or tracked comparison baseline changed.
These checks provide regression evidence, not engineering acceptance.
The documentation fix, validation record and rebuilt retained wheel remain unstaged
and uncommitted; no push or publication was performed.

PR #27 review and CI repair (2026-10-06): Owner: Unassigned. Status: verified locally.
Clarified the source regression's inlet-velocity basis and its conversion to the
full-barrel velocity basis. Checked Sellevold et al. Equations 4/5 (page
04023038-3), Equations 10/11 and Table 4 (page 04023038-8) in the
[author-uploaded full text](https://www.researchgate.net/publication/377473974).
An independent algebra check confirmed equal head loss on both velocity bases
and the conversion factor of 16 at 75% blockage. No solver code was changed.

Actions run 37351762892 failed Markdown checking on an extra blank line.
Removed it and added the missing research-page navigation entry, which also
caused a local strict-build failure. All three installed-wheel CI jobs passed.

Verification on Python 3.14.6:

- `python -m pytest -q`: 488 passed.
- `python -m ruff check .`: passed.
- `python -m ruff format --check .`: passed, 133 files formatted.
- `python -m pyright`: zero errors, warnings or information messages.
- `python -m pymarkdown -d MD013 scan -r README.md docs AGENTS.md`: passed.
- `python -m mkdocs build --strict`: passed.
- `git diff --check`: passed.

No new package build, local installed-wheel test or HY-8 executable comparison
was run for this documentation repair. Changes are uncommitted and unpushed;
no publication was performed. Implementation and experimental validation remain
future work under issue #18. Next action: commit and push, then verify fresh CI.

PR #26 CI repair (2026-10-06): Owner: Unassigned. Status: verified locally.
Added the Austroads worked-example research page to MkDocs navigation, resolving
the strict-build failure in Actions run 37349719931. The remaining checks in that
job were skipped after the documentation failure; all three installed-wheel jobs
passed. No hydraulic behaviour or source interpretation changed.

Verification on Python 3.14.6:

- `python -m pytest -q`: 488 passed.
- `python -m ruff check .`: passed.
- `python -m ruff format --check .`: passed, 132 files formatted.
- `python -m pyright`: zero errors, warnings or information messages.
- `python -m pymarkdown -d MD013 scan -r README.md docs AGENTS.md`: passed.
- `python -m mkdocs build --strict`: passed.
- `git diff --check`: passed.
- `python scripts/verify_wheel.py`: existing retained wheel integrity passed.

No new package build or local installed-wheel test was run for this navigation-only
repair. HY-8 executable comparison was not run. The repair is committed locally;
next action is to push the branch and confirm the new CI run completes. No release
or publication was performed.

- [External validation of advanced roadway overtopping](2026-10-05-roadway-overtopping-external-validation.md) â€” [47 discharge cases and seven boundary investigations recorded](2026-10-06-roadway-overtopping-comparison-results.md); irregular differences and submerged-method parity remain unresolved.

Before handoff, run focused tests for edited modules and record the exact commands and
results in the issue/PR or maintained engineering documentation as appropriate. The
ordinary repository checks are:

```powershell
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m pyright
python -m pymarkdown -d MD013 scan -r README.md docs
python -m mkdocs build --strict
git diff --check
```

Packaging/release work adds the package build and isolated installed-wheel checks. Do not
bump a version or create a release artifact merely to complete unrelated work.

## Repository boundary

`ryan-culverts` owns reusable hydraulic-domain models, equations, solver behaviour,
result/provenance contracts, and low-level domain utilities required by multiple consumers.

Application-level culvert project configuration, design-option search, batch/reporting
policy, plotting, GUI, and project-level uncertainty-study orchestration belong in
`ryan-tools`. In particular:

- [`ryan-tools` issue #81](https://github.com/Chain-Frost/ryan-tools/issues/81) owns project/scenario/alternative configuration;
- [`ryan-tools` issue #82](https://github.com/Chain-Frost/ryan-tools/issues/82) owns design-option/minimum-size search and ranking;
- [`ryan-tools` issue #83](https://github.com/Chain-Frost/ryan-tools/issues/83) owns CLI/reporting/export;
- [`ryan-tools` issue #84](https://github.com/Chain-Frost/ryan-tools/issues/84) owns plotting/GUI;
- [`ryan-tools` issue #87](https://github.com/Chain-Frost/ryan-tools/issues/87) owns floodway formation assessment/reporting; and
- [`ryan-tools` issue #91](https://github.com/Chain-Frost/ryan-tools/issues/91) owns project-level culvert uncertainty/sensitivity studies.

Core hydraulic prerequisites and reusable classes used by those workflows remain in
`ryan-culverts`.

## Legacy CS mapping

The CS identifiers below remain useful references into the detailed remediation record.
Their current implementation status is determined by the linked GitHub issue, not by this
table.

| Legacy ID | Current tracking | Boundary / disposition |
| --- | --- | --- |
| CS-009 | [`ryan-tools` #81](https://github.com/Chain-Frost/ryan-tools/issues/81); core work only if later required | Keep project/scenario configuration downstream. Add core serialization only if a stable hydraulic-object interchange contract becomes necessary. |
| CS-014 | Split background umbrella | Do not implement as one task. Its former hydraulic scope is separated into issues [#20](https://github.com/Chain-Frost/ryan-culverts/issues/20) through [#23](https://github.com/Chain-Frost/ryan-culverts/issues/23). |
| CS-015 | [`ryan-culverts` #15](https://github.com/Chain-Frost/ryan-culverts/issues/15) | Resolve the Austroads worked-example velocity inconsistency before numerical use. |
| CS-021 | [`ryan-culverts` #16](https://github.com/Chain-Frost/ryan-culverts/issues/16) | GitHub issue is authoritative; currently closed/not planned unless reopened. |
| CS-022 | [`ryan-culverts` #17](https://github.com/Chain-Frost/ryan-culverts/issues/17) | GitHub issue is authoritative; currently closed/not planned because the release-distribution activation trigger is not met. |
| CS-023 | [`ryan-tools` #82](https://github.com/Chain-Frost/ryan-tools/issues/82) | Design-option enumeration, feasibility and ranking remain downstream. |
| CS-024 | [`ryan-tools` #84](https://github.com/Chain-Frost/ryan-tools/issues/84); core result support in [`ryan-culverts` #9](https://github.com/Chain-Frost/ryan-culverts/issues/9) | Plotting dependencies stay out of the hydraulic core. |
| CS-025 | [`ryan-culverts` #3](https://github.com/Chain-Frost/ryan-culverts/issues/3) | Additional supported shapes and source-traceable materials. |
| CS-026 | [`ryan-culverts` #18](https://github.com/Chain-Frost/ryan-culverts/issues/18) | Explicit debris/blockage hydraulic scenarios. |
| CS-027 | [`ryan-culverts` #19](https://github.com/Chain-Frost/ryan-culverts/issues/19) plus [`ryan-tools` #91](https://github.com/Chain-Frost/ryan-tools/issues/91) | Core owns reusable uncertainty contracts/primitives; downstream owns study orchestration, aggregation and reporting. |
| CS-028 | [`ryan-culverts` #4](https://github.com/Chain-Frost/ryan-culverts/issues/4) and [#14](https://github.com/Chain-Frost/ryan-culverts/issues/14); PR [#13](https://github.com/Chain-Frost/ryan-culverts/pull/13) | Core owns advanced roadway overtopping and the downstream-consumable roadway hydraulic state. |
| CS-029 | [`ryan-culverts` #2](https://github.com/Chain-Frost/ryan-culverts/issues/2) | Implemented/closed issue; retain the CS section as background validation history. |
| CS-030 | [`ryan-culverts` #20](https://github.com/Chain-Frost/ryan-culverts/issues/20) | Slipline host/liner geometry and sourced roughness treatment. |
| CS-031 | [`ryan-culverts` #21](https://github.com/Chain-Frost/ryan-culverts/issues/21) | Receiving-section model and Borda-Carnot exit-loss refinement. |
| CS-032 | [`ryan-culverts` #22](https://github.com/Chain-Frost/ryan-culverts/issues/22) | Buried-invert geometry and coefficient disposition. |
| CS-033 | [`ryan-culverts` #23](https://github.com/Chain-Frost/ryan-culverts/issues/23) | Depth-dependent roughness with explicit material zones. |
| CS-034 | [`ryan-culverts` #1](https://github.com/Chain-Frost/ryan-culverts/issues/1) | Implemented/closed issue; retain the CS section as background inverse-capacity history. |

Completed CS-001 through CS-013, CS-016, CS-017, CS-019, and CS-020 remain historical
records of bounded work already delivered. Reopen or create a GitHub issue if new evidence
requires additional work rather than silently changing their historical status.

## Repository-review issues

The repository review and subsequent integration work are tracked directly as GitHub
issues:

- [#5](https://github.com/Chain-Frost/ryan-culverts/issues/5) synchronises packaged version, wheel and release documentation;
- [#6](https://github.com/Chain-Frost/ryan-culverts/issues/6) reconciles public API documentation with implemented capabilities;
- [#7](https://github.com/Chain-Frost/ryan-culverts/issues/7) provides machine-readable hydraulic result validity/severity;
- [#8](https://github.com/Chain-Frost/ryan-culverts/issues/8) covers independent heterogeneous-crossing and rating-curve validation;
- [#9](https://github.com/Chain-Frost/ryan-culverts/issues/9) provides longitudinal HGL/EGL data for full and pressurised reaches;
- [#10](https://github.com/Chain-Frost/ryan-culverts/issues/10) exposes representative-barrel/equal-flow applicability limits;
- [#11](https://github.com/Chain-Frost/ryan-culverts/issues/11) makes version reporting truthful for standalone and vendored layouts;
- [#14](https://github.com/Chain-Frost/ryan-culverts/issues/14) exposes roadway segment hydraulic state for downstream floodway analysis;
- [#15](https://github.com/Chain-Frost/ryan-culverts/issues/15) through [#23](https://github.com/Chain-Frost/ryan-culverts/issues/23) carry the migrated remaining CS work where applicable.

Always use the GitHub issue itself for current status and acceptance criteria.

## Python compatibility

[Python 3.11 migration](2026-11-24-python311-compatibility.md), issue #41, owner Unassigned; next review 2026-11-25.

## Low-flow S1/S2 jump bracket

[Issue #57](https://github.com/Chain-Frost/ryan-culverts/issues/57). Owner at handoff: Unassigned.

The circular-pipe witness has a 1.2 m diameter, 42 m length, inverts of 10.1 m
and 9.6 m, Manning n of 0.013, and a 10.05 m tailwater. At 0.0001 m³/s, the
old S1 cutoff at critical depth plus 0.0001 m left a positive residual at
both ends. [FHWA HDS-5 §3.5, printed pp. 3.36–3.37](https://www.fhwa.dot.gov/engineering/hydraulics/pubs/12026/hif12026.pdf#page=119)
describes matching S2 conjugate depth against S1 through the critical section.
The retry evaluates a finer logarithmic depth grid reaching critical depth
and still requires a signed bracket. Ordinary bracketed profiles retain the
original grid. The existing barrel control-transition warning remains active.

An independent 60-digit integration used the circular geometry and integrated
`(1 - Fr²) / (S0 - Sf)` from the sequent depth to the 0.45 m downstream
depth. The S2 approach reaches within 1e-20 m of normal depth in less than
0.27 m; the predicted station is over 4.68 m from the inlet. Equal momentum
at normal and sequent depths gives an energy loss near 1.22e-7 m. The
reference stations for discharges of 9.99e-5, 1e-4 and 1.001e-4 m³/s are
4.68014267, 4.68042198 and 4.68070114 m.

After #59 the mixed example reached a separate inverse failure at 3.5e-6 m³/s.
Two identical low pipes carry that known total below the relief invert and
road crest. The [direct allocation](../computational_basis.md#crossing-continuity-and-inverse-capacity)
retains the inactive box and equal-flow notice. A distinct JS1 discharge
at the same head now triggers an ambiguity warning. Physical selection
remains with [#50](https://github.com/Chain-Frost/ryan-culverts/issues/50).

The installed candidate and Ryan Tools e854787 wheels on Linux Python 3.12
completed the copied floodway wrapper with the example project, zone B and
the 20% AEP scenario. The default run produced one event and 21 sweep states.
No native HY-8 comparison was run.
