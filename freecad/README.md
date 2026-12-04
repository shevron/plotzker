# FreeCAD assembly

`make freecad` (`python -m plotzker freecad`) builds `PenPlotter.FCStd`, a FreeCAD 1.x Assembly
of the machine at mid-travel, pen up. It is derived from the machine's assembly model
(`assemblies/machine.py`) by cadder (`cadder.freecad.from_model.from_assembly`); the plotter's
`src/plotzker/freecad_assembly.py` only adds what the model doesn't say: the reference pose,
which parts to see through (baseboard, bed panel) and notes for the manifest. How that works,
the manifest and the general limitations: [`cadder/docs/freecad.md`](../../cadder/docs/freecad.md).

- Export: every part of the model is a component, labeled by its path
  (`carriage/wheel_top_0`), placed where the model puts it; equal parts share one STL → 271
  components from 63 STLs in `PenPlotter/stl/` plus `PenPlotter/manifest.json`.
- Build: grounds the baseboard, fixes every component to its rigid body's root and adds the
  joints below (about 5 s).

`python -m plotzker freecad --export-only` stops after the export (no FreeCAD needed).

Open `PenPlotter.FCStd` in FreeCAD and drag parts in the Assembly workbench.

## Joints

They are the model's moving connections; the rest of the model's connections make the rigid
bodies (15: the base, the gantry, the carriage with the pen holder, the pen slide, and each
pulley, idler, wheel and the servo horn).

| Motion | Joint |
|---|---|
| Baseboard | Grounded |
| Everything held together | Fixed, to its body's root part |
| Gantry along Y | Slider, left shaft ↔ left front SCS10UU block (limits ±272.4 mm); the right shaft is only checked in the model, so no loop |
| X carriage along X | Slider, beam ↔ carriage (limits ±213 mm) |
| Pen lift | Slider, rod ↔ pen slide (limits 0 to −7 mm) |
| Y and X pulleys, Y and X idlers, 4 V-wheels, servo horn | Revolute |

The Y shafts are pushed into their SK10s by sliders without limits in the model: those set a
position and stay fixed.

## Limitations

Besides cadder's (meshes only, limits not enforced by a scripted `solve()`; not checked in the
GUI):

- The belts do not couple the motion: the horn is not linked to the pen slide, V-wheels do not
  roll with the carriage. The upper Y belt runs and the Y loom are drawn at the reference pose:
  they move with their body but don't change length.
