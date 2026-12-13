"""Tests of Arras PyPower as the `pypower` module's editor for `arras --edit`
(`pypower.editor.EDITOR`, the `arras.editors` entry point `pypower`; fast, no network)"""

import os
import sys
import json
import subprocess

from arras.editor import Editor, EditorError, editors, editors_for, get_editor

import pypower.editor
from pypower.editor import EDITOR, PypowerEditor

DATA = os.path.join(os.path.dirname(__file__),"data")

def test_entry_point():
    """The installed distribution registers EDITOR for module pypower"""
    editor = get_editor("pypower")
    assert isinstance(editor,PypowerEditor) and isinstance(editor,Editor)
    assert editor.module == "pypower" and editor.title == "Arras PyPower"
    assert "pypower" in editors()

def test_entry_point_is_light():
    """Loading the entry point does not import the editor's server (arras decision 16.6)"""
    code = ("import sys; from arras.editor import get_editor; get_editor('pypower'); "
        "print(sorted(m for m in sys.modules if m.startswith('pypower.editor') or m == 'flask'))")
    out = subprocess.run([sys.executable,"-c",code],capture_output=True,text=True,check=True).stdout
    assert json.loads(out.replace("'",'"')) == ["pypower.editor"]

def test_command():
    cmd = EDITOR.command("/tmp/case.glm","127.0.0.1",8123,"tok")
    assert cmd == [sys.executable,"-m","pypower.editor","serve","/tmp/case.glm",
        "--host","127.0.0.1","-p","8123","--token=tok"]
    assert EDITOR.url("localhost",8123,"tok") == "http://localhost:8123/?token=tok"

def test_command_token_dash(tmp_path,capsys):
    """A token that starts with '-' is parsed as the token (secrets.token_urlsafe()
    makes one about once in 64); `check` in place of `serve` starts no server"""
    from pypower.editor import cli # pylint: disable=import-outside-toplevel
    args = EDITOR.command(str(tmp_path/"none.glm"),"127.0.0.1",8123,"-abc_DEF")[3:]
    assert args[0] == "serve" and args[-1] == "--token=-abc_DEF"
    cli.main(["check"]+args[1:]) # argparse exits (SystemExit 2) when it reads the token as an option
    assert "expected one argument" not in capsys.readouterr().err

def test_embeds():
    """The page runs inside the Arras Energy page (arras decision 16.16)"""
    assert EDITOR.embeds is True and EDITOR.to_dict()["embeds"] is True
    assert EDITOR.embed_url("localhost",8123,"tok","http://localhost:8070") \
        == "http://localhost:8123/?token=tok&embed=http%3A%2F%2Flocalhost%3A8070"

def test_editors_for(tmp_path):
    """GLM models that use module pypower, PYPOWER cases, PSS/E files; not gridlabd JSON"""
    glm = os.path.join(DATA,"case3.glm")
    assert [x.module for x in editors_for(glm)] == ["pypower"]
    other = tmp_path / "other.glm"
    other.write_text("module tape;\n",encoding="utf-8")
    assert editors_for(str(other)) == []
    gridlabd = tmp_path / "model.json"
    gridlabd.write_text(json.dumps({"modules":{"pypower":{}}}),encoding="utf-8")
    assert editors_for(str(gridlabd)) == [] and not EDITOR.opens(str(gridlabd))
    case = tmp_path / "case.json"
    case.write_text(json.dumps({"baseMVA":100}),encoding="utf-8")
    assert [x.module for x in editors_for(str(case))] == ["pypower"]
    assert not EDITOR.opens(str(tmp_path / "missing.json"))
    assert [x.module for x in editors_for(str(tmp_path / "x.raw"))] == ["pypower"]

def test_templates_new_model(tmp_path):
    names = EDITOR.templates()
    assert names[:3] == ["case4gs","case6ww","case9"] and "case118" in names and "caseformat" not in names
    for fmt in EDITOR.new_formats:
        path = str(tmp_path / f"c9.{fmt}")
        EDITOR.new_model(path,"case9")
        assert pypower.editor.Case.load(path).size()["bus"] == 9
    EDITOR.new_model(str(tmp_path / "empty.glm"))
    assert pypower.editor.Case.load(str(tmp_path / "empty.glm")).size()["bus"] == 0
    try:
        EDITOR.new_model(str(tmp_path / "x.glm"),"nope")
        assert False,"unknown template accepted"
    except EditorError as err:
        assert "not a pypower built-in case" in str(err)
    assert EDITOR.to_dict()["new_formats"] == ["glm","py","json"]

def test_lazy_attributes():
    assert pypower.editor.Case.__name__ == "Case"
    assert callable(pypower.editor.create_app) and callable(pypower.editor.main)
    try:
        pypower.editor.nothing # pylint: disable=pointless-statement
        assert False
    except AttributeError:
        pass

def test_module_main(tmp_path):
    """`python -m pypower.editor convert` runs the editor's command line
    (and warns about the clock, which the editor does not edit)"""
    out = str(tmp_path / "case3.py")
    src = tmp_path / "case3.glm"
    with open(os.path.join(DATA,"case3.glm"),encoding="utf-8") as fh:
        src.write_text('clock { timezone "UTC"; }\n' + fh.read(),encoding="utf-8")
    result = subprocess.run([sys.executable,"-m","pypower.editor","convert",str(src),out],
        capture_output=True,text=True,check=False)
    assert result.returncode == 0 and os.path.exists(out)
    assert "WARNING [Arras PyPower]" in result.stderr

def test_page_server_lists_editor(tmp_path):
    """The Arras Energy page offers Arras PyPower for a model that uses module pypower"""
    from arras.editor.server import create_app # pylint: disable=import-outside-toplevel
    app = create_app(str(tmp_path / "root"))
    client = app.test_client()
    headers = {"X-Arras":"1"}
    assert client.get("/api/meta").get_json()["editors"][0]["title"] == "Arras PyPower"
    client.post("/api/projects/new",json={"name":"p"},headers=headers)
    res = client.post("/api/projects/p/models/new",json={"file":"c14.glm","editor":"pypower","template":"case14"},
        headers=headers)
    item = res.get_json()["folders"]["models"][0]
    assert item["modules"] == ["pypower"] and item["editors"] == ["pypower"] and item["missing"] == []
    res = client.post("/api/editor/open",json={"project":"p","file":"c14.glm","module":"pypower",
        "parent":"http://localhost:8070"},headers=headers)
    try:
        assert res.status_code == 200,res.get_json()
        assert res.get_json()["embeds"] is True
        url = res.get_json()["embed_url"]
        assert "?token=" in url and "&embed=" in url
        import urllib.request, http.cookiejar # pylint: disable=import-outside-toplevel,multiple-imports
        browser = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        with browser.open(url,timeout=10) as page: # the token in the URL sets the session cookie
            assert b"Arras PyPower" in page.read() and "embed=" in page.geturl() # the redirect keeps embed
        with browser.open(url.split("?")[0]+"api/state",timeout=10) as state:
            assert len(json.load(state)["case"]["tables"]["bus"]) == 14
    finally:
        app.config["SERVERS"].stop_all()

def test_glm_output_loads_in_arras(tmp_path):
    """The GLM the editor writes is read by arras with the pypower classes (units, classes)"""
    from arras.model import Model # pylint: disable=import-outside-toplevel
    for name in ["case9","case30",os.path.join(DATA,"case9_dcline.py")]:
        case = pypower.editor.Case.load(name) if name.endswith(".py") else pypower.editor.Case.builtin(name)
        path = str(tmp_path/"out.glm")
        case.save(path)
        model = Model(path)
        assert len([o for o in model.objects.values() if o.oclass.name == "bus"]) == case.size()["bus"]

def test_owns():
    from pypower.editor.case import GLM_OWNS, GLM_OWNS_OBJECTS # pylint: disable=import-outside-toplevel
    assert EDITOR.owns == GLM_OWNS + GLM_OWNS_OBJECTS
