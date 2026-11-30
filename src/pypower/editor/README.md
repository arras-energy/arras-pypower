Arras PyPower (`pypower.editor`)
================================

The model editor of the `pypower` module, opened by `arras --edit` for
models that use `module pypower;` (the `arras.editors` entry point
`pypower`, `arras` decision group 16).

Source: [eudoxys/ppedit](https://github.com/eudoxys/ppedit) 0.5.1, commit
`6cf9fd189dd55be263bad98de2e59b5483083af9` (2026-11-25), imported
2026-11-30 (arras-energy/arras-pypower#2). License: MIT, in `LICENSE`
(Copyright (c) 2026 David P. Chassin). The history is in eudoxys/ppedit.

Files: `ppedit/*.py` and `ppedit/static/` (with the vendored Plotly in
`static/vendor/`), `ppedit/_test/` as `_test/` (tests renamed
`test_editor_*.py`), and ppedit's `LICENSE`. Not imported: ppedit's
`examples/` and the tests that read them (`test_examples.py`,
`test_ieee118.py`), and its repository files (`pyproject.toml`,
`Makefile`, workflows, `DESIGN.md`, `MANIFEST.md`, `TODO.md`).

Changes made to the ppedit files, and only these:

1. Module paths: `ppedit.X` is `pypower.editor.X` (imports, the solver
   child process of `_solveproc.py`, and docstring references).
2. PYPOWER: `from pypower.X import ...` is `from arras._pypower.X import
   ...`, and `pypower.api`'s `runpf`, `runopf`, and `ppoption` come from
   their modules in `arras._pypower`, because the top-level name `pypower`
   is this package's (`arras` decision 1.19). The DC line model uses
   `arras._pypower.toggle_dcline` and `add_userfcn` (arras-energy/arras#113).
3. Built-in cases: the PYPOWER 5.1.16 cases are in `cases/` (from the
   `PYPOWER-5.1.16.tar.gz` sdist, unchanged, BSD license in
   `cases/LICENSE`), read by `case.CASES`, `Case.builtin()`, and
   `builtin_cases()` instead of PYPOWER's package folder; the tests read
   PYPOWER's `t/t_case9_dcline.py` from `_test/data/`.
4. Name: the page, the command-line messages, the files the editor
   writes (`written by Arras PyPower`), the Claude system prompt, and the
   docstrings say Arras PyPower where ppedit said `ppedit`
   (`_branding.APP_NAME = "Arras PyPower"`, `APP_MARK = "Arras"`); the
   commands are `python -m pypower.editor serve|convert|check` (new
   `__main__.py`) or `arras --edit FILE`; browser storage keys are
   `arras-pypower.*`; the Claude model variable is
   `ARRAS_PYPOWER_CLAUDE_MODEL`.
5. About dialog: `server.about()` names ppedit as the work the editor is
   based on, with its license, copyright, and the acknowledgment below,
   and links to the `arras-pypower` repository, documentation, and issues.
6. `cli.py` reads its arguments with `parse_intermixed_args()`, so that
   options can come between the files (`convert -v IN OUT`), which
   `parse_args()` refuses on Python 3.12.3.
7. GLM units: `gen.apf` is written without a unit (ppedit wrote `pu`),
   because the `pypower` `gen` class declares it unitless and `arras`
   refuses a unit on a unitless property.
8. Saving keeps the content the editor does not edit (`arras` decision
   16.13): saving to GLM a case read from a GLM file with other objects
   (the module's other classes, other modules, the clock, ...) calls
   `case.save_glm()`, which merges the case's objects into the original
   model with `arras.editor.save_model()` (`GLM_OWNS`, `PypowerEditor.owns`)
   instead of dropping the rest. `POST /api/save` gains `keep` (default
   true), returns `messages` (references to deleted objects), and its 409
   answers carry `retry`, the fields the page sends again after the user
   confirms: before expanding the macros of the source file, and before
   dropping content that cannot be kept. `python -m pypower.editor convert`
   keeps the content from GLM to GLM. ppedit's notes say "not edited"
   instead of "not kept".
9. `__init__.py`: a new head of the docstring, `EDITOR`
   (`PypowerEditor`, the `arras.editor.Editor` of the module), and the
   package's classes imported on first use, so that loading the entry
   point does not import the server.

Kept as in ppedit: the API, the `X-PPEdit` request header, the session
cookie name, the tests (with their names and the branding changes), and
ppedit's design decisions, cited in the code as "decision #N" of
[ppedit's DESIGN.md](https://github.com/eudoxys/ppedit/blob/main/DESIGN.md).

## Acknowledgments

- This work was authored in part for the U.S. Department of Energy (DOE) by the National Laboratory of the Rockies under Contract No. DE-AC36-08GO28308 through a grant from the Grid Controls and Communications Devision and by Lawrence Livermore National Laboratory under Contract DE-AC52-07NA27344 through a grant from the Advanced Grid Modeling Program.
