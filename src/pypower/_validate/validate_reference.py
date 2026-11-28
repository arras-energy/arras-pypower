"""Values of the `pypower` module against independent reference values

Two references (decision 1.6):

1. Case solutions: the bus voltage magnitudes `Vm` (pu) and angles `Va`
   (deg) that the PYPOWER case files publish (`../_test/data/caseNAME.py`,
   the solved MATPOWER cases), compared with the solution of each ported
   gridlabd autotest that checks them with `caseNAME_verify.glm`
   (`test_case14`, `test_case39`, `test_case57`, `test_case118`), within
   the autotest's tolerances (`MRES`, `ARES`).
2. gridlabd recordings: every value of the files that gridlabd's
   recorders wrote for the ported autotests (`../_test/data/*_record.csv`,
   `test_case14_ts.csv`, `test_derating_powerplant_capacity.csv`),
   compared with what `arras` records for the same autotest, within the 6
   significant digits that gridlabd's recorders write.

Run it from the repository root, with the package, `arras-assert`, and
`arras-tape` installed:

    python3 src/pypower/_validate/validate_reference.py [CASE ...]

It prints a markdown table of the metrics of each case and exits with the
number of cases that have values outside the tolerance.
`../_test/test_validate_reference.py` runs some of the cases and checks
that none has.
"""

import os
import re
import sys
import math
import cmath
import shutil
import tempfile
import importlib.util

from arras.oclass import Class
from arras.module import Module
from arras.model import Model
from arras.runner import Runner
from arras._values import text_to_complex

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_test", "data")
"""The test data folder (ported autotests, cases, gridlabd recordings)"""

SOLUTIONS = {
    "case14": "test_case14.glm",
    "case39": "test_case39.glm",
    "case57": "test_case57.glm",
    "case118": "test_case118.glm",
}
"""Case solutions: case name and the autotest that solves it"""

RECORDINGS = {
    "test_case14_weather_pp_bus_1_record.csv": "test_case14_weather.glm",
    "test_case14_sensitivity_pp_bus_1_record.csv": "test_case14_sensitivity.glm",
    "test_case14_geodata_load_2_record.csv": "test_case14_geodata.glm",
    "test_derating_powerplant_capacity.csv": "test_derating.glm",
    "test_case14_storage_record.csv": "test_case14_storage.glm",
    "test_case14_ts.csv": "test_case14_ts.glm",
    "test_case14_powerplant_pp_gen_2_record.csv": "test_case14_powerplant_opt.glm",
    "test_case14_powerplant_pp_powerplant_2_record.csv": "test_case14_powerplant_opt.glm",
}
"""gridlabd recordings and the autotest that writes them (the files that
`../_test/test_pypower_autotest.py` compares line for line)"""

RTOL = 1e-5
"""Relative tolerance of a recorded value (6 significant digits)"""

ATOL = 1e-9
"""Absolute tolerance of a recorded value"""

def run(file:str, folder:str) -> Runner:
    """Run an autotest in `folder`, with the test data copied there (the
    recordings gridlabd wrote are renamed `*.gridlabd` first)"""
    for name in os.listdir(DATA):
        if os.path.isfile(os.path.join(DATA, name)):
            target = name + ".gridlabd" if name in RECORDINGS or name.endswith("_record.csv") else name
            shutil.copy(os.path.join(DATA, name), os.path.join(folder, target))
    cwd = os.getcwd()
    os.chdir(folder)
    Class.reset()
    Module.reset()
    installer, Model.module_installer = Model.module_installer, None
    try:
        return Runner(file)
    finally:
        Model.module_installer = installer
        Class.reset()
        Module.reset()
        os.chdir(cwd)

def defines(file:str) -> dict[str,float]:
    """The numeric `#define NAME=VALUE` macros of a GLM file"""
    with open(os.path.join(DATA, file), encoding="utf-8") as fh:
        return {m.group(1): float(m.group(2))
            for m in re.finditer(r"^#define\s+(\w+)=([-+.\deE]+)", fh.read(), re.MULTILINE)}

def case_data(name:str) -> dict:
    """The data of a PYPOWER case file `NAME.py` in the test data folder"""
    spec = importlib.util.spec_from_file_location(name, os.path.join(DATA, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, name)()

def metrics(case:str, pairs:list[tuple[str,complex,complex]], tolerance) -> dict:
    """Error metrics of `(where, value, reference)` pairs; `tolerance(ref)`
    is the largest error accepted"""
    row = {"case": case, "values": len(pairs), "max_abs": 0.0, "at_abs": "",
        "max_rel": 0.0, "at_rel": "", "rms_rel": 0.0, "outside": 0}
    squares = []
    for where, value, ref in pairs:
        same = value == ref or (cmath.isnan(value) and cmath.isnan(ref)) # equal infinities, nan for nan
        err = 0.0 if same else abs(value - ref)
        if err > row["max_abs"]:
            row["max_abs"], row["at_abs"] = err, where
        if ref != 0:
            rel = err / abs(ref)
            squares.append(rel*rel)
            if rel > row["max_rel"]:
                row["max_rel"], row["at_rel"] = rel, where
        if not err <= tolerance(ref):
            row["outside"] += 1
    row["rms_rel"] = math.sqrt(sum(squares)/len(squares)) if squares else 0.0
    return row

def solution(case:str, folder:str) -> list[dict]:
    """Rows of the `Vm` and `Va` errors of a case's solution"""
    file = SOLUTIONS[case]
    runner = run(file, folder)
    if runner.returncode != 0:
        raise RuntimeError(f"{file} failed with exit code {runner.returncode}")
    tol = defines(file)
    vm, va = [], []
    for bus in case_data(case)["bus"]:
        name = f"pp_bus_{bus[0]:.0f}"
        vm.append((name, float(runner.model.get_property(name, "Vm").split()[0]), float(bus[7])))
        va.append((name, float(runner.model.get_property(name, "Va").split()[0]), float(bus[8])))
    return [metrics(f"{case} Vm (pu)", vm, lambda ref: tol["MRES"]),
        metrics(f"{case} Va (deg)", va, lambda ref: tol["ARES"])]

_NUMBER = r"[-+]?(?:(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?|inf|nan)"
_RECORDED = re.compile(rf"\s*{_NUMBER}(?:{_NUMBER}[ijdr])?(?:\s+[^\s\d]\S*)?\s*", re.IGNORECASE)

def _value(text:str) -> complex|None:
    """A recorded number (real or complex, optionally with a unit), or
    `None` for text that is not one (timestamps, keywords)"""
    if not _RECORDED.fullmatch(text):
        return None
    return text_to_complex(text)

def recording(name:str, folder:str) -> list[dict]:
    """Row of the errors of a recording; timestamps and other text must
    be equal, and count as values outside the tolerance when they are not"""
    run(RECORDINGS[name], folder)
    with open(os.path.join(folder, name + ".gridlabd"), encoding="utf-8") as fh:
        expected = [x.replace(" GMT,", " UTC,") for x in fh.read().splitlines()]
    with open(os.path.join(folder, name), encoding="utf-8") as fh:
        actual = fh.read().splitlines()
    if len(actual) == len(expected) + 1:
        actual = actual[:1] + actual[2:] # arras's first row at the start time (tape decision 10.4)
    pairs, mismatched = [], abs(len(actual) - len(expected))
    header = expected[0].split(",") if expected else []
    for row, (want, got) in enumerate(zip(expected[1:], actual[1:]), 2):
        want, got = want.split(","), got.split(",")
        mismatched += abs(len(want) - len(got))
        for col, (ref, value) in enumerate(zip(want, got)):
            ref_value, value_value = _value(ref), _value(value)
            where = f"row {row} {header[col] if col < len(header) else col}"
            if ref_value is None or value_value is None:
                mismatched += ref != value
            else:
                pairs.append((where, value_value, ref_value))
    result = metrics(name.removesuffix(".csv"), pairs, lambda ref: ATOL + RTOL*abs(ref))
    result["outside"] += mismatched
    return [result]

def validate(cases:list[str]|None=None) -> list[dict]:
    """Metrics of the cases (all of them by default), each run in a new
    temporary folder"""
    names = list(SOLUTIONS) + list(RECORDINGS) if not cases else cases
    rows = []
    for name in names:
        with tempfile.TemporaryDirectory() as folder:
            if name in SOLUTIONS:
                rows.extend(solution(name, folder))
            elif name in RECORDINGS:
                rows.extend(recording(name, folder))
            else:
                raise ValueError(f"unknown case '{name}' (cases: {', '.join(list(SOLUTIONS) + list(RECORDINGS))})")
    return rows

def table(rows:list[dict]) -> str:
    """Markdown table of the metrics"""
    lines = ["| Case | Values | Max abs error | at | Max rel error | at | RMS rel error | Outside tolerance |",
        "| ---- | -----: | ------------: | -- | ------------: | -- | ------------: | ----------------: |"]
    for row in rows:
        lines.append(f"| {row['case']} | {row['values']} | {row['max_abs']:.3g} | {row['at_abs'] or '-'} "
            f"| {row['max_rel']:.3g} | {row['at_rel'] or '-'} | {row['rms_rel']:.3g} | {row['outside']} |")
    return "\n".join(lines)

def main(args:list[str]) -> int:
    """Print the table of the cases named (all by default); returns the
    number of cases with values outside the tolerance"""
    rows = validate(args)
    print(table(rows))
    return sum(1 for row in rows if row["outside"])

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
