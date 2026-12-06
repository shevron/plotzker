# FEM checks of the plotter's printed parts

The method (writing a spec, running a check, reading a result, assembly checks, limits) is
cadder's: [`cadder/docs/fem.md`](../../cadder/docs/fem.md). This page holds what is the plotter's:
which parts need a check, where its data lives, and its own modeling choices. Current verdicts: `make fem-status`; open ones are
listed in `STATUS.md`. The
checks are done by the `cadder:fem-analyst` sub-agent (cadder's Claude Code plugin), which reads this file as the project's FEM notes (`PROJECT.notes`).

Commands: `cadder fem NAME... [--viz]` (`make fem NAMES="..."`), `cadder fem-status`
(`make fem-status`), `cadder part NAME [--json]`, `cadder fem-setup` (installs CalculiX once; `make develop` runs it).

## Which parts

| Part | Structural? | State |
|------|-------------|-------|
| `idler_slider` (X and both Y idlers), `y_idler_mount_left/right`, `x_motor_mount`, `y_motor_mount_left`, `gantry_end_bracket_left/right`, `x_carriage`, `pen_slide`, `pen_holder_body` | yes | defined, checked |
| `psu_bracket` | yes | defined, checked (STATUS.md T3.31) |
| `y_motor_mount_right` | exact mirror image | covered by the left part (`mirror_of`) |
| `x_endstop_mount`, `belt_clamp`, `loom_anchor`, `loom_rail`, `psu_hood` | no (the belt clamp's screws and nuts take the belt pull) | not structural |

## Where things are

- **Parts:** a printed part is a `PrintedPart` defined at the end of its module and registered in
  `src/plotzker/parts/__init__.py` (`PARTS`).
- **Loads** shared between parts: `src/plotzker/loads.py`.
- **Materials:** `src/plotzker/materials.toml`; **print profiles:** `src/plotzker/profiles/`
  (`plotzker.materials.DEFAULT_PRINT`: `default.toml` is PETG, 0.6 mm nozzle, 0.3 mm layers, 3
  perimeters, 20 % gyroid; stiffness and strength factors 0.6, `sustained_factor` 0.5). `fine.toml`
  (0.4 mm nozzle, 0.12 mm layers, 100 % infill) is for the belt clamp's ridges. `rigid.toml`
  (`RIGID_PRINT`: PETG, 0.6 mm nozzle, 5 perimeters, 40 % gyroid; factors 0.85 / 0.8) is for the
  mounts that carry the belt pull on thin plates (`x_motor_mount`, `y_motor_mount_*`,
  `y_idler_mount_*`): its 3 mm walls print their 5-6 mm plates solid. All
  assumptions until measured; calibrating against a loaded printed part is postponed.
  What the literature says about PETG in tension and compression and against print settings, and
  the estimates taken from it: [`petg-strength.md`](petg-strength.md).
- **Region check:** `tests/test_part_specs.py` checks each region touches its part.
- **Verdicts:** `fem/verdicts.toml` (committed); results in `fem/results/` (git-ignored).

## Modeling choices

- Mount feet clamped by screws (`foot_fem.clamped_foot`, D49): the foot rests on its base
  through a push-only support (`pushes=(0, 0, 1)`). The baseboard or bracket base pushes it up
  but can't hold it down. Each screw's head seat carries its preload (`loads.WOOD_SCREW_PRELOAD`,
  `loads.M5_PRELOAD`, *assumed*). The preload first squeezes the foot onto its base, then the
  seat stays put, because a steel screw is far stiffer than PETG. Friction is a zone round each
  screw (`regions.bond_zone`), held in the plane of the base. The report notes how much of the
  foot stays in contact; displacements count from the clamped part. The beam on a bracket's face
  plate is a support, not a load.
- The belt tensioner's parts build their spec from one description (`slider_fem`, `mount_fem` in
  `parts/floating_idler.py`) placed in each part's frame with a `Placement`.
- Abuse cases (pen knock, servo stall, motor jam) get a strength check only, no displacement
  limit.
- The brackets carry the force of a mount (and the motor's weight) on its footprint, but not its
  couple: the clamped joint takes that through bolt preload, and applied as forces it would pull
  on a surface that can only be pushed. The mounts' own checks include the couple.
- Motor mounts (`motor_fem.py`, STATUS.md D48): the NEMA17 is a rigid body bonded to the plate on
  its four M3 screws' clamped areas (`clamp_zone`: the pressure cone through the plate), so the
  plate can't bend or twist under the motor. The belt pull acts at the pulley, the weight at the
  motor's middle, the stall torque on the body. The limits are where the pulley goes (along the
  belt 0.3 mm, along the shaft 0.3 mm, vertical 0.1 mm) and how far the shaft tilts (0.5°).
  The motor's flange also bears on the plate around the screws, which the bonded rings leave
  out; while the screws' preload is far above the loads, the joint behaves as bonded.
- Gantry-level effects (shaft sag, extrusion bending) are hand calculations, not meshed.

## Assembly checks

The belt tensioner showed why they are needed (STATUS.md T3.21): the belt pulled the idler axle
~14 mm above the tension screw, so a couple twisted the slider in its dovetail; it tilted by the
clearance while the mount bent. The floating idlers (T3.22) have no play, but their slider and
mount deflections still add up.

`ASSEMBLY_CHECKS` (`src/plotzker/assembly_checks.py`) lists them. cadder's `AssemblyTerm` also
takes a rigid term (`rigid_mm`) for play that the FEM cannot see; none is in use now.

```
cadder fem idler_slider y_idler_mount_left   # also runs y_idler_tensioner_left
cadder fem x_idler_tensioner                        # from the recorded member results
```
