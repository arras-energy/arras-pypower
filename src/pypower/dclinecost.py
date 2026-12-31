# pylint: disable=line-too-long
"""Class `dclinecost`: a PYPOWER DC line cost model

Syntax
------

    object pypower.dclinecost {
        parent <dcline>;
        model {UNKNOWN,PIECEWISE,POLYNOMIAL};
        startup <real> $;
        shutdown <real> $;
        costs "<value>[,...]";
    }

The output `cost` ($/h, the cost of the DC line's flow in the last
solution) is also published.

Description
-----------

A DC line cost model is a row of PYPOWER's `dclinecost` table, which
gives the cost of the flow at the 'from' end of a DC line in the format of
the `gencost` table. It is used when `pypower::qsts_solvers` includes `OPF`. Given a
model, a DC line cost model is expected to:

1. find the first `dcline` among its parent and the parent's ancestors,
   and refuse a cost model that has none, or a DC line that already has
   one;
2. refuse a `model` of `UNKNOWN` and negative `startup` or `shutdown`
   costs, at initialization and at each precommit (its inputs), where
   `costs` that are not numbers are refused too (the run stops);
3. at each postsync (the solution), set `cost` to the cost of the DC
   line's `flow_from.real` (0 when the line is `OUT`).

The module sends a row for each DC line, in creation order, when at least
one DC line has a cost model and the OPF runs; a DC line without one has
no cost (`POLYNOMIAL` with the coefficients 0, 0). `costs` holds the
coefficients (polynomial, highest order first) or the `x,y` pairs
(piecewise linear) of the cost of the flow `PF` (MW).

Events
------

| Event | Does |
| ----- | ---- |
| `precommit` | checks the cost model (external inputs) |
| `postsync` | evaluates the cost of the DC line's flow |

Caveats
-------

- gridlabd's `pypower` module has no `dclinecost` class (decision 1.12).
- The OPF dispatches DC lines only with PYPOWER's `toggle_dcline()`
  extension, which the solver enables whenever the case has DC lines
  (decision 1.14).

References
----------

- [MATPOWER manual](https://matpower.org/docs/MATPOWER-manual.pdf),
  Section 7.5.1 (DC lines) and Table B-4 (generator cost data)
- `pypower8.toggle_dcline`
"""

from typing import Any

from ._base import PypowerClass, prop, keywords, msg
from ._common import TS_NEVER, TS_INVALID, TRL_PROTOTYPE, get_complex, get_int, get_text, set_double
from .gencost import CM_UNKNOWN, CM_PIECEWISE, CM_POLYNOMIAL, owner, check, evaluate

DS_IN = 1
"""`dcline` status `IN` (as in `pypower.dcline`)"""

class Dclinecost(PypowerClass):
    """Behavior of class `dclinecost`"""

    NAME = "dclinecost"
    PASSCONFIG = "POSTTOPDOWN|AUTOLOCK|OBSERVER"
    TRL = TRL_PROTOTYPE
    PROPERTIES = (
        ("model", "enumeration", prop("cost model (1=piecewise linear, 2=polynomial)",
            keywords=keywords(("UNKNOWN", CM_UNKNOWN), ("PIECEWISE", CM_PIECEWISE), ("POLYNOMIAL", CM_POLYNOMIAL)))),
        ("startup[$]", "double", prop("startup cost ($)")),
        ("shutdown[$]", "double", prop("shutdown cost ($)")),
        ("costs", "char1024", prop("cost model (comma-separated values)")),
        ("cost[$/h]", "double", prop("cost of the flow in the last solution ($/h)", flags="OUTPUT")),
    )
    EVENTS = ("init", "precommit", "postsync")

    @classmethod
    def init(cls, model:Any, name:str, t:int) -> bool: # pylint: disable=unused-argument
        """Find the DC line and attach to it; check the cost model"""
        from .dcline import Dcline # pylint: disable=import-outside-toplevel
        out = msg(model, name)
        parent = owner(model, name, "dcline")
        if parent is None:
            out.error("parent does not trace back to a pypower.dcline object")
            return False
        state = Dcline.state(model, parent)
        if state["cost"] is not None:
            out.error(f"dcline '{parent}' already has dclinecost '{state['cost']}'")
            return False
        state["cost"] = name
        return check(model, name)

    @classmethod
    def precommit(cls, model:Any, name:str, t:int) -> int: # pylint: disable=unused-argument
        """Check the cost model"""
        return TS_NEVER if check(model, name) else TS_INVALID

    @classmethod
    def postsync(cls, model:Any, name:str, t:int) -> int: # pylint: disable=unused-argument
        """Evaluate the cost of the DC line's flow"""
        line = owner(model, name, "dcline")
        value = 0.0
        if line is not None and get_int(model, line, "status") == DS_IN:
            value = evaluate(get_int(model, name, "model"), get_text(model, name, "costs"), get_complex(model, line, "flow_from").real)
        set_double(model, name, "cost", value)
        return TS_NEVER
