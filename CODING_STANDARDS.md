# Coding standards

The plotter follows **cadder's coding standards**:
[`../cadder/CODING_STANDARDS.md`](../cadder/CODING_STANDARDS.md)
([on GitHub](https://github.com/shevron/cadder/blob/master/CODING_STANDARDS.md)): language and
style, code structure, types, comments, CAD conventions, 2D sketches and testing. This file adds
only what is specific to the plotter; on anything else, cadder's file wins. The project's goals,
design and working process are in [`README.md`](README.md).

## Layout of the `plotzker` package

- `params.py`: the shared parameters, as frozen dataclasses with one module-level instance each
  (`TOL`, `FRAME`, `BEAM`, `CARRIAGE`, `TOOL_PLATE`, `Y_DRIVE`, …), the derived values, and the
  design rules (`design_checks()`, run by `check_design()`).
- `hardware/`: purchased parts that only the plotter uses (its PSU, its pen); vendor parts any
  project could use belong in `cadder.hardware`.
- `parts/`: one printable part per module, registered in `parts.PARTS`.
- `assemblies/`: registered in `assemblies.ASSEMBLIES`; `machine` is the whole plotter.
- `freecad_assembly.py`: the FreeCAD assembly, derived from the `machine` model
  (`cadder.freecad.from_model`), with only what the model can't express.
- `layout.py`: the baseboard drilling layout (`BOARDS`, written by `cadder drilling`).
- `legacy/`: superseded hardware (D43). It may import the active code, never the reverse (a test
  checks it).
- Design choices are marked `DESIGN (Tn.m)` with the task from `STATUS.md`.

## Print tolerances measured on our prints

`params.TOL` is a `cadder.printing.Tolerances` with cadder's defaults and these values measured
on our PETG prints (0.4 mm nozzle):

- Nut slots come out ~0.1 mm narrower across and ~0.1 mm thicker than designed (`TOL.nut_slot`,
  `TOL.nut_thickness` allow for it).
- **No heat-set inserts** (D29): pressed-in hex nuts everywhere, in slots or hex shafts with a
  wall behind them that takes the load (`TOL.nut_wall`).

## Tests

`tests/` covers the plotter's parts, assemblies and specs (cadder's own tests stay in cadder).
`tests/test_code_rules.py` enforces the "no local name shadows a module-level name" rule.
