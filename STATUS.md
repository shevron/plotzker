# Project status

The state of the ongoing development: where we are, what is next, open questions,
detailed decisions, inventory, key numbers, as-built design notes and ideas. Goals,
requirements, the high-level design and the coding standards are in
[`README.md`](README.md); references like "README §3.2" point there.

> **Status** (2026-12-05; screwed-down feet rest on a push-only base with preloaded screws, D49; motor mounts re-checked with the motor as a rigid body, D48): the **X axis is built and works** on the bench (Creality V4.2.2,
> D41): all printed X parts are tested, it homes and travels (T2.7). The pen servo runs from the
> board's 5 V (T2.4). The rest of the mechanical
> CAD for v1 is designed; open are the X cable (T3.8), the PSU hood (now with a flanged XT60E-F, ready to reprint) and brackets (T3.31) and a
> controller mount for the new board (T3.32). The Y drive parts and the pen holder are not yet
> test-printed and checked.
>
> The gantry (without the tool head) and both Y drives are assembled (2026-12-16).
>
> **Next:** bring up X and Y together on the board, with
> [`docs/xy-bringup.md`](docs/xy-bringup.md) (T2.2, T2.3, T2.5). The X cable mock-up (T3.8) and the baseboard (T4.1) can go on
> in parallel.

**Contents:** 1 Work plan · 2 Open questions · 3 Decision log · 4 Inventory ·
5 Key numbers · 6 As-built design notes · 7 Ideas and future possibilities

---

## 1. Work plan

### Build phases

| Phase | Name | Output | Status |
|-------|------|--------|--------|
| 0 | Inventory & requirements | README §2, §4 | ✅ Done |
| 1 | Architecture decisions | README §3, §4 | ✅ Done |
| 2 | **Electronics bench bring-up** | Marlin configured and flashed; pin map verified; motors, endstops and servo working on the bench | 🔧 X axis and servo done |
| 3 | **Mechanical CAD (Python)** | Parametric model: gantry, carriage, mounts, v1 pen holder, baseboard layout | 🔧 In progress |
| 4 | Print & assemble | Baseboard, Y axis, gantry, X axis, wiring | X parts printed |
| 5 | Integration & calibration | Homing, squaring, steps/mm, soft limits, bed leveling | — |
| 6 | First plots & pen-lift experiments | Test patterns from hand-written/scripted G-code; pen-lift mechanism chosen (Q6) | — |
| 7 | Software toolchain | SVG/PDF → G-code workflow (Q10) | Deferred |
| 8 | Enhancements | Automatic pen change, other tools, TFT35 standalone use | — |

Phases 2 and 3 are independent and can run in parallel.

Tasks are marked ✅ done or ⬜ open. Tasks are sized for one working session each; what to do when one is finished is in README
§7.1. Finished tasks are kept as one line; their details are in git history, the decision log
(§3) and the as-built notes (§6).

### Phase 2 — Electronics bench bring-up (see `docs/controller.md`)

- ✅ **T2.1 Read the hardware facts** (2026-11-27): PSU, MCU, driver markings, servo model and the
  drivers' factory Vref, in [`docs/controller.md`](docs/controller.md).
- ⬜ **T2.2 Configure Marlin.** The X-axis settings are done (`firmware/apply_config.py`,
  [`firmware/README.md`](firmware/README.md)). Dual Y (Y2 on the E driver, its endstop on Z−)
  compiles (2026-12-16), not flashed yet. Left: SD card support. With SD working, repeat the servo stall **without USB** from an SD file, and run the
  servo test's `motor` step ([`docs/servo-bringup.md`](docs/servo-bringup.md) §5). *Done when:* the full configuration compiles (`STM32F103RE_creality`).
- ⬜ **T2.3 Flash and verify the pin map.** Flashing and the X driver and endstop are verified.
  Left: Y and Y2 (the E driver drives Y2) and the Y endstops, with the guide
  [`docs/xy-bringup.md`](docs/xy-bringup.md) and `firmware/xy_test.py` (ready, 2026-12-16).
  *Done when:* the pin map in `docs/controller.md` is marked verified, or corrected.
- ✅ **T2.4 Servo and 5 V test** (2026-11-27): the servo's signal is on the `BL_T` pin labeled `IN`;
  S90 / S83 / S97 = horizontal / pen up / pen down; no reset in six stalls (5 V: 4.97 idle, 4.6
  lowest), so **no separate 5 V supply**. Guide: [`docs/servo-bringup.md`](docs/servo-bringup.md);
  results: [`docs/controller.md`](docs/controller.md). The stall without USB and with the X axis
  moving are not checked (T2.2).
- ⬜ **T2.5 Driver current (Vref).** X is set (0.88 V). Y and Y2 must match: Y reads 0.88 V as
  delivered, E (Y2) 1.1 V. Left: turn E (`RP4`) down to Y's value and check both.
- ⬜ **T2.6 (Optional) TFT35-E3.** Make an adapter from the board's LCD connector (UART3) and
  connect the TFT in touch mode.
- ✅ **T2.7 X-axis bench bring-up** (2026-11-26): the carriage homes (ten homings within
  0.1 mm) and travels to X = 410. Guide: [`docs/x-axis-bringup.md`](docs/x-axis-bringup.md);
  results: [`docs/controller.md`](docs/controller.md).

### Phase 3 — Mechanical CAD (Python on cadder; conventions in CODING_STANDARDS.md, workflow in README §6)

Done:

- ✅ **T3.1** CAD scaffold: `params.py`, vendor hardware models, design checks.
- ✅ **T3.2** Gantry end brackets. Print-tested.
- ✅ **T3.3** X carriage. Print-tested (the tool-plate hook fit is checked with T3.6).
- ✅ **T3.4** X motor mount, X idler and X endstop. Print-tested.
- ✅ **T3.5** Y motor mounts, Y idlers, belt tensioners and Y endstops (print test open, see
  below).
- ✅ **T3.6** v1 pen holder (D37; print test open, see below).
- ✅ **T3.7** Full assembly, ZRIB mount and 1:1 baseboard drilling layout (D30, D31).
- ✅ **T3.9** CAD migrated from OpenSCAD to PythonSCAD (D22).
- ✅ **T3.10** Handles and `align()` rolled out to the assemblies (D28).
- ✅ **T3.11–T3.14** Fixes after the first X prints: motor mount bolt heads counterbored,
  hex-profile nut slots, one slot per belt clamp nut, endstop solder relief and a shorter
  trigger screw. Tested on X.
- ✅ **T3.15–T3.17** Dovetail belt tensioners: superseded by the floating idlers (D42).
- ✅ **T3.18** FEM check tooling and the `fem-analyst` sub-agent ([`docs/fem.md`](docs/fem.md)).
- ✅ **T3.19** Shelf under the left bracket's idler side (D35).
- ✅ **T3.20** Design diff tool (`python -m plotzker diff`).
- ✅ **T3.21** Tensioner tilt under belt load: found by an assembly FEM check, fixed by T3.22
  and T3.23.
- ✅ **T3.22** Floating X idler on a tower in the left bracket (D42). Tested.
- ✅ **T3.23** Floating Y idlers (D42; print test open, see below).
- ✅ **T3.24** CAD split into `cadder` and `plotzker` (D36; revert point `pre-cadder-split`).
- ✅ **T3.25** Nut pocket tolerances retuned on prints; prototype parts removed.
- ✅ **T3.26** One `idler_slider` for all three idlers. Print-tested.
- ✅ **T3.27** CPSK sketch format: draft spec and reader (cadder's `docs/cpsk/`). Follow-ups: a
  command-line tool and the spec's open issues (Appendix A). Using `.cpsk` files as plotter CAD
  sources is not decided (it would change D23/D24 and README §7.1).
- ✅ **T3.28** CPSK FreeCAD addon. Follow-ups: Addon Manager release, ellipses and B-splines.
- ✅ **T3.29** Photo measurement tried; use the caliper (D39).
- ✅ **T3.30** Endstop board length corrected (20.3 mm); blank renders fixed.

Open:

- ⬜ **Y drive test print** (follow-ups of T3.5, T3.14, T3.23, T3.30). Print the current Y
  motor mounts, Y idler mounts and two `idler_slider`s, and check:
  - the SK10 sits in the pocket corner; measure the SK10 bore offset from the base edges (it
    limits belt parallelism);
  - belt tension range and the floating idlers on both ends;
  - Y endstops: trip point (set by the trigger screw length), where the switch clicks
    (*assumed* at 75 % of the lever travel), plug fit;
  - the mounts' feet and wood-screw positions on the baseboard.
- ⬜ **Pen holder test print** (follow-ups of T3.3, T3.6). Print `pen_holder_body` and
  `pen_slide` (STLs from 2026-12-02 or later: earlier ones were mirror images), and check: hook-groove fit on the carriage; sleeve fit (ream to 6.2 mm) and
  friction; key groove; the horn's M2 pin (use M2×5, head on the servo side: it reaches 3.5
  behind the arm, the CAD has 3.0); the horn's raised center passes the lug (0.3 beside it, 0.2
  in front; its Ø7 is *assumed*); the horn screw (head height not measured) goes in and clears;
  servo pilot holes (Ø1.6, *assumed*); slide mass and pen pressure (20–80 g; the slide has
  no weight pocket yet); slide-to-pen stiffness. If the sleeves stick, use LM6UU bearings or
  brass-tube bushings. Then: servo cable route to the carriage connector window, and the limit
  angles and `M280` values (±23° about horizontal; bench values S83 / S97, T2.4).
- ⬜ **Open FEM verdicts** (`make fem-status`). The user will re-analyze these; some parts
  still need testing and changes. None is accepted:
  - `gantry_end_bracket_left` FAIL (the tower seat's vertical movement at belt peak, over its
    0.1 mm limit); the printed part works in the X-axis tests;
  - the screwed-down mounts, re-checked 2026-12-05 with the motor as a rigid body (D48) and the
    foot on a push-only base held by preloaded screws (D49; 150 N per wood screw, 300 N per M5,
    *assumed*). The pulley limits pass (at most 64 % along the belt, shaft tilt ≤ 0.19° of
    0.5°). What is left:
    - all three print on the `rigid` profile since 2026-12-06 (D50), which alone scales the
      strength numbers by 0.75 and the movements by about 0.7;
    - `x_motor_mount` INCONCLUSIVE (2026-12-07), only because convergence misses
      (5.9 / 5.7 % against 5 %; the 1.3 mm diagnostic converges at 2.6 %): strength 69 %
      sustained / 52 % peak on the official mesh, all axial; pulley at most 19 % along the belt,
      tilt 0.08° of 0.5°. It was 137 % / 106 %. Real figures: the plate root's middle 25–35 %,
      the R2.5 root fillet behind the -x M5 52 % (59 % at its foot on the diagnostic, still
      climbing a little: the fillet starts 0.5 mm from the head seat's edge), behind the +x
      seat 40–50 %; the 69 % and the diagnostic's 94 % are singular points at the rim of the
      +x M5 head seat, which the model holds rigid (+38 % with refinement). Pinned heads (T3.41)
      don't remove them: the rigid ring's edge is a punch edge either way (101 %, +47 %). All meshes came from cadder's fTetWild fallback: gmsh still failed, even after
      cadder#1. The interlayer strength may be ~1.6× lower than assumed
      (`docs/petg-strength.md`), which would bring the real 59 % to ~95 %: a measured value
      would settle it. Changed (T3.4, D52): the front M5s are DIN 7984
      low-head on the foot's flat top (no counterbore: its rim 0.65 mm from the plate notched
      the root); the plate is 6 mm and 3 mm behind the heads (the motor moves back 3.25 mm, the
      pulley out along the shaft); an R2.5 fillet along its front root (2026-12-07, was a 45° chamfer at 64–70 %), running into a
      full-height flange at each end (-x outboard, clear of the loom; +x clear of the motor's
      M3 heads); a 5 mm rib under the pulley. Tried and dropped: ribs alone (114 %), printing
      on the motor face (crushing under the heads), a chamfer cut back round the heads (a
      notch, 160 %), a short end gusset (its toe, 154 %). **Head bearing by hand**: 300 N
      preload on 33.8 mm² (Ø8.5 head on a Ø5.4 hole) is 8.9 MPa; with the whole belt tipping
      load added to the -x bolt (an upper bound) 10.6 MPa sustained, 12.0 peak. The head bears
      on the hole's perimeters (5 × 0.6 mm: a solid ring Ø11.4, wider than the head) and the
      top solid layers. Against 48 MPa (D51) × 0.8 (profile) × 0.5 (sustained) = 19.2 MPa it
      is 46–55 %, peak 31 %; with the FEM's SF 3 it would be 139–166 % / 94 %. **Accepted
      (user, 2026-12-06) without SF 3**: the head bears on confined, solid perimeters, and an
      overload would only creep the seat and lose some preload, not crack the part. So check
      the two front M5s and retighten them after the first week of use (bring-up step 5). No
      washer fits (the motor's M3 heads). Follow-ups: the carriage at full travel (skeleton
      `moving_parts(…, 1.0)`) touches the foot's front +x corner (18 mm³; the foot is
      unchanged, so this predates T3.4's change); `gantry_end_bracket_right`'s motor footprint
      grew with the foot (to y 47.75), so its re-check should use this geometry. The printed
      part (the old design) works in the X-axis tests;
    - `y_motor_mount_left` MARGINAL (2026-12-07), 81 % preload / 68 % peak, pulley along the
      belt 20 %; MARGINAL only from the raw peak at a seat edge (1.60, the wood-screw boss's
      counterbore rim), the governing values are in the PASS band. The FEM's near size is 1.5
      mm (`MESH_SIZE`): on the default 2 mm the convergence check failed (5.5 %); now 4.2 %. It
      went 620 % → 170 % → 108 % → 100 % → 75 % → 81 % (the last at D51's compression
      strength, so the two don't compare). First, each gusset runs into its screw boss through
      a web: the hull of the boss and the gusset's last 8 mm, cut back on a 45° cone above the
      screw head, replacing a sharp crevice. Second, each gusset's top turns up into the plate
      on a 20 mm arc (`gusset_runout_radius`), ending 1 mm off the plate. Third, the rear wood
      screw sits 3.5 mm off the plate's outboard face (`rear_screw_plate_gap`, room for the
      lower motor screw's head) and 8 mm in from the rear edge (`rear_screw_inset`): the
      plate's heel no longer lifts and the pulley moves half as much. Then the rigid profile.
      Last, both bosses run into the foot on an R2 fillet (`BOSS_FILLET`, in place of a 1.5 mm
      chamfer whose foot was a singularity, 135 % at 1.3 mm): the peak there now stays put on
      finer meshes. It governs as tension across the layers in the plate's lower rear corner
      (-17.5, 841.8, 12.5), 5 mm from the lower rear M3 seat (+1.8 MPa against 8 sustained, plus
      1.2 MPa shear), from the belt bending the plate. The fillet meshes only through cadder's
      needle-collapse fallback (cadder#1). Open: a fillet or a thicker root near that M3 would
      add margin; a measured belt preload would firm up the number;
    - `y_idler_mount_left` PASS / `_right` MARGINAL (2026-12-07; was FAIL: the tower tipped as
      the foot peeled off, its front screw 27 mm beside the tower). The front wood screw now
      sits in a 9 mm block right in front of the tower plate, under the tension screw, with an
      R4 fillet into the plate's front face; the old front boss (and its corner singularity) is
      gone, and the foot's bearing covers the whole underside (it missed the pad under the
      inboard wall). Tower seat vertical 0.016 mm (16 %), all displacements ≤ 16 %; strength 45 %
      L / 44 % R (belt preload, interlayer tension on the fillet beside the bore over the screw
      head), 37 % / 36 % at belt peak. It converges (1.5 mm diagnostic: 0.61 → 0.68, +12 %),
      where the 4 mm 45° chamfer it replaces (55 % / 54 %) rose 0.63 → 1.25 at its edge, a
      singularity; the fillet meshes since cadder's fix of tangent-fillet meshing (issue #1).
      The right mount is MARGINAL only by cadder's rule on raw peaks at a patch edge (1.05 at
      the front screw's head seat, modeled fixed after the preload); the stress there is about
      1.1–1.4 MPa against 8 MPa sustained. Moving the screw forward to clear it has no room
      (the block starts 0.7 mm from the board's front edge). The front screw is 7 mm from the
      board's edge (plywood, accepted). The tensioner assembly checks pass (at most 20 %);
    - all of them scale with the assumed 80 N belt preload (2 × 40 N): to be measured;
  - `pen_holder_body` MARGINAL (2026-11-27, after the horn fix: sideways knock 0.95 and
    back knock 0.90 of the limit at the lower rod seat, as before; servo stall passes, 0.80,
    was 0.76), not yet printed and tested.
  `idler_slider` MARGINAL is accepted after its print test; `psu_bracket` is under T3.31.
  The other structural parts show STALE since cadder 7ccdc14 (wood and Poisson ratio fixes),
  which changed every spec hash; they need re-running.
  `belt_clamp` is not structural (D46). *Done when:* each verdict is accepted or the part is
  changed.
- ⬜ **T3.8 Cable management** (D32: loose loom on printed rails). Moving cables: X motor and X
  endstop (move in Y), pen servo (moves in X and Y). The Y motors and endstops are static.
  - ⬜ **Loom spec** (the user builds it to this; values *assumed* until it exists). Gantry
    loom: 10 conductors (X motor 4 at 24 AWG or thicker, ~1.5 A; X endstop 3; pen servo 3; the
    last two may be 26–28 AWG). Finished outer diameter **≤ 8 mm**, flexible wire, bend radius
    **≤ 16 mm**. About **1.1 m** from the controller to the gantry anchor (cut at build); about
    **0.5 m** from the carriage to the beam end (servo and endstop only, 15 cm spare). Keep each
    device's plug at the device end and use one inline connector at the gantry anchor, so the
    gantry can be taken off.
  - ✅ Y loom modeled (`params.LOOM`, `parts/loom_anchor.py` ×1, `parts/loom_rail.py` ×6,
    `assemblies/loom.py`): anchor on the right bracket, loom drops to the baseboard, folds in a
    U beside the right Y belt and goes through a Ø12 hole at (690, 150). Rails are laid out by
    tape. The run to the controller changes with T3.32.
  - ⬜ **X cable mock-up** (D33, user, before any CAD): a ribbon festoon in the beam's two rear
    T-slots; the fixed run lies in the lower slot, a free U (R ~10) outside the face returns it
    in the upper slot to a printed shoe on the carriage's rear block. Ribbon: flat,
    silicone-insulated, 6 conductors (28–30 AWG), **≤ 1.2 mm thick, ≤ 7.5 mm wide**, ~0.7 m
    (slot cavity 12 × 6.1 mm behind a 6.2 neck). On a spare 520 mm offcut: (1) lay 0.3 m in one
    slot and form the U; (2) push and pull the free end over ~200 mm at ~100 mm/s (the upper run
    is pushed when the carriage moves left): does it buckle, drag or snag; (3) 1000 cycles, then
    check insulation and continuity. Report pass / buckles / drags and the ribbon's size and
    bend radius.
    Fallbacks: flat ribbon in the 10 mm gap behind the beam; X travel cut to ~350 mm; a short
    drag chain on a tray. Rejected: sleeve behind the beam (droops), U fold on the beam top (no
    room), take-up pulley (cord force varies too much over 213 mm, needs a new anchor tower).
  - ⬜ Test-print the loom anchor and one rail: zip tie path, nut slots, the loom seating in
    the groove, real loom diameter and bend radius.
- ⬜ **T3.31 PSU mount and terminal hood** (D38): `parts/psu_bracket.py` ×2,
  `parts/psu_hood.py`, `hardware/psu.py`, `assemblies/psu_mount.py`, `params.PSU_MOUNT`.
  - ✅ Hood redesigned after the first print; the XT60 press fit is approved on test pieces
    (7.4 mm proud).
  - ✅ (2026-12-02) The hood takes an **XT60E-F** (flanged female) instead of the press-fitted
    XT60H-F: flange on the board-side wall's outer face (long side across the hood's depth),
    body through a cutout in the plain 2 mm wall, 2 × M3×8 countersunk (supplied) into plain
    nuts on the wall's inner face (no nut traps: they are inside the hood). Each nut needs a
    flat toward the body (0.25 clearance). Flange, hole spacing and body measured; the
    countersink and solder cups *assumed*.
  - ✅ (2026-12-03) The XT60 cutout follows the body's rounded corners, at the top (toward the
    PSU): the connector goes in one way only.
  - ✅ (2026-12-04) A test print of the hood's XT60 corner fits perfectly (user) with a 3 mm
    body radius and **0 cutout fit** (0.3 and 0.2 per side were loose); the cutout's bridge is
    5.6 mm.
  - ✅ (2026-12-05) The plain nuts were hard to hold while screwing (user): each XT60 nut now
    presses into a hex trap in a Ø9 × 2.35 boss on the wall's inner face, the nut on the wall
    (so the M3×8 still goes through it), a flat toward the body. The traps open into the
    cutout (the 0.25 left would not print): connector in first, then the nuts; the body
    closes them.
  - ✅ FEM of `psu_bracket`: **accepted by the user, print as is.** Agreed limits: 0.5 mm under
    the PSU's weight, 1 mm if leant on. Last result: weight 0.18 mm, leant on 0.71 mm, official
    verdict INCONCLUSIVE (mesh convergence 5.8 % vs 5 %), abuse strength 0.93–1.09 at the flange
    fillet. If more margin is wanted: flange 9 → 11 mm with 4 × 30 screws. `fem --viz` crashed
    on this part (KeyError in cadder's FEM visualization).
  - ⬜ Reprint the hood: fit on the case (0 clearance; −0.05 if loose), the 48 mm inlet bridge,
    the XT60E-F's cutout, holes (the lower hole has a flat top) and nut traps, wire room behind the XT60
    and inlet.
  - ⬜ Test-print a bracket.
  - ⬜ Ease the baseboard's lower right edge 1 mm × 45° at the brackets (y 340–368 and 490–518)
    for their corner fillet.
  - ⬜ Measure the inlet's push-on tabs (9 mm *assumed*) and flange flats (32 *assumed*).
  - ⬜ Before closing the hood: set the output voltage (the ADJ pot gets covered), set the
    115/230 V selector to 230 V, fit a T3.15 A slow-blow fuse.
- ✅ **T3.41 Pins in the FEM: held rigid bodies** (from the review of
  [shevron/cadder#15](https://github.com/shevron/cadder/pull/15), 2026-12-07; cadder 97343b6
  leaves a support's nodes on a rigid body's seats to the body). `RigidBody(..., held=(x, y, z))`
  models a joint that holds a part along some axes but carries no moment; a patch `Support`
  resists turning.
  - ✅ `floating_idler`: the slider's `screw_nut_seat` is a held body (reference on the tension
    screw's axis, held along the belt; D42: the screw carries no couple). `idler_slider` stays
    MARGINAL and unchanged (56 % / 50 %; the screw hole's edge peak 3.31 → 2.87); the nut takes
    the whole 80 N and tilts ~1 mrad.
  - ✅ Experiment on `x_motor_mount` (2026-12-07), not kept: each M5 head a rigid ring held on
    its axis, free to tilt, pressed down by the 300 N preload. Official 65 % / 53 % (was 69 /
    52 %), pulley unchanged; the head ring's rim peak stays (diagnostic 101 %, +47 % with
    refinement; it was 94 %, +38 %): it comes from the ring being rigid, not from its moment.
    Convergence got worse (10.3 / 8.6 %). A pin doesn't help a clamped head seat; an elastic
    seat (`stiffness_n_mm3`) might. So `y_idler_mount` and `gantry_end_bracket` were not
    tried.
  - Not a candidate: `pen_slide`'s rod sleeves (they resist tilt, they are not pins).
  - Each spec change is a load-path change: run the `cadder:fem-analyst` and report its
    verdict; never change loads, limits or safety factors to make a part pass without the
    user's agreement.
- ✅ **T3.33 ZRIB code moved to `plotzker.legacy.zrib`** (2026-11-26, D43): out of the machine,
  FreeCAD assembly, registries and drilling layout; the PSU mount and loom are unchanged.
- ✅ **T3.34 Readable names** (2026-11-26, CODING_STANDARDS.md §1): constants used by name, hardware specs
  suffixed `_SPEC`, abbreviations spelled out. Names in TOML files, `--json`, the CLI and CPSK kept.
- ✅ **T3.35 Disallowed nested functions removed** (2026-11-26, CODING_STANDARDS.md §2): 23 nested functions
  remain, all allowed cases.
- ✅ **T3.36 Polymorphism instead of type checks** (2026-11-26, CODING_STANDARDS.md §2): parts,
  regions, sketch geometry, assembly checks, CPSK documents and the photo and diff records carry
  their own behavior; solver and exporter code still dispatches with `isinstance`.
- ✅ **T3.37 Faster FEM checks without FreeCAD** (2026-11-29, D44): gmsh and VTK from pip,
  CalculiX 2.24 from conda-forge through `cadder fem-setup` (its threaded solver halves the solve
  time), numpy post-processing, parallel pictures: a check takes about half as long (pen holder
  45 → 28 s, gantry bracket 73 → 35 s). Reports compare with the previous (or official) run and
  name the governing criterion; `<case>_sheet.png` puts the four key views on one image. The
  `fem-analyst` prompt was cut down after analyzing four runs (no doc reading, no polling or
  background runs, no hand comparisons or tool debugging, a fresh agent per design iteration).
  A gmsh error that leaves no volume mesh now falls through to the next meshing setting (pip's
  gmsh needs it on `psu_bracket`'s fine mesh, where FreeCAD's build did not); `psu_bracket
  --viz` works again.
- ✅ **T3.39 Renders work again** (2026-12-01): since numpy came into `cadder.regions` (T3.37)
  every render was an empty image. The PythonSCAD app ran the project's code in its own Python,
  and being signed with the hardened runtime it can't load the venv's numpy ("different Team
  IDs"). `render` now builds the geometry in the venv and gives the app an OpenSCAD CSG file, so
  the project's code may use any native extension. Images are the same as before (`x_carriage`
  byte for byte). `preview.py` works the same way: it runs `python -m plotzker csg NAME` with the
  repository's `.venv` Python and shows the CSG with `scad()` (2026-12-02).
- 🔧 **T3.42 CAD on OpenCASCADE** (2026-12-12, D53; branch `occt-backend`): geometry from
  `cadder.cad`; `preview.py` removed (the studio replaces it). Results:
  [`docs/occt-migration.md`](docs/occt-migration.md). FEM re-baseline
  accepted (`fem/verdicts.toml`). The loom
  starts flat (its round start reached into the right end bracket). Needs cadder
  386bac0 (not yet in `../cadder`); with it the suite passes, the STLs are watertight, and the
  re-run verdicts, all unchanged, are accepted.
- ⬜ **T3.32 Controller mount for the Creality board** (D41). The machine has no controller mount
  and the drilling layout no holes for one; the ZRIB's mount is in `legacy/zrib/` (D43). The loom
  run, the PSU's XT60 position (D38) and `BASEBOARD.controller_center` were designed around the
  ZRIB: revisit them. Measure the Creality board first (outline, holes, height, connector
  positions); check that the USB cable can reach it. The spare SKR Mini E3 V3.0 has a nearly
  identical layout (user): compare the two, and if practical let the mount take either.

- ✅ **T3.40 cadder in its own repository** (2026-12-04, D47): [shevron/cadder](https://github.com/shevron/cadder),
  checked out at `../cadder` and installed editable. Moved there: the generic coding standards,
  contribution process and decisions, the `fem-analyst` sub-agent (now `cadder:fem-analyst`, a
  Claude Code plugin with a `cadder-project` skill), generic helpers (loads, drilling template,
  endstop board, C14/XT60, hardware gallery, geometry and handle helpers) and the generic tests
  (cadder's pytest plugin). New: `cadder init`. Parts unchanged (`make diff REV_A=pre-cadder-repo`).
  cadder's follow-ups are its own (GitHub issues).
- ✅ **T3.38 Assemblies by connected handles, and cadder studio** (D45; plan:
  [cadder's `docs/rfc/studio.md`](../cadder/docs/rfc/studio.md)). cadder work: an object model of
  parts, assemblies and handles (hardware is parts too; PythonSCAD solids are the geometry
  underneath), a named assembly tree whose parts are placed by mating handles, the outputs
  derived from it (PythonSCAD solids, FreeCAD, BOM, checks), and a local web GUI
  (`cadder studio`) with the design diff in it.
  - ✅ Phase 1 (2026-12-01): handles with kind, size and symmetry (`cadder.handles.Handle`),
    `mate()`, the direction convention; standard handles on every `cadder.hardware` model;
    `cadder.testing.handle_problems` checks handles against the convention. No geometry
    changed (design diff: all parts and assemblies unchanged). Its storage on solids is
    replaced in phase 2 (RFC revised 2026-12-01: handles are data on the part).
  - ✅ Phase 2 (2026-12-01): the object model. `Component` (name, description, handles as
    data) under `Part` and `Assembly`; every part gives its geometry by `solid()` (built once by
    `build()` or a `builder`), and `print_pose` turns it onto the bed (`print_solid()`, replacing
    `MaterialPart.analysis` and the print-orientation functions); `mirrored()`; `PurchasedPart`;
    hardware is `Hardware` classes (`SocketHeadScrew(5, 40)`, `B608`...) instead of functions;
    `handle_problems(part)`. plotzker moved over (13 parts, about 80 hardware calls). No part or
    assembly changed (design diff) and every FEM verdict is still current.
  - ✅ Phase 3 (2026-12-01): the assembly model and solver. `Assembly(define=...)` adds
    instances and connects their handles (`Fixed`, `Revolute`, `Slider`; `check=True` for
    redundant ones); `model(**values)` solves the joint tree into an `AssemblyModel` (placed
    solids, BOM, problems, plain data); `cadder check` reports misaligned holes, joints out of
    their limits and unregistered printed parts. Mating is always rigid (mirrored parts mate
    without being mirrored back). The fixture project has a sled sub-assembly sliding on a
    rail. plotzker unchanged (design diff).
  - ✅ Phase 4 (2026-12-02): migrate plotzker's assemblies (and its handles onto its parts; `fasten`).
    Done: the carriage (`carriage_unit`, `carriage`: handles on `x_carriage.PART` and
    `belt_clamp.PART`, connected). The bottom wheels and their bolts now sit on the eccentric
    spacers' bore (`EccentricSpacer.bore`), 0.7 mm along the beam at `ecc_rot` = 0 (design
    height, mid-adjustment), where the old model drew them on the boss axis; the only render
    change (2026-12-02, user's decision: connections follow the real hardware). The gantry
    (`gantry_end_left`/`_right`, `gantry_unit`, `gantry`): handles on both brackets, the X motor
    and endstop mounts, the idler slider, the loom anchor and the endstop board
    (`plotzker.hardware.endstop.ENDSTOP`). Checks now verify the SCS hole patterns, the mount
    feet on the rear block's bolts, the beam between the ends and the blocks on the shafts.
    The Y drive (`y_drive_unit`, `y_drive`): handles on the Y idler and motor mounts; one
    floating-idler helper for the X and both Y idlers; SK10s and the gantry checked on the
    shafts. Right sides are built directly (user's decision, 2026-12-02): the right-hand printed
    parts (gantry bracket, Y idler and motor mounts; `model_mirrored`) are placed mirrored,
    everything else connects to them unmirrored; `cadder check` reports mirrored hardware. The
    right Y motor mount is now modeled in the left frame and printed mirrored (same STL).
    Render changes: the right gantry end's close-up shows the real right end; the right X and Y
    motors and the right Y endstop board are no longer mirror images (the board turns over, as
    its mount's land is drawn for). The pen holder (`pen_holder_unit`, `pen_holder`): the body
    screwed to the carriage's tool-plate holes (checked), the rod in its seat, the slide on the
    rod (a slider; `pen_up` 0..1 lifts it once the pin has taken up the slot's float), the servo
    by its tabs on the wall (checked), the horn on the spline, the pin in its horn hole, the pen
    (`plotzker.hardware.pen.Pen`, any size) in the V and the thumbscrew on it. **Fixed: the pen
    holder STLs were mirror images of the design** (the head frame is the carriage frame's
    mirror image, d = −y, and the print poses didn't mirror): `pen_holder_body` and
    `pen_slide` are now mirror-image models whose print poses mirror them; the new STLs are the
    old ones' exact mirror images, the renders and FEM are unchanged. The PSU mount
    (`psu_mount_unit`, `psu_mount`): the PSU (`plotzker.hardware.PSU`, with the inlet and XT60 as
    parts too) grounded in the machine frame; the brackets on its bottom holes and the hood on
    its side holes (both checked), the inlet on the hood (checked), the XT60E-F's flange on
    the wall (second hole checked), and all screws and nuts in their seats; the hood is now a `Part` with a print pose.
    The baseboard (`baseboard.BASEBOARD_UNIT`): the board (a `Part` with the drilling
    layout's holes as handles, no STL) grounded; runners on their seats under the board with
    their countersunk screws and T-nuts; each SK10 on its two holes (the second checked), bolts,
    washers and nuts on them, the shaft in the first SK10's bore and checked in the others;
    the bed panel on its four springs (three checked), studs, washers and nuts; the PSU mount
    by its brackets' flanges on the pilot holes (one connected, three checked); the loom rails
    on their marks (`loom_rail.PART` gained a handle). `Sk10` gained `base_holes` and `VSlot`
    a `top` handle. The FreeCAD export reads the base from the model. All 115 solids match
    the committed version; renders unchanged. The loom cable itself moves with the gantry and
    joins the machine. The skeleton (`skeleton.SKELETON`) and the machine (`machine.MACHINE`,
    parameters gantry_position, carriage_position, pen_up): the gantry checked on the shafts
    (the baseboard unit's in the machine), both Y drives and the carriage (placed on the beam
    at its travel position: there is no handle along the beam to slide on), the pen holder on
    the tool plate, and the Y loom (`loom.YLoom`, a cable shaped for the gantry's position)
    from the anchor's groove (the anchor gained a `loom` handle) to the board's hole (checked).
    Both are now in the design checks (at their default pose). Identical to the list code they
    replace. Legacy paths removed: no part sets handles on its solid any more (they were
    duplicates of the parts' declared handles; the tests, the FreeCAD export and the ZRIB
    legacy read the parts' handles or the modules' matrices), and cadder dropped
    `set_handles`/`get_handle(s)` and `Assembly(build=)` (the hardware gallery places its parts;
    the design diff still reads `build` from old revisions). Parts and the gallery unchanged
    (design diff). `fasten` (RFC §4.7): `asm.fasten(screw, seat, thread=...)` checks that a
    screw reaches far enough past its thread (a nut's height, a threaded hole's `engage`, else
    its diameter) and not past a hole's `depth`. Every plotzker screw with a modeled thread
    uses it: the motor screws, SCS block bolts, idler axle and tension screws, the
    thumbscrew, the PSU's screws (the case's M4 holes: 2.5–5 mm, `PSU_SPEC.min/max_screw_depth`),
    the inlet screws, the runner screws, SK10 bolts and bed studs. It found the 8
    NEMA17 M3×10 reaching 5.0 mm into holes modeled 4.5 deep (assumed); measured 5 mm, so
    they fit (Q14). The remaining screws now have their nuts and threads modeled and are
    checked too: the printed parts' nut traps are `nut_trap` handles (on the wall the nut bears
    on), and the units press `HexNut`s into them (`AssemblyBuilder.press_nuts`); the carriage's axle
    bolts (nuts on the wheels' backs), belt clamp screws (the cap has `screw_seats`), trigger
    screw and the tool plate's nuts; the brackets' belt clamp, trigger and loom anchor screws;
    the beam bolts into the beam's tapped end bores (`VSlot` `start_bores`/`end_bores`; the
    bolts moved to the gantry unit, which holds both); the PSU's wood screws into the board's
    pilots (no deeper than `WOOD_SCREW.tip_margin` short of the top; they moved to where the
    board is, `psu_mount.fasten_to_board`); the tool head's screws into the carriage's nuts
    (`pen_holder.mount_on_carriage`). A screw reaching into a sub-assembly's nut finds the nut
    behind the exposed handle (`AssemblyModel.exposed_refs`). The FreeCAD export takes its
    components from the machine model by path (it had the loom anchor, the right Y clamps and
    a carriage wheel mixed up by index). Findings: the loom anchor's 2 × M3×16 ended 0.25 mm
    short of the nut's far face (2.00 mm into a 2.25 mm nut); their heads now sit in 0.5 mm
    counterbores (`LOOM.anchor_head_recess`, Q15), so they reach through with 0.25 mm spare; the carriage's M5×42 axle
    bolts stuck out 12 mm past their nuts (now M5×40: 10 mm; the M5×35 before: 5 mm);
    nothing else is short or too long.
  - ✅ Phase 5 (2026-12-02): `cadder studio` (`python -m plotzker studio`, `make studio-run`;
    `make studio` builds the page once, with Node.js), read-only. A FastAPI server on
    127.0.0.1:8766 and a worker subprocess that loads the project, builds assemblies with the
    page's parameter values and meshes parts (cached in `build/studio/`); the page (Vite, Lit,
    Web Awesome, three.js) has the assemblies and parts in a tree, the 3D view with picking
    (again: the parent), fit, sections, edges, ghost and isolate, the selection's handles and
    connections, the information panel (BOM, problems, a part's size, volume, mass, FEM
    verdict, fields, source line, connections, handles) and parameter sliders; "Sources
    changed" offers a Reload. Browses the fixture project and plotzker; the machine's gantry
    slides with `gantry_position` (a slider step's scene takes about 0.07 s; only the parts
    that change, such as the belts, are meshed again).
    Seen while trying it: `belt_clamp`, `loom_anchor`, `loom_rail` and `psu_hood` were plain
    `Part`s; they are `PrintedPart`s now (PETG, not structural; the clamp on the `fine` profile,
    the others on `default`; D46), geometry unchanged.
  - ✅ Phase 6 (2026-12-02): print plates. `cadder plates ASSEMBLY` (`make plates`) lays out an
    assembly's printed parts on print beds (`cadder.layout`, packed with `rectpack`, turned 90°
    where that packs better, 5 mm apart) into `plates/<assembly>/plate_N.stl` and `parts.txt`;
    the studio shows the plates (bed, height and gap in its settings) and downloads them as a
    zip, and a part's STL. Parts printed differently (material, print profile) get their own
    plates, and parts taller than the printer are reported. The printer's build volume is
    **250 × 210 × 210 mm** (user, 2026-12-02; `PROJECT.print_bed_mm`, `print_height_mm`): the
    machine's 30 printed parts take three plates (two PETG default, one PETG fine with the six
    belt clamps), the carriage two (x_carriage; the two clamps) (`tests/test_plates.py`).
  - ✅ Phase 7 (2026-12-02): the design diff in the studio. A **Changes** tab picks two
    revisions (working tree, HEAD, branches, recent commits) and runs the diff in the
    background; it shows the old report's views (changes, overlay, swipe, before, after, a
    section cut) on three.js, and the Browse tree marks changed parts, assemblies and nodes.
    Assembly instances now match by node path (`gantry/end_right/loom_anchor (loom_anchor)`),
    by geometry only for revisions without assembly models. `cadder diff --open` writes the same
    tab as one self-contained HTML file (needs `make studio`); the hand-written viewer is gone.
    Tried with a temporary 1 mm loom-anchor recess: the tab and the report show the same part
    and five assemblies changed.
  - ✅ Phase 8 (2026-12-02): FreeCAD from the model. `cadder.freecad.from_model.from_assembly`
    derives the FreeCAD assembly from an assembly model: every part a component (labeled by its
    path, equal parts sharing one STL), the moving connections (`Revolute`, `Slider` with
    limits) as joints, the rest as rigid bodies. The machine model now says how the gantry
    slides on its left shaft and the carriage on the beam (with their travel as limits; a
    reference handle `beam` on `x_carriage`, the beam's `start` exposed by the gantry) and the
    pen slide's lift; the design diff shows no change. `plotzker/freecad_assembly.py` went from
    369 to about 45 lines. `PenPlotter.FCStd`: 271 components, 15 bodies, the same 14 joints
    and limits as before; it solves and drags along its joints (checked in `freecadcmd`).
    Handles without a kind are reference frames, not checked against the part's faces.
  - *Done when:* phases 1–8 are done (RFC §7). ✅ The RFC is done.

### Phase 4 — Build

- ⬜ **T4.1** Cut the baseboard and bed panel; fit the runners; drill from the T3.7 layout
  (`make layout`: print `docs/baseboard-layout-a0.pdf` on A0 at 100 % and check the 100 mm bar, or
  mark by hand from `docs/baseboard-dimensions-a4.pdf`; the underside holes are on its page 2)
  (holes for the controller wait for T3.32). Check the T-nut thickness and slot lip (*assumed*
  4 / 1.8 mm), the Ø2.5 pilot holes in your plywood, and the bed panel's sag between its four
  posts (est. 0.2–0.4 mm; add a center post if it shows).
- ⬜ **T4.2** Mount the SK10s and shafts; fit the gantry; align the shafts (README §3.2).
- ⬜ **T4.3** Fit the beam, carriage, motors, belts and endstops; check that the axes move
  freely by hand.
- ⬜ **T4.4** Mount the electronics and PSU; wire everything; safety checks on mains wiring.

### Phase 5 — Integration & calibration

- ⬜ **T5.1** First homing (Y squaring, then X); set soft limits from the measured travel.
- ⬜ **T5.2** Steps/mm check (draw/measure a 300 mm line); squareness check (diagonals of a
  large square); belt tension.
- ⬜ **T5.3** Bed leveling (README §3.8); set the pen-down height and the float.

### Phase 6 — First plots & pen-lift experiments

- ⬜ **T6.1** Test-pattern G-code in `software/test-patterns/` (squares, circles, grids,
  text, pen up/down stress test); speed/acceleration tuning.
- ⬜ **T6.2** Pen-lift experiments (Q6): gravity + servo, then spring + servo and
  solenoid/magnet options; compare pressure consistency, line quality and speed; record the
  results in `docs/pen-lift.md` and choose a mechanism.
- ⬜ **T6.3** Registration corner (README §3.8).

### Phase 7 — Software toolchain (Q10)

- ⬜ **T7.1** Choose and document the SVG/PDF → G-code workflow.

### Phase 8 — Enhancements (backlog)

- Automatic pen changing; TFT35 standalone plotting; other tool heads (see §7).

---

## 2. Open questions

| ID | Question | Status |
|----|----------|--------|
| Q6 | Pen lift and thickness handling | 🔬 Approach decided (README §3.3); mechanism chosen by experiment (T6.2) |
| Q10 | SVG/PDF → G-code toolchain | ⏸ Deferred to phase 7 (D20) |
| Q13 | Under-board space and mount for the controller | 🔬 To redo for the Creality board (T3.32) |

Answered, and recorded where the answer lives: Q1 controller (D41), Q2 inventory (§4), Q3 work
area (README §2, §3.2), Q4 kinematics (D5), Q5 gantry squaring (D13), Q7 firmware (README §3.5),
Q8 tool plate and pen holder (README §3.4, D37), Q9 frame and bed (README §3.8), Q11 wheel
preload (D21), Q12 beam end bores (all tapped M5), Q14 NEMA17 hole depth (measured 5 mm: the
M3×10 motor screws fit, `NEMA17_SPEC.hole_depth`), Q15 loom anchor screws (heads sunk 0.5 mm, 2026-12-02).

---

## 3. Decision log

Detailed and in-progress decisions. The high-level decisions (D1–D10, D12–D16, D18, D19)
are in README §4; IDs are shared and never reused. To change a decision, propose it and
update the log once it is agreed (README §7.1). 🟡 = to be confirmed at build; 🔬 = trial.

| ID | Decision | Status | Ref |
|----|----------|--------|-----|
| D11 | Y travel ~540 mm; Y length parametric in CAD | ✅ | README §3.2 |
| D17 | Bed: adjustable panel (4 points) with a bonded steel sheet and magnets; acrylic as alternative; no glass | 🟡 | README §3.8 |
| D20 | SVG/PDF toolchain deferred; prove the machine with hand-written/scripted G-code first | ✅ | README §3.9 |
| D21 | X-carriage preload: 2 eccentric spacers on the bottom wheel pair (no slot fallback) | ✅ | README §3.4 |
| D22 | CAD migrated from OpenSCAD to PythonSCAD (ported 1:1) | ✅ | README §6 |
| D23 | 2D sketches as SVG files next to the module that extrudes them, loaded with `load_sketch()`; so far only the V-slot profiles. Python stays the only 3D source; printed parts stay parametric in Python | 🔬 | `CODING_STANDARDS.md` §6; → cadder C2 |
| D24 | Parametric sketches: no open interchange format carries constraints, and a Python constraint module was tried and rejected. Draw and constrain in a CAD tool and export SVG (D23) | ✅ | cadder's `docs/sketch-formats.md`; → cadder C3 |
| D25 | Y drive: motor behind the rear SK10, shaft outboard, belt 30 mm outboard of the shaft; idler and Y endstop at the **front** on both sides; printed mounts screwed to the baseboard with 4 × 25 countersunk wood screws through 9 mm bosses | ✅ | §6 |
| D26 | The Y motor and idler mounts have a **corner pocket for their SK10**, so the belt line follows the SK10 (outer face and outboard edge), not the drilling. Mounts are fitted last and screwed down with no pre-drilled positions | ✅ | README §3.2 |
| D27 | Belt clamps: flat undersides on the gantry brackets and the carriage's rear block; one cap design for all six, with the groove and tooth ridges in the cap; M3×14 | ✅ | §6 |
| D28 | **Handles and `align()`:** parts expose named handles and assemblies place hardware on them instead of repeating coordinates | 🔬 in use | `CODING_STANDARDS.md` §5; → cadder C4 |
| D29 | **No heat-set inserts: pressed-in hex nuts everywhere**, in slots or hex shafts with a wall behind them that takes the load (`TOL.nut_wall`). **Avoid self-tapping into printed plastic**; exception: the servo's own screws in the pen holder | ✅ | README §7.1 |
| D30 | Baseboard **700 × 900 × 18 mm**; bed on 4 M5 posts adjusted from above; controller bare (no case) under the board between the runners; PSU off the board (see D38) and mains off the plywood; runners from extrusions on hand | 🟡 | README §3.8 |
| D31 | Baseboard layout: three 2040 runners on edge along X (y 150 / 450 / 750) on M5 countersunk screws into drop-in T-nuts; bed posts = M5×45 stud from below + spring + nut on the panel; steel stops 24 mm short of the panel edge; SK10s on through-bolts, the right rail's holes oversized (Ø7) for alignment; the layout is generated, not drawn | 🟡 | `cadder drilling` |
| D32 | Cable management: loose round loom on printed support rails for Y, not drag chains or flat ribbon; X per D33. Revisit if the loom drags or fatigues | 🟡 | T3.8 |
| D33 | X cable: ribbon festoon in the beam's two rear T-slots, mock-up first | 🔬 | T3.8 |
| D34 | **X belt attached at the bottom of the carriage** (motor/idler axis z 70.7; the X− endstop board lies flat on its foot at the left end). Revert point: git tag `pre-x-belt-bottom` | ✅ | §6 |
| D35 | The left bracket's base extends outboard under the X idler (shelf, now carrying the D42 tower) instead of leaving it overhanging | ✅ | `BRACKET.shelf_x` |
| D36 | **CAD split into `cadder` (generic framework) and `plotzker` (the plotter)**; one repo for now, cadder moves out later. cadder never imports a project; firmware stays in plotzker. Candidates to move with cadder: `CODING_STANDARDS.md`, the generic half of README §7, the `fem-analyst` agent, generic Makefile targets | ✅ | README §5, `cadder/README.md`; → cadder C1 |
| D37 | **v1 pen holder:** pen slide in two printed sleeves on one Ø6 rod (LM6UU later), key rib against rotation, FT90M servo with a pin in a slot (the slot's clearance is the float), 90° V-block with an M5 thumbscrew. Rejected: flexure/four-bar, plastic dovetail. Alternate if the sleeves stick: 625-bearing rollers | ✅ | §6 |
| D38 | **PSU mount:** PSU on edge beside the board's right edge on two printed L brackets, fan face out, label wall up, terminal end to the front, clear of the table; printed hood with the fused, switched C14 inlet and the flanged female XT60E-F, screwed on (male on the controller lead); no internal partition (mains separation rests on insulation); opens only with a tool. XT60 position to recheck in T3.32 | 🟡 | README §3.6 |
| D39 | **Measure with the caliper, not from photos** (photos only for flat hole patterns) | ✅ | README §7.7; → cadder C7 |
| D40 | **Licensing:** CC BY-SA 4.0 for the plotter's designs and documentation, LGPL-3.0-or-later for software (all of `cadder/` included); no source headers | ✅ | README §8; → cadder C8 |
| D41 | **Controller: Creality V4.2.2 instead of the ZRIB v5.8**, which failed on the bench. Given up: spare drivers and endstop inputs (pen changer), swappable drivers. Last ZRIB state: git tag `pre-creality-board` | ✅ | `docs/controller.md` |
| D42 | **Floating belt idlers:** the idler's slider hangs on its tension screw, which runs along the belt line at the axle's height (no couple, no rail, no play); one slider for all three idlers, printed top down. Replaced the dovetail tensioners, which tilted under belt load | ✅ | `parts/floating_idler.py` |
| D43 | **Superseded hardware code is kept under `plotzker.legacy`**, outside the current machine: it may import the active code, never the reverse (a test checks it). Kept for possible reuse or a later choice of board at build time | ✅ | `src/plotzker/legacy/` |
| D44 | **FEM tools without FreeCAD:** gmsh and VTK are Python packages (cadder's `fem` extra); CalculiX is conda-forge's build, installed by `cadder fem-setup` with py-rattler (no conda). A `ccx` of one's own (`CADDER_CCX`, `PATH`) takes precedence; FreeCAD's bundled tools are the last resort. Rejected: pygccx and PyCCX (wrappers that need a `ccx` anyway and duplicate cadder's deck writer; pygccx is GPL), a numpy/scipy solver (correct, but no pip solver on arm64 beats CalculiX), Homebrew's tap (builds from source with gcc) | ✅ | cadder's `docs/fem.md`; → cadder C5 |
| D45 | **Assemblies by connected handles, and cadder studio:** cadder's model becomes parts, assemblies and handles (a part composes its geometry and carries its handles as data; hardware is `Part` subclasses; no booleans between parts); assemblies become a named tree; parts and hardware are placed by mating handles (z = the contact face's outward normal, mated faces opposite, overridable per connection), solved as a tree of joints with redundant connections as alignment checks; assembly parameters (joint values, build options) are changeable in a local web GUI, `cadder studio` (FastAPI on uvicorn; Lit, Web Awesome and three.js built with Vite, built files not committed), which also holds the design diff and downloads print-oriented STLs and packed print plates | ✅ | cadder's `docs/rfc/studio.md`; → cadder C4 |
| D46 | **Belt clamp, loom parts and PSU hood are `PrintedPart`s, not structural** (PETG): the belt clamp's screws and the nuts in the bracket or carriage take the belt pull, the cap is only squeezed; the clamp prints on a new `fine` profile (0.4 mm nozzle, 0.12 mm layers, 4 perimeters, 100 % infill) for its tooth ridges, the others on `default` | ✅ | `docs/fem.md` |
| D47 | **cadder in its own repository** ([shevron/cadder](https://github.com/shevron/cadder), public; amends D36): checked out beside this one (`../cadder`) and installed editable (`[tool.uv.sources]` path); its history kept (filter-repo). cadder owns the generic coding standards, contribution process, decision log (C1–C8) and the Claude Code plugin (`cadder:fem-analyst`, `cadder-project` skill); plotzker's docs reference them and add the plotter's rules. Generic helpers and tests moved into cadder (its pytest plugin runs the generic project tests); `cadder init` starts a new project without plotzker. The command line is cadder's alone (`cadder COMMAND`, 2026-12-05): the `plotzker` script and `python -m plotzker` are gone, and the baseboard template is a registered drilled board (`cadder drilling`). Revert point: git tag `pre-cadder-repo` | ✅ | README §5, §6 |
| D48 | **Motor mounts: the motor is a rigid body, judged at the pulley** (2026-12-05): in the FEM of `x_motor_mount` and `y_motor_mount_*` the NEMA17 is a rigid body bonded to the plate on its four M3 screws' clamped areas (cadder's `RigidBody`, `clamp_zone`), loaded by the belt pull at the pulley, its weight at its middle and the stall torque. It replaced loads spread over the 42 × 42 face, which let the plate twist freely under a motor that really holds it. The face limits (largest movement over the face; a twist read as 1–2 mm "sideways" at the corners) became limits at the pulley: along the belt 0.3 mm, along the shaft 0.3 mm, vertical 0.1 mm, and **shaft tilt 0.5°** (timing-belt guidance: 0.25–0.5° of misalignment), all *assumed* | ✅ | `motor_fem.py`, `docs/fem.md` |
| D49 | **Screwed-down feet rest on a push-only base, clamped by preloaded screws** (2026-12-05): in the FEM of `x_motor_mount`, `y_motor_mount_*` and `y_idler_mount_*` (`foot_fem.clamped_foot`) the base only pushes the foot up (cadder's `Support.pushes`). Each screw's head seat is preloaded (`Support.preload`; 150 N per wood screw, 300 N per M5, *assumed*, low for creep in PETG). The preload alone first squeezes the foot down, then the seat stays where it settled, because the screw is far stiffer than PETG. Friction zones round the screws hold only in the plane of the base, and displacements count from the clamped part. It replaced a foot glued to its base in z, which held the foot down where it really lifts off. With it, the Y idler mounts fail (their foot peels up at the tower) | ✅ | `docs/fem.md`, cadder `docs/fem.md` |
| D50 | **A rigid print profile for the mounts that carry the belt pull** (2026-12-06): `x_motor_mount`, `y_motor_mount_*` and `y_idler_mount_*` print on `profiles/rigid.toml` (`RIGID_PRINT`): PETG, 0.6 mm nozzle, 0.3 mm layers, **5 perimeters, 40 % gyroid**. Its 3 mm walls print the 5–6 mm plates, ribs and gussets solid, so the FEM factors are 0.85 stiffness / 0.8 strength (*assumed*, between the default's 0.6 and the solid fine profile's 1.0 / 0.9; a print test should confirm them). It costs print time and filament on four parts only; the rest stay on the default | ✅ | `profiles/rigid.toml`, `docs/fem.md` |
| D51 | **PETG in-plane compression strength 48 MPa** (2026-12-06): `strength_transverse_compression_mpa = 48`, 1.2 × the 40 MPa in-plane tension (it had defaulted to equal it). Independent tests of solid printed PETG give 52–70 MPa, with a 0.2 % yield of 58–64 MPa, almost regardless of orientation (Azcaray et al. 2026; Pérez Mendoza 2024; bulk 55 MPa). One lab's 21 MPa is treated as an outlier (its specimens likely buckled). Sparse infill is far weaker in compression (0.4–0.6 of tension), which the single profile factor can't show; judge compressive peaks inside infill by hand. Open: the same review found tension across bead welds of 12.3 MPa, against our 20 MPa across the layers (*assumed*), not yet changed | ✅ | `docs/petg-strength.md` |
| D52 | **Low-head M5 on the X motor mount's foot** (2026-12-06, user's decision): the two front M5×25 that clamp `x_motor_mount` are DIN 7984 (head Ø8.5 × 3.5, 3 mm key; cadder `LowHeadScrew`) on the foot's flat top, instead of ISO 4762 heads in 2 mm counterbores. The ISO head would reach the motor's lowest M3 heads; the counterbore's rim, 0.65 mm from the plate face, notched the plate's root, and the layers separated there in the FEM (137 %). The plate also stands 3 mm behind the heads, so a root fillet clears them. The bearing under the heads goes into the hole's solid perimeters; if needed, a local slicer modifier (more walls or 100 % infill round those holes) | ✅ | `x_motor_mount.py`, `docs/hardware.md`, README §7.1 |
| D53 | **CAD geometry through `cadder.cad` on OpenCASCADE** (2026-12-12; amends D2 and D22): cadder's OpenSCAD-style API on exact solids (build123d) replaces PythonSCAD: exact circles, STEP export, renders without the app. PythonSCAD is gone (cadder #41): `cadder diff` can't build revisions from before this move | 🟡 | README §6 |

---

## 4. Inventory (parts on hand)

Working assumption: any **commonly available** 3D-printer / maker part can be obtained.
Parts listed here are ones we specifically plan around. Dimensions are in
[`docs/hardware.md`](docs/hardware.md).

| Part | Qty | Details | Still to confirm |
|------|-----|---------|------------------|
| 2020 V-slot extrusion | several | **520 mm** long | — |
| 4020 V-slot extrusion | 2 | **520 mm** long → X beam; end bores tapped M5 | — |
| 2040 V-slot extrusion | 3 | **520 mm** long → baseboard runners | — |
| Shorter 2020 / 2040 / 4040 extrusions | a few | e.g. 340 mm 2040 | Lengths |
| V-wheels | many | Ø24 × 10 mm POM on 625 bearings; eccentric spacers | — |
| Ø10 mm hardened shafts | 2 | **700 mm** → Y axis | — |
| SK10 shaft supports | 4 | Shaft center 20 mm above the mounting surface | Bore offset from the base edges |
| SCS10UU linear bearing blocks | 4 | 2 per shaft | — |
| NEMA17 stepper motors | ≥ 3 (+1 for optional Z) | Sizes vary (39.2 mm body / 22.6 shaft, or 33.5 / 19) | Rated current (X motor label `42H-22012L-23BD`; no datasheet found) |
| GT2 belt, pulleys, idlers | assorted | 6 mm belt (plenty); common 20T pulleys and idlers | — |
| Lead screws, linear bearings, misc. bearings | assorted | No LM6UU/LM8UU found yet | Only for a stepper Z or the pen slide upgrade |
| Ø6 rod | 1 | ~200 mm; the pen holder needs 63 mm | — |
| Hobby servos | 2+ | FeeTech FT90M (pen lift) and FS90 (spare) | — (horn measured, `docs/hardware.md`) |
| **Controller: Creality V4.2.2** | 1 | [`docs/controller.md`](docs/controller.md) | Outline and holes (T3.32) |
| BTT SKR Mini E3 V3.0 (spare; option for later) | 1 | Untested; [`docs/controller.md`](docs/controller.md) | Outline, holes, motor pin order |
| Zonestar ZRIB v5.8 (set aside, D41) | 1 | Failed; don't power from 24 V | — |
| BigTreeTech TFT35-E3 | 1 | Touch screen and SD/USB G-code sender; not a motion controller | Hardware version |
| Power supply | 1 | Cheng Liang P360W24V, 24 V 15 A, 215 × 113 × 50 mm, 770 g with the inlet | — |
| C14 inlet (fused, switched), XT60E-F (with 2 × M3 screws and nuts) | 1 each | For the PSU hood | See T3.31; an XT60H-F is spare |
| Endstop switch boards | ≥ 3 | Creality-type, 20 × 20.3 mm | Click point, lever length |
| Wood screws | many | 4 × 25 mm countersunk (the shortest on hand) | Head diameter (*assumed* 8 mm) |
| M5 hardware for the baseboard | to buy | 12 × M5×30 countersunk + 12 drop-in T-nuts (runners); 8 × M5×35 + nuts + washers (SK10s); 4 × M5×45 + washers, nuts, springs Ø9 × 12 (bed posts) | T-nut thickness and slot lip |
| Plywood, steel sheet, magnets | to buy/cut | Baseboard, bed panel, work holding | — |

---

## 5. Key numbers (quick reference)

`cadder check` prints the current values from `params.py`.

| Item | Value |
|------|-------|
| X travel / Y travel | ~426 mm / ~545 mm (firmware limits 410 × 540) |
| Steps/mm (GT2, 20T, 1.8°, 1/16) | 80 |
| Shaft spacing | 520 mm |
| Shaft center / SCS10UU top face above the mounting surface | 20 / 33.5 mm |
| Bed top / thickest media top (above baseboard) | ~15 / ~30 mm (*design values*) |
| X beam bottom / top (above baseboard) | 58 / 98 mm |
| Carriage | Wheels 64 mm apart; front face 21.3 mm in front of the beam center; z 33.15–122.85 mm (3.35 mm over 15 mm media) |
| Tool-plate interface | 50 W × 45 H, bottom edge at z 33.15; 2 × M3 36 mm apart |
| Pen holder | Lift 7 / float 3 mm; rod Ø6 × 63; pen axis 16–22 mm in front of the carriage face; ~40.5 mm deep, up to z ~105 |
| Y belt | 30 mm outboard of each shaft; motor/idler axis z ~26.8; idler axle y 56.3 (±4), motor axis y 825; ~1.6 m belt per side |
| X belt | Center 26 mm behind the beam's center plane; motor/idler axis z ~70.7; ~1.2 m belt |
| Baseboard | 18 mm plywood, 700 × 900; runners at y 150 / 450 / 750, x 90–610; holes in `docs/baseboard-holes.md` |
| Bed | Panel 400 × 480 × 9 on posts at x 165 / 535, y 225 / 675; steel 352 × 432 × 0.8; post nuts up to z 22.7 |
| Pen reach (10 mm pen) | x 150–576, y 138–683 (A3 centered: x 201–499, y 240–660) |
| Y loom | Ø8, R 16; lying length 666 mm; hole (690, 150) |

---

## 6. As-built design notes

How the designed parts fit together. The principles are in README §3, the exact values in
`params.py`, and each part's hardware and print settings in its module docstring.

**Gantry end brackets** (`gantry_end_bracket.py`, left and right): a 10 mm base plate on both
SCS blocks (8 × M5), a ribbed face plate the beam end bolts to (2 × M5 into the end bores, in
a 1.5 mm locating pocket), the two Y belt clamps underneath and an M3 trigger screw for the Y
endstop, which also fine-tunes each side's home position. The beam end sits directly over the
shaft. The left bracket also carries the X idler's tower (D42) on its shelf (D35); the right
one carries the loom anchor.

**Height stack-up** (from the shaft mounting surface): shaft center 20 → SCS10UU base 7 → top
face 33.5 → beam bottom 58. The carriage's bottom V-wheels hang ~25 mm below the beam, so the
brackets lift the beam ~24.5 mm above the blocks (table in `docs/hardware.md`).

**Belts and clamps** (D27): the Y top run is cut and both ends clamp under the gantry bracket;
the X lower run is cut and clamped on top of the carriage's rear block. One cap
(`belt_clamp.py`) for all six, with the groove and tooth ridges, on M3×14 into pressed-in nuts.
Printed on the `fine` profile (0.4 mm nozzle, 0.12 mm layers, 100 % infill) for the ridges.

**X drive:** the motor sits behind the beam at the right end (`x_motor_mount.py`). At the left
end the floating idler (`idler_slider.py`) hangs on an M3×25 screw from the bracket's tower, and
`x_endstop_mount.py` is the foot of the X− endstop board (the trigger head presses the lever
along the board). Both the motor mount and the endstop mount are clamped by two of the rear SCS
block's bolts (M5×25 instead of M5×20), so the brackets need no extra holes; the motor mount's
are DIN 7984 low-head (D52), seated on the foot's flat top under the motor's lowest M3 heads.

**Y drive:** per side, the motor sits behind the rear SK10 with its shaft outboard
(`y_motor_mount.py`). In front of the front SK10, `y_idler_mount.py` carries the idler tower
(floating `idler_slider`, screw head at the front) and the Y endstop's tower, in the plane of
the bracket's trigger screw. One wood screw sits in a block right in front of the tower plate,
under the tension screw (it holds the foot down where the belt's pull lifts it), the other
behind the tower, outboard. Each mount has an SK10 pocket (`sk10_pocket.py`, D26). The
right-hand parts are mirror images except the endstop tower (the board is chiral).

**X carriage** (`x_carriage.py`): an 8 mm front plate with four V-wheels (top pair on printed
8.3 mm stand-offs, bottom pair on the eccentric spacers) on M5×40 bolts; a bridge under the
beam carries the rear block with the X belt clamp and the endstop trigger. Printed front face
down.

**Work area:** X travel = 520 mm beam − carriage − end keep-outs (the tool head can't pass in
front of the SCS blocks). Y travel = 700 mm − 2 × 13.1 mm SK10 − ~125 mm gantry end − margins.

**Baseboard and bed** (D30, D31): on top, the SK10s, the Y mounts and the bed panel on four
posts; a post is an M5 stud from below with a spring in the 5 mm gap and a washer and nut on the
panel (gap 2–8 mm). The post nuts are why the steel stops short of the panel edge. Underneath,
three 2040 runners on edge (40 mm) and the controller mount (T3.32). Everything the drilling
needs is in `params.BASEBOARD`; `layout.py` makes the SVG and the hole table.

**v1 pen holder** (D37): the **body** (`pen_holder_body.py`) is a 50 × 45 mm plate with the hook
lip and 2 × M3, two arms holding the Ø6 rod, a key rib and the servo wall; printed on its left
side. The servo wall's position follows from the horn as measured (`FT90M_SPEC`): the arm 0.8 in
front of the slide's lug, 2.4 from the servo's gear boss, its raised center beside the lug. The
**slide** (`pen_slide.py`) has two 13 mm sleeves, the V-block (pens 7–16 mm), a yoke
with the thumbscrew and a lug with the pin slot and key groove; printed back face down. The
pen's height (~20 mm range) is set by sliding it in the clamp.

---

## 7. Ideas and future possibilities

- **Automatic pen changing:** parking slots at the edge of the work area, or a carousel.
  The tool-plate interface and connector leave room for it.
- **Extrusion "spine" tool head** (e.g. the 340 mm 2040): not for v1 (a pen needs only a few mm
  of stroke); could become its own tool head for a heavy tool needing a long Z.
- **TFT35-E3 standalone plotting** from its SD/USB (T2.6).
- **BTT SKR Mini E3 V3.0 instead of the Creality board** (on hand; quieter TMC2209 drivers, more
  inputs). Not switching for now; comparison and checklist in
  [`docs/controller.md`](docs/controller.md).
- **Supported rails** (e.g. SBR12) in place of the Ø10 shafts if shaft sag ever shows up.
- **FEM calibration** against a loaded printed part, to replace the assumed material values.
- **Other tool heads** (README §1 lists the non-goals for now).
