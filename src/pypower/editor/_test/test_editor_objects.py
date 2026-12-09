"""Tests of the Objects tab's ancillary objects (`pypower.editor._objects`,
`Case.add_object` ... `Case.auto_objects`, `/api/objects/*`, GLM, `.py`,
and `.json` input and output)"""

import os

import pytest

from arras import exitcodes
from arras.runner import Runner

from pypower.editor import _objects
from pypower.editor.case import Case, CaseError, save_glm

DATA = os.path.join(os.path.dirname(__file__),"data")

def bus_v(result:dict) -> dict:
    """Bus voltages of an editor solution, by bus number"""
    return {b["bus_i"]:(round(b["Vm"],6),round(b["Va"],4)) for b in result["bus"]}

#
# Schema and menu
#
def test_meta():
    """The menu groups the classes by the case table they attach to; the
    schema has the input properties (no outputs) and the Auto rules"""
    meta = _objects.meta()
    assert [m["id"] for m in meta["menu"]] == ["bus","gen","branch"]
    assert meta["menu"][2]["classes"] == ["powerline","transformer","relay","switch"]
    props = {p["name"]:p for p in meta["schema"]["capacitor"]["properties"]}
    assert "Q" not in props and "operations" not in props
    assert props["step_size"]["required"] and props["step_size"]["unit"] == "MVAr"
    assert props["control"]["keywords"] == ["MANUAL","VOLTAGE"]
    assert meta["schema"]["powerline"]["parents"] == ["branch","powerline"]
    assert meta["schema"]["load"]["summary"].startswith("A ZIP load")
    assert "bus.load" in meta["auto"] and "relay" in meta["auto_none"]

#
# Adding, changing, deleting
#
def test_add_set_delete():
    """Objects are checked, named, changed (renaming moves composed
    powerlines), and deleted with the powerlines composed into them"""
    case = Case.builtin("case9")
    assert case.add_object({"class":"load","parent":{"table":"bus","key":5},"values":{"P":"10+2j MVA"}}) == "load_1"
    case.add_object({"class":"powerline","name":"top","parent":{"table":"branch","key":0},
        "values":{"length":"0","impedance":"0","composition":"SERIES"}})
    case.add_object({"class":"powerline","name":"a","parent":{"table":"powerline","key":"top"},
        "values":{"length":"1","impedance":"0.1+1j"}})
    assert case.set_object("top",{"class":"powerline","name":"top2","parent":{"table":"branch","key":0},
        "values":{"length":"0","impedance":"0","composition":"SERIES"}}) == "top2"
    assert case.objects[2]["parent"] == {"table":"powerline","key":"top2"}
    with pytest.raises(CaseError,match="must stay a powerline"):
        case.set_object("top2",{"class":"switch","name":"top2","parent":{"table":"branch","key":0},"values":{}})
    assert case.delete_objects(["top2"]) == 2
    assert [o["name"] for o in case.objects] == ["load_1"]

@pytest.mark.parametrize("obj,message",[
    ({"class":"meter","parent":{"table":"bus","key":1}},"not an ancillary class"),
    ({"class":"load","name":"1x","parent":{"table":"bus","key":1}},"is not valid"),
    ({"class":"load","name":"pp_bus_1","parent":{"table":"bus","key":1}},"case object in GLM"),
    ({"class":"load","parent":{"table":"gen","key":0}},"attaches to a bus"),
    ({"class":"load","parent":{"table":"bus","key":99}},"does not exist"),
    ({"class":"capacitor","parent":{"table":"bus","key":1}},"needs step_size"),
    ({"class":"capacitor","parent":{"table":"bus","key":1},"values":{"step_size":"x"}},"must be a number"),
    ({"class":"load","parent":{"table":"bus","key":1},"values":{"status":"MAYBE"}},"must be one of"),
    ({"class":"load","parent":{"table":"bus","key":1},"values":{"P":"1+j"}},"complex number"),
])
def test_check_errors(obj,message):
    """Objects that are not valid are refused"""
    with pytest.raises(CaseError,match=message):
        Case.builtin("case9").add_object(obj)

def test_duplicate_name():
    """Names are unique"""
    case = Case.builtin("case9")
    case.add_object({"class":"switch","name":"s","parent":{"table":"branch","key":0}})
    with pytest.raises(CaseError,match="already exists"):
        case.add_object({"class":"switch","name":"s","parent":{"table":"branch","key":1}})

def test_parents_follow_rows():
    """Inserting a row moves the rows after it; deleting a row deletes the
    objects on it; renumbering a bus moves its objects; deleting a bus
    deletes the objects on it and on its generators and branches"""
    case = Case.builtin("case9")
    case.add_object({"class":"switch","name":"s3","parent":{"table":"branch","key":3}})
    case.add_object({"class":"switch","name":"s5","parent":{"table":"branch","key":5}})
    case.add_object({"class":"condenser","name":"k","parent":{"table":"gen","key":2},"values":{"rated_power":"10"}})
    case.add_object({"class":"load","name":"l9","parent":{"table":"bus","key":9}})
    case.add_row("branch",list(case.tables["branch"][0]),after=0)
    assert [o["parent"]["key"] for o in case.objects[:2]] == [4,6]
    assert case.delete_rows("branch",[4])["objects"] == 1
    assert case.objects[0]["parent"] == {"table":"branch","key":5}
    case.set_value("bus",8,"bus_i",19)
    assert case.objects[-1]["parent"] == {"table":"bus","key":19}
    removed = case.delete_rows("bus",[2],cascade=True)  # bus 3: gen 3 and the branches at bus 3
    assert removed["objects"] == 1 and all(o["name"] != "k" for o in case.objects)

#
# Auto
#
def test_auto_loads_keep_the_solution():
    """Auto loads take the bus demand, which the editor's PF counts again,
    so the solution does not change"""
    case = Case.builtin("case9")
    before = bus_v(case.solve("pf"))
    added,notes = case.auto_objects("bus","load")
    assert added == ["load_1","load_2","load_3"] and not notes
    assert case.tables["bus"][4][2:4] == [0,0]
    assert case.objects[0]["values"] == {"P":"90+30j MVA","status":"ONLINE"}
    assert bus_v(case.solve("pf")) == before
    assert case.auto_objects("bus","load") == ([],[])  # not twice

def test_auto_rules():
    """Capacitors from bus Bs, transformers from tap ratios, powerplants
    from generators (with their polynomial costs), switches from branches
    out of service, condensers from reactive-only generators"""
    case = Case.builtin("case14")
    added,_ = case.auto_objects("bus","capacitor")
    assert len(added) == 1 and case.objects[0]["values"]["step_size"] == "19 MVAr"
    added,_ = case.auto_objects("branch","transformer")
    assert len(added) == 3 and case.objects[1]["values"]["tap_ratio"] == "0.978 pu"
    added,_ = case.auto_objects("branch","powerline")
    assert len(added) == 17
    case.set_value("gen",4,"Pmax",0)  # a synchronous condenser
    case.set_value("gen",4,"Pmin",0)
    plants,_ = case.auto_objects("gen","powerplant")
    assert len(plants) == 4
    plant = next(o for o in case.objects if o["name"] == plants[0])
    assert plant["values"]["scarcity_cost"].startswith("0.0430293")
    condensers,notes = case.auto_objects("gen","condenser")
    assert condensers == ["condenser_1"] and not notes
    assert case.objects[-1]["values"]["rated_power"] == "24 MVAr"
    case.set_value("branch",0,"status",0)
    assert case.auto_objects("branch","switch")[0] == ["switch_1"]
    with pytest.raises(CaseError,match="needs a controller"):
        case.auto_objects("branch","relay")

def test_auto_skips():
    """Auto powerplants skip piecewise linear costs; Auto loads skip buses
    with a demand time series"""
    case = Case.load(os.path.join(os.path.dirname(DATA),"..","cases","case30pwl.py"))
    added,notes = case.auto_objects("gen","powerplant")
    assert not added and "piecewise linear" in notes[0]
    case = Case.builtin("case9")
    case.set_series(["bus.Pd.5"],[[80],[85]])
    added,notes = case.auto_objects("bus","load")
    assert len(added) == 2 and "time series" in notes[0]

#
# Files
#
@pytest.mark.parametrize("ext",["py","json"])
def test_py_json(tmp_path,ext):
    """`.py` and `.json` cases keep the objects (`objects`)"""
    case = Case.builtin("case9")
    case.auto_objects("branch","powerline")
    path = str(tmp_path/f"c.{ext}")
    case.save(path)
    assert Case.load(path).objects == case.objects

def test_glm_runs_as_solved(tmp_path):
    """A GLM model written with Auto loads, powerplants, and powerlines runs
    in arras with the editor's solution"""
    case = Case.builtin("case9")
    for table,cls in (("bus","load"),("gen","powerplant"),("branch","powerline")):
        case.auto_objects(table,cls)
    expected = bus_v(case.solve("pf"))
    path = tmp_path/"m.glm"
    path.write_text('clock { timezone "UTC"; starttime "2020-01-01 00:00:00"; stoptime "2020-01-01 00:00:00"; }\n'
        + case.dumps("glm"))
    runner = Runner(str(path))
    assert runner.returncode == exitcodes.SUCCESS, runner.stderr
    for bus in (5,7,9):
        vm = float(runner.model.get_property(f"pp_bus_{bus}","Vm").split()[0])
        assert vm == pytest.approx(expected[bus][0],abs=1e-6)
    back = Case.load(str(path))
    assert [(o["class"],o["name"],o["parent"]) for o in back.objects] == \
        [(o["class"],o["name"],o["parent"]) for o in case.objects]

def test_glm_nested_and_named(tmp_path):
    """Objects nested in a bus take it as parent; unnamed ones get a name;
    an object's parent may be given by name"""
    text = open(os.path.join(DATA,"case3.glm"),encoding="utf-8").read()
    text = text.replace('    name "pp_bus_2";','    name "pp_bus_2";\n    object pypower.load { P 1+1j MVA; };',1)
    text += 'object pypower.switch { name "sw"; parent "pp_branch_1"; status OPEN; }\n'
    case = Case.load("case3.glm",text)
    assert case.objects_note is None
    nested = case.objects[0]
    assert (nested["class"],nested["name"],nested["parent"]) == ("load","load_1",{"table":"bus","key":2})
    assert case.objects[-1]["parent"] == {"table":"branch","key":0}
    assert not case.notes  # nothing left unedited

def test_glm_not_editable_is_kept(tmp_path):
    """A model with # directives keeps its objects as they are: not
    editable, and kept by saving"""
    src = tmp_path/"m.glm"
    text = open(os.path.join(DATA,"case3.glm"),encoding="utf-8").read()
    src.write_text("#define X=1\n" + text + 'object pypower.switch { name "sw"; parent "pp_branch_1"; }\n')
    case = Case.load(str(src))
    assert case.objects is None and "directives" in case.objects_note
    with pytest.raises(CaseError,match="cannot be edited"):
        case.add_object({"class":"switch","parent":{"table":"branch","key":0}})
    case.set_value("bus",0,"Vm",1.01)
    save_glm(case,str(src))
    assert 'name "sw"' in src.read_text() or "name sw" in src.read_text()

def test_glm_dclinecost_module_class(tmp_path):
    """DC line costs are written as pypower.dclinecost objects, and saving
    over the model replaces them (no copies)"""
    case = Case.load(os.path.join(DATA,"case9_dcline.py"))
    path = str(tmp_path/"d.glm")
    case.save(path)
    text = open(path,encoding="utf-8").read()
    assert "object pypower.dclinecost" in text and "class dclinecost" not in text
    save_glm(Case.load(path),path)
    assert open(path,encoding="utf-8").read().count("pypower.dclinecost") == len(case.tables["dclinecost"])

#
# API
#
def test_api(post):
    """`/api/objects/*` add, change, delete, and auto-add objects as
    undoable edits"""
    status,st = post("/api/objects/add",{"object":{"class":"switch","parent":{"table":"branch","key":1},"values":{"status":"OPEN"}}})
    assert status == 200 and st["name"] == "switch_1" and st["case"]["objects"][0]["values"]["status"] == "OPEN"
    status,st = post("/api/objects/set",{"name":"switch_1","object":{"class":"switch","name":"sw","parent":{"table":"branch","key":2},"values":{}}})
    assert st["name"] == "sw" and st["case"]["objects"][0]["parent"]["key"] == 2
    status,st = post("/api/objects/auto",{"table":"bus","class":"load"})
    assert len(st["added"]) == 3 and st["case"]["tables"]["bus"][4][2] == 0
    status,st = post("/api/undo")
    assert len(st["case"]["objects"]) == 1 and st["case"]["tables"]["bus"][4][2] == 90
    status,st = post("/api/objects/delete",{"names":["sw"]})
    assert st["removed"] == 1 and st["case"]["objects"] == []
    status,st = post("/api/objects/add",{"object":{"class":"load","parent":{"table":"gen","key":0}}})
    assert status == 400 and "attaches to a bus" in st["error"]

def test_meta_api(client):
    """`/api/meta` carries the menu and schema"""
    meta = client.get("/api/meta").get_json()["objects"]
    assert meta["menu"][0]["title"] == "Bus" and "load" in meta["schema"]
