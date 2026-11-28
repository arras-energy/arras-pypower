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

- Change a class's properties or behavior: the class module (`src/pypower/<class>.py`), its docstring; tests in `src/pypower/_test/test_pypower_classes.py`, registration in `test_pypower_module.py`
- Change the data exchange with PYPOWER or the module solvers: `src/pypower/_module.py` (decision 11.4); the PYPOWER call: `src/pypower/solver.py`
- Change PYPOWER itself or the value helpers (`get_double()`, `set_complex()`, ...): in `arras-energy/arras` (`src/arras/_pypower/`, `src/arras/_values.py`; decisions 1.1, 1.2)
- Change controllers: `src/pypower/_controller.py`, `src/pypower/scada.py`; tests in `src/pypower/_test/test_pypower_controllers.py`
- Change weather files: `src/pypower/_weather.py`, `src/pypower/weather.py`
- Change `load` properties that `arras`'s `powerflow.substation` uses (`Vn`, `V`, `I`, `Z`, `P`): also change `arras` (decision 1.2)
- Port or change an autotest: `src/pypower/_test/data/` and its `README.md`; `src/pypower/_test/test_pypower_autotest.py`
- Regenerate the case GLM files: `src/pypower/_test/data/make_cases.py` (run in that folder)
- Re-run the validation: `src/pypower/_validate/validate_reference.py`; results in `src/pypower/_validate/README.md`
- Update docs: the docstrings (pdoc), `README.md` (its examples are doctests)
- Release: `pyproject.toml` version; see the eudoxys-package checklist

## Package

| Path | Purpose | Notes |
|---|---|---|
| `src/pypower/__init__.py` | package docs, `load()`, `classes()`, the event handlers | pdoc landing page; entry point `pypower:load`; tested by `_test/test_pypower_module.py` |
| `src/pypower/bus.py` | `Bus`: class `bus` | tested by `_test/test_pypower_classes.py` |
| `src/pypower/branch.py` | `Branch`: class `branch`; autosizing | tested by `_test/test_pypower_classes.py` |
| `src/pypower/dcline.py` | `Dcline`: class `dcline` | tested by `_test/test_pypower_classes.py` |
| `src/pypower/gen.py` | `Gen`: class `gen` | tested by `_test/test_pypower_classes.py` |
| `src/pypower/gencost.py` | `Gencost`: class `gencost` | tested by `_test/test_pypower_classes.py` |
| `src/pypower/geodata.py` | `Geodata`: class `geodata`; `geocode_decode()` | tested by `_test/test_pypower_classes.py`, `test_pypower_module.py` |
| `src/pypower/load.py` | `Load`: class `load` | read by `arras`'s `powerflow.substation`; tested by `_test/test_pypower_classes.py` |
| `src/pypower/powerplant.py` | `Powerplant`: class `powerplant` | tested by `_test/test_pypower_classes.py` |
| `src/pypower/powerline.py` | `Powerline`: class `powerline` | tested by `_test/test_pypower_classes.py` |
| `src/pypower/relay.py` | `Relay`: class `relay` | tested by `_test/test_pypower_classes.py`, `test_pypower_controllers.py` |
| `src/pypower/scada.py` | `Scada`: class `scada` | tested by `_test/test_pypower_controllers.py` |
| `src/pypower/shunt.py` | `Shunt`: class `shunt` | tested by `_test/test_pypower_classes.py` |
| `src/pypower/transformer.py` | `Transformer`: class `transformer` | tested by `_test/test_pypower_classes.py` |
| `src/pypower/weather.py` | `Weather`: class `weather` | tested by `_test/test_pypower_classes.py` |
| `src/pypower/solver.py` | `solver()`: the PYPOWER call, saved cases | uses `arras._pypower`; tested by `_test/test_pypower_module.py` |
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

## Repository

| Path | Purpose | Notes |
|---|---|---|
| `README.md` | user overview, installation, examples | examples are doctests |
| `CLAUDE.md` | assistant guidance | |
| `DESIGN.md` | package design and decisions | |
| `MANIFEST.md` | this file | |
| `CONTRIBUTING.md` | contributor guide | approved-issue rule |
| `TODO.md` | roadmap | |
| `pyproject.toml` | packaging, entry point, pytest and coverage settings | version here |
| `requirements.txt` | dependencies (`arras` from GitHub, numpy) | |
| `Makefile` | `make docs`, `make test`, `make manifest` | |
| `conftest.py` | turns `arras` module installs off in tests | |
| `LICENSE` | MIT | |
| `.gitignore` | | |
| `.gitattributes` | line endings | |
| `.github/workflows/validate.yaml` | CI: manifest, pylint, tests, coverage | also weekly; installs `arras-assert` and `arras-tape` for the autotests |
| `.github/workflows/deploy-pages.yml` | docs and coverage report to GitHub Pages | after Validation on `main` |
| `.github/workflows/approved-issue.yaml` | closes new contributors' PRs without an approved issue | |
| `.github/workflows/assign-issues.yaml` | assigns unassigned issues | |
| `.github/check_manifest.py` | checks this file | |

## Don't read

`docs/` (generated), `htmlcov/`, `.venv/`, `*.egg-info/`, `src/pypower/_test/data/test_case14_weather.csv` and `test_case14_sensitivity.csv` in full, the `*_record.csv` files in full, `src/pypower/_test/data/case118.glm` in full.
