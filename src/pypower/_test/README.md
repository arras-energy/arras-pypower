Testing
-------

From the repository root:

	python3.12 -m venv .venv
	. .venv/bin/activate
	pip install -e . pytest pytest-cov
	pip install --no-deps "arras-assert @ git+https://github.com/arras-energy/arras-assert" \
	    "arras-tape @ git+https://github.com/arras-energy/arras-tape"
	pytest --cov

The package must be installed (editable or not), because `Model` finds the
module through the `arras.modules` entry point in `pyproject.toml`.
Installing it installs `pypower8` (the solver, with numpy and scipy) and
`arras` from their `main` unless they are installed; install
an `arras` working copy first (`pip install -e ../arras`) to test against
it. The ported autotests load the `assert` and `tape` modules, which are
in their own distributions (`arras-assert`, `arras-tape`); `--no-deps`
keeps the installed `arras`. The repository's `conftest.py` turns `arras`
module installs off, so a missing module fails a test rather than being
installed. The tests use no
network and no credentials, and finish in about a minute (about 2
minutes with coverage), most of it in the month-long hourly runs of the
ported autotests (`test_case14_load`, `_load_drop`, `_powerline`,
`_geodata`, `_weather`, `_sensitivity`, 745 time steps each).
`conftest.py` runs each test in an empty temporary folder with empty
`arras.oclass.Class.registry` and `arras.module.Module.registry`, ignores
the `data` folder when collecting tests, and provides helpers (the
`helpers` fixture): `model()` and `run()` (GLM text after a clock and
`module pypower;`), `THREE_BUS` (a three-bus network whose solution is
known), `copy_data()` (the test data into the working folder), `write()`,
`lines()`, `errors()`, and `warnings()`.

test_pypower_autotest.py
------------------------

Runs each ported gridlabd autotest (`data/test_*.glm`) in its own folder.
Files named `_opt` may fail, as gridlabd ignores their exit code; the
others must succeed with no error lines. Then makes the checks of the
autotests' `#on_exit` commands:

- `check_case.py CASE.json CASE_ref.json pp_bus_1/Vm` (from `case.glm`):
  the solution's `pp_bus_1` `Vm` equals the case's within 1e-4 of it;
  `test_case14_err` (whose case has a wrong `Vm`) must fail it.
- the recordings that gridlabd wrote, line for line:
  `test_case14_weather_pp_bus_1_record.csv`,
  `test_case14_sensitivity_pp_bus_1_record.csv`,
  `test_case14_geodata_load_2_record.csv`,
  `test_derating_powerplant_capacity.csv`,
  `test_case14_storage_record.csv`, `test_case14_ts.csv`, and the
  generator and powerplant recordings of `test_case14_powerplant_opt`.
  `arras`'s recorders write a first row at the start time that gridlabd's
  do not (tape decision 10.4); that row is left out, and `GMT` reads
  `UTC`.

It also checks: the OPF of case 14 (the autotest's asserts hold gridlabd's
voltages to 0.001 pu) and its case files; the bus demand of the
powerplant autotest (gridlabd's recording keeps the voltages of the first
solution all day, so voltages are not compared); the OPF dispatch
autotest (generator outputs unchanged; its voltage asserts depend on the
numerical libraries and may fail, which gridlabd allows); the controllers
of `test_case14_controller` (49 steps, the SCADA historian); the loads,
powerlines, autosizing, and shunts of their autotests.

test_pypower_module.py
----------------------

The docstring examples of every module and the README examples;
registration of the module with
its solvers, its 14 classes in gridlabd's order, and its globals in
gridlabd's order; published properties, units, defaults, keywords (in
gridlabd's order), flags, pass configurations, readiness levels, and
event handlers; handlers outside a run and on objects of other classes;
the solver call: the five power flow methods, generators out of service,
the three save formats and `jsonify()`, failures (diagnostics files,
`stop_on_failure`, exceptions), the OPF and its debug tables; and the
helpers (complex notations, C division and square root, `from_string()`,
geohashes, message flags, saved case names).

test_pypower_dcline.py
----------------------

The DC line modules of `pypower8`, which the editor uses: they import,
`idx_dcline`'s column indexes, and `add_userfcn()`, `remove_userfcn()`,
and `toggle_dcline()` register and remove the user functions as PYPOWER
does, with the DC line status that MATPOWER 7.0 added
(`toggle_dcline(ppc,"status")`). They tested the vendored
`pypower._pypower` until decision 1.11 (moved from `arras` with
arras-energy/arras#108).

test_pypower_classes.py
-----------------------

The three-bus network's solution, losses, and currents, also with bus
numbers other than 1 to N and buses created out of order (#27); models without
branches; `maximum_timestep`; solver failures; the OPF with tight
tolerances (the defaults are gridlabd's loose ones); verbose messages;
and each class: bus base loads, weather files, and sensitivities; weather
objects; branch errors and autosizing; generator and cost model errors;
DC line losses, control points (with a constant loss, #33), and status; load status and voltages;
powerplants on buses (storage) and generators (derating, ramps, costs,
emissions); powerline, transformer, relay, and shunt behavior and
errors; geodata targets and file errors; saved case files.

test_pypower_ancillary.py
-------------------------

The model objects of decisions 1.12 to 1.14: the events each model object
handles and its pass configuration; capacitors (manual steps added to the
bus's `Bs`, the reactive power at the solved voltage, position limits,
voltage control with its dwell time and operations count, errors);
condensers (the generator's case data, the reactive power and energy,
`OFFLINE`, errors, PQ buses); switches (the branch's status combined with
transformers, powerlines, and relays whatever the order of the objects,
the current, the operations counted from a `tape` player, errors); DC
lines solved with `toggle_dcline()` (fixed flow, losses, terminal
voltages); the OPF dispatch of a DC line at the cost of its `dclinecost`
(none, linear, piecewise linear) and the published costs; cost model
checks at precommit; and `pypower.gencost.evaluate()`.

test_pypower_controllers.py
---------------------------

The controllers module: `on_init`, `on_precommit`, `on_sync`,
`on_commit`, and `on_term` calls and results, functions that are not
callable or fail, halting with `stop_on_failure`, a module that cannot be
imported, module initialization before any object (no object initializes
when it fails) and in a run without objects; load, powerplant, and relay controllers (arguments, results,
errors, values not accepted); and SCADA points, historian, and writes.

test_validate_reference.py
--------------------------

Runs every case of the validation (`../_validate/validate_reference.py`,
decision 1.6) and checks that none has values outside its tolerance;
checks that the validation compares the same recordings as
`test_pypower_autotest.py` and the solutions of the autotests that
include `caseNAME_verify.glm`; and tests its metrics and table. It takes
about 20 seconds.
