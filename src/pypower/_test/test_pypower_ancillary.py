"""The model objects that update the case data (decisions 1.12 to 1.14):
the classes `capacitor`, `condenser`, `dclinecost`, and `switch`, the events
in which every model object updates the case data, and DC lines solved
with PYPOWER's `toggle_dcline()`"""

import math

import pytest

from arras import exitcodes
from arras.model import Model
from arras.oclass import Class

from pypower._common import get_complex
from pypower.gencost import evaluate, CM_PIECEWISE, CM_POLYNOMIAL

def value(runner, name:str, prop:str) -> float:
    """A property value as a number"""
    return float(str(runner.model.get_property(name, prop)).split()[0])

def cvalue(runner, name:str, prop:str) -> complex:
    """A complex property value"""
    return get_complex(runner.model, name, prop)

def init_error(helpers, glm:str, message:str) -> None:
    """The model fails to initialize with an error that contains
    `message`"""
    runner = helpers.run(glm)
    assert runner.returncode == exitcodes.INIERR, runner.stderr
    assert any(message in line for line in helpers.errors(runner)), runner.stderr

OPF = """
module pypower { qsts_solvers OPF; maximum_iterations_opf 100; opf_feasibility_tolerance 1e-6;
    opf_gradient_tolerance 1e-6; opf_condition_tolerance 1e-6; opf_cost_tolerance 1e-6; }
object gencost { name gc1; parent g1; model POLYNOMIAL; costs "0.01,10,0"; }
"""
"""OPF options with tight tolerances and a cost for the three-bus network's
generator"""

#
# Event rule (decision 1.13)
#
EVENTS = {
    "capacitor": {"init", "precommit", "presync", "postsync", "commit"},
    "condenser": {"init", "precommit", "presync", "postsync", "commit"},
    "dclinecost": {"init", "precommit", "postsync"},
    "gencost": {"init", "precommit", "postsync"},
    "load": {"init", "presync", "sync", "postsync"},
    "powerline": {"init", "presync"},
    "powerplant": {"init", "precommit", "presync", "sync", "postsync", "commit"},
    "relay": {"init", "presync", "sync"},
    "shunt": {"init", "presync", "postsync"},
    "switch": {"init", "presync", "postsync", "commit"},
    "transformer": {"init", "precommit", "presync"},
}

@pytest.mark.parametrize("name", sorted(EVENTS))
def test_events(name):
    """Each model object handles the events of decision 1.13, and its pass
    configuration names the sync passes it handles"""
    Model().read_glm("module pypower;\n")
    oclass = Class.find(name, module="pypower")
    assert set(oclass.events) == EVENTS[name]
    for event, passname in (("presync", "PRETOPDOWN"), ("postsync", "POSTTOPDOWN")):
        assert oclass.has_pass(passname) == (event in EVENTS[name])

#
# Capacitor
#
def test_capacitor_manual(helpers):
    """A capacitor adds its switched steps to the bus's `Bs` in presync and
    reads its reactive power at the solved voltage in postsync; `position`
    -1 is all the steps"""
    runner = helpers.run(helpers.THREE_BUS + "object capacitor { name c1; parent b2; steps 2; step_size 10 MVAr; }")
    assert runner.returncode == exitcodes.SUCCESS, runner.stderr
    assert value(runner, "c1", "position") == 2
    assert value(runner, "b2", "Bs") == pytest.approx(20)
    vm = value(runner, "b2", "Vm")
    assert vm == pytest.approx(0.9927, abs=1e-4)
    assert value(runner, "c1", "Q") == pytest.approx(20*vm*vm)
    assert value(runner, "c1", "operations") == 0

def test_capacitor_offline_and_limit(helpers):
    """An `OFFLINE` capacitor adds nothing; a position outside its steps is
    limited with a warning"""
    runner = helpers.run(helpers.THREE_BUS + """
        object capacitor { name c1; parent b2; steps 2; step_size 10 MVAr; status OFFLINE; }
        object capacitor { name c2; parent b3; steps 2; step_size 5 MVAr; position 5; }
        """)
    assert runner.returncode == exitcodes.SUCCESS, runner.stderr
    assert value(runner, "b2", "Bs") == 0
    assert value(runner, "c1", "Q") == 0
    assert value(runner, "c2", "position") == 2
    assert value(runner, "b3", "Bs") == pytest.approx(10)
    assert any("position 5 is outside 0..2, using 2" in x for x in helpers.warnings(runner))

def test_capacitor_voltage_control(helpers):
    """With voltage control, a capacitor switches one step in at a time
    while the voltage is low, waiting `dwell_time` between steps, and counts
    its operations at each commit"""
    runner = helpers.run(helpers.THREE_BUS + """
        object capacitor { name c1; parent b2; steps 4; step_size 5 MVAr; position 0; control VOLTAGE;
            voltage_low 0.99; voltage_high 1.01; dwell_time 600 s; }
        """, stop="2020-01-01 01:00:00")
    assert runner.returncode == exitcodes.SUCCESS, runner.stderr
    assert value(runner, "c1", "position") == 4
    assert value(runner, "c1", "operations") == 4
    assert value(runner, "b2", "Vm") > 0.99
    assert runner.steps == 5 # one step at the start, then one at the end of each dwell time

def test_capacitor_switches_out(helpers):
    """With voltage control, a capacitor switches steps out while the
    voltage is high"""
    runner = helpers.run(helpers.THREE_BUS + """
        object capacitor { name c1; parent b2; steps 3; step_size 10 MVAr; control VOLTAGE;
            voltage_low 0.95; voltage_high 0.985; dwell_time 60 s; }
        """, stop="2020-01-01 00:10:00")
    assert runner.returncode == exitcodes.SUCCESS, runner.stderr
    assert value(runner, "c1", "position") < 3
    assert value(runner, "b2", "Vm") <= 0.985 or value(runner, "c1", "position") == 0

@pytest.mark.parametrize("glm,message", [
    ("object capacitor { step_size 1; }", "capacitor parent must be specified"),
    ("object capacitor { parent br; step_size 1; }", "capacitor parent 'br' is not a pypower bus"),
    ("object capacitor { parent b1; step_size 1; steps 0; }", "steps must be at least 1"),
    ("object capacitor { parent b1; step_size 0; }", "step_size must not be zero"),
    ("object capacitor { parent b1; step_size 1; control VOLTAGE; voltage_low 1.1; }", "voltage_low must be less than voltage_high"),
    ("object capacitor { parent b1; step_size 1; control VOLTAGE; dwell_time 0; }", "dwell_time must be positive"),
])
def test_capacitor_errors(helpers, glm, message):
    """Capacitor initialization errors"""
    init_error(helpers, """object bus { name b1; baseKV 1 kV; } object bus { name b2; baseKV 1 kV; }
        object branch { name br; from b1; to b2; rateA 1; }\n""" + glm, message)

#
# Condenser
#
CONDENSER = """
object bus { name b1; type REF; baseKV 230 kV; Vm 1.0 pu.kV;
    object gen { name g1; Pmax 200 MW; Qmax 100 MVAr; Qmin -100 MVAr; Vg 1.0 pu.kV; }; }
object bus { name b2; type PQ; baseKV 230 kV; Pd 50 MW; Qd 20 MVAr; }
object bus { name b3; type PV; baseKV 230 kV; Pd 40 MW; Qd 10 MVAr;
    object gen { name g3; object condenser { name k3; rated_power 50 MVAr; voltage_setpoint 1.0 pu; }; }; }
object branch { name l12; from b1; to b2; r 0.01; x 0.1; b 0.02; rateA 100 MVA; }
object branch { name l23; from b2; to b3; r 0.01; x 0.1; b 0.02; rateA 100 MVA; }
object branch { name l13; from b1; to b3; r 0.01; x 0.1; b 0.02; rateA 100 MVA; }
"""
"""The three-bus network with a condenser holding bus 3 at 1 pu"""

def test_condenser(helpers):
    """A condenser sets its generator's case data in presync, reads its
    reactive power in postsync, and accumulates its reactive energy at each
    commit"""
    runner = helpers.run(CONDENSER + "module pypower { maximum_timestep 3600; }", stop="2020-01-01 02:00:00")
    assert runner.returncode == exitcodes.SUCCESS, runner.stderr
    assert value(runner, "b3", "Vm") == pytest.approx(1.0)
    assert [value(runner, "g3", p) for p in ("Pg", "Pmin", "Pmax", "Qmax", "Qmin")] == [0, 0, 0, 50, -50]
    q = value(runner, "k3", "Q")
    assert q == pytest.approx(value(runner, "g3", "Qg")) and 0 < q < 50
    assert value(runner, "k3", "reactive_energy") == pytest.approx(2*q)

def test_condenser_offline(helpers):
    """An `OFFLINE` condenser takes its generator out of service"""
    runner = helpers.run(CONDENSER.replace("voltage_setpoint 1.0 pu;", "voltage_setpoint 1.0 pu; status OFFLINE; losses 0.5 MW;"))
    assert runner.returncode == exitcodes.SUCCESS, runner.stderr
    assert runner.model.get_property("g3", "status") == "OUT_OF_SERVICE"
    assert value(runner, "g3", "Pg") == pytest.approx(-0.5)
    assert value(runner, "k3", "Q") == 0

@pytest.mark.parametrize("glm,message", [
    ("object condenser { rated_power 1; }", "condenser parent must be specified"),
    ("object condenser { parent b1; rated_power 1; }", "condenser parent 'b1' is not a pypower gen"),
    ("object condenser { parent g1; rated_power 0; }", "rated_power must be positive"),
    ("object condenser { parent g1; rated_power 1; minimum_power 2; }", "minimum_power must not be greater than rated_power"),
    ("object condenser { parent g1; rated_power 1; voltage_setpoint 0; }", "voltage_setpoint must be positive"),
    ("object condenser { parent g1; rated_power 1; losses -1; }", "losses must be non-negative"),
    ("object condenser { parent g1; rated_power 1; } object condenser { parent g1; rated_power 1; }", "already has condenser"),
    ("object powerplant { parent g1; } object condenser { parent g1; rated_power 1; }", "has a powerplant and cannot be a condenser"),
    ("object condenser { parent g1; rated_power 1; } object powerplant { parent g1; }", "is a condenser and cannot have a powerplant"),
])
def test_condenser_errors(helpers, glm, message):
    """Condenser initialization errors"""
    init_error(helpers, "object bus { name b1; type REF; baseKV 1 kV; object gen { name g1; }; }\n" + glm, message)

def test_condenser_pq_bus(helpers):
    """A condenser on a PQ bus warns that its voltage setpoint is not used"""
    runner = helpers.run(CONDENSER.replace("type PV;", "type PQ;"))
    assert any("is not a PV or REF bus" in x for x in helpers.warnings(runner))

#
# Switch
#
def test_switch(helpers):
    """A switch opens its branch in presync and reads the branch current in
    postsync"""
    runner = helpers.run(helpers.THREE_BUS + """
        object switch { name s1; parent l13; status OPEN; }
        object switch { name s2; parent l12; }
        """)
    assert runner.returncode == exitcodes.SUCCESS, runner.stderr
    assert runner.model.get_property("l13", "status") == "OUT"
    assert runner.model.get_property("l12", "status") == "IN"
    assert cvalue(runner, "s1", "current") == 0
    assert cvalue(runner, "s2", "current") == pytest.approx(cvalue(runner, "l12", "current"))
    assert runner.model.get_property("s2", "current").endswith("d")
    assert value(runner, "b3", "Vm") == pytest.approx(0.9410, abs=1e-4)

def test_switch_with_components(helpers):
    """A branch is `IN` only while its transformer or powerline is `IN` and
    every relay and switch on it is closed, whatever the order of the
    objects"""
    runner = helpers.run(helpers.THREE_BUS + """
        object switch { parent l13; status OPEN; }
        object transformer { parent l13; impedance 0.01+0.1j Ohm; rated_power 100 MVA; }
        object powerline { parent l23; length 1; impedance 0.01+0.1j Ohm/mile; }
        object switch { parent l23; status OPEN; }
        object relay { parent l12; }
        object switch { parent l12; }
        """)
    assert runner.returncode == exitcodes.SUCCESS, runner.stderr
    assert [runner.model.get_property(n, "status") for n in ("l12", "l23", "l13")] == ["IN", "OUT", "OUT"]

def test_switch_operations(helpers):
    """A switch counts the status changes committed"""
    helpers.write("status.csv", """datetime,status
        2020-01-01 00:00:00,CLOSED
        2020-01-01 01:00:00,OPEN
        2020-01-01 02:00:00,CLOSED
        2020-01-01 03:00:00,CLOSED
        """.replace("        ", ""))
    runner = helpers.run(helpers.THREE_BUS + """
        module tape;
        object switch { name s1; parent l13; object player { file "status.csv"; }; }
        """, stop="2020-01-01 04:00:00")
    assert runner.returncode == exitcodes.SUCCESS, runner.stderr
    assert value(runner, "s1", "operations") == 2
    assert runner.model.get_property("l13", "status") == "IN"

@pytest.mark.parametrize("glm,message", [
    ("object switch { }", "switch parent must be specified"),
    ("object switch { parent b1; }", "switch parent 'b1' is not a pypower branch"),
])
def test_switch_errors(helpers, glm, message):
    """Switch initialization errors"""
    init_error(helpers, """object bus { name b1; baseKV 1 kV; } object bus { name b2; baseKV 1 kV; }
        object branch { name br; from b1; to b2; rateA 1; }\n""" + glm, message)

#
# DC lines (decision 1.14) and their costs
#
def test_dcline_solved(helpers):
    """A DC line changes the solution: its flow is fixed at `Sfrom.real` in
    a power flow, its 'to' end receives the flow less its losses, and its
    buses are held at its voltage setpoints"""
    base = helpers.run(helpers.THREE_BUS)
    runner = helpers.run(helpers.THREE_BUS + """
        object dcline { name d1; from b1; to b3; Sfrom 20 MVA; Sto 19 MVA; Pmax 30 MW;
            Qminf -10; Qmaxf 10; Qmint -10; Qmaxt 10; }
        """)
    assert runner.returncode == exitcodes.SUCCESS, runner.stderr
    assert value(runner, "d1", "loss1") == pytest.approx(0.05)
    assert cvalue(runner, "d1", "flow_from").real == pytest.approx(20)
    assert cvalue(runner, "d1", "flow_to").real == pytest.approx(19)
    assert value(runner, "b3", "Vm") == pytest.approx(1.0)
    assert value(runner, "b3", "Va") != pytest.approx(value(base, "b3", "Va"), abs=0.1)
    assert value(runner, "g1", "Pg") > value(base, "g1", "Pg")

@pytest.mark.parametrize("cost,flow,amount", [
    ("", 0, None),
    ('model POLYNOMIAL; costs "-2,0";', 30, -60),
    ('model POLYNOMIAL; costs "5,0";', 0, 0),
    ('model PIECEWISE; costs "0,0,30,60";', 0, 0),
])
def test_dclinecost(helpers, cost, flow, amount):
    """The OPF dispatches a DC line within its limits at the cost of its
    `dclinecost` (none: only its losses), and the cost model publishes the
    cost of the flow"""
    glm = helpers.THREE_BUS.replace("rateA 100 MVA", "rateA 250 MVA") + OPF + """
        object dcline { name d1; from b1; to b3; Sfrom 10 MVA; loss1 0.05; Pmin 0 MW; Pmax 30 MW;
            Qminf -10; Qmaxf 10; Qmint -10; Qmaxt 10; }
        """
    if cost:
        glm += f"object dclinecost {{ name dc1; parent d1; {cost} }}\n"
    runner = helpers.run(glm)
    assert runner.returncode == exitcodes.SUCCESS, runner.stderr
    assert cvalue(runner, "d1", "flow_from").real == pytest.approx(flow, abs=1e-3)
    if amount is not None:
        assert value(runner, "dc1", "cost") == pytest.approx(amount, abs=1e-3)
    assert value(runner, "gc1", "cost") == pytest.approx(evaluate(CM_POLYNOMIAL, "0.01,10,0", value(runner, "g1", "Pg")))

def test_dclinecost_errors(helpers):
    """DC line cost errors: no DC line, a second cost model, an `UNKNOWN`
    model, and costs that are not numbers"""
    glm = "object bus { name b1; baseKV 1 kV; } object bus { name b2; baseKV 1 kV; }\n"
    cost = "object dclinecost { parent %s; model POLYNOMIAL; costs %s; }\n"
    init_error(helpers, glm + cost % ("b1", "1"), "does not trace back to a pypower.dcline")
    line = glm + "object dcline { name d1; from b1; to b2; Pmax 1; }\n"
    init_error(helpers, line + cost % ("d1", "1") * 2, "already has dclinecost")
    init_error(helpers, line + "object dclinecost { parent d1; costs 1; }",
        "cost model must be PIECEWISE or POLYNOMIAL")
    init_error(helpers, line + cost % ("d1", '"a,b"'), "are not comma-separated numbers")

def test_gencost_checked(helpers):
    """A gencost's costs are checked at each precommit: costs that are not
    numbers stop the run"""
    runner = helpers.run(helpers.THREE_BUS + OPF.replace('costs "0.01,10,0"', 'costs "0.01,x"'))
    assert runner.returncode == exitcodes.RUNERR
    assert any("are not comma-separated numbers" in x for x in helpers.errors(runner))

def test_evaluate():
    """Polynomial costs (highest order first) and piecewise linear costs,
    extended along their end segments"""
    assert evaluate(CM_POLYNOMIAL, "0.01,10,0", 100) == pytest.approx(1100)
    assert evaluate(CM_POLYNOMIAL, "5", 3) == 5
    assert evaluate(CM_PIECEWISE, "0,0,100,2500,200,5500", 150) == pytest.approx(4000)
    assert evaluate(CM_PIECEWISE, "0,0,100,2500,200,5500", 250) == pytest.approx(7000)
    assert evaluate(CM_PIECEWISE, "0,0,100,2500", -10) == pytest.approx(-250)
    assert evaluate(CM_PIECEWISE, "10,7", 99) == 7
    assert math.isnan(evaluate(CM_PIECEWISE, "1,2,3", 1))
    assert math.isnan(evaluate(CM_POLYNOMIAL, "a", 1))
