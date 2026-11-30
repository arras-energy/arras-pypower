# CLAUDE.md

Guidance for Claude when working in the `arras-energy/arras-pypower`
repository. General package conventions are in the `eudoxys-package` skill
([eudoxys/claude](https://github.com/eudoxys/claude)) and in `arras`'s
`DESIGN.md`; this file records only what is specific to this package.

## What this is

The gridlabd `pypower` module for the `arras` engine, as its own
distribution (`arras-pypower`, top-level package `pypower`,
`arras.modules` entry point `pypower`). Python 3.12 only, alpha. Input:
models that load `module pypower;`, with PYPOWER case tables as objects,
the weather, geodata, and player files their objects read, and an
optional controllers module of Python functions; output: the power flow
or optimal power flow solution in the objects' properties at each time
step of an `arras.runner.Runner` simulation, saved case files on request,
and error and warning lines. `arras` installs this package on demand when
a model loads the module (`arras` decision 6.17).

- Docs site: https://arras-energy.github.io/arras-pypower (pdoc from docstrings)
- Maintainer: David P. Chassin
- No console script; the `arras` command runs models that use the module, and
  `arras --edit` opens the module's model editor, Arras PyPower
  (`pypower.editor`, `python -m pypower.editor`).

## Where things are

- `MANIFEST.md`: map of every file, a task index, and what not to read.
  Read it first instead of listing folders.
- `DESIGN.md`: numbered decisions. Group 11 keeps its `arras` numbers
  (11.1 to 11.10), so "decision 11.6" in code means the same here and in
  `arras`. Group 1 is this distribution. Follow the decisions; ask before
  departing from one.

Depends on `arras` (`arras-energy/arras`): the public modules
`arras.model`, `module`, `oclass`, `runner`, `exceptions`, `exitcodes`,
and three private ones kept for the module packages: `arras._core`
(timestamps, `Prop`), `arras._values` (property value helpers, C
arithmetic), and `arras._pypower` (the vendored PYPOWER 5.1.16).

## Core conventions

- One module per class (`bus.py`, `branch.py`, ...), each with one public
  class whose `NAME` is the gridlabd class name; the module solvers and
  data exchange in `_module.py`, the PYPOWER call in `solver.py`,
  controllers in `_controller.py`, weather files in `_weather.py`, shared
  helpers in `_common.py`.
- `pypower._common` imports the value helpers from `arras._values`; the
  classes keep importing them from `pypower._common`. Don't copy them
  back here: `arras`'s `powerflow`, `generators`, `commercial`, and
  `residential` use the same code.
- Behavior comes from the class event handlers `python:pypower.EVENT`;
  module and object state is kept per model (`_common.module_state()`,
  `object_state()`), not in the model.
- Behavior is reproduced against gridlabd (decision 11.5). A change in a
  value is a difference from gridlabd: list it in the module docstring's
  numbered "Differences from gridlabd", and re-run the validation.
- Errors raise `PypowerError` (an `arras.exceptions.ArrasException`);
  error messages end the run with `RUNERR` without stopping it (11.9).
- `arras`'s `powerflow.substation` reads and writes a `pypower` `load`
  parent's `Vn`, `V`, `I`, `Z`, and `P` (decision 1.2); keep them, or
  change `arras` with them.

## Model editor (`src/pypower/editor/`)

Arras PyPower is eudoxys/ppedit imported (decision 1.8): ppedit's code,
page, and tests, with the changes listed in `src/pypower/editor/README.md`.
It keeps ppedit's house style (no spaces after commas in calls and
signatures) and its design decisions, cited as "decision #N" of ppedit's
`DESIGN.md`; don't reformat it. PYPOWER calls go to `arras._pypower`
(never `import pypower` for PYPOWER: the name is this package's), and the
built-in cases are `src/pypower/editor/cases/`. `pypower.editor`'s
`__init__.py` must not import the server or the case module at import
time: `arras.editor.editors()` loads the entry point to list editors
(`arras` decision 16.6; `test_editor_arras.py` checks it). Record every
change from ppedit in the editor's `README.md`.

## Build, test, docs

```bash
python3.12 -m venv .venv && . .venv/bin/activate
pip install --upgrade pip && pip install -e . pytest pytest-cov
pip install --no-deps "arras-assert @ git+https://github.com/arras-energy/arras-assert" \
    "arras-tape @ git+https://github.com/arras-energy/arras-tape"
pytest --cov
python3 src/pypower/_validate/validate_reference.py
python3 .github/check_manifest.py
make docs
```

`pip install -e .` installs `arras` from its `main` unless one is installed;
install an `arras` working copy first (`pip install -e ../arras`) to test
against it. Tests take about a minute (most of it the month-long hourly
runs of six autotests and the validation), need no network, and turn
`arras` module installs off (`conftest.py`). The validation takes about
20 seconds and a test runs it. CI installs non-editable and also runs
weekly, because `arras` `main` changes without a push here.

## Known rough edges (don't "fix" silently; mention or ask)

- Module initialization runs at the first pypower object's
  initialization (11.3) until `arras` has `preinit`/`postinit` module
  events (arras-energy/arras#57); the change here is tracked in #1.
- The ported autotests load `module assert;` and `module tape;`, so the
  tests need `arras-assert` and `arras-tape` (decision 1.3).
- The autotests are changed for `arras` (IANA zones, global units, no
  `#if` macros, expanded `#for` loops); the list is in
  `src/pypower/_test/data/README.md`.
- `src/pypower/_test/data/case*.glm` and `case*_verify.glm` are
  generated by `make_cases.py` from the `case*.py` files; regenerate them
  rather than editing them. `*_record.csv`, `test_case14_ts.csv`, and
  `test_derating_powerplant_capacity.csv` were written by gridlabd.
- The solutions of `case14`, `case57`, and `case118` differ from the
  published case voltages by up to 0.045 pu, inside the autotests'
  tolerances; the cause is not identified (`_validate/README.md`).
- PYPOWER defects kept (`src/arras/_pypower/README.md` in `arras`):
  `enforce_q_limits TRUE` makes the solver fail, and the PIPS OPF fails
  when no branch has a rating.

## Working rules

- Don't commit generated output (`docs/`, `htmlcov/`, `.coverage`, files
  the tests write).
- `src/pypower/_test/data/` is curated: ported gridlabd autotests,
  cases, weather and player files, and gridlabd's outputs, with the
  changes and provenance in its README.
- When a class, property, or output changes: update the module docstring
  and its example output, the package docstring, the README, `DESIGN.md`,
  and, if values move, the validation results in `_validate/README.md`.
- Update `MANIFEST.md` when adding, moving, or deleting files.
- A change that needs a change in `arras` (the solver, the value helpers,
  `arras._core`) goes to `arras` first; this repository's CI uses `arras`
  `main`.
