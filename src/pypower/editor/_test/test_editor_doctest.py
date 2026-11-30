"""Run the examples in module docstrings against the installed package"""

import doctest

import pypower.editor.case

def test_case_examples():
    """`pypower.editor.case` docstring examples reproduce their shown output"""
    failed,tried = doctest.testmod(pypower.editor.case)
    assert tried > 0 and failed == 0

def test_server_examples():
    """`pypower.editor.server` docstring examples reproduce their shown output"""
    import pypower.editor.server # pylint: disable=import-outside-toplevel
    failed,tried = doctest.testmod(pypower.editor.server)
    assert tried > 0 and failed == 0
