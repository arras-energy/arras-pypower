# Tests of Arras PyPower (`pypower.editor`)

The tests of [eudoxys/ppedit](https://github.com/eudoxys/ppedit), imported
with the editor and renamed `test_editor_*.py` (`test_server.py` is
`test_editor_server.py`, ...; arras decision 1.11 keeps test file names
apart across packages), with the changes listed in
`src/pypower/editor/README.md`, and `test_editor_arras.py`. Run them from
the repository root with the other tests (`pytest`), or alone:

    pytest src/pypower/editor/_test

They are fast (about ten seconds) and need no network or credentials.
The `cvxopf` tests are skipped unless `cvxopf` is installed, and the
tests of ppedit's `examples/` folder were not imported (`test_examples.py`,
`test_ieee118.py`, and the WECC 240 case of `test_editor_psse.py`, which
is skipped).

| File | Checks |
|---|---|
| `conftest.py` | `client` (Flask test client on `case9`) and `post` fixtures |
| `test_editor_arras.py` | the GLM the editor writes read by `arras` with the `pypower` classes; `EDITOR.owns`; the `arras.editors` entry point `pypower` (`EDITOR`): loaded without importing the server, its command, the files it opens (`arras.editor.editors_for()`; gridlabd JSON refused), templates and new models, `python -m pypower.editor`, and the Arras Energy page listing it, starting it, and reaching its page with the token |
| `test_editor_case.py` | format round trips for all built-in cases, `.py` parsing without execution, GLM import conventions, edit cascades, validation, PF/OPF solve |
| `test_editor_server.py` | API guard (header, host), edits, undo/redo, rollback of bad edits, rows, solve/apply, upload, export, save (keeping the other objects of a GLM model, references to deleted buses, and the confirmations for macros, content that cannot be kept, and dropping) |
| `test_editor_doctest.py` | examples in the `pypower.editor.case` docstring |
| `test_editor_cvxopf.py` | `CVXOPF-*` OPF solvers: AC matches PIPS, all formulations solve case9, isolated buses, piecewise-linear and reactive costs, DC line direction (skipped unless cvxopf is installed) |
| `test_editor_solveproc.py` | `CVXOPF-*` solves in a child process: same result as in process, progress phases and IPOPT iterations, errors, stop (stand-in child), a child killed without a result, `/api/solve/progress` and `/api/solve/stop` (solver tests skipped unless cvxopf is installed) |
| `test_editor_cli.py` | `convert` (GLM to GLM keeps the other objects) and `check` commands and error exit codes |
| `test_editor_areas.py` | `areas` table on `case30`: defaults rebuilt from bus areas, price reference bus, round trips, dropped on GLM output, not passed to the solver, renumber cascades, validation, per-area results (unlisted areas, isolated buses, DC line ties) |
| `test_editor_dcline.py` | `dcline` and `dclinecost` tables: load and round trips (including `gridlabd convert` GLM style), PF and OPF against the expected values of `pypower/t/t_dcline.py`, isolated terminals, validation, edit cascades |
| `test_editor_psse.py` | PSS/E RAW input on `data/psse_v33.raw`, `data/psse_v35.raw` and the IEEE cases: field parsing, buses, generators, branches, DC lines, read-only save guard, errors, API and CLI, `examples/wecc240/wecc240_case.raw` |
| `test_editor_claude.py` | `pypower.editor.claude` and `/api/claude`: sessions with a fake API client (no key), edits with undo, tool errors rolled back, local reads confined to the root, several sessions |
| `test_editor_geodata.py` | geodata CSV parsing and errors, `.py`/`.json`/`.glm` round trips, bus edit cascades, validation warnings, `/api/geodata`, `convert --geodata` |
| `test_editor_objects.py` | Objects tab (`_objects.py`): menu and schema, add/change/delete and their checks, parents following row insertions, deletions, and bus renumbering, Auto for each class (loads keep the editor's PF solution; skips), `.py`/`.json`/`.glm` round trips, a GLM model with Auto objects running in `arras` with the editor's solution, nested and named GLM objects, models with directives kept read only, `pypower.dclinecost` objects, `/api/objects/*` with undo |
| `data/` | curated inputs; see `data/README.md` |
