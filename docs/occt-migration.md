# Move to cadder's OpenCASCADE backend (T3.42, D53)

Results of porting plotzker from PythonSCAD to `cadder.cad` on OpenCASCADE, 2026-12-12, against
cadder `worktree-cad-facade` (1d88bd8).

## Open before merging

1. **cadder's later commits break the tests** (§6). With cadder 1d88bd8 the whole suite passes on
   occt (342 passed, 3 skipped); with d3c62c2, 18 fail.
2. The seven FEM verdicts that d3c62c2 marks stale (both gantry brackets, X carriage, idler
   slider, Y motor mount, both Y idler mounts) have not been re-run.
3. `uv.lock` needs a `uv sync` once the new cadder is at `../cadder`.

The loom now starts flat (2026-12-12): its round start overlapped the right gantry end bracket by
0.51 mm³ (limit 0.5), which the 12-facet ball had hidden.

## 1. Geometry

All 17 STLs have the same bounding box as before (within 0.0001 mm) and one body; volumes agree
within 0.012 %, except `loom_anchor` (−0.11 %: its relief was 16-facet balls). All 843 assembly
instances match in volume and bounding box. All 27 STEP files read back with valid solids.

Print fit: no tolerance needs a test print because of this move. The occt STL facets small circles
as finely as before (within 0.002 mm across up to 10 mm, 0.017 mm at 22.4 mm). Real changes:

| Where | Before → now | Change |
|---|---|---|
| `loom_anchor` relief where the loom bends down (Ø8.2) | 16-gon → circle | up to 0.16 mm wider across |
| `x_carriage` top bosses (Ø7.5, outside) | 32-gon → circle | 0.03 mm larger across |

In STEP, circles are exact: up to 0.12 % of the diameter larger across than the old 64-gons.

Hulls still faceted: `y_motor_mount` webs and `loom_anchor` relief (curved), `x_carriage`
widening (all flat faces, so exact anyway).

## 2. Renders

The geometry matches from all seven views. The VTK renders are much darker than the PythonSCAD
app's and ignore transparency (bed panel, media).

## 3. Build time

| `machine` assembly, build + mesh | Time |
|---|---|
| PythonSCAD, before the port | 1.1 s |
| PythonSCAD, after (every round shape now 64 facets) | 3.2 s |
| occt | 26.7 s (loom anchor 10.6 s) |

The test suite went from 1 minute to 18.

## 4. FEM re-baseline (accepted 2026-12-12)

Not every change below is the backend's. Six of the old results (both gantry brackets, pen
holder body, pen slide, X carriage, PSU bracket) were already stale before the move (D51's
compression strength, newer cadder judging rules), and the X motor mount's old result files were
from the dropped pinned-head experiment.

| Part | Verdict | Governing criterion | Utilization | Why it changed |
|---|---|---|---|---|
| gantry_end_bracket_left | FAIL → FAIL | tower_seat_vertical, belt_peak | 1.47 → 1.48 | Same. Its strength 0.67 → 0.87 is a mixed-mesher corner peak (+49 % between meshes) |
| gantry_end_bracket_right | PASS → PASS | strength, belt_preload | 0.23 → 0.19 | D51 only |
| pen_holder_body | MARGINAL → INCONCLUSIVE | strength, pen_knock_x | 0.95 → 0.96 | Convergence of pen_knock_d 6.8 % (limit 5 %; was 4.3 %): mesh noise |
| pen_slide | PASS → PASS | strength, pen_knock_d → pen_knock_x | 0.21 → 0.29 | Concentration at the edge of a fixed support |
| x_carriage | PASS → PASS | strength, pen_knock_y | 0.54 → 0.44 | Mesher now fTetWild |
| psu_bracket | INCONCLUSIVE → INCONCLUSIVE | strength, abuse | 0.92 → 0.82 | Same support-edge convergence failure as before |
| x_motor_mount | INCONCLUSIVE → MARGINAL | strength, belt_preload | 0.65 → 0.58 | Old result was the dropped pinned-head model; gmsh now meshes it |
| idler_slider | MARGINAL → MARGINAL | strength, belt_preload | 0.56 → 0.53 | Mesh noise |
| y_motor_mount_left | MARGINAL → MARGINAL | strength, belt_preload | 0.81 → 0.74 | fTetWild on the non-watertight STL: re-check after the fix |
| y_idler_mount_left | PASS → PASS | strength, belt_preload | 0.45 → 0.52 | Coarser mesh near a support edge |
| y_idler_mount_right | MARGINAL → PASS | strength, belt_preload | 0.44 → 0.45 | A raw edge peak of 1.05 is gone |

The three tensioner assembly checks stay PASS, deflections within 0.005 mm of before.

## 5. cadder bugs and gaps

Reproductions run with `CADDER_BACKEND=occt`, against 1d88bd8. cadder 009dd73 addresses bugs
1–3; checked here: the Y motor mount STL is watertight with it (its hulls now stand 0.02 mm
proud of curved faces).

**Bug 1: `mesh()` is not watertight** after fusing a 3D hull with the solid it wraps; the ASCII
STL also writes 7 significant digits (`{:e}`), which merges close vertices (289 degenerate facets
on the Y motor mount at y ≈ 800).

```python
from cadder.cad import circle, cube, cylinder, hull, rotate_extrude, square

fillet = rotate_extrude(square([2, 2]).translate([5.99, 0]) - circle(r=2).translate([8, 2]))
boss = cylinder(d=12, h=9) | fillet.translate([0, 0, 5])
solid = boss | hull(boss, cube([3, 4, 30]).translate([-14, -2, 0]))
solid.mesh()  # 116 edges not shared by exactly two triangles
```

**Bug 2: fusing a 3D hull can silently drop the other operand** (invalid solid, no error).

```python
plate = cube([42.3, 5, 48.3]).translate([-21.15, 27.5, 0])
rib = hull(cube([3.8, 14, 3.1]).translate([17.35, 19.5, 0]), cube([3.8, 8, 0.01]).translate([17.35, 25.5, 48.29]))
(plate | rib).volume  # 2054: the rib alone; the plate's 10215 mm3 are gone
```

**Bug 3: a chain of cylinders with end spheres fuses wrong** (tangent faces; also raises
`BRepAlgoAPI_Fuse failed` on longer chains). The result is not checked.

```python
def capsule(a, b, d=8):
    ball = sphere(d=d)
    dx, dy, dz = (q - p for p, q in zip(a, b))
    length = math.dist(a, b)
    turn = math.degrees(math.atan2(dy, dx))
    rod = cylinder(d=d, h=length).rotate([0, math.degrees(math.acos(dz / length)), turn])
    return union(rod.translate(a), ball.translate(a), ball.translate(b))


arc = [(15 * math.sin(math.radians(15 * i)), 0, 15 * math.cos(math.radians(15 * i)) - 15) for i in range(5)]
path = [(-20, 0, 0), *arc]
union(*[capsule(a, b) for a, b in zip(path, path[1:]) if a != b]).volume  # 455; one capsule is 1273
```

The loom works around it with balls `EPS` proud of the rods.

Gaps:

- Booleans on faceted hulls are very slow: a union with the Y motor mount takes 9 s, and the
  original loom (hulls of balls) ran for over 13 minutes and 6 GB.
- Collision and connectivity checks have no helper that works pair by pair.
- On the PythonSCAD backend, `rotate_extrude` without `fn=` gets no default facet count.
- The VTK renderer drops alpha and is dark.

## 6. Regression in cadder d3c62c2

009dd73 checks every 3D boolean and raises `BooleanError` when it finds no valid result. It also
raises for operations that 1d88bd8 computes, where parts only touch: every connectivity and
collision test does that (17 failures, `intersection`), and the union of the whole `machine`
(1 failure).

```python
from cadder.cad import cylinder, cube
from cadder.geometry import teardrop_between

bore = teardrop_between(6, "z", -5, 5, (0, 0, 0), (1, 0, 0))
part = cube([12, 12, 8]).translate([-6, -6, -4]) - bore
(part & cylinder(d=6, h=20)).volume  # 1d88bd8: 0.0; d3c62c2: BooleanError
```
