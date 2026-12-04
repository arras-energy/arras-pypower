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
2. PYPOWER: `from pypower.X import ...` is `from pypower8.X import
   ...`, and `pypower.api`'s `runpf`, `runopf`, and `ppoption` come from
   their modules in `pypower8`, because the top-level name `pypower`
   is this package's (decision 1.11; the vendored `pypower._pypower` until
   then, and `arras._pypower` until arras-energy/arras#108). The DC line
   model uses `pypower8.toggle_dcline` and `add_userfcn`
   (arras-energy/arras#113, eudoxys/pypower8#9).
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
   `__main__.py`); browser storage keys are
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
10. The page runs inside the Arras Energy page (`arras` `UIDESIGN.md`,
    decisions 16.14 to 16.21; `EDITOR.embeds`): `static/index.html` has no
    top bar, tab bar, About dialog, Results, or Issues views, and its
    Settings view keeps only the case settings and the cvxopf options.
    `static/app.js` exports its tabs (Network, Case, Multistep), its
    solvers (Run PF ▾, Run OPF ▾ with Multistep OPF), its display
    precision keys, state, results, and issues to the Arras Energy page
    with `window.postMessage()` (`exportAll()`, `resultsPayload()`,
    `issuesPayload()`, `solversExport()`), and follows its commands
    (`onMessage()`: show, undo, redo, save, solve, settings, action, step,
    goto). Display precision, missing values on import, and the agent
    settings come from the Arras Energy page (`applySettings()`). New,
    Open (file and URL), Save as, Download, the folder chooser, Exit, and
    the server-restart command are gone (the Arras Energy page's Project
    tab and projects folder replace them), as is the conversion report
    view (the report is a note on Results). The Results steps plot is
    exported as the Plot view of the Steps table (`stepsPlot()`, the
    results' `plots`, `arras` decision 16.19), which the Arras Energy page
    draws with its own Plotly; a click on a point chooses that step. The
    page's confirmations use its own dialog (`ask()`), because browsers
    may refuse `confirm()` in a frame of another origin; a save that the
    server wants confirmed is answered with `confirm` and `retry`, so the
    Arras Energy page asks. Opened on its own, the page says that it
    opens in the Arras Energy page. `cli.py`'s `serve` needs `--token`,
    never opens a browser, and `--no-browser` is accepted and ignored;
    `EDITOR.command()` no longer passes it, and passes the token as one
    `--token=TOKEN` argument, so that a token that starts with `-` is not
    read as an option. The server's routes are
    unchanged. The page asks before it unloads whenever it is not
    exiting (not only with unsaved changes), so that closing the Arras
    Energy page's window asks even when the user interacted only with
    this frame, which some browsers require of the document that asks.
11. Network legend (#8): the legend folds to a **Legend ▸** title button
    and unfolds with **Legend ▾** (`setLegend()`, `legendBox()`; the
    choice is kept in `localStorage` as `arras-pypower.legend`; it starts
    folded until the user unfolds it, #16), lists
    only the entries the drawn case uses (`legendUsage()`: bus types,
    generators, loads, transformers, DC lines, closed and open breakers
    and switches, the reference bus, disconnected buses, and the loading
    scale or bands when branches have loading values), and is hidden when
    it has nothing to explain. ppedit listed every entry of the style.

Kept as in ppedit: the API, the `X-PPEdit` request header, the session
cookie name, the tests (with their names and the branding changes), and
ppedit's design decisions, cited in the code as "decision #N" of
[ppedit's DESIGN.md](https://github.com/eudoxys/ppedit/blob/main/DESIGN.md).

## Acknowledgments

- This work was authored in part for the U.S. Department of Energy (DOE) by the National Laboratory of the Rockies under Contract No. DE-AC36-08GO28308 through a grant from the Grid Controls and Communications Devision and by Lawrence Livermore National Laboratory under Contract DE-AC52-07NA27344 through a grant from the Advanced Grid Modeling Program.
