# pylint: disable=line-too-long
"""Class `powerline`: a line that sets a branch's impedance

Syntax
------

    object pypower.powerline {
        parent <branch|powerline>;
        length <real> mile;
        impedance <complex> Ohm/mile;
        susceptance <real> S/mile;
        status {IN,OUT};
        composition {NONE,SERIES,PARALLEL};
    }

Description
-----------

A powerline gives its parent branch the impedance of a line, or of lines
composed in series or in parallel. Given a model, a powerline is expected
to:

1. on a branch, refuse a branch that already has a powerline or
   transformer; on a powerline, refuse a parent with a nonzero impedance
   or with `composition NONE`; refuse other parents, and warn when there
   is no parent;
2. with a nonzero `impedance`, refuse a `length` that is not positive, and
   compute its impedance `Z = impedance length`, admittance `Y = 1/Z`, and
   susceptance `b = susceptance length`;
3. at each presync (the case data of its branch), when its parent is a
   branch: compose the lines below it, a composition (a powerline without
   impedance of its own) taking the sum of the `Z` and `b` of its `IN`
   children (`SERIES`) or the sum of their `Y` and `b` (`PARALLEL`), with
   `Y = 1/Z`; then, when `IN`, copy `Z` to the branch's `r` and `x` and
   `b` to `b`; and set the branch's `status`, which is `IN` when the
   powerline is `IN` and every relay and switch on the branch is closed.
   The branch keeps its `rateA`. A powerline below another powerline
   writes nothing itself.

Events
------

| Event | Does |
| ----- | ---- |
| `presync` | composes the lines and writes the branch's case data |

Caveats
-------

- `Z`, `Y`, and `b` are members that gridlabd does not publish.
- The impedance is copied in ohms to the branch's `r` and `x`, which are
  per unit, as in gridlabd.

Differences from gridlabd (as of gridlabd master 076e78a, 2026-08-16)
-----------------------------------------------------------------

1. The branch keeps its `rateA`. gridlabd copies a rating member that
   nothing sets (so 0) to the branch's `rateA`, and composes it as the
   smaller (series) or the sum (parallel) of the lines' ratings
   (arras-energy/gridlabd#411).
2. The lines are composed and the branch written in presync, by the
   powerline whose parent is the branch, which walks the powerlines below
   it; gridlabd composes them bottom-up in sync, each line adding to its
   parent (decision 1.13). The values are the same.
3. The branch's `status` also follows the relays and switches on the
   branch (decision 1.13).

References
----------

- `arras-energy/gridlabd`: `module/pypower/powerline.cpp`, `powerline.h`
"""

from typing import Any

from ._base import PypowerClass, prop, keywords, msg
from ._common import TS_NEVER, object_state, isa, parent_of, get_double, get_complex, get_int, set_double
from .branch import Branch, set_status

PLS_OUT, PLS_IN = 0, 1
PLC_NONE, PLC_SERIES, PLC_PARALLEL = 0, 1, 2

def _inv(value:complex) -> complex:
    """gridlabd `complex::Inv()` (`nan` for 0)"""
    return 1/value if value != 0 else complex(float("nan"), float("nan"))

class Powerline(PypowerClass):
    """Behavior of class `powerline`"""

    NAME = "powerline"
    PASSCONFIG = "PRETOPDOWN|AUTOLOCK|OBSERVER"
    PROPERTIES = (
        ("length[mile]", "double", prop("length (miles)", flags="REQUIRED")),
        ("impedance[Ohm/mile]", "complex", prop("line impedance (Ohm/mile)", flags="REQUIRED")),
        ("susceptance[S/mile]", "double", prop("line susceptance (S/mile)")),
        ("status", "enumeration", prop("line status (IN or OUT)", "IN", keywords=keywords(("IN", PLS_IN), ("OUT", PLS_OUT)))),
        ("composition", "enumeration", prop("parent line composition (SERIES or PARALLEL)",
            keywords=keywords(("NONE", PLC_NONE), ("SERIES", PLC_SERIES), ("PARALLEL", PLC_PARALLEL)))),
    )
    EVENTS = ("init", "presync")

    @classmethod
    def state(cls, model:Any, name:str) -> dict[str,Any]:
        """State of a powerline: `parent_is_branch`, `Z`, `Y`, `b` (members
        gridlabd does not publish), and `children` (the powerlines below it,
        in initialization order)"""
        return object_state(model, name, lambda: {"parent_is_branch": False, "Z": 0j, "Y": 0j, "b": 0.0,
            "children": []})

    @classmethod
    def init(cls, model:Any, name:str, t:int) -> bool: # pylint: disable=unused-argument
        """`powerline::init()`"""
        # pylint: disable=too-many-return-statements
        out = msg(model, name)
        state = cls.state(model, name)
        parent = parent_of(model, name)
        if parent is not None:
            if isa(model, parent, "branch"):
                state["parent_is_branch"] = True
                branch = Branch.state(model, parent)
                if branch["child_count"] > 0:
                    out.error(f"parent '{parent}' cannot accept more than one child component")
                    return False
                branch["child_count"] += 1
            elif isa(model, parent, "powerline"):
                if get_complex(model, parent, "impedance") != 0:
                    out.error(f"parent '{parent}' non-zero impedance would be overwritten")
                    return False
                if get_int(model, parent, "composition") == PLC_NONE:
                    out.error(f"parent '{parent}' does not specify powerline composition")
                    return False
                cls.state(model, parent)["children"].append(name)
            else:
                out.error(f"parent '{parent}' is not a pypower branch or powerline")
                return False
        else:
            out.warning("powerline without parent does nothing")
        impedance = get_complex(model, name, "impedance")
        length = get_double(model, name, "length")
        if impedance != 0:
            if length <= 0:
                out.error("line length must be positive to calculate impedance and admittance")
                return False
            state["Z"] = impedance*length
            state["Y"] = _inv(state["Z"])
        state["b"] = get_double(model, name, "susceptance")*length
        return True

    @classmethod
    def presync(cls, model:Any, name:str, t:int) -> int: # pylint: disable=unused-argument
        """Compose the lines and write the branch's case data"""
        parent = parent_of(model, name)
        state = cls.state(model, name)
        if parent is None or not state["parent_is_branch"]:
            return TS_NEVER
        _compose(model, name)
        status = get_int(model, name, "status") == PLS_IN
        if status:
            set_double(model, parent, "r", state["Z"].real)
            set_double(model, parent, "x", state["Z"].imag)
            set_double(model, parent, "b", state["b"])
        set_status(model, parent, status)
        return TS_NEVER

def _compose(model:Any, name:str) -> None:
    """Compute the `Z`, `Y`, and `b` of a composition from the `IN`
    powerlines below it (a line with impedance keeps its own)"""
    state = Powerline.state(model, name)
    if get_complex(model, name, "impedance") != 0:
        return
    composition = get_int(model, name, "composition")
    state["Z"] = state["Y"] = 0j
    state["b"] = 0.0
    for child in state["children"]:
        if get_int(model, child, "status") != PLS_IN:
            continue
        _compose(model, child)
        other = Powerline.state(model, child)
        if composition == PLC_SERIES:
            state["Z"] = state["Z"] + other["Z"]
            state["Y"] = _inv(state["Z"])
            state["b"] += other["b"]
        elif composition == PLC_PARALLEL:
            state["Y"] = state["Y"] + other["Y"]
            state["Z"] = _inv(state["Y"])
            state["b"] += other["b"]
        else:
            msg(model, child).exception(f"invalid powerline composition value '{composition}' encountered")
