# arras-energy/arras-pypower — package design (draft 6)

Status: decisions 11.1 to 11.10 agreed for the `pypower` package in
`arras-energy/arras` (#55), 2026-11-24, and moved here with the package
(arras-energy/arras#95); package decisions (group 1) recorded 2026-11-28; the model editor
(decision 1.8, #2) added 2026-11-30; module initialization moved to the
`preinit` module event (decision 11.3, #1), 2026-12-03; the vendored
PYPOWER moved here from `arras` as `pypower._pypower` (decision 1.10,
arras-energy/arras#108), 2026-12-03; the vendored PYPOWER replaced by the
`pypower8` dependency (decision 1.11, eudoxys/pypower8#9), 2026-12-04; the
classes `capacitor`, `condenser`, `dclinecost`, and `switch`, the event
rule of the model objects, and DC lines solved with `toggle_dcline()`
(decisions 1.12 to 1.14, #19), 2026-12-07; the `qsts_solvers` global
(decision 1.16, #35), 2026-12-31.

## Purpose

`arras-pypower` is the gridlabd `pypower` module for the `arras` engine of
Arras Energy (HiPAS GridLAB-D), as a distribution of its own. It provides
the top-level package `pypower`, which registers the classes `bus`,
`branch`, `dcline`, `gen`, `gencost`, `geodata`, `load`, `powerplant`,
`powerline`, `relay`, `scada`, `shunt`, `transformer`, and `weather`, the
classes `capacitor`, `condenser`, `dclinecost`, and `switch` that gridlabd
does not have (1.12), the module solvers, and the `pypower::` globals when
a model loads the module (`module pypower;`), and gives their objects the
behavior of gridlabd's `module/pypower` in `arras.runner.Runner`
simulations, with the model objects updating the case data in the events
of 1.13 and DC lines solved (1.14): a transmission or
subtransmission network described as PYPOWER case tables, solved by
PYPOWER's power flow or optimal power flow whenever its inputs change,
with model objects that reduce detailed models to those tables, weather
and geodata inputs, SCADA points, and controllers written as Python
functions.

Excluded: the `arras` engine itself (models, classes, units, folders, the
runner), which is in
[arras-energy/arras](https://github.com/arras-energy/arras); the property
value helpers, `arras._values` (`arras` decision 1.18), which the module
packages `powerflow`, `generators`, `commercial`, and `residential` use
too; and the module packages that read
`pypower` objects (`powerflow`, through the published properties of
`load`, 1.2).

Reference version: gridlabd `master` at 076e78a (2026-08-16). Every
"Differences from gridlabd" section in the module docstrings is stated
against that commit.

## Decisions settled

Decisions are numbered `MAJOR.MINOR`, as in `arras`. Group 11 keeps the
numbers it had in `arras/DESIGN.md`, so citations of "decision 11.6" in
the code and documentation of both repositories name the same decision;
group 1 holds the decisions about this distribution. Numbers are
permanent: a new decision takes the next minor number in its group, and a
reversed decision is edited in place with the date noted rather than
deleted. The package docstrings cite `arras` decisions as "`arras`
decision N".

### 1. Package

| # | Decision |
|---|---|
| 1.1 | The distribution `arras-pypower`, in the repository `arras-energy/arras-pypower`, holds the top-level package `pypower` in `src/pypower/` and registers it as the `arras.modules` entry point `pypower = "pypower:load"` (`arras` decisions 1.13, 1.14). It depends on `arras` (`arras @ git+https://github.com/arras-energy/arras`, in `requirements.txt`) and numpy, which `arras` also requires; scipy comes with `arras`. Besides the public `arras` modules (`exceptions`, `exitcodes`, `model`, `module`, `oclass`, `runner`), it imports three private ones that `arras` keeps for the module packages: `arras._core` (`arras` decision 1.16), `arras._values` (1.18 there), and `arras._pypower` (1.19 there). (edited 2026-12-03: `arras._pypower` is `pypower._pypower` here, and numpy and scipy are listed in `requirements.txt` for it, since `arras` no longer needs them, 1.10; edited 2026-12-04: the solver is the dependency `pypower8`, which requires numpy and scipy, and scipy is no longer listed, 1.11) |
| 1.2 | `arras` installs the distribution when a model loads `pypower` and no installed package provides it (`arras.model.install_module()`, `arras` decision 6.17); users may install it ahead of time with `pip`. Nothing in this package installs other packages. `arras` does not import this package: its `powerflow` package reads a `pypower` `load` parent of a `substation` through the model, by class (`load` of module `pypower`) and properties (`Vn`, `V`, `I`, `Z`, `P`), so a change to those properties goes with a change in `arras`. The value helpers that this package shares with the other module packages are in `arras` (1.1), so a change to them is made there. (edited 2026-12-03: the solver is here since 1.10, and `arras-powerflow` depends on this distribution for it) |
| 1.3 | Tests are fast and self-contained: no network, no credentials, no gridlabd install; the suite finishes in about a minute. The repository `conftest.py` turns `arras` module installs off. Coverage is reported but has no threshold. The README examples and the module docstring examples run as doctests. The ported autotests load `module assert;` and `module tape;`, so `arras-assert` and `arras-tape` are test dependencies, installed by CI with `--no-deps` and not listed in `requirements.txt`. |
| 1.4 | Python 3.12 only (`requires-python = "== 3.12.*"`), as `arras`. CI pins `ubuntu-24.04` and Python 3.12, installs the package non-editable (with `arras` from its `main`), checks `MANIFEST.md`, runs pylint (informational) and the tests with coverage, and runs weekly as well, because `arras` changes without a push here. |
| 1.5 | Documentation is pdoc from the docstrings, published with the coverage report at https://arras-energy.github.io/arras-pypower after Validation passes on `main`. The docstring style is `arras`'s (decision 1.7 there): Syntax, a spec-style Description, Examples with real output, Caveats, Differences from gridlabd, References. |
| 1.6 | Validation compares the package's results with two independent references (`src/pypower/_validate/validate_reference.py`): the bus voltages of the published PYPOWER case solutions (`case14`, `case39`, `case57`, `case118`), within the tolerances of the gridlabd autotests that check them, and every value of the recordings that gridlabd wrote for the ported autotests, within the 6 significant digits of gridlabd's recorders. The results are recorded in `src/pypower/_validate/README.md`, and a test runs every case, so a value that moves outside its tolerance shows up as a test failure. There is no threshold other than these tolerances. |
| 1.8 | The module's model editor for `arras --edit` (`arras` decision group 16) is Arras PyPower, `pypower.editor`: eudoxys/ppedit 0.5.1 (commit `6cf9fd1`) imported with its tests and renamed, registered as the `arras.editors` entry point `pypower = "pypower.editor:EDITOR"` (`arras` decision 16.6). PYPOWER cannot be installed beside this package (1.1), so the editor's PYPOWER calls go to `pypower8` (since 1.11, 2026-12-04; before it, to the vendored PYPOWER, `pypower._pypower` since 1.10 and `arras._pypower` before), which has PYPOWER's DC line modules for it (arras-energy/arras#113, eudoxys/pypower8#9), and PYPOWER's built-in cases ship in `src/pypower/editor/cases/`. It opens `.glm` models that use the module, PYPOWER `.py` and `.json` cases, and PSS/E `.raw` files, and refuses gridlabd JSON models (`EDITOR.opens()`), since it reads PYPOWER's JSON format only. It edits the `module pypower` tables (bus, gen, branch, gencost, dcline) of a GLM model, not the module's other classes (edited 2026-12-09: the ancillary classes are edited too, 1.15); saving a GLM model keeps the objects of the module's other classes and of other modules by default (`arras` decision 16.13): `EDITOR.owns` lists the classes it writes, and `case.save_glm()` merges them into the original model with `arras.editor.save_model()`, so each module writes its own objects. Dropping the rest needs the user to confirm. Flask and pandas become dependencies for it. ppedit's history stays in eudoxys/ppedit; the changes made are listed in `src/pypower/editor/README.md`. (2026-11-30, #2) |
| 1.7 | The package moved from `arras` (`src/pypower/` at `arras` commit 3e7b450, 2026-11-28, arras-energy/arras#95) without its git history, which stays in `arras`. The vendored PYPOWER (`src/pypower/_pypower/`) stayed in `arras` as `arras._pypower`, and the property value helpers and C arithmetic of `_common.py` moved to `arras._values`, both unchanged except the package path (`arras` decisions 1.18, 1.19); `pypower._common` imports the helpers from there, and `pypower.solver` imports the solver. The rest of the code moved unchanged, except the citations of `arras` decisions and issues in docstrings, which now name `arras`, and a README doctest test added to `_test/test_pypower_module.py`. Decision 11.2 is edited for the new location of the solver. (edited 2026-12-03: the vendored PYPOWER moved here, 1.10) |
| 1.8b | Arras PyPower's page runs inside the Arras Energy page (`arras` `UIDESIGN.md`, decisions 16.14 to 16.21): `EDITOR.embeds` is set, the page has no top bar or tab bar, and it exports its tabs (*Network*, *Case*, *Objects* since 1.15, *Multistep*), its solvers (*Run PF ▾*, *Run OPF ▾* with *Multistep OPF*), its display precision keys, its state, its results (with the steps plot of a multistep result as the *Plot* view of its *Steps* table, `arras` decision 16.19), and its issues with the page protocol (`arras` decision 16.16), and follows the page's commands. *Results*, *Issues*, *Agent* settings, display precision, and data import settings are the Arras Energy page's; New, Open, Save as, Download, the folder chooser, and Exit are replaced by its Project tab and top bar. The editor no longer opens on its own: `serve` needs `--token` and opens no browser, and the page opened outside a frame says where it opens. (2026-12-01, follows arras-energy/arras#120) |
| 1.9 | The data dictionary of the module's classes is generated, not written: `.github/datamodel.py` loads the module named by the `arras.modules` entry point into an empty `arras.model.Model` and writes `DATAMODEL.json` (the module globals and, for each class in registration order, its parent, Python class, summary from its module docstring, pass configuration, TRL, event handlers, and published properties with type, unit, keywords, access, flags, default, description, and, for `object` properties, the classes referred to) and `DATAMODEL.md` (Mermaid class diagrams: an overview of inheritance and references, then the classes with their properties, split by `GROUPS` when a diagram would exceed Mermaid's default 50,000-character limit). gridlabd does not publish the class an `object` property refers to, so `REFERENCES` in the script lists it for every `object` property (`module:class` for another module's class, an empty list for any object); the script fails when an `object` property has no entry, an entry names no `object` property, or a diagram is too large. A default under the user's home folder is written with `~`, so that the files do not depend on the machine that writes them. CI runs it with `--check`, which fails when either file differs from what the script writes, so a class change is merged with its data dictionary. Only `REFERENCES` and `GROUPS` are specific to a module; the rest of the script is the same in every module repository (arras-energy/arras-pypower#4, from arras-energy/arras-module-template#1). |
| 1.10 | The vendored PYPOWER 5.1.16 is `pypower._pypower` (`src/pypower/_pypower/`), moved from `arras._pypower` (arras-energy/arras#108; it was `pypower._pypower` before the package moved here, 1.7). Its files changed only in their package path (`src/pypower/_pypower/README.md`); the DC line test of `arras` (`test_pypower_dcline.py`) moved with it. numpy and scipy are listed in `requirements.txt` for it. `arras-powerflow`, whose `powerflow.solver` calls it (its decision 12.3), depends on `arras-pypower` (`arras-pypower @ git+https://github.com/arras-energy/arras-pypower` in its `requirements.txt`) and imports it from here; importing `pypower._pypower` imports the `pypower` package but does not load the module into a model, which `load()` does (1.2). It is private (not in the documentation) and not covered by the coverage report, as in `arras`. A change to it is checked against the `arras-powerflow` tests. (2026-12-03, arras-energy/arras#108; reversed 2026-12-04: the vendored copy is removed and replaced by the dependency `pypower8`, 1.11) |
| 1.11 | The solver is `pypower8` (`pypower8 @ git+https://github.com/eudoxys/pypower8` in `requirements.txt`), the MATPOWER 8.1 power flow and OPF with the module names, signatures, case format, options, and result dicts of PYPOWER 5.1.16, and the vendored PYPOWER of 1.10 (`src/pypower/_pypower/`) is removed. Its import name `pypower8` does not collide with this package's `pypower`, so PYPOWER no longer has to be vendored (11.2): `pypower._pypower.X` imports become `pypower8.X` (`solver`, the editor, the DC line test), with no other change. pypower8 added PYPOWER's DC line modules (`add_userfcn`, `remove_userfcn`, `toggle_dcline`, `idx_dcline`) for the editor (eudoxys/pypower8#9). The validation results (1.6) and the ported autotests (11.10) are unchanged; MATPOWER 8.1 removes two PYPOWER 5.1.16 failures gridlabd has (`enforce_q_limits TRUE`, the OPF of cases without branch ratings), listed under Differences from gridlabd in `pypower.solver`, and `toggle_dcline` also records the DC line status, as in MATPOWER 7.0 and later. `arras-powerflow` imports `pypower8` directly instead of `pypower._pypower` from this distribution. numpy stays a dependency (the package uses it directly); scipy comes with `pypower8`. (2026-12-04, eudoxys/pypower8#9) |
| 1.12 | The package adds model objects that gridlabd's `module/pypower` does not have, registered after gridlabd's 14 classes (so gridlabd's registration order of 11.1 is kept for those): `capacitor` (a switched capacitor bank of equal steps on a bus, added to the bus's `Bs`, with optional voltage control of its position and a dwell time), `condenser` (a synchronous condenser that sets the case data of its parent `gen`: no real power but its losses, reactive limits, voltage setpoint, status; a generator has a condenser or powerplants, not both), `switch` (a manually operated switch on a branch, a relay without controller), and `dclinecost` (a row of PYPOWER's `dclinecost` table for the OPF, the `gencost` of a DC line; the module sends one row per DC line when any has one, with no cost for the others). They are prototypes (TRL 7), documented in the style of 1.5 with "gridlabd's `pypower` module has no ... class" under Caveats instead of Differences from gridlabd, and tested in `src/pypower/_test/test_pypower_ancillary.py`; there are no gridlabd recordings to compare. (2026-12-07, #19) |
| 1.13 | The model objects (`capacitor`, `condenser`, `dclinecost`, `gencost`, `load`, `powerline`, `powerplant`, `relay`, `shunt`, `switch`, `transformer`) update the case data in fixed events: `precommit` for inputs from external sources (the object's own inputs, which players, schedules, weather, and controllers set, are read and checked), `presync` for state changes to other objects (the case data of the parent, written before the module's `sync` runs the solver; the parent's presync, top-down, resets what its children add), `postsync` for state changes from other objects (the solution read into the object's outputs; a control decision that changes the case data returns the clock to iterate), and `commit` for outputs to external targets (accumulated energy, costs, operations). Object controllers stay in `sync`, where they can make the time step iterate. A branch's `status` is `IN` only while its powerline or transformer (if any) is `IN` and every relay and switch on it is `CLOSED`; every writer computes the same value, so the order of siblings does not matter. Pass configurations name the sync passes each class handles. The moves from gridlabd's events are listed under each class's Differences from gridlabd; they change no value of the validation (1.6) or of the ported autotests (11.10), which pass unchanged. This departs from 11.5 for the timing of these updates only. (2026-12-07, #19) |
| 1.14 | DC lines change the solution: the solver enables PYPOWER's `toggle_dcline()` (`pypower8.toggle_dcline`) whenever the case has DC lines, passes the `dclinecost` rows to the OPF, and returns the solved DC line rows, from which the module sets the new `dcline` outputs `flow_from` and `flow_to` (and the OPF multipliers, now computed). The flows are sent in PYPOWER's column order (`PF`, `PT`, `QF`, `QT`; gridlabd sends `PF`, `QF`, `PT`, `QT`), and `loss1` is inferred as the loss fraction that the line output and PYPOWER use (gridlabd infers its complement). gridlabd passes the rows to PYPOWER, which ignores them, so its DC lines change nothing; the ported autotest `test_case9dc.glm` still passes (it checks the reference bus voltage). (2026-12-07, #19) |
| 1.15 | Arras PyPower edits the module's ancillary objects in an *Objects* tab (`pypower.editor._objects`): `load`, `powerplant`, `shunt`, and `capacitor` under *Bus*, `powerplant` and `condenser` under *Generator*, `powerline`, `transformer`, `relay`, and `switch` under *Branch*, a menu cascade by the case object they attach to, as `arras-powerflow` arranges its classes under `node` and `link`. Their properties come from the class behaviors' `PROPERTIES` (inputs only), without loading the module in the editor's process. *Auto* adds the objects the case data gives without changing the module's results: loads take the bus demand (bus `Pd`, `Qd` set to 0; buses with a demand time series are skipped), and the editor's PF adds the demand of the loads that are on, as the module does, so its results do not change either; capacitors take bus `Bs` (which the module's bus resets); powerplants and condensers reproduce generators (a powerplant posts its polynomial costs; the module then sets the generator's reactive limits from `pypower::default_reactive_power_fraction`); powerlines and transformers reproduce branches; open switches mark branches out of service. Saving a GLM model owns the ancillary classes (`GLM_OWNS_OBJECTS`) only when the editor read all their objects; with `#` directives, a parent that is not a case object, or an unnamed object with nested objects, they are read only and kept as they are. `.py` and `.json` cases keep them as `objects`. (2026-12-09, #25) |
| 1.16 | `pypower::qsts_solvers`, a set of `PF` (1, default) and `OPF` (2), selects the solvers of each solution and replaces gridlabd's `pypower::enable_opf` (#35). With `PF\|OPF`, `pypower.solver` runs the OPF, then the power flow from its results: generator `Pg`, `Qg`, and `Vg`, DC line flows and terminal voltages, and bus voltages as initial values. The solution received is the power flow's, with the OPF's multipliers, so the reference generator takes up the OPF's power mismatch. The power flow does not run when the OPF fails. The set is read once, at initialization, where an empty set is an error. `arras` accepts module globals that a module does not define, so `enable_opf TRUE` would be ignored without a message; the module gives a warning. The OPF tolerances keep gridlabd's loose defaults. |

### 11. The `pypower` module

Inside this group, numbers of other groups are decisions of `arras` (or of
the distributions their groups moved to), as they were when the group was
written; they are written "`arras` decision N" (or "`arras-tape` decision
N", ...) below. Decision 11.2 was edited for the move (1.7).

| # | Decision |
|---|---|
| 11.1 | (Extended 2026-12-07 by 1.12: four classes gridlabd does not have are registered after these.) The package reproduces gridlabd's `module/pypower` (`pypower.cpp`, `pypower_solver.py`, and the class files): the classes `bus`, `branch`, `dcline`, `gen`, `gencost`, `geodata`, `load`, `powerplant`, `powerline`, `relay`, `scada`, `shunt`, `transformer`, and `weather` in registration order, with the published property names, types, units, keywords (in reverse publication order, `arras-assert` decision 8.1), defaults (including the values the `create()` functions set), flags, descriptions, pass configurations, and readiness levels; the event handlers each class exports; and the module globals in gridlabd's creation order (`pypower::message_flags`, the globals the class constructors create, then those of `init()`). One module per class, the solver call in `solver.py` (`pypower_solver.py`), and private helpers: `_common.py` (messages, state, and the value helpers and complex notation of `arras._values`, `arras` decision 1.18), `_base.py` (registration), `_module.py` (the module solvers and the data exchange of `pypower.cpp`), `_controller.py` (object controllers), `_weather.py` (weather files). |
| 11.2 | PYPOWER is vendored: the 75 modules of PYPOWER 5.1.16 (the version gridlabd pins in `python/requirements.csv`, BSD license) that `runpf()` and `runopf()` import, changed only for numpy 2 and current scipy and for the package path (`src/arras/_pypower/README.md` in `arras`). The package name `pypower` (`arras` decision 1.13) is PYPOWER's import name, so PYPOWER cannot be a dependency. numpy and scipy become the first third-party dependencies (`requirements.txt` of `arras`, arras-energy/arras#19). Their results were checked against PyPI's PYPOWER 5.1.16 under numpy 1.26 and scipy 1.13 on seven cases (2026-11-24). The vendored copy was `pypower._pypower` until the package moved here; it was `arras._pypower` (`arras` decision 1.19, 2026-11-28, arras-energy/arras#95), because `arras`'s `powerflow` calls it too, and it is `pypower._pypower` again (1.10, 2026-12-03, arras-energy/arras#108); `arras-powerflow` depends on this distribution for it. (edited 2026-12-04: PYPOWER is no longer vendored; the solver is the dependency `pypower8`, MATPOWER 8.1 with the PYPOWER 5.1.16 API, whose import name does not collide with `pypower`, 1.11) |
| 11.3 | The module solvers `init`, `precommit`, `sync`, `commit`, and `term` reproduce gridlabd's `on_init()` ... `on_term()`. Module initialization (importing the controllers module, allocating the solver data, reading the solver options once per run) is the `preinit` solver, which `arras.runner` calls before any object initializes, as gridlabd's `init_all()` calls `module_initall()` first (`arras` decision 7.11); the module has no `init` (`postinit`) solver, and the class handlers do not check whether the module has initialized. A failed module initialization fails the run with `INIERR` before any object initializes. This needs `arras` with arras-energy/arras#129 (commit 2c502a9, 2026-12-03); `requirements.txt` installs `arras` from `main`, which has it. (Edited 2026-12-03, #1: until then the module initialized at its first object's initialization, and the `init` solver ran it when no object did, because `arras.runner` initialized modules only after objects.) |
| 11.4 | The data exchange reproduces `update_controller()` and `update_solution()` item by item: a value is sent only when it differs from the item by more than `solver_update_resolution`; an integer item that is not an integer reads as -1, as `PyLong_AsLong()` gives it, so the first call sends everything, and generator rows that the solver replaced with its (float) solution count as changed at the next sync, which runs the solver again; only the changes of the columns gridlabd counts make the solver run; the solver runs the first time and after such changes; values received that changed make the time step iterate. |
| 11.5 | (Edited 2026-12-07: the events in which the model objects update the case data follow 1.13, and DC lines change the solution, 1.14.) Behavior that changes results is reproduced, except for the quirks fixed in 11.6. Module precommit times count only as `arras.runner` uses them (`arras` decision 2.13). Complex values keep a notation per value as gridlabd's `complex` class does (`j` for new values, the left operand's for arithmetic, `d` from `SetPolar()`), so recordings match gridlabd's. |
| 11.6 | These gridlabd defects are fixed in `arras` (2026-11-24), filed in gridlabd (2026-11-25), and listed under Differences from gridlabd (`arras` decision 1.4): `bus.S` is the base load (gridlabd publishes it at the address of `Pd`); bus and load voltage angles are taken in degrees (gridlabd passes degrees to `SetPolar()` as radians); `powerplant.emissions_rate` and `total_emissions` are their own values (gridlabd publishes them at the addresses of `energy_rate` and `total_cost`), costs accumulate over the hours since the last commit (gridlabd's integer division by the time since the last precommit gives 0), and emissions accumulate; `pypower::total_loss` is the loss of the last solution (gridlabd adds every solution's); branch OPF multipliers are received from the solution; the global `pypower::default_reactive_power_fraction` is named without `[pu]` (arras-energy/gridlabd#414). These gridlabd quirks are also fixed in `arras` (2026-11-25), each filed in gridlabd and listed under its module's Differences from gridlabd: a `CONTINUOUS_V` shunt's reference voltage is the limit crossed and its changes start the dwell time (gridlabd#409; gridlabd assigns a `bool`, so the reference is 1, and never sets `last_update`); a `REACTIVE` shunt adds its admittance to `Qd` (gridlabd#408; gridlabd adds it to `Pd`); a generator resets `Pmax` at each presync and its powerplants add the change of their output since their last presync, so generator totals no longer grow with the iterations of a time step (gridlabd#410); a powerline leaves its branch's `rateA` unchanged (gridlabd#411; gridlabd sets it to 0); DC line multipliers are received in the columns they are sent in (gridlabd#412); the ported autotest `controllers.py` treats relay `status` 0 as `CLOSED` (gridlabd#413). (Edited 2026-12-07, #21: the solver passes a piecewise linear cost with `NCOST` the number of its points, and pads cost rows of different lengths, listed under `pypower.solver`'s Differences from gridlabd; gridlabd passes the number of values, so its piecewise linear OPF fails.) |
| 11.7 | Where gridlabd's behavior is undefined, the package defines it and lists it (`arras` decision 1.4): a load without parent or `Vn` fails its initialization; divisions by zero give C's infinities and `nan`. |
| 11.8 | The controllers module is imported as a new module object for each run (gridlabd imports it once per process); the `gridlabd` object that gridlabd adds to it is not added. Python exceptions in controllers are one error line. When the `modelname` global is empty (`arras` does not set it), saved case files are named after the run's first model file. |
| 11.9 | Error messages are written as `gl_error()` writes them and end the run with `RUNERR` without stopping it (`Runner.setexitcode()`, `arras` decision 2.14), as `tape` does (`arras-tape` decision 10.6). |
| 11.10 | The tests port every gridlabd autotest in `module/pypower/autotest/` (25) to `src/pypower/_test/data/`, with the changes listed in its README: cases converted to GLM by `make_cases.py` (gridlabd's `py2glm.py` conversion), IANA time zones, global units converted, `#for` loops expanded, the `#on_exit` checks made by the tests, and the weather and player files trimmed to the times run. The recordings that gridlabd wrote are compared line for line (except the first row `arras`'s recorders add, `arras-tape` decision 10.4). Without a gridlabd build in the session, published properties were checked against the C++ source. |

## Conventions inherited

From `arras` ([DESIGN.md](https://github.com/arras-energy/arras/blob/main/DESIGN.md),
"Conventions inherited"), and through it the Eudoxys package guidelines
([eudoxys/claude](https://github.com/eudoxys/claude), `skills/eudoxys-package`):

- `src/` layout with the tests in `src/pypower/_test/` and their data in
  `src/pypower/_test/data/`, each with a README (`arras` decision 1.11);
- one module per class with one public class; private helpers start
  with `_`;
- behavior from class event handlers `python:pypower.EVENT` (`arras`
  decisions 1.13, 2.6); messages through `Runner.current()`;
- exceptions derived from `arras.exceptions.ArrasException`
  (`PypowerError`), arguments checked early;
- "Differences from gridlabd" numbered in each module docstring with the
  reference commit (`arras` decision 1.4);
- pinned runner and Python in CI; pylint informational; coverage
  informational;
- one concern per PR, each PR referencing an approved issue
  (`CONTRIBUTING.md`); every issue assigned (`assign-issues.yaml`).

Departures from the Eudoxys guidelines, as in `arras`: the `src/` layout,
the documentation at `arras-energy.github.io` rather than `eudoxys.com`,
and no `"eudoxys"` keyword (not a Eudoxys package; not installed with
`epm`).

## Module layout

```
src/pypower/       gridlabd pypower module (group 11), entry point pypower:load
  __init__.py      package docs; load(model), classes(), init/precommit/presync/sync/postsync/commit(name,t)
  bus.py           Bus: class bus; add_load()
  branch.py        Branch: class branch; distance()
  dcline.py        Dcline: class dcline
  gen.py           Gen: class gen; powerplant and cost links
  gencost.py       Gencost: class gencost; check(), evaluate() (cost models)
  geodata.py       Geodata: class geodata; geocode_decode()
  load.py          Load: class load
  powerplant.py    Powerplant: class powerplant
  powerline.py     Powerline: class powerline
  relay.py         Relay: class relay
  scada.py         Scada: class scada
  shunt.py         Shunt: class shunt
  transformer.py   Transformer: class transformer
  weather.py       Weather: class weather
  capacitor.py     Capacitor: class capacitor (1.12)
  condenser.py     Condenser: class condenser (1.12)
  dclinecost.py    Dclinecost: class dclinecost (1.12)
  switch.py        Switch: class switch (1.12)
  solver.py        solver(pf_case): the PYPOWER call (gridlabd pypower_solver.py), with pypower8
  _module.py       ModuleState; module solvers; data exchange with the solver and controllers
  _controller.py   object controllers (load, powerplant, relay)
  _weather.py      WeatherData: weather files of buses and weather objects
  _common.py       messages, state, flags; the value helpers and C arithmetic of arras._values
  _base.py         PypowerClass: registration
  _test/           pytest tests
    data/          gridlabd pypower autotests ported to arras; cases, make_cases.py, gridlabd outputs
  _validate/       results compared with the case solutions and gridlabd's recordings (1.6)
  editor/          Arras PyPower, the model editor (1.8), from eudoxys/ppedit; entry point arras.editors pypower
    __init__.py    package docs; EDITOR (PypowerEditor, arras.editor.Editor)
    __main__.py    python -m pypower.editor serve|convert|check
    case.py        Case: tables, file formats, edits, validation, PF/OPF (pypower8)
    server.py      create_app(case, path, ...): Flask server and JSON API
    cli.py, claude.py, _cvxopf.py, _dcline.py, _psse.py, _solveproc.py, _tableio.py, _branding.py
    static/        the page (vanilla JS; vendored Plotly)
    cases/         PYPOWER 5.1.16 built-in cases
    _test/         ppedit's tests (test_editor_*.py) and test_editor_arras.py
```

Dependencies on `arras`:

```mermaid
graph LR
  pypower --> arras.model
  pypower --> arras.module
  pypower --> arras.oclass
  pypower --> arras.runner
  pypower --> arras.exceptions
  pypower --> arras.exitcodes
  pypower --> arras._core
  pypower --> arras._values
```

Module packages that read `pypower` objects, through the model only
(1.2); `powerflow` and `pypower` both import the solver `pypower8`
(1.11):

```mermaid
graph LR
  powerflow -.-> pypower
  powerflow --> pypower8
  pypower --> pypower8
```

## Contracts

| function | called by | does |
|---|---|---|
| `load(model)` | `arras.model.Model.load_module("pypower")` (entry point) | loads the module in `Module.registry` with its solvers; registers the 18 classes (once per process); creates the `pypower::` globals in the model |
| `init`, `precommit`, `presync`, `sync`, `postsync`, `commit` `(name, t)` | the event handlers of the classes | the object behavior of each class (11.1); raise `PypowerError` outside a run or for an object of another class |
| `classes()` | users | the registered classes of module `pypower`, in registration order |
| `pypower.solver.solver(pf_case)` | the module solvers | solves a case with PYPOWER (`runpf()`, `runopf()`, or `runopf()` then `runpf()`, 1.16) as gridlabd's `pypower_solver.py` does; saves case files on request |

## Data sources and method

| output | source |
|---|---|
| bus voltages, generator outputs, branch flows, DC line flows, OPF multipliers | `pypower8` (MATPOWER 8.1 with the PYPOWER 5.1.16 API, 1.11): `runpf()` (`NR`, `FD_XB`, `FD_BX`, `GS`, DC), `runopf()`, or both (1.16) |
| bus and powerplant weather | weather files of `bus` and `weather` objects (`_weather.py`) |
| values by location | `geodata` files |
| controlled values | the functions of the controllers module (11.8) |

The values are reproduced, not reconciled: the tests compare gridlabd's
recordings line for line (11.10) and the validation reports the
differences from the published case solutions (1.6).

## Files and formats

| format | read | write | reference |
|---|---|---|---|
| bus and powerplant weather CSV | `pypower._weather.WeatherData` | — | gridlabd `module/pypower/bus.cpp`, `weather.cpp` |
| geodata CSV | `pypower.geodata.Geodata` | — | gridlabd `module/pypower/geodata.cpp` |
| saved cases (`save_case`) | — | `pypower.solver` (`csv`, `json`, `py`), solver results (JSON), failure diagnostics (text) | gridlabd `module/pypower/pypower_solver.py` |
| controllers module | `pypower._controller` (imported per run, 11.8) | — | gridlabd `module/pypower/pypower.cpp` |

## Dependencies

| need | status |
|---|---|
| `arras` | ✔ `arras-energy/arras` `main` with arras-energy/arras#95: public modules, `arras._core`, `arras._values` (1.1), and `Model.module_installer` (`arras` decision 6.17) for the tests; with arras-energy/arras#129 (commit 2c502a9): the `preinit` module event (11.3) |
| `arras-assert`, `arras-tape` | test only: the ported autotests load `module assert;` and `module tape;` (1.3) |
| third-party packages | `pypower8` (`eudoxys/pypower8` `main`, with numpy and scipy), 1.11; numpy directly; Flask (also required by `arras` for `arras --edit`) and pandas for the editor (1.8) |
| `arras` editor API | `arras.editor` (`arras --edit`, `arras` decision group 16), arras-energy/arras#112, and the DC line modules of `pypower8`, eudoxys/pypower8#9 (1.8, 1.11; vendored as `pypower._pypower` before, arras-energy/arras#113) |
| `gridlabd` install | not needed; the recordings gridlabd wrote are committed (11.10) |

## Known issues to handle

- The package imports private `arras` modules (1.1); `arras` checks a
  change to them against this repository's tests by hand before merging
  it (`arras` known issues), and this repository's CI tests `arras`
  `main` weekly.
- `arras`'s `powerflow` reads `pypower` loads by property name (1.2);
  renaming them breaks `substation`, and `arras` CI tests that only
  against this repository's `main`.
- The ported autotests are changed where `arras` needs it (IANA time
  zones, global units converted, no `#if` macros, `#for` loops expanded;
  `src/pypower/_test/data/README.md`); `arras` open questions 2 and 8
  and arras-energy/arras#41 would remove some of these changes.
- The solutions of `case14`, `case57`, and `case118` differ from the
  published case voltages by up to 0.045 pu and 0.75 deg, inside the
  tolerances the gridlabd autotests give them (`case39` agrees to 5e-7);
  the cause is not identified (`src/pypower/_validate/README.md`).
  They are the same with `pypower8` as with the vendored PYPOWER 5.1.16
  (1.11).
- `pypower8` is installed from its `main` (1.11); a change there can
  change results here, and this repository's weekly CI run tests it.

## Open questions

None at this time.
