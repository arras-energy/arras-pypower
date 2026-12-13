# pylint: disable=line-too-long
"""Class `capacitor`: a switched shunt capacitor bank on a bus

Syntax
------

    object pypower.capacitor {
        parent <bus>;
        status {OFFLINE,ONLINE};
        control {MANUAL,VOLTAGE};
        steps <integer>;
        step_size <real> MVAr;
        position <integer>;
        voltage_low <real> pu;
        voltage_high <real> pu;
        dwell_time <real> s;
    }

The outputs `Q` (MVAr, the reactive power injected at the solved voltage)
and `operations` (the number of steps switched, counted at each commit)
are also published.

Description
-----------

A capacitor bank of `steps` equal steps of `step_size` (MVAr injected at 1
pu), of which `position` are switched in, adds to its parent bus's shunt
susceptance `Bs`, so that its reactive power varies with the square of the
voltage. Given a model, a capacitor is expected to:

1. refuse a parent that is missing or is not a pypower bus, `steps` below
   1, and a `step_size` of 0; with `control VOLTAGE`, refuse a
   `voltage_low` not below `voltage_high` and a `dwell_time` that is not
   positive; take `position` -1 (the default) as all the steps;
2. at each precommit (its inputs), limit `position` to `0..steps`, with a
   warning when it is outside;
3. at each presync (the case data of its bus), when `ONLINE`, add
   `position step_size` to the bus's `Bs`;
4. at each postsync (the solution), set `Q` to `position step_size Vm^2`
   (0 when `OFFLINE`); with `control VOLTAGE` and `ONLINE`, once
   `dwell_time` has passed since its last step, switch one step in when
   the bus's `Vm` is below `voltage_low` and one out when it is above
   `voltage_high`, and ask to run again at once after a step (so that the
   next presync adds it), or at the end of the dwell time while it runs;
5. at each commit, add to `operations` the number of steps that
   `position` moved since the previous commit (or since initialization).

Events
------

| Event | Does |
| ----- | ---- |
| `precommit` | limits the position (external input) |
| `presync` | adds the switched steps to the bus's `Bs` |
| `postsync` | reads the bus's `Vm`; computes `Q`; voltage control |
| `commit` | counts the operations |

Caveats
-------

- gridlabd's `pypower` module has no `capacitor` class (decision 1.12);
  its `shunt` class adds a voltage-controlled admittance to the bus's
  `Pd` or `Qd` instead, as a load that does not depend on the voltage.
- A negative `step_size` makes a switched reactor.
- The bus resets `Bs` to 0 in its presync, before its capacitors add to
  it, so a `Bs` given to the bus in the model is replaced.

References
----------

- [MATPOWER manual](https://matpower.org/docs/MATPOWER-manual.pdf),
  Table B-1 (bus data, `BS`)
"""

from typing import Any

from ._base import PypowerClass, prop, keywords, msg
from ._common import (TS_NEVER, TRL_PROTOTYPE, object_state, isa, parent_of, get_double, get_int,
    set_double, set_int)

CS_OFFLINE, CS_ONLINE = 0, 1
CC_MANUAL, CC_VOLTAGE = 0, 1

class Capacitor(PypowerClass):
    """Behavior of class `capacitor`"""

    NAME = "capacitor"
    PASSCONFIG = "PRETOPDOWN|POSTTOPDOWN|AUTOLOCK|OBSERVER"
    TRL = TRL_PROTOTYPE
    PROPERTIES = (
        ("status", "enumeration", prop("capacitor status (OFFLINE or ONLINE)", "ONLINE",
            keywords=keywords(("OFFLINE", CS_OFFLINE), ("ONLINE", CS_ONLINE)))),
        ("control", "enumeration", prop("step control (MANUAL or VOLTAGE)", "MANUAL",
            keywords=keywords(("MANUAL", CC_MANUAL), ("VOLTAGE", CC_VOLTAGE)))),
        ("steps", "int32", prop("number of steps", "1")),
        ("step_size[MVAr]", "double", prop("reactive power of one step at 1 pu (MVAr)", flags="REQUIRED")),
        ("position", "int32", prop("number of steps switched in (-1 is all)", "-1")),
        ("voltage_low[pu]", "double", prop("voltage below which a step is switched in (VOLTAGE control)", "0.95 pu")),
        ("voltage_high[pu]", "double", prop("voltage above which a step is switched out (VOLTAGE control)", "1.05 pu")),
        ("dwell_time[s]", "double", prop("minimum time between steps (VOLTAGE control)", "300 s")),
        ("Q[MVAr]", "double", prop("reactive power injected at the solved voltage (MVAr)", flags="OUTPUT")),
        ("operations", "int32", prop("number of steps switched", flags="OUTPUT")),
    )
    EVENTS = ("init", "precommit", "presync", "postsync", "commit")

    @classmethod
    def state(cls, model:Any, name:str) -> dict[str,Any]:
        """State of a capacitor: `last_step` (time of its last voltage
        control step or `None`) and `last_position` (the position at the
        last commit, or at initialization)"""
        return object_state(model, name, lambda: {"last_step": None, "last_position": None})

    @classmethod
    def init(cls, model:Any, name:str, t:int) -> bool: # pylint: disable=unused-argument
        """Check the parent and the inputs"""
        # pylint: disable=too-many-return-statements
        out = msg(model, name)
        cls.state(model, name)
        parent = parent_of(model, name)
        if parent is None:
            out.error("capacitor parent must be specified")
            return False
        if not isa(model, parent, "bus"):
            out.error(f"capacitor parent '{parent}' is not a pypower bus")
            return False
        steps = get_int(model, name, "steps")
        if steps < 1:
            out.error("steps must be at least 1")
            return False
        if get_double(model, name, "step_size") == 0:
            out.error("step_size must not be zero")
            return False
        if get_int(model, name, "control") == CC_VOLTAGE:
            if get_double(model, name, "voltage_low") >= get_double(model, name, "voltage_high"):
                out.error("voltage_low must be less than voltage_high")
                return False
            if get_double(model, name, "dwell_time") <= 0:
                out.error("dwell_time must be positive")
                return False
        if get_int(model, name, "position") == -1:
            set_int(model, name, "position", steps)
        cls.state(model, name)["last_position"] = get_int(model, name, "position")
        return True

    @classmethod
    def precommit(cls, model:Any, name:str, t:int) -> int: # pylint: disable=unused-argument
        """Limit the position"""
        position, steps = get_int(model, name, "position"), get_int(model, name, "steps")
        if not 0 <= position <= steps:
            limited = min(max(position, 0), steps)
            msg(model, name).warning(f"position {position} is outside 0..{steps}, using {limited}")
            set_int(model, name, "position", limited)
        return TS_NEVER

    @classmethod
    def presync(cls, model:Any, name:str, t:int) -> int: # pylint: disable=unused-argument
        """Add the switched steps to the bus's `Bs`"""
        if get_int(model, name, "status") == CS_ONLINE:
            parent = parent_of(model, name)
            set_double(model, parent, "Bs", get_double(model, parent, "Bs") + _susceptance(model, name))
        return TS_NEVER

    @classmethod
    def postsync(cls, model:Any, name:str, t:int) -> int:
        """Compute `Q` from the solved voltage and control the steps"""
        online = get_int(model, name, "status") == CS_ONLINE
        vm = get_double(model, parent_of(model, name), "Vm")
        set_double(model, name, "Q", _susceptance(model, name)*vm*vm if online else 0.0)
        if not online or get_int(model, name, "control") != CC_VOLTAGE:
            return TS_NEVER
        state = cls.state(model, name)
        dwell = get_double(model, name, "dwell_time")
        if state["last_step"] is not None and t < state["last_step"] + dwell:
            return int(state["last_step"] + dwell)
        position, steps = get_int(model, name, "position"), get_int(model, name, "steps")
        if vm < get_double(model, name, "voltage_low") and position < steps:
            position += 1
        elif vm > get_double(model, name, "voltage_high") and position > 0:
            position -= 1
        else:
            return TS_NEVER
        msg(model, name).verbose(f"switching to position {position} at Vm={vm:g}")
        set_int(model, name, "position", position)
        state["last_step"] = t
        return t

    @classmethod
    def commit(cls, model:Any, name:str, t:int) -> int: # pylint: disable=unused-argument
        """Count the operations"""
        state = cls.state(model, name)
        position = get_int(model, name, "position")
        if position != state["last_position"]:
            set_int(model, name, "operations", get_int(model, name, "operations") + abs(position - state["last_position"]))
        state["last_position"] = position
        return TS_NEVER

def _susceptance(model:Any, name:str) -> float:
    """The switched steps (MVAr at 1 pu)"""
    return get_int(model, name, "position")*get_double(model, name, "step_size")
