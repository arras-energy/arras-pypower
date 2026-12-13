# pylint: disable=line-too-long
"""Class `switch`: a manually operated switch on a branch

Syntax
------

    object pypower.switch {
        parent <branch>;
        status {CLOSED,OPEN};
    }

The outputs `current` (A, the branch current while closed) and
`operations` (the number of status changes committed) are also published.

Description
-----------

A switch opens its parent branch: the branch is `IN` only while every
relay and switch on it is `CLOSED` (and its powerline or transformer, if
any, is `IN`). Unlike a relay, a switch has no controller: its `status` is
an input, set in the model, by a player, or by another module. Given a
model, a switch is expected to:

1. refuse a parent that is missing or is not a pypower branch;
2. at each presync (the case data of its branch), set the branch `OUT`
   when `OPEN`; when `CLOSED` and the branch has no powerline or
   transformer, set it `IN` when every relay and switch on it is closed;
3. at each postsync (the solution), set `current` to the branch's
   `current` while closed, and to 0 while open;
4. at each commit, add 1 to `operations` when `status` differs from its
   value at the previous commit (or at initialization).

Events
------

| Event | Does |
| ----- | ---- |
| `presync` | writes the branch's `status` |
| `postsync` | reads the branch's `current` |
| `commit` | counts the operations |

Caveats
-------

- gridlabd's `pypower` module has no `switch` class (decision 1.12).
- A `status` of 0 is `CLOSED`, as for a relay.
- A switch opened and closed again within one time step counts no
  operation.

References
----------

- `pypower.relay`, the controlled switch
"""

from typing import Any

from ._base import PypowerClass, prop, keywords, msg
from ._common import TS_NEVER, TRL_PROTOTYPE, object_state, isa, parent_of, get_complex, get_int, set_complex, set_int
from .branch import add_switch
from .relay import write_status

SW_CLOSED, SW_OPEN = 0, 1

class Switch(PypowerClass):
    """Behavior of class `switch`"""

    NAME = "switch"
    PASSCONFIG = "PRETOPDOWN|POSTTOPDOWN|AUTOLOCK|OBSERVER"
    TRL = TRL_PROTOTYPE
    PROPERTIES = (
        ("status", "enumeration", prop("switch status (OPEN or CLOSED)", "CLOSED",
            keywords=keywords(("CLOSED", SW_CLOSED), ("OPEN", SW_OPEN)))),
        ("current[A]", "complex", prop("branch current while the switch is closed (A)", flags="OUTPUT")),
        ("operations", "int32", prop("number of status changes committed", flags="OUTPUT")),
    )
    EVENTS = ("init", "presync", "postsync", "commit")

    @classmethod
    def state(cls, model:Any, name:str) -> dict[str,Any]:
        """State of a switch: `last_status` (the status at the last commit,
        or at initialization)"""
        return object_state(model, name, lambda: {"last_status": None})

    @classmethod
    def init(cls, model:Any, name:str, t:int) -> bool: # pylint: disable=unused-argument
        """Check the parent and attach the switch to it"""
        out = msg(model, name)
        cls.state(model, name)
        parent = parent_of(model, name)
        if parent is None:
            out.error("switch parent must be specified")
            return False
        if not isa(model, parent, "branch"):
            out.error(f"switch parent '{parent}' is not a pypower branch")
            return False
        add_switch(model, parent, name)
        cls.state(model, name)["last_status"] = get_int(model, name, "status")
        return True

    @classmethod
    def presync(cls, model:Any, name:str, t:int) -> int: # pylint: disable=unused-argument
        """Write the branch's `status`"""
        write_status(model, name, parent_of(model, name))
        return TS_NEVER

    @classmethod
    def postsync(cls, model:Any, name:str, t:int) -> int: # pylint: disable=unused-argument
        """Read the branch's `current`"""
        if get_int(model, name, "status") == SW_CLOSED:
            set_complex(model, name, "current", get_complex(model, parent_of(model, name), "current"), "d")
        else:
            set_complex(model, name, "current", 0)
        return TS_NEVER

    @classmethod
    def commit(cls, model:Any, name:str, t:int) -> int: # pylint: disable=unused-argument
        """Count the operations"""
        state = cls.state(model, name)
        status = get_int(model, name, "status")
        if status != state["last_status"]:
            set_int(model, name, "operations", get_int(model, name, "operations") + 1)
        state["last_status"] = status
        return TS_NEVER
