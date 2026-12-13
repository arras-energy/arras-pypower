# pylint: disable=line-too-long
"""Class `condenser`: a synchronous condenser on a generator

Syntax
------

    object pypower.condenser {
        parent <gen>;
        status {OFFLINE,ONLINE};
        rated_power <real> MVAr;
        minimum_power <real> MVAr;
        voltage_setpoint <real> pu;
        losses <real> MW;
    }

The outputs `Q` (MVAr, the reactive power of the solution) and
`reactive_energy` (MVArh, the energy of `|Q|` accumulated at each commit)
are also published.

Description
-----------

A synchronous condenser is a machine that makes or absorbs reactive power
to hold its bus voltage, and makes no real power. It turns its parent
generator (a row of PYPOWER's gen table) into one. Given a model, a
condenser is expected to:

1. refuse a parent that is missing or is not a pypower gen, a generator
   that has a powerplant or another condenser, a `rated_power` that is
   not positive, a `minimum_power` above `rated_power`, a
   `voltage_setpoint` that is not positive, and negative `losses`; warn
   when the generator's bus is not a PV or REF bus, where the voltage
   setpoint is not used; `minimum_power` 0 means `-rated_power`;
2. at each precommit (its inputs), refuse the same values of
   `rated_power`, `minimum_power`, `voltage_setpoint`, and `losses` (the
   run stops);
3. at each presync (the case data of its generator), set the generator's
   `Pg`, `Pmin`, and `Pmax` to `-losses`, `Qmax` to `rated_power`, `Qmin`
   to `minimum_power`, `Vg` to `voltage_setpoint`, and `status` to
   `IN_SERVICE` when `ONLINE`, `OUT_OF_SERVICE` when `OFFLINE`;
4. at each postsync (the solution), set `Q` to the generator's `Qg` when
   `ONLINE`, 0 when `OFFLINE`;
5. at each commit, add `|Q|` at the previous commit times the hours since
   it to `reactive_energy`.

Events
------

| Event | Does |
| ----- | ---- |
| `precommit` | checks the ratings and setpoint (external inputs) |
| `presync` | writes the generator's case data |
| `postsync` | reads the generator's `Qg` |
| `commit` | accumulates the reactive energy |

Caveats
-------

- gridlabd's `pypower` module has no `condenser` class (decision 1.12);
  `shunt` objects with `control_mode CONTINUOUS_V` approximate a
  condenser as a voltage-controlled reactive load instead.
- A `gencost` of the generator is used by the OPF as usual; a condenser
  makes no real power, so only its losses are costed.

References
----------

- [MATPOWER manual](https://matpower.org/docs/MATPOWER-manual.pdf),
  Table B-2 (generator data)
"""

from typing import Any

from ._base import PypowerClass, prop, keywords, msg
from ._common import (TS_NEVER, TS_INVALID, TRL_PROTOTYPE, object_state, isa, parent_of, get_double, get_int,
    set_double, set_int)
from .gen import Gen, GS_INSERVICE, GS_OUTOFSERVICE

CS_OFFLINE, CS_ONLINE = 0, 1
BUS_PV, BUS_REF = 2, 3

class Condenser(PypowerClass):
    """Behavior of class `condenser`"""

    NAME = "condenser"
    PASSCONFIG = "PRETOPDOWN|POSTTOPDOWN|AUTOLOCK|OBSERVER"
    TRL = TRL_PROTOTYPE
    PROPERTIES = (
        ("status", "enumeration", prop("condenser status (OFFLINE or ONLINE)", "ONLINE",
            keywords=keywords(("OFFLINE", CS_OFFLINE), ("ONLINE", CS_ONLINE)))),
        ("rated_power[MVAr]", "double", prop("maximum reactive power output (MVAr)", flags="REQUIRED")),
        ("minimum_power[MVAr]", "double", prop("minimum reactive power output (MVAr; 0 is -rated_power)")),
        ("voltage_setpoint[pu]", "double", prop("voltage magnitude setpoint (per unit)", "1 pu")),
        ("losses[MW]", "double", prop("real power consumed (MW)", "0 MW")),
        ("Q[MVAr]", "double", prop("reactive power output (MVAr)", flags="OUTPUT")),
        ("reactive_energy[MVAr*h]", "double", prop("reactive energy output, absolute value (MVArh)", flags="OUTPUT")),
    )
    EVENTS = ("init", "precommit", "presync", "postsync", "commit")

    @classmethod
    def state(cls, model:Any, name:str) -> dict[str,Any]:
        """State of a condenser: `last_commit` (time of the last commit or
        `None`) and `last_Q` (`|Q|` then)"""
        return object_state(model, name, lambda: {"last_commit": None, "last_Q": 0.0})

    @classmethod
    def _check(cls, model:Any, name:str) -> bool:
        """Check the inputs (an error for each that is not valid)"""
        out = msg(model, name)
        rated = get_double(model, name, "rated_power")
        if rated <= 0:
            out.error("rated_power must be positive")
            return False
        if _minimum(model, name) > rated:
            out.error("minimum_power must not be greater than rated_power")
            return False
        if get_double(model, name, "voltage_setpoint") <= 0:
            out.error("voltage_setpoint must be positive")
            return False
        if get_double(model, name, "losses") < 0:
            out.error("losses must be non-negative")
            return False
        return True

    @classmethod
    def init(cls, model:Any, name:str, t:int) -> bool: # pylint: disable=unused-argument
        """Check the parent and the inputs; attach the condenser to the
        generator"""
        # pylint: disable=too-many-return-statements
        out = msg(model, name)
        cls.state(model, name)
        parent = parent_of(model, name)
        if parent is None:
            out.error("condenser parent must be specified")
            return False
        if not isa(model, parent, "gen"):
            out.error(f"condenser parent '{parent}' is not a pypower gen")
            return False
        gen = Gen.state(model, parent)
        if gen["plant_count"] > 0:
            out.error(f"generator '{parent}' has a powerplant and cannot be a condenser")
            return False
        if gen["condenser"] is not None:
            out.error(f"generator '{parent}' already has condenser '{gen['condenser']}'")
            return False
        if not cls._check(model, name):
            return False
        gen["condenser"] = name
        bus = parent_of(model, parent)
        if bus is not None and get_int(model, bus, "type") not in (BUS_PV, BUS_REF):
            out.warning(f"bus '{bus}' is not a PV or REF bus, so the voltage setpoint is not used")
        return True

    @classmethod
    def precommit(cls, model:Any, name:str, t:int) -> int: # pylint: disable=unused-argument
        """Check the inputs"""
        return TS_NEVER if cls._check(model, name) else TS_INVALID

    @classmethod
    def presync(cls, model:Any, name:str, t:int) -> int: # pylint: disable=unused-argument
        """Write the generator's case data"""
        parent = parent_of(model, name)
        losses = -get_double(model, name, "losses")
        for key in ("Pg", "Pmin", "Pmax"):
            set_double(model, parent, key, losses)
        set_double(model, parent, "Qmax", get_double(model, name, "rated_power"))
        set_double(model, parent, "Qmin", _minimum(model, name))
        set_double(model, parent, "Vg", get_double(model, name, "voltage_setpoint"))
        online = get_int(model, name, "status") == CS_ONLINE
        set_int(model, parent, "status", GS_INSERVICE if online else GS_OUTOFSERVICE)
        return TS_NEVER

    @classmethod
    def postsync(cls, model:Any, name:str, t:int) -> int: # pylint: disable=unused-argument
        """Read the generator's `Qg`"""
        online = get_int(model, name, "status") == CS_ONLINE
        set_double(model, name, "Q", get_double(model, parent_of(model, name), "Qg") if online else 0.0)
        return TS_NEVER

    @classmethod
    def commit(cls, model:Any, name:str, t:int) -> int:
        """Accumulate the reactive energy"""
        state = cls.state(model, name)
        if state["last_commit"] is not None:
            hours = (t - state["last_commit"])/3600.0
            set_double(model, name, "reactive_energy", get_double(model, name, "reactive_energy") + state["last_Q"]*hours)
        state["last_commit"] = t
        state["last_Q"] = abs(get_double(model, name, "Q"))
        return TS_NEVER

def _minimum(model:Any, name:str) -> float:
    """The minimum reactive power (`-rated_power` when 0)"""
    minimum = get_double(model, name, "minimum_power")
    return minimum if minimum != 0 else -get_double(model, name, "rated_power")
