# Package

- [x] Move the `pypower` package from `arras` to its own distribution (see `DESIGN.md` group 1, arras-energy/arras#95)
- [x] Validation against the published case solutions and gridlabd's recordings (see `src/pypower/_validate/`)
- [x] Create the `approved` and `priority: *` labels
- [x] Data dictionary `DATAMODEL.json` and its Mermaid diagrams `DATAMODEL.md`, maintained by `.github/datamodel.py` (decision 1.9, #4)
- [ ] Confirm GitHub Pages uses the source "GitHub Actions" (Settings → Pages), so the Documentation workflow can deploy
- [ ] Make the repository public, as the other module repositories are: `arras` CI and `arras.model.install_module()` install it anonymously with `pip install git+https://...`
- [ ] First release (`YEAR.MONTH.0`), after arras-energy/arras#95 is on `arras` `main`

# Model editor

- [x] Arras PyPower, the module's editor for `arras --edit`, imported from eudoxys/ppedit (decision 1.8, #2)
- [ ] Bring in later eudoxys/ppedit changes (`src/pypower/editor/README.md` records the commit imported)
- [x] Keep the other objects of a GLM model when saving (`arras` decision 16.13, `case.save_glm()`)

# Module

- [x] Classes `bus`, `branch`, `dcline`, `gen`, `gencost`, `geodata`, `load`, `powerplant`, `powerline`, `relay`, `scada`, `shunt`, `transformer`, `weather`, the module solvers, and the `pypower::` globals (decision 11.1)
- [x] Every gridlabd pypower autotest ported (decision 11.10)
- [x] Classes `capacitor`, `condenser`, `dclinecost`, `switch`; the model objects update the case data in precommit, presync, postsync, and commit; DC lines solved with `toggle_dcline()` (decisions 1.12 to 1.14, #19)
- [ ] Autotests for the classes of decision 1.12, with recordings, once a reference exists to compare them with
- [x] Move module initialization to `preinit` once `arras` has `preinit` and `postinit` module events (decision 11.3, arras-energy/arras#57, #1; `_module.solver_preinit()`)
- [ ] Find why the `case14`, `case57`, and `case118` solutions differ from the published case voltages (`src/pypower/_validate/README.md`)
- [ ] Run the autotests with fewer changes, if `arras` reads IANA abbreviations, converts global units, and supports `#if` macros (`arras` open questions 2 and 8, arras-energy/arras#41)
