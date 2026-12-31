# pylint: disable=line-too-long
"""@private Helpers shared by the pypower classes

Constants, runner access and messages (gridlabd `gl_error()`,
`gld_object::error()`, ...), the state that the module and each object
keep between handler calls, and property values read and written as
numbers. The property value helpers and the C arithmetic are those of
`arras._values` (`arras` decision 1.18), imported here so that the
classes keep importing them from `pypower._common`.
"""

import re
import weakref
from typing import Any

from arras.exceptions import ArrasException
from arras import exitcodes
# the property value helpers and the C arithmetic (arras decision 1.18:
# moved unchanged to arras._values, which powerflow, generators,
# commercial, and residential also use)
from arras._values import (fdiv, csqrt, _LG, text_to_double, # pylint: disable=unused-import
    text_to_complex, get_double, get_complex, get_int, get_text, fmt, fmt_complex, notation,
    set_double, set_complex, set_int, set_text)

MODULE = "pypower"
"""Module name"""

TS_NEVER = (1 << 63) - 1
"""Timestamp that means no event"""

TS_INVALID = -1
"""Timestamp that reports a failure"""

TRL_PROTOTYPE = 7
"""Technology readiness level `TRL_PROTOTYPE`"""

TRL_PROVEN = 9
"""Technology readiness level `TRL_PROVEN`"""

OF_QUIET = 0x00010000
OF_WARNING = 0x00020000
OF_DEBUG = 0x00040000
OF_VERBOSE = 0x00080000

MESSAGE_FLAGS = {"QUIET": OF_QUIET, "WARNING": OF_WARNING, "DEBUG": OF_DEBUG, "VERBOSE": OF_VERBOSE}
"""Keywords of the `pypower::message_flags` global (gridlabd `INIT_MMF()`)"""

OBJECT_FLAGS = {"NONE": 0, "HASPLC": 0x1, "LOCKED": 0x2, "RERANKED": 0x4000, "RECALC": 0x8,
    "DELTAMODE": 0x40, **MESSAGE_FLAGS}
"""Keywords of the object `flags` header (gridlabd `oflags[]`)"""

SOLVER_PF = 1
SOLVER_OPF = 2
QSTS_SOLVERS = {"PF": SOLVER_PF, "OPF": SOLVER_OPF}
"""Keywords of the `pypower::qsts_solvers` global (decision 1.16)"""

class PypowerError(ArrasException):
    """Pypower module error"""

#
# Runner and messages
#
def runner() -> Any:
    """Runner of the calling thread

    Exceptions
    ----------
    - `PypowerError`: no simulation is running in the calling thread
    """
    from arras.runner import Runner # pylint: disable=import-outside-toplevel
    current = Runner.current()
    if current is None:
        raise PypowerError("pypower handlers run only during an arras.runner.Runner simulation")
    return current

def gl_error(message:str) -> None:
    """`gl_error()`: an error line; the run goes on but ends with exit code
    `RUNERR`, as gridlabd's `output_error()` sets it"""
    current = runner()
    current.error(message)
    current.setexitcode(exitcodes.RUNERR)

def gl_warning(message:str) -> None:
    """`gl_warning()`: a warning line"""
    runner().warning(message)

def gl_verbose(message:str) -> None:
    """`gl_verbose()`: a verbose line"""
    runner().verbose(message)

def gl_debug(message:str) -> None:
    """`gl_debug()`: a debug line (when the `debug` global is true)"""
    current = runner()
    current._debug(message) # pylint: disable=protected-access

def python_error(err:BaseException) -> None:
    """`PyErr_Print()` of an exception raised by user Python code (a
    controller): one error line, without changing the exit code"""
    runner().error(f"{type(err).__name__}: {err}")

def _parse_flags(text:Any, keywords:dict[str,int]) -> int:
    if text in (None, ""):
        return 0
    if isinstance(text, (set, frozenset)):
        return sum(keywords.get(x, 0) for x in text)
    text = str(text).strip()
    if re.fullmatch(r"0[xX][0-9a-fA-F]+|\d+", text):
        return int(text, 0)
    bits = 0
    for key in text.split("|"):
        bits |= keywords.get(key.strip(), 0)
    return bits

def object_flags(model:Any, name:str) -> int:
    """Flag bits of an object: its `flags` header ORed with the
    `pypower::message_flags` global (gridlabd ORs the module's message
    flags into the flags of the objects it creates)"""
    flags = _parse_flags(model.objects[name].get("flags"), OBJECT_FLAGS)
    if model.globals.isdefined(f"{MODULE}::message_flags"):
        flags |= _parse_flags(model.globals.get(f"{MODULE}::message_flags"), MESSAGE_FLAGS)
    return flags

class Messages:
    """`gld_object` messages of one object: `error()`, `warning()`,
    `verbose()`, `debug()` write `NAME: message` as gridlabd does, following
    the object's flags; `exception()` raises"""

    def __init__(self, model:Any, name:str):
        self.model = model
        self.name = name

    def error(self, message:str) -> None:
        """`gld_object::error()`: unless the object is `QUIET`"""
        if not object_flags(self.model, self.name) & OF_QUIET:
            gl_error(f"{self.name}: {message}")

    def warning(self, message:str) -> None:
        """`gld_object::warning()`: unless the object has the `WARNING`
        flag"""
        if not object_flags(self.model, self.name) & OF_WARNING:
            gl_warning(f"{self.name}: {message}")

    def verbose(self, message:str) -> None:
        """`gld_object::verbose()`: only for `VERBOSE` objects"""
        if object_flags(self.model, self.name) & OF_VERBOSE:
            gl_verbose(f"{self.name}: {message}")

    def debug(self, message:str) -> None:
        """`gld_object::debug()`: only for `DEBUG` objects"""
        if object_flags(self.model, self.name) & OF_DEBUG:
            gl_debug(f"{self.name}: {message}")

    def exception(self, message:str) -> None:
        """`gld_object::exception()`: raise `PypowerError` (the handler
        fails and the run stops)"""
        raise PypowerError(f"{self.name}: {message}")

#
# Module and object state
#
_STATE: "weakref.WeakKeyDictionary[Any,Any]" = weakref.WeakKeyDictionary()

def module_state(model:Any) -> Any:
    """State of the module for a model (`pypower._module.ModuleState`),
    created on first use and dropped with the model"""
    state = _STATE.get(model)
    if state is None:
        from ._module import ModuleState # pylint: disable=import-outside-toplevel
        state = ModuleState(model)
        _STATE[model] = state
    return state

def object_state(model:Any, name:str, factory:Any=dict) -> Any:
    """State of an object, created with `factory()` on first use"""
    objects = module_state(model).objects
    if name not in objects:
        objects[name] = factory()
    return objects[name]

#
# Classes and objects
#
def isa(model:Any, name:str|None, cname:str) -> bool:
    """`True` when the object's class is the pypower class `cname` or
    inherits from it (gridlabd `gld_object::isa(cname, "pypower")`)"""
    if name is None or name not in model.objects:
        return False
    oclass = model.objects[name].oclass
    while oclass is not None:
        if oclass.name == cname and oclass.module == MODULE:
            return True
        oclass = getattr(oclass, "parent", None)
    return False

def parent_of(model:Any, name:str) -> str|None:
    """Name of the object's parent, or `None`"""
    parent = model.objects[name].get("parent")
    return parent if parent else None

def ref(model:Any, name:str, prop:str) -> str|None:
    """Name of the object an `object` property refers to, or `None`"""
    value = model.get_property(name, prop)
    if value in (None, "", "NULL"):
        return None
    value = str(value).strip().strip('"')
    return value if value in model.objects else None

def objects_of(model:Any, cname:str) -> list[str]:
    """Names of the objects of a pypower class (or classes that inherit
    from it), in creation order"""
    return [name for name in model.objects if isa(model, name, cname)]

#
# Global variables
#
def global_value(model:Any, name:str) -> Any:
    """Value of a global variable: numbers for `double`, `int`, `bool`, and
    `enumeration` (the keyword's value), text for the others"""
    var = model.globals.find(name)
    if var is None:
        return None
    value = model.globals.getvalue(name)
    keywords = getattr(var, "keywords", None) or {}
    if var.ptype == "enumeration" and isinstance(value, str):
        return keywords.get(value, 0)
    if var.ptype == "set" and isinstance(value, (set, frozenset)):
        return sum(keywords.get(x, 0) for x in value)
    return value

def set_global(model:Any, name:str, value:Any) -> None:
    """Set a global variable"""
    model.globals.set(name, value)

#
# Values from Python (controller results)
#
def python_text(value:Any) -> str:
    """Text of a Python value as gridlabd's `PyObject_Str()` gives it"""
    return str(value)

def from_string(model:Any, name:str, prop:str, text:str) -> bool:
    """Set a property from text as gridlabd's `gld_property::from_string()`
    does; `False` when the text is not accepted. A `complex` property
    also accepts Python's notation `(a+bj)`, and a number followed only by
    a notation letter is its real part (`5j` is 5, as gridlabd's `sscanf()`
    reads it)"""
    spec = model.objects[name].oclass.find_property(prop)
    try:
        if spec is not None and spec.ptype == "complex":
            match = re.fullmatch(rf"\s*\(\s*({_LG})({_LG})([ijdr])\s*\)\s*", text, re.IGNORECASE)
            if match:
                text = f"{match.group(1)}{match.group(2)}{match.group(3)}"
            else:
                match = re.fullmatch(rf"\s*({_LG})\s*[ijdr]?\s*", text, re.IGNORECASE)
                if match and not re.fullmatch(rf"\s*({_LG})({_LG})[ijdr].*", text, re.IGNORECASE):
                    text = match.group(1)
        model.set_property(name, prop, text)
        return True
    except ArrasException:
        return False
