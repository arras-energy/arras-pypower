# pylint: disable=line-too-long
# (the Auto texts and messages are kept one per line, as in case.py)
"""@private Ancillary objects of the `pypower` module in the editor

The case tables (bus, gen, branch, gencost, dcline, ...) are PYPOWER's;
the module's other model classes reduce detailed models to them: loads,
powerplants, shunts, and capacitors on buses; powerplants and condensers
on generators; powerlines, transformers, relays, and switches on branches
(`arras-pypower` decisions 1.12, 1.13). The Objects tab lists, adds,
edits, and deletes these objects; this module holds their schema, their
place in the menu (`MENU`, by the parent they attach to, as
`arras-powerflow` arranges its classes under `node` and `link`), their
checks, and the rules of the tab's Auto button (`auto()`).

An object is a dict: `class` (a name of `CLASSES`), `name`, `parent`
(`{"table": "bus", "key": BUS_I}`, `{"table": "gen"|"branch", "key": ROW}`
with `ROW` counted from 0, or `{"table": "powerline", "key": NAME}` for a
powerline composed into another), and `values` (property name -> GLM text,
only the properties given; the others take the class defaults when the
model runs). The case keeps them in `Case.objects` (`None` when they could
not be read, then saving keeps them as they are).
"""

import re
import cmath

MENU = (
    {"id":"bus","title":"Bus","classes":("load","powerplant","shunt","capacitor")},
    {"id":"gen","title":"Generator","classes":("powerplant","condenser")},
    {"id":"branch","title":"Branch","classes":("powerline","transformer","relay","switch")},
)
"""The Objects tab's menu: the parent table, its title, and the classes
attached to it, in menu order"""

PARENTS = {
    "load":("bus",),"powerplant":("bus","gen"),"shunt":("bus",),"capacitor":("bus",),
    "condenser":("gen",),
    "powerline":("branch","powerline"),"transformer":("branch",),"relay":("branch",),
    "switch":("branch",),
}
"""Parent kinds each class accepts (`powerline`: a powerline composed into
another powerline)"""

CLASSES = tuple(PARENTS)
"""The ancillary classes, in `PARENTS` order"""

AUTO = {
    ("bus","load"):"One load per bus with demand and no load: the bus Pd and Qd move "
        "into the load's P (the bus keeps no base load), so the module's totals do not "
        "change. Buses whose Pd or Qd has a time series are skipped.",
    ("bus","capacitor"):"One capacitor per bus with a shunt susceptance Bs and no "
        "capacitor, of one step of Bs MVAr (the module resets the bus Bs to 0 and adds "
        "its capacitors). A shunt conductance Gs has no class and is left as it is.",
    ("gen","powerplant"):"One powerplant per generator with Pmax above 0 and no "
        "powerplant or condenser, with its Pmax, Pg, Qg, status, and its polynomial "
        "gencost as scarcity, variable, and fixed costs. The module then sets the "
        "generator's Qmax and Qmin from pypower::default_reactive_power_fraction.",
    ("gen","condenser"):"One condenser per generator with Pmin and Pmax 0, Qmax above "
        "0, Qmin below 0, and no powerplant or condenser, with its Qmax, Qmin, Vg, "
        "status, and -Pg as losses.",
    ("branch","powerline"):"One powerline per branch with no tap ratio or phase shift "
        "and no powerline or transformer: 1 mile of r+jx Ohm/mile and b S/mile.",
    ("branch","transformer"):"One transformer per branch with a tap ratio or phase "
        "shift and no powerline or transformer, with its r+jx, b, rateA, ratio, and angle.",
    ("branch","switch"):"One OPEN switch per branch out of service that has no switch.",
}
"""What the Auto button adds, by (menu, class); the classes without an entry
have nothing in the case data to add them from"""

AUTO_NONE = {
    "powerplant":"A powerplant on a bus is a negative load, which the case data does not separate from the bus demand.",
    "shunt":"A shunt is a voltage-controlled reactive load, which the case data does not have (Auto under Capacitor adds the bus Bs).",
    "relay":"A relay needs a controller function, which the case data does not have.",
}
"""Why the Auto button adds nothing for the other classes"""

RESERVED = re.compile(r"^pp_(bus|gen|branch|gencost|dcline|dclinecost|storage|geodata)_\d+$")
"""Names the editor gives the case's own objects in GLM"""

_NAME = re.compile(r"^[A-Za-z_][\w.:-]*$")
_NUMBER = r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?"
_REAL = re.compile(rf"^\s*(?:{_NUMBER}|[+-]?inf)(\s+\S.*)?$",re.I)
_INT = re.compile(r"^\s*[+-]?\d+\s*$")
_COMPLEX = re.compile(rf"^\s*({_NUMBER})(?:\s*([+-]\s*{_NUMBER})\s*([ijdr]))?(\s+\S.*)?$")

_SCHEMA = None

class ObjectError(ValueError):
    """An object that cannot be added or changed"""

def schema() -> dict:
    """The published input properties of each class (from the class
    behaviors of `pypower`, without loading the module), and its summary

    Returns `{class: {"summary", "parents", "properties": [{"name",
    "type", "unit", "keywords", "default", "required", "description"}]}}`;
    outputs and methods are left out.
    """
    global _SCHEMA # pylint: disable=global-statement
    if _SCHEMA is None:
        import pypower # pylint: disable=import-outside-toplevel
        behaviors = {cls.NAME:cls for cls in pypower.CLASSES}
        out = {}
        for name in CLASSES:
            cls = behaviors[name]
            props = []
            for spec,ptype,options in cls.PROPERTIES:
                flags = str(options.get("flags") or "")
                if "OUTPUT" in flags or ptype == "method":
                    continue
                m = re.match(r"^(\w+)(?:\[(.*)\])?$",spec)
                keywords = options.get("keywords")
                props.append({"name":m.group(1),"type":ptype,"unit":m.group(2) or "",
                    "keywords":list(reversed(list(keywords))) if keywords else None,
                    "default":options.get("default"),"required":"REQUIRED" in flags,
                    "description":options.get("description") or ""})
            doc = (__import__(cls.__module__,fromlist=["_"]).__doc__ or "").strip().splitlines()
            summary = re.sub(r"^Class `\w+`:\s*","",doc[0]) if doc else name
            summary = summary[:1].upper() + summary[1:]
            out[name] = {"summary":summary,"parents":list(PARENTS[name]),"properties":props}
        _SCHEMA = out
    return _SCHEMA

def meta() -> dict:
    """What the page needs: the menu, the schema, and the Auto rules"""
    return {"menu":[dict(m,classes=list(m["classes"])) for m in MENU],"schema":schema(),
        "auto":{f"{t}.{c}":text for (t,c),text in AUTO.items()},"auto_none":AUTO_NONE}

#
# Parents
#
def parent_name(case,parent:dict) -> str: # pylint: disable=unused-argument
    """The GLM name of a parent (as `Case._dump_glm` names the case's objects)"""
    table,key = parent["table"],parent["key"]
    if table == "bus":
        return f"pp_bus_{key}"
    if table in ("gen","branch"):
        return f"pp_{table}_{key+1}"
    return str(key)

def parent_exists(case,parent:dict) -> bool:
    """Whether a parent is in the case"""
    table,key = parent.get("table"),parent.get("key")
    if table == "bus":
        return any(r[0] == key for r in case.tables["bus"])
    if table in ("gen","branch"):
        return isinstance(key,int) and 0 <= key < len(case.tables[table])
    if table == "powerline":
        return any(o["class"] == "powerline" and o["name"] == key for o in case.objects or [])
    return False

def menu_of(case,obj:dict) -> str: # pylint: disable=unused-argument
    """The menu table an object is listed under (a composed powerline under
    `branch`)"""
    table = obj["parent"]["table"]
    return "branch" if table == "powerline" else table

#
# Checks
#
def _check_value(prop:dict,text:str) -> str:
    """Check a property value; returns the text to keep"""
    # pylint: disable=too-many-return-statements,too-many-branches
    text = str(text).strip()
    kind = prop["type"]
    if kind == "enumeration":
        names = {k.upper():k for k in prop["keywords"] or []}
        if text.upper() in names:
            return names[text.upper()]
        if _INT.match(text):
            return text
        raise ObjectError(f"{prop['name']} must be one of {', '.join(prop['keywords'] or [])}")
    if kind == "set":
        names = {k.upper():k for k in prop["keywords"] or []}
        parts = [x.strip() for x in text.split("|") if x.strip()]
        if not parts or not all(x.upper() in names or _INT.match(x) for x in parts):
            raise ObjectError(f"{prop['name']} must be keywords of {', '.join(prop['keywords'] or [])} joined by |")
        return "|".join(names.get(x.upper(),x) for x in parts)
    if kind in ("double","random"):
        if not _REAL.match(text):
            raise ObjectError(f"{prop['name']} must be a number, optionally with a unit")
        return text
    if kind.startswith("int"):
        if not _INT.match(text):
            raise ObjectError(f"{prop['name']} must be an integer")
        return text
    if kind == "complex":
        if not _COMPLEX.match(text):
            raise ObjectError(f"{prop['name']} must be a complex number (a+bj), optionally with a unit")
        return text
    if kind == "bool":
        if text.upper() not in ("TRUE","FALSE","0","1"):
            raise ObjectError(f"{prop['name']} must be TRUE or FALSE")
        return text.upper()
    return text

def check(case,obj:dict,replacing:str|None=None) -> dict:
    """Check an object and return it normalized

    Arguments
    ---------
      - `case`: the case it goes in
      - `obj`: `class`, `name`, `parent`, `values`
      - `replacing`: name of the object it replaces (an edit), or `None`

    Exceptions
    ----------
      - `ObjectError`: unknown class, a name that is not valid or not unique,
        a parent that is missing or of a kind the class does not take, a
        value that is not valid, or a required property without a value
    """
    cls = obj.get("class")
    if cls not in PARENTS:
        raise ObjectError(f"'{cls}' is not an ancillary class ({', '.join(CLASSES)})")
    name = str(obj.get("name") or "").strip()
    if not _NAME.match(name):
        raise ObjectError(f"name '{name}' is not valid (letters, digits, _ . : -, not starting with a digit)")
    if RESERVED.match(name):
        raise ObjectError(f"name '{name}' is the name of a case object in GLM")
    if any(o["name"] == name and o["name"] != replacing for o in case.objects):
        raise ObjectError(f"an object named '{name}' already exists")
    parent = obj.get("parent") or {}
    table,key = parent.get("table"),parent.get("key")
    if table not in PARENTS[cls]:
        raise ObjectError(f"a {cls} attaches to a {' or '.join(PARENTS[cls])}, not to '{table}'")
    if table in ("bus","gen","branch"):
        try:
            key = int(key)
        except (TypeError,ValueError) as err:
            raise ObjectError(f"parent {table} '{key}' is not a number") from err
    parent = {"table":table,"key":key}
    if not parent_exists(case,parent):
        raise ObjectError(f"parent {table} {key+1 if table in ('gen','branch') else key} does not exist")
    if table == "powerline" and (key == replacing or key == name):
        raise ObjectError("a powerline cannot be its own parent")
    props = {p["name"]:p for p in schema()[cls]["properties"]}
    values = {}
    for prop,text in (obj.get("values") or {}).items():
        if text is None or str(text).strip() == "":
            continue
        if not re.match(r"^\w+$",prop) or prop in ("name","parent"):
            raise ObjectError(f"'{prop}' is not a property name")
        values[prop] = _check_value(props[prop],text) if prop in props else str(text).strip()
    missing = [p for p,spec in props.items() if spec["required"] and p not in values]
    if missing:
        raise ObjectError(f"a {cls} needs {', '.join(missing)}")
    return {"class":cls,"name":name,"parent":parent,"values":values}

def new_name(case,cls:str) -> str:
    """The first free name `CLASS_N`"""
    names = {o["name"] for o in case.objects or []}
    n = 1
    while f"{cls}_{n}" in names:
        n += 1
    return f"{cls}_{n}"

#
# Case row changes
#
def rows_inserted(case,table:str,index:int):
    """A row was inserted at `index` of `table` (gen, branch)"""
    if case.objects and table in ("gen","branch"):
        for obj in case.objects:
            if obj["parent"]["table"] == table and obj["parent"]["key"] >= index:
                obj["parent"]["key"] += 1

def rows_deleted(case,table:str,rows:list[int]) -> int:
    """Rows of `table` were deleted (`rows`: their former indexes, or the
    bus numbers for `bus`): delete the objects attached to them (and the
    powerlines composed into deleted powerlines) and move the keys of the
    others; returns the number of objects deleted"""
    if not case.objects:
        return 0
    gone = set(rows)
    doomed = {o["name"] for o in case.objects if o["parent"]["table"] == table and o["parent"]["key"] in gone}
    while True:
        more = {o["name"] for o in case.objects if o["parent"]["table"] == "powerline"
            and o["parent"]["key"] in doomed and o["name"] not in doomed}
        if not more:
            break
        doomed |= more
    case.objects[:] = [o for o in case.objects if o["name"] not in doomed]
    if table in ("gen","branch"):
        for obj in case.objects:
            if obj["parent"]["table"] == table:
                obj["parent"]["key"] -= sum(1 for r in gone if r < obj["parent"]["key"])
    return len(doomed)

def bus_renumbered(case,old:int,new:int):
    """Bus `old` is now bus `new`"""
    for obj in case.objects or []:
        if obj["parent"]["table"] == "bus" and obj["parent"]["key"] == old:
            obj["parent"]["key"] = new

def delete(case,names:list[str]) -> int:
    """Delete objects by name, with the powerlines composed into them;
    returns the number deleted"""
    doomed = set(names)
    unknown = doomed - {o["name"] for o in case.objects}
    if unknown:
        raise ObjectError(f"no object named {', '.join(sorted(unknown))}")
    before = len(case.objects)
    rows_deleted(case,"powerline",list(doomed))
    case.objects[:] = [o for o in case.objects if o["name"] not in doomed]
    return before - len(case.objects)

def rename(case,old:str,new:str):
    """Move the powerlines composed into `old` to `new`"""
    for obj in case.objects:
        if obj["parent"]["table"] == "powerline" and obj["parent"]["key"] == old:
            obj["parent"]["key"] = new

#
# Auto
#
def _fmt(value:float) -> str:
    return f"{value:.12g}"

def _has(case,table:str,key,classes:tuple) -> bool:
    return any(o["parent"]["table"] == table and o["parent"]["key"] == key and o["class"] in classes
        for o in case.objects)

def _series_buses(case) -> set:
    """Bus numbers whose Pd or Qd has a time series"""
    out = set()
    for ser in case.series:
        for col in ser.get("columns",[]):
            parts = col.split(".")
            if len(parts) == 3 and parts[0] == "bus" and parts[1] in ("Pd","Qd"):
                out.add(int(parts[2]))
    return out

def auto(case,table:str,cls:str) -> tuple[list[dict],list[str]]:
    """Add the objects of class `cls` under menu `table` that the case data
    gives and that are not there yet (`AUTO`); returns the objects added
    and notes on what was skipped. A load added this way takes its bus's
    demand, which is set to 0."""
    # pylint: disable=too-many-locals,too-many-branches,too-many-statements
    if (table,cls) not in AUTO:
        raise ObjectError(AUTO_NONE.get(cls,f"Auto adds no {cls} under {table}"))
    added,notes,skipped = [],[],0

    def add(parent,values):
        obj = check(case,{"class":cls,"name":new_name(case,cls),"parent":parent,"values":values})
        case.objects.append(obj)
        added.append(obj)

    if table == "bus":
        series = _series_buses(case)
        for n,bus in enumerate(case.tables["bus"]):
            number,pd,qd,gs,bs = bus[0],bus[2],bus[3],bus[4],bus[5]
            if cls == "load" and (pd or qd) and not _has(case,"bus",number,("load",)):
                if number in series:
                    skipped += 1
                    continue
                add({"table":"bus","key":number},{"P":f"{_fmt(pd)}{_fmt(qd) if qd < 0 else '+'+_fmt(qd)}j MVA",
                    "status":"ONLINE"})
                case.set_value("bus",n,"Pd",0)
                case.set_value("bus",n,"Qd",0)
            elif cls == "capacitor" and bs and not _has(case,"bus",number,("capacitor",)):
                add({"table":"bus","key":number},{"steps":"1","step_size":f"{_fmt(bs)} MVAr"})
                if gs:
                    skipped += 1
        if skipped and cls == "load":
            notes.append(f"{skipped} bus(es) with a Pd or Qd time series skipped")
        elif skipped:
            notes.append(f"{skipped} bus(es) also have a shunt conductance Gs, which no class adds")
    elif table == "gen":
        costs = case.tables["gencost"]
        for n,gen in enumerate(case.tables["gen"]):
            if _has(case,"gen",n,("powerplant","condenser")):
                continue
            pg,qg,qmax,qmin,vg,status,pmax,pmin = gen[1],gen[2],gen[3],gen[4],gen[5],gen[7],gen[8],gen[9]
            if cls == "powerplant" and pmax > 0:
                values = {"operating_capacity":f"{_fmt(pmax)} MW","Pg":f"{_fmt(pg)} MW",
                    "Qg":f"{_fmt(qg)} MW","status":"ONLINE" if status else "OFFLINE"}
                if n < len(costs):
                    model,startup,shutdown,_,text = costs[n]
                    coefficients = [float(x) for x in str(text).split(",") if x.strip()]
                    if model != 2 or len(coefficients) > 3:
                        skipped += 1
                        continue
                    coefficients = [0.0]*(3-len(coefficients)) + coefficients
                    values.update(scarcity_cost=f"{_fmt(coefficients[0])} $/MW^2/h",
                        variable_cost=f"{_fmt(coefficients[1])} $/MWh",
                        fixed_cost=f"{_fmt(coefficients[2])} $/h",
                        startup_cost=f"{_fmt(startup)} $",shutdown_cost=f"{_fmt(shutdown)} $")
                add({"table":"gen","key":n},values)
            elif cls == "condenser" and pmax == 0 and pmin == 0 and qmax > 0:
                if qmin >= 0:
                    skipped += 1
                    continue
                add({"table":"gen","key":n},{"rated_power":f"{_fmt(qmax)} MVAr",
                    "minimum_power":f"{_fmt(qmin)} MVAr","voltage_setpoint":f"{_fmt(vg)} pu",
                    "losses":f"{_fmt(max(-pg,0.0))} MW","status":"ONLINE" if status else "OFFLINE"})
        if skipped and cls == "powerplant":
            notes.append(f"{skipped} generator(s) with a piecewise linear or higher order gencost skipped "
                "(a powerplant posts a quadratic cost)")
        elif skipped:
            notes.append(f"{skipped} generator(s) with Qmin not below 0 skipped (a condenser's minimum is negative)")
    else:
        for n,br in enumerate(case.tables["branch"]):
            r,x,b,rate,ratio,angle,status = br[2],br[3],br[4],br[5],br[8],br[9],br[10]
            component = _has(case,"branch",n,("powerline","transformer"))
            transformer = (ratio not in (0,1)) or angle != 0
            state = "IN" if status else "OUT"
            if cls == "powerline" and not component and not transformer:
                add({"table":"branch","key":n},{"length":"1 mile",
                    "impedance":f"{_fmt(r)}{_fmt(x) if x < 0 else '+'+_fmt(x)}j Ohm/mile",
                    "susceptance":f"{_fmt(b)} S/mile","status":state})
            elif cls == "transformer" and not component and transformer:
                if r <= 0 and x == 0:
                    skipped += 1
                    continue
                add({"table":"branch","key":n},{"impedance":f"{_fmt(r)}{_fmt(x) if x < 0 else '+'+_fmt(x)}j Ohm",
                    "susceptance":f"{_fmt(b)} S","rated_power":f"{_fmt(rate)} MVA",
                    "tap_ratio":f"{_fmt(ratio or 1)} pu","phase_shift":f"{_fmt(angle)} deg","status":state})
            elif cls == "switch" and not status and not _has(case,"branch",n,("switch",)):
                add({"table":"branch","key":n},{"status":"OPEN"})
        if skipped:
            notes.append(f"{skipped} branch(es) with no impedance skipped (a transformer needs one)")
    return added,notes

#
# Solving
#
def load_demand(case) -> dict:
    """Demand (MW + j MVAr) of the loads that are on, by bus number: Z+I+P,
    times 1-response when CURTAILED, as the module's loads add it to their
    buses; values in units other than MVA are not counted"""
    out = {}
    for obj in case.objects or []:
        if obj["class"] != "load" or obj["parent"]["table"] != "bus":
            continue
        v = obj["values"]
        status = str(v.get("status","ONLINE")).upper()
        if status in ("OFFLINE","0"):
            continue
        total = 0j
        for key in ("Z","I","P"):
            total += _mva(v.get(key,"0"))
        if status in ("CURTAILED","2"):
            m = re.match(rf"^\s*({_NUMBER})",str(v.get("response","0")))
            total *= 1 - (float(m.group(1)) if m else 0.0)
        bus = obj["parent"]["key"]
        out[bus] = out.get(bus,0j) + total
    return out

def _mva(text:str) -> complex:
    m = _COMPLEX.match(str(text))
    if not m:
        return 0j
    unit = (m.group(4) or "").strip()
    if unit and unit != "MVA":
        return 0j
    a = float(m.group(1))
    if m.group(2) is None:
        return complex(a,0)
    b = float(m.group(2).replace(" ",""))
    if m.group(3) in "ij":
        return complex(a,b)
    return cmath.rect(a,b*cmath.pi/180 if m.group(3) == "d" else b)

#
# GLM
#
_QUOTE_TYPES = ("char","object")

def dump_glm(case,out):
    """Write the objects as GLM after the case's own objects"""
    if not case.objects:
        return
    types = {c:{p["name"]:p["type"] for p in schema()[c]["properties"]} for c in CLASSES}
    out.write("\n//\n// ancillary objects (Arras PyPower Objects tab)\n//\n")
    # composed powerlines after the powerlines they are composed into
    order,placed = [],set()
    pending = list(case.objects)
    while pending:
        ready = [o for o in pending if o["parent"]["table"] != "powerline" or o["parent"]["key"] in placed]
        if not ready:
            ready = pending
        for obj in ready:
            order.append(obj)
            placed.add(obj["name"])
        pending = [o for o in pending if o["name"] not in placed]
    for obj in order:
        out.write(f'object pypower.{obj["class"]}\n{{\n    name "{obj["name"]}";\n'
            f'    parent "{parent_name(case,obj["parent"])}";\n')
        for prop,text in obj["values"].items():
            kind = types[obj["class"]].get(prop,"char")
            if kind.startswith(_QUOTE_TYPES) and not (text.startswith('"') and text.endswith('"')):
                text = '"' + text.replace('"','\\"') + '"'
            out.write(f"    {prop} {text};\n")
        out.write("}\n")

def read_glm(found:list,names:dict) -> tuple[list[dict]|None,str|None]:
    """Resolve the ancillary objects read from GLM

    Arguments
    ---------
      - `found`: `(class, name, props, enclosing, nested)` for each object
        of an ancillary class, in file order: its name (`None` if unnamed),
        its properties (GLM text), the name of the object it is nested in
        (or `None`), and whether other objects are nested in it
      - `names`: GLM names of the case's objects: `bus` (name -> BUS_I),
        `gen` and `branch` (name -> row)

    Returns `(objects, None)`, or `(None, reason)` when they cannot all be
    edited (then they are kept as they are when the model is saved)
    """
    # pylint: disable=too-many-locals
    for cls,name,_,_,nested in found:
        if name is None and nested:
            return None,f"an unnamed {cls} has objects nested in it"
    taken = {name for _,name,_,_,_ in found if name}
    powerlines = {name for cls,name,_,_,_ in found if cls == "powerline" and name}
    objects = []
    for cls,name,props,enclosing,_ in found:
        if name is None:
            n = 1
            while f"{cls}_{n}" in taken:
                n += 1
            name = f"{cls}_{n}"
            taken.add(name)
        ref = props.get("parent")
        ref = ref.strip().strip('"') if ref else enclosing
        if ref is None:
            return None,f"{cls} '{name}' has no parent"
        parent = None
        for table in PARENTS[cls]:
            if table == "powerline" and ref in powerlines:
                parent = {"table":"powerline","key":ref}
            elif table in names and ref in names[table]:
                parent = {"table":table,"key":names[table][ref]}
            if parent:
                break
        if parent is None:
            return None,f"{cls} '{name}' parent '{ref}' is not a {' or '.join(PARENTS[cls])} of the case"
        values = {k:v.strip() for k,v in props.items() if k not in ("name","parent")}
        for key,text in list(values.items()):
            if len(text) >= 2 and text[0] == text[-1] == '"':
                values[key] = text[1:-1]
        objects.append({"class":cls,"name":name,"parent":parent,"values":values})
    return objects,None
