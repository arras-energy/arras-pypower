# pylint: disable=line-too-long
"""Class `gencost`: a PYPOWER generator cost model

Syntax
------

    object pypower.gencost {
        parent <gen>;
        model {UNKNOWN,PIECEWISE,POLYNOMIAL};
        startup <real> $;
        shutdown <real> $;
        costs "<value>[,...]";
    }

The output `cost` ($/h, the cost of the generator's output in the last
solution) is also published.

Description
-----------

A cost model is a row of PYPOWER's gencost table, used when
`pypower::qsts_solvers` includes `OPF`. Given a model, a cost model is expected to:

1. find the first `gen` among its parent and the parent's ancestors, and
   refuse a cost model that has none;
2. attach itself to that generator (a generator keeps its first cost
   model; another one that differs in any property is an error);
3. refuse a `model` of `UNKNOWN` and negative `startup` or `shutdown`
   costs;
4. at each precommit (its inputs, which players and powerplants may
   change), refuse the same values and `costs` that are not numbers (the
   run stops);
5. at each postsync (the solution), set `cost` to the cost of the
   generator's `Pg` (0 when the generator is out of service).

Events
------

| Event | Does |
| ----- | ---- |
| `precommit` | checks the cost model (external inputs) |
| `postsync` | evaluates the cost of the generator's output |

The rows are passed to PYPOWER in creation order and matched to the
in-service generators by position, so cost models should be created in
the order of their generators, as PYPOWER cases list them. `costs` holds
the coefficients (polynomial, highest order first) or the `x,y` pairs
(piecewise linear) of PYPOWER's cost columns; a piecewise linear cost is
extended beyond its first and last points along its first and last
segments.

Differences from gridlabd (as of gridlabd master 076e78a, 2026-08-16)
-----------------------------------------------------------------

1. The inputs are checked at each precommit as well as at initialization,
   and the `cost` output is published (decision 1.13); gridlabd checks
   them only at initialization and has no `cost`.

References
----------

- `arras-energy/gridlabd`: `module/pypower/gencost.cpp`, `gencost.h`
"""

import math
from typing import Any

from ._base import PypowerClass, prop, keywords, msg
from ._common import TS_NEVER, TS_INVALID, isa, parent_of, get_double, get_int, get_text, set_double

GS_INSERVICE = 1
"""`gen` status `IN_SERVICE` (as in `pypower.gen`, which imports this module)"""

CM_UNKNOWN, CM_PIECEWISE, CM_POLYNOMIAL = 0, 1, 2

class Gencost(PypowerClass):
    """Behavior of class `gencost`"""

    NAME = "gencost"
    PASSCONFIG = "POSTTOPDOWN|AUTOLOCK|OBSERVER"
    PROPERTIES = (
        ("model", "enumeration", prop("cost model (1=piecewise linear, 2=polynomial)",
            keywords=keywords(("UNKNOWN", CM_UNKNOWN), ("PIECEWISE", CM_PIECEWISE), ("POLYNOMIAL", CM_POLYNOMIAL)))),
        ("startup[$]", "double", prop("startup cost ($)")),
        ("shutdown[$]", "double", prop("shutdown cost($)")),
        ("costs", "char1024", prop("cost model (comma-separate values)")),
        ("cost[$/h]", "double", prop("cost of the output in the last solution ($/h)", flags="OUTPUT")),
    )
    EVENTS = ("init", "precommit", "postsync")

    @classmethod
    def init(cls, model:Any, name:str, t:int) -> bool: # pylint: disable=unused-argument
        """`gencost::init()`"""
        from .gen import add_cost # pylint: disable=import-outside-toplevel
        out = msg(model, name)
        parent = owner(model, name, "gen")
        if parent is None:
            out.error("parent does not trace back to a pypower.gen object")
            return False
        add_cost(model, parent, name)
        return check(model, name, costs=False)

    @classmethod
    def precommit(cls, model:Any, name:str, t:int) -> int: # pylint: disable=unused-argument
        """Check the cost model"""
        return TS_NEVER if check(model, name) else TS_INVALID

    @classmethod
    def postsync(cls, model:Any, name:str, t:int) -> int: # pylint: disable=unused-argument
        """Evaluate the cost of the generator's output"""
        gen = owner(model, name, "gen")
        value = 0.0
        if gen is not None and get_int(model, gen, "status") == GS_INSERVICE:
            value = evaluate(get_int(model, name, "model"), get_text(model, name, "costs"), get_double(model, gen, "Pg"))
        set_double(model, name, "cost", value)
        return TS_NEVER

def owner(model:Any, name:str, cname:str) -> str|None:
    """The first object of class `cname` among the parent of `name` and
    its ancestors"""
    parent = parent_of(model, name)
    while parent is not None and not isa(model, parent, cname):
        parent = parent_of(model, parent)
    return parent

def check(model:Any, name:str, costs:bool=True) -> bool:
    """Check a cost model (`gencost` or `dclinecost`); with `costs`, also
    that its `costs` are numbers"""
    out = msg(model, name)
    if get_int(model, name, "model") == CM_UNKNOWN:
        out.error("cost model must be PIECEWISE or POLYNOMIAL")
        return False
    if get_double(model, name, "startup") < 0:
        out.error("startup cost must be non-negative")
        return False
    if get_double(model, name, "shutdown") < 0:
        out.error("shutdown cost must be non-negative")
        return False
    if costs:
        try:
            values(get_text(model, name, "costs"))
        except ValueError:
            out.error(f"costs '{get_text(model, name, 'costs')}' are not comma-separated numbers")
            return False
    return True

def values(costs:str) -> list[float]:
    """The numbers of a `costs` text"""
    return [float(x) for x in costs.split(",") if x.strip()]

def evaluate(model_type:int, costs:str, power:float) -> float:
    """The cost ($/h) of `power` (MW) for a cost model: a polynomial
    (coefficients highest order first) or a piecewise linear function
    (`x,y` pairs, extended along its end segments); `nan` for costs that
    cannot be evaluated"""
    try:
        coefficients = values(costs)
    except ValueError:
        return math.nan
    if model_type == CM_POLYNOMIAL:
        result = 0.0
        for coefficient in coefficients:
            result = result*power + coefficient
        return result
    if model_type == CM_PIECEWISE and len(coefficients) >= 2 and len(coefficients) % 2 == 0:
        points = list(zip(coefficients[0::2], coefficients[1::2]))
        if len(points) == 1:
            return points[0][1]
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            if power <= x1 or (x1, y1) == points[-1]:
                return y0 + (y1-y0)*(power-x0)/(x1-x0) if x1 != x0 else y1
    return math.nan

def is_equal(model:Any, name:str, other:str) -> bool:
    """`gencost::is_equal()`"""
    return (get_int(model, other, "model") == get_int(model, name, "model")
        and get_double(model, other, "startup") == get_double(model, name, "startup")
        and get_double(model, other, "shutdown") == get_double(model, name, "shutdown")
        and get_text(model, other, "costs") == get_text(model, name, "costs"))
