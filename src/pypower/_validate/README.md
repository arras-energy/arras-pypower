Validation
----------

## Values against independent references

Does the package give the power flow solutions that the published cases
give, and the values that gridlabd records for the same models? The tests
check that every ported gridlabd autotest succeeds and that the
recordings gridlabd wrote are reproduced line for line (decision 11.10);
this measures how close the values are and records the figures (decision
1.6). The class definitions are checked against gridlabd's published
properties by `../_test/test_pypower_module.py`.

Run it from the repository root, with the package, `arras-assert`, and
`arras-tape` installed:

	python3 src/pypower/_validate/validate_reference.py [CASE ...]

`CASE` is a case name (`case14`, `case39`, `case57`, `case118`) or the
name of a recording (`test_case14_ts.csv`, ...). It prints a markdown
table of the metrics of each case and exits with the number of cases that
have values outside the tolerance. `../_test/test_validate_reference.py`
runs every case and checks that none has, so a change that moves a value
outside its tolerance shows up as a test failure. The whole validation
takes about 20 seconds.

### Inputs

| Input | File | Basis |
| ----- | ---- | ----- |
| published case solutions | `../_test/data/case14.py`, `case39.py`, `case57.py`, `case118.py` | the bus voltage magnitudes (`Vm`, column 8) and angles (`Va`, column 9) of the PYPOWER 5.1.16 case files, as gridlabd's autotests copy them (see `../_test/data/README.md`) |
| tolerances of the case solutions | `../_test/data/test_case14.glm`, `test_case39.glm`, `test_case57.glm`, `test_case118.glm` | the `MRES` (pu) and `ARES` (deg) macros that the gridlabd autotests give their `caseNAME_verify.glm` asserts |
| gridlabd recordings | `../_test/data/*_record.csv`, `test_case14_ts.csv`, `test_derating_powerplant_capacity.csv` | written by gridlabd's recorders for the gridlabd autotests (master 076e78a); the same files `../_test/test_pypower_autotest.py` compares |
| models | `../_test/data/test_*.glm`, `case*.glm` | the ported gridlabd autotests and the cases converted by `make_cases.py` |

### Procedure

1. For each case, copy the test data to a new temporary folder (the
   gridlabd recordings renamed `*.gridlabd`), and run the autotest there
   with `arras.runner.Runner`, with module installs turned off (`run()`).
2. Case solutions (`solution()`): read each bus's solved `Vm` and `Va`
   and compare them with the case file's; a value is outside the
   tolerance when its error is larger than the autotest's `MRES` or
   `ARES`.
3. Recordings (`recording()`): drop the first row that `arras`'s
   recorders add at the start time (`arras-tape` decision 10.4), read
   gridlabd's `GMT` as `UTC`, and compare every number (real or complex)
   with gridlabd's; a value is outside the tolerance when its error is
   larger than `1e-9 + 1e-5*|reference|` (the 6 significant digits that
   gridlabd's recorders write). Timestamps and other text must be equal,
   and missing or extra rows or columns count as values outside the
   tolerance.
4. Metrics (`metrics()`): the number of values, the largest absolute and
   relative errors and where they occur, the root mean square relative
   error (over the nonzero references), and the number of values outside
   the tolerance.

### Results

2026-11-28, `arras-pypower` 0.0.0 (the code moved from `arras` 3e7b450)
with `arras` at arras-energy/arras#95, numpy 2.5.5, scipy 1.18.1:

| Case | Values | Max abs error | at | Max rel error | at | RMS rel error | Outside tolerance |
| ---- | -----: | ------------: | -- | ------------: | -- | ------------: | ----------------: |
| case14 Vm (pu) | 14 | 0.0223 | pp_bus_9 | 0.0211 | pp_bus_9 | 0.00924 | 0 |
| case14 Va (deg) | 14 | 0.198 | pp_bus_12 | 0.0139 | pp_bus_6 | 0.00759 | 0 |
| case39 Vm (pu) | 39 | 4.8e-08 | pp_bus_25 | 4.54e-08 | pp_bus_25 | 2.37e-08 | 0 |
| case39 Va (deg) | 39 | 4.92e-07 | pp_bus_15 | 4.34e-08 | pp_bus_15 | 1.81e-08 | 0 |
| case57 Vm (pu) | 57 | 0.0442 | pp_bus_25 | 0.045 | pp_bus_25 | 0.0131 | 0 |
| case57 Va (deg) | 57 | 0.745 | pp_bus_46 | 0.0627 | pp_bus_46 | 0.0125 | 0 |
| case118 Vm (pu) | 118 | 0.0185 | pp_bus_44 | 0.0187 | pp_bus_44 | 0.00339 | 0 |
| case118 Va (deg) | 118 | 0.364 | pp_bus_44 | 0.0293 | pp_bus_1 | 0.0127 | 0 |
| test_case14_weather_pp_bus_1_record | 7440 | 0 | - | 0 | - | 0 | 0 |
| test_case14_sensitivity_pp_bus_1_record | 7440 | 0 | - | 0 | - | 0 | 0 |
| test_case14_geodata_load_2_record | 3 | 0 | - | 0 | - | 0 | 0 |
| test_derating_powerplant_capacity | 80 | 0 | - | 0 | - | 0 | 0 |
| test_case14_storage_record | 98 | 0 | - | 0 | - | 0 | 0 |
| test_case14_ts | 1344 | 0 | - | 0 | - | 0 | 0 |
| test_case14_powerplant_pp_gen_2_record | 3 | 0 | - | 0 | - | 0 | 0 |
| test_case14_powerplant_pp_powerplant_2_record | 6 | 0 | - | 0 | - | 0 | 0 |

### Known gaps

- The solutions of `case14`, `case57`, and `case118` differ from the
  published case voltages by up to 0.045 pu and 0.75 deg, inside the
  tolerances that the gridlabd autotests give them, while `case39` agrees
  to 5e-7. The causes are not identified here; this validation records the
  size of the differences only. There is no threshold other than the
  autotests' tolerances.
- gridlabd recordings exist only for the autotests listed above; the
  other autotests are checked by their asserts and `check_case.py`
  (`../_test/test_pypower_autotest.py`), not value by value.
- The optimal power flow is not compared with a reference solution here;
  `test_case14_opf.glm`'s asserts hold its voltages to 0.001 pu.
- The solver itself is `pypower8` (decision 1.11), which pypower8
  validates against MATPOWER 8.1. The results above did not change when
  it replaced the vendored PYPOWER 5.1.16 (2026-12-04); the vendored
  copy had been checked against PyPI's PYPOWER 5.1.16 under numpy 1.26
  and scipy 1.13 on seven cases.
