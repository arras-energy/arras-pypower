# pylint: disable=line-too-long
"""Class `dcline`: a PYPOWER DC line

Syntax
------

    object pypower.dcline {
        from <bus>;
        to <bus>;
        fbus <integer>;
        tbus <integer>;
        status {IN,OUT};
        Sfrom <complex> MVA;
        Sto <complex> MVA;
        Vfrom <real> pu.V;
        Vto <real> pu.V;
        Pmin <real> MW;
        Pmax <real> MW;
        Qminf <real> MVAr;
        Qmaxf <real> MVAr;
        Qmint <real> MVAr;
        Qmaxt <real> MVAr;
        loss0 <real> MW;
        loss1 <real> MW/MW;
        control {FROM,TO};
    }

The OPF multipliers `mu_Pmin`, `mu_Pmax`, `mu_Qminf`, `mu_Qmaxf`,
`mu_Qmint`, `mu_Qmaxt` ($/MW), the solved flows `flow_from` and `flow_to`
(MVA, into the line at its 'from' end and out of it at its 'to' end) are
also published, and the module globals
`pypower::default_dcline_loss0` (MW, 0) and
`pypower::default_dcline_loss1` (MW/MW, 0.05).

Description
-----------

A DC line is a row of PYPOWER's dcline table. Given a model, a DC line is
expected to:

1. refuse a `from` or `to` object that is missing or not a pypower bus,
   and take `fbus` and `tbus` from the buses as a branch does;
2. at initialization, when both `Sfrom` and `Sto` have positive real
   parts, infer `loss1` from them (`1-(Sto.real+loss0)/Sfrom.real`, or the
   reverse when `Sto` is larger) when `loss1` is 0, or warn and fix the
   line output when the given `loss1` differs from it by more than 1e-6;
   when `loss1` is 0 and cannot be inferred, warn and use the default
   loss globals; otherwise fix the line output;
3. fix the line output at each precommit (its inputs) by PYPOWER's loss
   model, `Sto = Sfrom (1-loss1) - loss0`: an `OUT` line carries nothing;
   with `control TO`, `Sfrom = (Sto + loss0)/(1-loss1)` limited to
   `Pmin..Pmax` (real) and `Qminf..Qmaxf` (imaginary), then
   `Sto = Sfrom (1-loss1) - loss0`; with `control FROM`,
   `Sto = Sfrom (1-loss1) - loss0` limited the same way, then
   `Sfrom = (Sto + loss0)/(1-loss1)`;
4. receive `flow_from` and `flow_to` from each solution (`PF+jQF` and
   `PT+jQT` of PYPOWER's DC line results), and the multipliers from each
   OPF solution.

The solver enables PYPOWER's `toggle_dcline()` extension whenever the
case has DC lines (decision 1.14), which models each in-service line as a
pair of generators at its buses, makes those buses PV buses held at
`Vfrom` and `Vto`, and, in a power flow, fixes the flow at `Sfrom.real`;
in an OPF, the flow is dispatched within `Pmin..Pmax` at the cost of its
`dclinecost`, if any.

Events
------

| Event | Does |
| ----- | ---- |
| `precommit` | fixes the line output from its inputs |

Caveats
-------

- With `control FROM`, `Sto` is limited with `Pmin`, `Pmax`, `Qminf`,
  and `Qmaxf`, the limits of the 'from' end, as gridlabd does.
- `toggle_dcline()` recomputes the 'to' end flow from the 'from' end flow
  and the losses, so `flow_to.real` is `flow_from.real (1-loss1) - loss0`
  whatever `Sto` is.

Differences from gridlabd (as of gridlabd master 076e78a, 2026-08-16)
-----------------------------------------------------------------

1. The multipliers are received in the columns they are sent in.
   gridlabd sends `mu_Pmin` in column 17 and `mu_Pmax` in 18 but receives
   `mu_Pmax` from 17 and `mu_Pmin` from 18, so each OPF time step swaps
   them (arras-energy/gridlabd#412).
2. DC lines change the solution: the solver enables `toggle_dcline()`
   (decision 1.14), and the flows of columns 3 to 6 are sent in PYPOWER's
   order (`PF`, `PT`, `QF`, `QT`, from `Sfrom.real`, `Sto.real`,
   `Sfrom.imag`, `Sto.imag`). gridlabd sends `PF`, `QF`, `PT`, `QT`, and
   PYPOWER ignores the rows without `toggle_dcline()`.
3. The solved flows `flow_from` and `flow_to` are published (decision
   1.13).
4. `loss1` is inferred as the loss fraction `1-(Sto.real+loss0)/Sfrom.real`
   that the line output (3 above) and PYPOWER use; gridlabd infers its
   complement `(Sto.real+loss0)/Sfrom.real`, so a line given `Sfrom` and
   `Sto` and no `loss1` loses most of its flow, and a PYPOWER case's
   consistent `loss1` is reported as inconsistent and its output changed.
   This was harmless while DC lines did not change the solution (2).
5. The line output works back from the 'to' end with
   `Sfrom = (Sto + loss0)/(1-loss1)`, the inverse of the loss model
   `Sto = Sfrom (1-loss1) - loss0` (Description 3): with `control TO`
   for `Sfrom`, and with `control FROM` for `Sfrom` after `Sto` is
   limited. gridlabd's `update_from()` and `update_to()` use
   `Sfrom = Sto/(1-loss1) + loss0`, which differs by
   `loss0 loss1/(1-loss1)` when `loss0` is not 0, so a line with a
   constant loss carries a flow other than the case's (PYPOWER's
   `t_case9_dcline` line 1: 9.99 MW for 10 MW; #33).

References
----------

- `arras-energy/gridlabd`: `module/pypower/dcline.cpp`, `dcline.h`
"""

from typing import Any

from ._base import PypowerClass, prop, keywords, msg
from ._common import (TS_NEVER, MODULE, fdiv, object_state, global_value, isa, ref, get_double, get_complex, get_int,
    set_double, set_complex, set_int, notation)

DS_OUT, DS_IN = 0, 1
CP_FROM, CP_TO = 0, 1

class Dcline(PypowerClass):
    """Behavior of class `dcline`"""

    NAME = "dcline"
    PROPERTIES = (
        ("from", "object", prop("'from' bus name", flags="REQUIRED")),
        ("to", "object", prop("'to' bus name", flags="REQUIRED")),
        ("fbus", "int32", prop("'from' bus number", flags="OUTPUT")),
        ("tbus", "int32", prop("'to' bus number", flags="OUTPUT")),
        ("status", "enumeration", prop("initial branch status, IN=1 - in service, OUT=0 - out of service", "IN",
            keywords=keywords(("IN", DS_IN), ("OUT", DS_OUT)))),
        ("Sfrom[MVA]", "complex", prop("MVA flow in at 'from' bus", flags="REQUIRED")),
        ("Sto[MVA]", "complex", prop("MW flow in at 'to' bus", flags="REQUIRED")),
        ("Vfrom[pu.V]", "double", prop("voltage setpoint at 'from' bus (p.u.)", "1 pu.V")),
        ("Vto[pu.V]", "double", prop("voltage setpoint at  'to'  bus (p.u.)", "1 pu.V")),
        ("Pmin[MW]", "double", prop("lower limit on PF (MW flow at 'from' end)")),
        ("Pmax[MW]", "double", prop("upper limit on PF (MW flow at 'from' end)")),
        ("Qminf[MVAr]", "double", prop("lower limit on MVAr injection at 'from' bus")),
        ("Qmaxf[MVAr]", "double", prop("upper limit on MVAr injection at 'from' bus")),
        ("Qmint[MVAr]", "double", prop("lower limit on MVAr injection at  'to'  bus")),
        ("Qmaxt[MVAr]", "double", prop("upper limit on MVAr injection at  'to'  bus")),
        ("loss0[MW]", "double", prop("constant term of linear loss function (MW) on Sfrom")),
        ("loss1[MW/MW]", "double", prop("linear term of linear loss function (MW/MW) w.r.t Sfrom")),
        ("mu_Pmin[$/MW]", "double", prop("Kuhn-Tucker multiplier on lower flow limit at 'from' bus", flags="OUTPUT")),
        ("mu_Pmax[$/MW]", "double", prop("Kuhn-Tucker multiplier on upper flow limit at 'from' bus", flags="OUTPUT")),
        ("mu_Qminf[$/MW]", "double", prop("Kuhn-Tucker multiplier on lower VAr limit at 'from' bus", flags="OUTPUT")),
        ("mu_Qmaxf[$/MW]", "double", prop("Kuhn-Tucker multiplier on upper VAr limit at 'from' bus", flags="OUTPUT")),
        ("mu_Qmint[$/MW]", "double", prop("Kuhn-Tucker multiplier on lower VAr limit at 'to' bus", flags="OUTPUT")),
        ("mu_Qmaxt[$/MW]", "double", prop("Kuhn-Tucker multiplier on upper VAr limit at 'to' bus", flags="OUTPUT")),
        ("control", "enumeration", prop("Control point at which power flow is regulated", "TO",
            keywords=keywords(("FROM", CP_FROM), ("TO", CP_TO)))),
        ("flow_from[MVA]", "complex", prop("solved flow into the line at its 'from' end (MVA)", flags="OUTPUT")),
        ("flow_to[MVA]", "complex", prop("solved flow out of the line at its 'to' end (MVA)", flags="OUTPUT")),
    )
    EVENTS = ("init", "precommit")

    @classmethod
    def state(cls, model:Any, name:str) -> dict[str,Any]:
        """State of a DC line: `cost` (name of its dclinecost or `None`)"""
        return object_state(model, name, lambda: {"cost": None})

    @classmethod
    def init(cls, model:Any, name:str, t:int) -> bool|int: # pylint: disable=unused-argument
        """`dcline::init()`"""
        # pylint: disable=too-many-return-statements,too-many-locals
        out = msg(model, name)
        buses = {}
        for end in ("from", "to"):
            other = ref(model, name, end)
            if other is None:
                out.error(f"{end} bus not specified")
                return False
            if not isa(model, other, "bus"):
                out.error(f"{end} object '{other}' is not a pypower bus")
                return False
            buses[end] = other
        for field, other in (("fbus", buses["from"]), ("tbus", buses["to"])):
            if get_int(model, name, field) == 0:
                number = get_int(model, other, "bus_i")
                if number == 0:
                    return 2
                set_int(model, name, field, number)
        loss0, loss1 = get_double(model, name, "loss0"), get_double(model, name, "loss1")
        loss = calculate_loss(model, name, loss0)
        sfrom, sto = get_complex(model, name, "Sfrom"), get_complex(model, name, "Sto")
        if sfrom.real > 0 and sto.real > 0:
            if loss1 == 0:
                set_double(model, name, "loss1", loss)
            elif abs(loss1-loss) > 1e-6:
                out.warning(f"specified loss function Sto={loss1:.6g}*Sfrom{loss0:+.6g} is inconsistent with Sfrom={sfrom.real:.6g}{sfrom.imag:+.6g}j and Sto={sto.real:.6g}{sto.imag:+.6g}j, fixing line output")
                update(model, name)
        elif loss1 == 0:
            default0 = float(global_value(model, f"{MODULE}::default_dcline_loss0"))
            default1 = float(global_value(model, f"{MODULE}::default_dcline_loss1"))
            out.warning(f"loss1 is not specified and cannot be inferred from initial values of Sfrom and Sto, using default {default1:.6g}*S{default0:+.6g} loss")
            set_double(model, name, "loss0", default0)
            set_double(model, name, "loss1", default1)
        else:
            update(model, name)
        return True

    @classmethod
    def precommit(cls, model:Any, name:str, t:int) -> int: # pylint: disable=unused-argument
        """`dcline::precommit()`"""
        update(model, name)
        return TS_NEVER

def calculate_loss(model:Any, name:str, constant:float) -> float:
    """`dcline::calculate_loss()`, as the loss fraction that `update()` and
    PYPOWER use (gridlabd returns its complement, the efficiency)"""
    sfrom, sto = get_complex(model, name, "Sfrom"), get_complex(model, name, "Sto")
    if sto.real < sfrom.real:
        return 1 - fdiv(sto.real+constant, sfrom.real)
    if sfrom.real < sto.real:
        return 1 - fdiv(sfrom.real+constant, sto.real)
    return get_double(model, name, "loss1")

def update(model:Any, name:str) -> None:
    """`dcline::update()`"""
    if get_int(model, name, "status") == DS_OUT:
        set_complex(model, name, "Sfrom", 0)
        set_complex(model, name, "Sto", 0)
        return
    loss0, loss1 = get_double(model, name, "loss0"), get_double(model, name, "loss1")
    pmin, pmax = get_double(model, name, "Pmin"), get_double(model, name, "Pmax")
    qmin, qmax = get_double(model, name, "Qminf"), get_double(model, name, "Qmaxf")
    def limit(value:complex) -> complex:
        return complex(min(max(pmin, value.real), pmax), min(max(qmin, value.imag), qmax))
    if get_int(model, name, "control") == CP_TO:
        form = notation(model, name, "Sto")
        # the inverse of Sto = Sfrom (1-loss1) - loss0 (difference 5, #33)
        sfrom = limit(_div(get_complex(model, name, "Sto") + loss0, 1-loss1))
        sto = sfrom*(1-loss1) - loss0
    else:
        form = notation(model, name, "Sfrom")
        sto = limit(get_complex(model, name, "Sfrom")*(1-loss1) - loss0)
        sfrom = _div(sto + loss0, 1-loss1)
    set_complex(model, name, "Sfrom", sfrom, form)
    set_complex(model, name, "Sto", sto, form)

def _div(value:complex, divisor:float) -> complex:
    """Division of a complex by a real number as C++ divides doubles"""
    return complex(fdiv(value.real, divisor), fdiv(value.imag, divisor))
