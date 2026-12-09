# MANIFEST

Map of the `arras-energy/arras-pypower` repository. Every tracked file is
covered by one row or glob below; check with
`python3 .github/check_manifest.py`. Update this file in the same PR that
adds, moves, or deletes a file.

## Start here

1. `CLAUDE.md` — conventions and working rules
2. `DESIGN.md` — decisions (group 11 keeps its `arras` numbers)
3. `src/pypower/__init__.py` — package docs, `load()`, the event handlers
4. `src/pypower/_module.py` — module solvers and the data exchange with the solver
5. `src/pypower/_common.py` — shared helpers (the value helpers come from `arras._values`)

## Task index

- Change a class's properties or behavior: the class module (`src/pypower/<class>.py`), its docstring; tests in `src/pypower/_test/test_pypower_classes.py` (gridlabd's classes) or `test_pypower_ancillary.py` (`capacitor`, `condenser`, `dclinecost`, `switch`, and the event rule of decision 1.13), registration in `test_pypower_module.py`
- Change the event in which a model object updates the case data: decision 1.13 (`precommit` inputs, `presync` writes to other objects, `postsync` reads from them, `commit` outputs), the class module's Events table and Differences from gridlabd
- Change the data exchange with PYPOWER or the module solvers: `src/pypower/_module.py` (decision 11.4); the PYPOWER call: `src/pypower/solver.py`
- Change PYPOWER itself: `eudoxys/pypower8`, a dependency (decision 1.11); its DC line modules are tested here in `src/pypower/_test/test_pypower_dcline.py`, and the rest through the solver
- Change the value helpers (`get_double()`, `set_complex()`, ...): in `arras-energy/arras` (`src/arras/_values.py`; decisions 1.1, 1.2)
- Change controllers: `src/pypower/_controller.py`, `src/pypower/scada.py`; tests in `src/pypower/_test/test_pypower_controllers.py`
- Change weather files: `src/pypower/_weather.py`, `src/pypower/weather.py`
- Change `load` properties that `arras`'s `powerflow.substation` uses (`Vn`, `V`, `I`, `Z`, `P`): also change `arras` (decision 1.2)
- Port or change an autotest: `src/pypower/_test/data/` and its `README.md`; `src/pypower/_test/test_pypower_autotest.py`
- Regenerate the case GLM files: `src/pypower/_test/data/make_cases.py` (run in that folder)
- Re-run the validation: `src/pypower/_validate/validate_reference.py`; results in `src/pypower/_validate/README.md`
- Change the editor's Objects tab (ancillary objects): `src/pypower/editor/_objects.py`, the objects section of `static/app.js`, `Case.add_object` ... in `case.py`; tests in `src/pypower/editor/_test/test_editor_objects.py`
- Change the model editor (Arras PyPower): `src/pypower/editor/` (record changes from ppedit in its `README.md`); tests in `src/pypower/editor/_test/`; the `arras --edit` API is `arras.editor` in `arras-energy/arras`
- Update docs: the docstrings (pdoc), `README.md` (its examples are doctests)
- Update the data dictionary after a class, property, or global changes: `python3 .github/datamodel.py` (writes `DATAMODEL.json` and `DATAMODEL.md`; `REFERENCES` in it names the classes each `object` property refers to, `GROUPS` splits the class diagram)
- Release: `pyproject.toml` version; see the eudoxys-package checklist

## Package

| Path | Purpose | Notes |
|---|---|---|
| `src/pypower/__init__.py` | package docs, `load()`, `classes()`, the event handlers | pdoc landing page; entry point `pypower:load`; tested by `_test/test_pypower_module.py` |
| `src/pypower/bus.py` | `Bus`: class `bus` | tested by `_test/test_pypower_classes.py` |
| `src/pypower/branch.py` | `Branch`: class `branch`; autosizing | tested by `_test/test_pypower_classes.py` |
| `src/pypower/dcline.py` | `Dcline`: class `dcline` | tested by `_test/test_pypower_classes.py` |
| `src/pypower/gen.py` | `Gen`: class `gen` | tested by `_test/test_pypower_classes.py` |
| `src/pypower/gencost.py` | `Gencost`: class `gencost`; cost model `check()` and `evaluate()` (also for `dclinecost`) | tested by `_test/test_pypower_classes.py`, `test_pypower_ancillary.py` |
| `src/pypower/geodata.py` | `Geodata`: class `geodata`; `geocode_decode()` | tested by `_test/test_pypower_classes.py`, `test_pypower_module.py` |
| `src/pypower/load.py` | `Load`: class `load` | read by `arras`'s `powerflow.substation`; tested by `_test/test_pypower_classes.py` |
| `src/pypower/powerplant.py` | `Powerplant`: class `powerplant` | tested by `_test/test_pypower_classes.py` |
| `src/pypower/powerline.py` | `Powerline`: class `powerline` | tested by `_test/test_pypower_classes.py` |
| `src/pypower/relay.py` | `Relay`: class `relay` | tested by `_test/test_pypower_classes.py`, `test_pypower_controllers.py` |
| `src/pypower/scada.py` | `Scada`: class `scada` | tested by `_test/test_pypower_controllers.py` |
| `src/pypower/shunt.py` | `Shunt`: class `shunt` | tested by `_test/test_pypower_classes.py` |
| `src/pypower/transformer.py` | `Transformer`: class `transformer` | tested by `_test/test_pypower_classes.py` |
| `src/pypower/weather.py` | `Weather`: class `weather` | tested by `_test/test_pypower_classes.py` |
| `src/pypower/capacitor.py` | `Capacitor`: class `capacitor` (decision 1.12) | tested by `_test/test_pypower_ancillary.py` |
| `src/pypower/condenser.py` | `Condenser`: class `condenser` (decision 1.12) | tested by `_test/test_pypower_ancillary.py` |
| `src/pypower/dclinecost.py` | `Dclinecost`: class `dclinecost` (decision 1.12) | tested by `_test/test_pypower_ancillary.py` |
| `src/pypower/switch.py` | `Switch`: class `switch` (decision 1.12) | tested by `_test/test_pypower_ancillary.py` |
| `src/pypower/solver.py` | `solver()`: the PYPOWER call, saved cases | uses `pypower8`; tested by `_test/test_pypower_module.py` |
| `src/pypower/_module.py` | module state, solvers, data exchange | private; tested through every test |
| `src/pypower/_controller.py` | object controllers | private; tested by `_test/test_pypower_controllers.py` |
| `src/pypower/_weather.py` | weather files of buses and weather objects | private |
| `src/pypower/_common.py` | messages, state, flags; value helpers from `arras._values` | private |
| `src/pypower/_base.py` | `PypowerClass`: registration | private |

## Tests and validation

| Path | Purpose | Notes |
|---|---|---|
| `src/pypower/_test/README.md` | how to run the tests, what each checks | |
| `src/pypower/_test/conftest.py` | registry reset, `helpers` fixture | |
| `src/pypower/_test/test_*.py` | tests | fast, no network; `test_validate_reference.py` runs the validation |
| `src/pypower/_test/data/README.md` | provenance of the autotests, cases, and gridlabd outputs; changes made for `arras` | |
| `src/pypower/_test/data/test_*.glm` | gridlabd autotests ported to `arras` | curated |
| `src/pypower/_test/data/case.glm` | the case model included by the case autotests | curated |
| `src/pypower/_test/data/case*.py` | PYPOWER case files (with the published solutions) | source of `case*.glm` and the validation |
| `src/pypower/_test/data/case?.glm`, `src/pypower/_test/data/case??.glm`, `src/pypower/_test/data/case???.glm` | cases converted to GLM | generated by `make_cases.py`; `case118.glm` 121 kB |
| `src/pypower/_test/data/case*_verify.glm` | asserts on the case solutions | generated by `make_cases.py` |
| `src/pypower/_test/data/make_cases.py` | writes the case GLM and verify files | run in that folder |
| `src/pypower/_test/data/check_case.py`, `src/pypower/_test/data/verify.py`, `src/pypower/_test/data/controllers.py` | Python files of the autotests | from gridlabd; `controllers.py` changed (data README) |
| `src/pypower/_test/data/test_case14_weather.csv`, `src/pypower/_test/data/test_case14_sensitivity.csv` | 5-minute weather | curated, trimmed; 0.6 MB each; don't read, use `head` |
| `src/pypower/_test/data/test_case14_geodata_P.csv`, `src/pypower/_test/data/test_derating_weather.csv`, `src/pypower/_test/data/test_case14_powerplant_pp_bus_2.csv` | geodata, weather, and player inputs | curated |
| `src/pypower/_test/data/*_record.csv`, `src/pypower/_test/data/test_case14_ts.csv`, `src/pypower/_test/data/test_derating_powerplant_capacity.csv` | recordings that gridlabd wrote | gridlabd-written; compared by the tests and the validation |
| `src/pypower/_validate/README.md` | validation: inputs, procedure, results | |
| `src/pypower/_validate/validate_reference.py` | error metrics against the case solutions and gridlabd's recordings | run by hand and by `_test/test_validate_reference.py` |

## Model editor (Arras PyPower, from eudoxys/ppedit)

| Path | Purpose | Notes |
|---|---|---|
| `src/pypower/editor/__init__.py` | package docs; `EDITOR` (`PypowerEditor`), the `arras.editors` entry point | lazy re-exports of `Case`, `create_app`, `main`; tested by `_test/test_editor_arras.py` |
| `src/pypower/editor/__main__.py` | `python -m pypower.editor serve|convert|check` | `serve` is the command `EDITOR.command()` runs |
| `src/pypower/editor/README.md` | provenance (ppedit commit), the changes made, the funding acknowledgment | read by the About dialog (`server.about()`) |
| `src/pypower/editor/LICENSE` | ppedit's MIT license | shown in the About dialog |
| `src/pypower/editor/.gitignore` | test output | |
| `src/pypower/editor/case.py` | `Case`: tables, load/save (`.py`, `.json`, `.glm`, `.raw`), edits, validation, PF/OPF | ppedit's core; tested by `_test/test_editor_case.py` and most tests |
| `src/pypower/editor/server.py` | `create_app()`: Flask server and JSON API, `about()` | tested by `_test/test_editor_server.py` |
| `src/pypower/editor/cli.py` | `main()`: serve, convert, check | tested by `_test/test_editor_cli.py` |
| `src/pypower/editor/claude.py` | Agent tab sessions (Anthropic Messages API) | tested by `_test/test_editor_claude.py` (fake client) |
| `src/pypower/editor/_branding.py` | `APP_NAME = "Arras PyPower"`, `APP_MARK` | private |
| `src/pypower/editor/_objects.py` | Objects tab: menu, schema, checks, Auto rules, GLM input and output of the ancillary objects | private; tested by `_test/test_editor_objects.py` |
| `src/pypower/editor/_cvxopf.py`, `src/pypower/editor/_dcline.py`, `src/pypower/editor/_psse.py`, `src/pypower/editor/_solveproc.py`, `src/pypower/editor/_tableio.py` | cvxopf solvers, DC line model (uses `pypower8.toggle_dcline`), PSS/E input, background solves, table import/export | private; tested by `_test/test_editor_<name>.py` |
| `src/pypower/editor/static/index.html`, `src/pypower/editor/static/app.js`, `src/pypower/editor/static/style.css` | the editor page, shown in a frame of the Arras Energy page (decision 1.8b) | `app.js` 4150 lines; read by section; the page protocol is in its "page protocol" section |
| `src/pypower/editor/static/vendor/plotly-basic.min.js`, `src/pypower/editor/static/vendor/plotly-LICENSE.txt` | vendored Plotly (ppedit decision #2) | 1 MB minified; don't read |
| `src/pypower/editor/cases/case*.py` | PYPOWER 5.1.16 built-in cases | unchanged from the sdist; `case300.py` 120 kB |
| `src/pypower/editor/cases/README.md`, `src/pypower/editor/cases/LICENSE` | provenance and BSD license of the cases | |
| `src/pypower/editor/_test/README.md` | how to run the editor tests, what each checks | |
| `src/pypower/editor/_test/conftest.py` | `client` and `post` fixtures (Flask test client on `case9`) | |
| `src/pypower/editor/_test/test_editor_*.py` | editor tests (ppedit's, renamed, and `test_editor_arras.py`) | fast, no network; cvxopf tests skipped unless installed |
| `src/pypower/editor/_test/data/README.md` | provenance of the editor test data | |
| `src/pypower/editor/_test/data/*.raw` | PSS/E test cases | curated (ppedit) |
| `src/pypower/editor/_test/data/case3.glm`, `src/pypower/editor/_test/data/case9_dcline.py`, `src/pypower/editor/_test/data/case9_dcline_pypower_reference.json`, `src/pypower/editor/_test/data/case9_geodata.csv` | GLM, DC line, and geodata test cases | curated (ppedit) |
| `src/pypower/editor/_test/data/t_case9_dcline.py` | PYPOWER 5.1.16 `t/t_case9_dcline.py` | unchanged from the sdist |

## Repository

| Path | Purpose | Notes |
|---|---|---|
| `README.md` | user overview, installation, examples | examples are doctests |
| `CLAUDE.md` | assistant guidance | |
| `DESIGN.md` | package design and decisions | |
| `MANIFEST.md` | this file | |
| `DATAMODEL.json` | data dictionary: globals, classes, published properties, `object` references | generated by `.github/datamodel.py`; use `jq` when large |
| `DATAMODEL.md` | Mermaid class diagrams of the data dictionary | generated by `.github/datamodel.py` |
| `CONTRIBUTING.md` | contributor guide | approved-issue rule |
| `TODO.md` | roadmap | |
| `pyproject.toml` | packaging, entry point, pytest and coverage settings | version here |
| `requirements.txt` | dependencies (`arras` from GitHub, numpy and scipy; flask and pandas for the editor) | |
| `Makefile` | `make docs`, `make test`, `make manifest`, `make datamodel` | |
| `conftest.py` | turns `arras` module installs off in tests | |
| `LICENSE` | MIT | |
| `.gitignore` | | |
| `.gitattributes` | line endings | |
| `.github/workflows/validate.yaml` | CI: manifest, data model, pylint, tests, coverage | also weekly; installs `arras-assert` and `arras-tape` for the autotests |
| `.github/workflows/deploy-pages.yml` | docs and coverage report to GitHub Pages | after Validation on `main` |
| `.github/workflows/approved-issue.yaml` | closes new contributors' PRs without an approved issue | `workflow_run` after the trigger below; runs from `main` |
| `.github/workflows/approved-issue-trigger.yaml` | starts the approved-issue check for each opened, reopened, or edited PR | `pull_request`, read-only, runs no PR code |
| `.github/workflows/assign-issues.yaml` | assigns unassigned issues | |
| `.github/check_manifest.py` | checks this file | |
| `.github/datamodel.py` | writes `DATAMODEL.json` and `DATAMODEL.md` from the registered classes; `--check` reports them out of date | run by hand and by CI (`--check`); only `REFERENCES` and `GROUPS` are module-specific |

## Don't read

`docs/` (generated), `htmlcov/`, `.venv/`, `*.egg-info/`, `src/pypower/_test/data/test_case14_weather.csv` and `test_case14_sensitivity.csv` in full, the `*_record.csv` files in full, `src/pypower/_test/data/case118.glm` in full, `src/pypower/editor/static/vendor/`, `src/pypower/editor/cases/case300.py` in full.
