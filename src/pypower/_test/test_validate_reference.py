"""The validation (`../_validate/validate_reference.py`, decision 1.6):
every case is within its tolerance, and the validation covers the same
recordings as the autotest tests"""

import os
import importlib.util

import pytest

import test_pypower_autotest

PATH = os.path.join(os.path.dirname(__file__), "..", "_validate", "validate_reference.py")

def _validation():
    spec = importlib.util.spec_from_file_location("validate_reference", PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

validation = _validation()

def test_cases():
    """The validation compares the recordings that the autotest tests
    compare line for line, and the solutions of the autotests that check
    them with `caseNAME_verify.glm`"""
    outputs = {name: file for file, names in test_pypower_autotest.OUTPUTS.items() for name in names}
    assert validation.RECORDINGS == outputs
    for case, file in validation.SOLUTIONS.items():
        assert test_pypower_autotest.CASES[file] == case
        with open(os.path.join(validation.DATA, file), encoding="utf-8") as fh:
            assert f'#include "case${{CASE}}_verify.glm"' in fh.read()

@pytest.mark.parametrize("case", list(validation.SOLUTIONS) + list(validation.RECORDINGS))
def test_validate(case):
    """Every value of the case is within its tolerance"""
    rows = validation.validate([case])
    assert rows and all(row["values"] > 0 for row in rows)
    assert [row for row in rows if row["outside"]] == []

def test_table():
    """The table has a row per case, and an unknown case is refused"""
    rows = [{"case": "x", "values": 1, "max_abs": 0.5, "at_abs": "row 2 a", "max_rel": 0.0,
        "at_rel": "", "rms_rel": 0.0, "outside": 1}]
    assert validation.table(rows).splitlines()[2] == "| x | 1 | 0.5 | row 2 a | 0 | - | 0 | 1 |"
    with pytest.raises(ValueError, match="unknown case"):
        validation.validate(["nonesuch"])

def test_metrics():
    """Errors, relative errors (not for a zero reference), and the count
    outside the tolerance"""
    row = validation.metrics("m", [("a", 1.1, 1.0), ("b", 0.0, 0.0), ("c", 0.5, 0.0)], lambda ref: 0.2)
    assert row["values"] == 3 and row["outside"] == 1
    assert row["max_abs"] == 0.5 and row["at_abs"] == "c"
    assert row["max_rel"] == pytest.approx(0.1) and row["at_rel"] == "a"
    inf, nan = float("inf"), float("nan")
    assert validation.metrics("m", [("a", inf, inf), ("b", nan, nan)], lambda ref: 0)["outside"] == 0
    assert validation.metrics("m", [("a", inf, 1.0), ("b", nan, 1.0)], lambda ref: 0)["outside"] == 2
    assert validation._value("+1.5+2j") == complex(1.5, 2) # pylint: disable=protected-access
    assert validation._value("2020-01-01 00:00:00 PST") is None # pylint: disable=protected-access
