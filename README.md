[![Validation](https://github.com/arras-energy/arras-pypower/actions/workflows/validate.yaml/badge.svg)](https://github.com/arras-energy/arras-pypower/actions/workflows/validate.yaml)
[![Coverage](https://img.shields.io/endpoint?url=https%3A%2F%2Farras-energy.github.io%2Farras-pypower%2Fcoverage%2Fbadge.json)](https://arras-energy.github.io/arras-pypower/coverage/)
[![Documentation](https://github.com/arras-energy/arras-pypower/actions/workflows/deploy-pages.yml/badge.svg)](https://github.com/arras-energy/arras-pypower/actions/workflows/deploy-pages.yml)

# arras-pypower

The gridlabd `pypower` module for [Arras Energy](https://www.arras.energy/), implemented in Python for the [`arras`](https://github.com/arras-energy/arras) engine. Its objects describe a transmission or subtransmission network as PYPOWER case tables (buses, branches, generators, generator costs, DC lines), and users solve its power flow, its optimal power flow, or the optimal power flow and then the power flow (`pypower::qsts_solvers`), at each time step of an `arras` simulation whenever its inputs change. Loads, powerplants, powerlines, transformers, shunts, capacitors, condensers, relays, and switches reduce detailed models to those tables, each writing the case data in presync, before the solver runs, and reading the solution in postsync; weather and geodata objects feed them; and Python functions in a controllers module can control loads, powerplants, relays, and SCADA points. The package provides the classes `bus`, `branch`, `dcline`, `gen`, `gencost`, `geodata`, `load`, `powerplant`, `powerline`, `relay`, `scada`, `shunt`, `transformer`, and `weather`, and the `pypower::` globals, as gridlabd's `module/pypower` publishes them, and the classes `capacitor`, `condenser`, `dclinecost`, and `switch`, which gridlabd does not have. DC lines change the solution: the solver enables PYPOWER's `toggle_dcline()` extension, which gridlabd does not. It reproduces the recordings of gridlabd's autotests value for value (see `src/pypower/_validate/README.md`).

## Documentation

See https://arras-energy.github.io/arras-pypower for the classes, their properties and behavior, the controllers module, and the differences from gridlabd.

See https://arras-energy.github.io/arras for the `arras` engine, and https://docs.gridlabd.us/ for HiPAS GridLAB-D.

## Installation

`arras` installs this package itself the first time a model loads the module (`module pypower;`) and no installed package provides it: it finds this repository, `arras-energy/arras-pypower`, and installs it with `pip` into the running Python (see `arras.model.install_module()`). To install it ahead of time, for example on a computer without network access at run time:

```bash
pip install "arras-pypower @ git+https://github.com/arras-energy/arras-pypower"
```

The package needs Python 3.12 and `arras`, which `pip` installs from `arras-energy/arras` when it is not installed already; an installed `arras` is kept. The power flow solver is [`pypower8`](https://github.com/eudoxys/pypower8), MATPOWER 8.1 with the API of PYPOWER 5.1.16 (the version gridlabd pins), which `pip` installs from `eudoxys/pypower8` with numpy and scipy; PYPOWER itself cannot be installed beside this package, which takes PYPOWER's import name `pypower`.

## Example

A model loads the module as gridlabd does, with `module pypower;`. A two-bus network with a generator on the reference bus and a load on the other:

```python
>>> from arras import Model, Runner
>>> m = Model()
>>> m.read_glm("""
... clock { starttime "2020-01-01 00:00:00 UTC"; stoptime "2020-01-01 00:00:00 UTC"; }
... module pypower;
... object bus { name b1; type REF; baseKV 230 kV; object gen { name g1; Pmax 200 MW; Qmax 100 MVAr; Qmin -100 MVAr; }; }
... object bus { name b2; type PQ; baseKV 230 kV; Pd 50 MW; Qd 20 MVAr; }
... object branch { from b1; to b2; r 0.01; x 0.1; b 0.02; rateA 100 MVA; }
... """)
>>> Runner(model=m).returncode
0
>>> round(float(m.get_property("b2", "Vm")), 4), round(float(m.get_property("g1", "Pg")), 2)
(0.9741, 50.3)
```

The classes are registered in gridlabd's order, followed by the classes gridlabd does not have:

```python
>>> import pypower
>>> [oclass.name for oclass in pypower.classes()]
['bus', 'branch', 'dcline', 'gen', 'gencost', 'geodata', 'load', 'powerplant', 'powerline', 'relay', 'scada', 'shunt', 'transformer', 'weather', 'capacitor', 'condenser', 'dclinecost', 'switch']
```

The `powerflow` module of `arras` reads `pypower` objects too: a `substation` whose parent is a `pypower` `load` takes its voltage from the load and posts the distribution load to it.

## Model editor

`arras --edit` opens models that use `module pypower;` in Arras PyPower, the module's editor (`pypower.editor`): a browser editor of the bus, generator, branch, generator cost, DC line, and area tables and of the module's ancillary objects (loads, powerplants, lines, transformers, ..., by the bus, generator, or branch they attach to), with a network diagram, checks, and PYPOWER power flow and optimal power flow. It is [eudoxys/ppedit](https://github.com/eudoxys/ppedit) imported into this package; it also opens PYPOWER `.py` and `.json` cases and PSS/E `.raw` files, and starts new models from PYPOWER's built-in cases. Its page runs inside the Arras Energy page, which shows its tabs (*Network*, *Case*, *Objects*, *Multistep*) between *Project* and *Results*, its *Run PF ▾* and *Run OPF ▾* dropdowns in the top bar, and its results and issues on *Results* and *Issues* (`arras`'s `UIDESIGN.md`):

```bash
arras --edit -P ieee14    # the project's active model in Arras PyPower
python -m pypower.editor convert case14.py case14.glm
```

See the [`pypower.editor` documentation](https://arras-energy.github.io/arras-pypower/pypower/editor.html), and `src/pypower/editor/README.md` for what was changed from ppedit.

## Maintenance

```bash
python3.12 -m venv .venv && . .venv/bin/activate
pip install -e . pytest pytest-cov
pip install --no-deps "arras-assert @ git+https://github.com/arras-energy/arras-assert" \
    "arras-tape @ git+https://github.com/arras-energy/arras-tape"
pytest --cov                                            # tests, with coverage
python3 src/pypower/_validate/validate_reference.py    # values against the references
python3 .github/check_manifest.py                       # MANIFEST.md covers every file
python3 .github/datamodel.py                            # DATAMODEL.json and DATAMODEL.md from the classes
make docs                                               # documentation in docs/
```

The ported gridlabd autotests load the `assert` and `tape` modules, so the tests need `arras-assert` and `arras-tape`; `--no-deps` keeps the installed `arras`. To test with an `arras` working copy rather than its `main`, install it first (`pip install -e ../arras`); `pip` keeps it. See `src/pypower/_test/README.md` for what the tests check and `src/pypower/_validate/README.md` for the validation. The coverage report for `main` is published at https://arras-energy.github.io/arras-pypower/coverage/.

Contributors: see [CONTRIBUTING.md](CONTRIBUTING.md). The design and its decisions are in [DESIGN.md](DESIGN.md), a map of the files in [MANIFEST.md](MANIFEST.md), and the data dictionary of the classes in [DATAMODEL.json](DATAMODEL.json), with its Mermaid diagrams in [DATAMODEL.md](DATAMODEL.md).

## Source Code Repositories

See https://github.com/arras-energy for the project's repositories.
