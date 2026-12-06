# Testing our own PETG at home

A plan for measuring the material values our FEM assumes, using our printer, filament and
profiles, without a testing machine. The literature review is in
[`petg-strength.md`](petg-strength.md). This page is about what it couldn't settle.

## Is it worth it?

Yes, for three of the values. They carry the most uncertainty, every part depends on them, and
each can be measured with a bucket of water, a luggage scale and a dial gauge.

| Priority | What we'd learn | FEM value it replaces | Why it matters |
|---|---|---|---|
| 1 | **Tension across the layers** (delamination) | `strength_axial_mpa = 20` (*assumed*) | The literature says it may be as low as 12 MPa. `x_motor_mount` fails in this mode. |
| 2 | **Creep under a sustained load** | `sustained_factor = 0.5` (*assumed*) | It halves every allowable for the belt preload, so it governs most checks. |
| 3 | **Stiffness of our profiles** | `stiffness_factor` 0.6 / 0.85 (*assumed*) | The pulley and seat movement limits scale with it directly. |
| 4 | Tension within a layer, along the perimeters | `strength_transverse_mpa = 40` | The literature agrees fairly well (42–48 MPa). This checks our filament. |
| 5 | Compression (proof test only) | `strength_transverse_compression_mpa = 48` | Well supported in the literature. Only check we're not below it. |
| 6 | **A real mount, loaded like the belt loads it** | All of the above together | The best test of the FEM: measured pulley movement against predicted. |

Tests 1–3 and 6 are the useful ones. Tests 4 and 5 are optional. Each later tests section is
numbered after its priority here.

## Equipment

Most of it is household or cheap:

- **Digital luggage scale with peak hold**, 50 kg (about €10–15). It measures the breaking load.
  Check it against water: 1 L = 1.00 kg.
- **Buckets or jerrycans and water** for dead weights, 10–25 kg each. Pour slowly so the load
  rises steadily. Weigh the bucket afterwards to get the breaking load.
- **Ratchet strap or turnbuckle**, an alternative to buckets: pull slowly with the luggage scale
  in line. It's faster, but less steady.
- **Dial indicator, 0.01 mm, with a magnetic or clamp base** (about €20–30), for stiffness,
  creep and the mount test. A digital caliper will do for creep.
- **Kitchen scale** (1 g resolution), to weigh hangers, small weights and the lever's own weight.
- **Hardware:** M6 bolts as load pins; two shackles or carabiners rated ≥ 200 kg; an eye bolt
  or hook into a sturdy beam, workbench or wall bracket; a strap loop; a bench vice.
- **Timber:** a 2×4 or similar, about 1 m, for the lever rig (test 5) and a base board for the
  bend rig (test 1b).
- **Steel rods or bolt shanks, Ø8–10 mm,** as the bend rig's supports and loading nose.
- **Safety glasses.** Coupons snap. Hang buckets only a few centimetres above a padded floor,
  and keep your feet out from under them.

## General rules

- **Print the coupons like the plotter's parts:** the same filament brand and colour, the same
  printer, and the plotter's slicer profile (`default` or `rigid` as stated). Dry the filament
  first. Print all coupons of a test in one job, so they share conditions.
- **Five coupons per condition.** Report the mean and the lowest value. The FEM takes the
  lower of the mean minus two standard deviations and the lowest value.
- **Condition the coupons** at room temperature for a day before testing.
- **Load slowly:** a break should take about 30–60 s from zero. Film the scale with a phone, in
  case the peak hold misses.
- **Measure each coupon's real section** with a caliper at the break, and use that area, not
  the drawing's.
- **Write down the failure:** where it broke, whether flat between layers or through them, and
  any whitening. A coupon that breaks at its head doesn't count.
- **Force:** F [N] = mass [kg] × 9.81.

## The coupons

All dimensions are in mm, for the 0.6 mm nozzle.

- **Pin holes are Ø6.4 for M6 pins.** Holes that lie horizontal in the print get a teardrop top.
- **The gauge section blends into the heads on R10 arcs.** That keeps the break in the gauge
  rather than at a corner.
- **Expected loads are kept below about 40 kg**, so one luggage scale or two buckets will do.

| Coupon | Test | Printed | Size | Expected break |
|---|---|---|---|---|
| **Z-dog-bone** | 1a | upright: the load runs across the layers | 90 long; gauge 5 × 4 section, 20 long; heads 16 × 8 with the pin hole 12 from the end | 12–20 MPa → 240–400 N (25–41 kg) |
| **Z-bar** | 1b, 2b | upright | 10 × 10 × 100 | 3-point bend over an 80 span at 15–25 MPa → 125–210 N (13–21 kg) |
| **Flat bar** | 3, 2a | flat | 120 × 12 × 6, once per profile (`default`, `rigid`) | (stiffness and creep only, not broken) |
| **Flat dog-bone** | 4 | flat | 100 long; gauge 3.6 × 2.4 (8 layers), 25 long; heads 16 × 4.8 (thicker, so they don't tear) | 40–48 MPa → 345–415 N (35–42 kg) |
| **Cube** | 5 | flat | 8 × 8 × 8, once per profile | proof load 48 MPa → 3.1 kN (lever, about 31 kg at a 10:1 ratio) |

Printing upright coupons:
- The Z coupons are tall and thin. Give them a brim, print several together, and tie them
  with a thin sacrificial web (cut off before testing) so they don't wobble.
- Keep the profile's normal speeds. Slowing down would make the coupons stronger than the
  parts they stand for.

If this plan goes ahead, the coupons can be added to the CAD as ordinary parts. They would then
get STLs and print plates like everything else.

## Tests

### 1a. Tension across the layers: direct pull (priority 1)

**Rig:** hang the Z-dog-bone from the eye bolt by an M6 pin and a shackle. Hang a bucket from
the lower pin, a few centimetres above the floor, and fill it slowly from a jug or hose until
the coupon breaks.
- Alternative: a ratchet strap to the floor anchor with the luggage scale in line.

**Result:** σ = F / (w × t), where w and t are the gauge width and thickness measured at the
break.

**What it means:** this value replaces `strength_axial_mpa`. A flat break between two layers is
the expected failure. A break with a stepped or ragged face means the coupon was bent
(misaligned pins); check the shackles hang straight.

### 1b. Tension across the layers: bend cross-check

**Rig:** two Ø8–10 rods fixed on a board 80 mm apart are the supports. Lay the Z-bar across
them (its layers stand vertical, across the bar). Put a third rod on top in the middle, with a
strap loop over it carrying a bucket under the board through a slot. Fill the bucket until the
bar breaks.

**Result:** σ = 3 F L / (2 b h²), with L = 80, b = h = 10.
- Weigh the rod, strap and bucket and include them in F.

**What it means:** bending reads about 1.2–1.6× higher than a direct pull: only the outer
layer is at full stress, so a flaw there is less likely. Use it to check 1a, not to replace it.
If 1a's rig gives trouble, the bend test alone, divided by about 1.4, is a usable estimate.

### 2. Creep under a sustained load (priority 2)

**2a. Within a layer (bending creep).**
- **Rig:** clamp a flat bar in the vice with 100 mm sticking out. Hang a constant weight at
  the tip that puts about 35 % of the in-plane strength on the root: 1.0 kg gives
  σ = 6 F L / (b h²) ≈ 14 MPa. Set the dial gauge on the tip.
- **Readings:** 1 min, 10 min, 1 h, 1 day, 3 days, 1 week, 2 weeks (log time and room
  temperature).

**2b. Across the layers (creep rupture).** This is the real question for sustained loads.
- **Rig:** hang Z-bars or Z-dog-bones from a rail, each loaded with a fixed weight, at 40 %,
  50 % and 60 % of the strength measured in 1a: two coupons at each level.
- **Readings:** the date and time each coupon breaks, or that it survived two weeks.

**What it means:**
- The deflection after 2 weeks divided by the deflection after 1 min is the creep factor. For
  stiffness under sustained loads, the effective modulus drops by that factor.
- For strength, `sustained_factor` is the highest load level at which no Z coupon breaks within
  two weeks and its creep levels off.
  - If 50 % survives, the assumed 0.5 holds.
  - If 60 % survives too, it could rise to about 0.55–0.6.
  - If 50 % breaks, it must fall.

Warm rooms creep faster, so note summer and winter.

### 3. Stiffness of our profiles (priority 3)

**Rig:** the same cantilever as 2a. Load the tip in steps of 100 g up to 500 g (a
deflection of a few mm) and read the dial at each step. Unload and check it returns to zero.

**Result:** E = F L³ / (3 δ I), with I = b h³ / 12. Use the slope of F against δ, not one point.
- With L = 100, b = 12, h = 6: I = 216 mm⁴, so E [MPa] = 1543 × slope [N/mm].

**What it means:**
- The effective E of each profile against a solid print. Take 2000 MPa, or test the `fine`
  profile's 100 % infill as the reference.
- The ratio checks `stiffness_factor`: 0.6 for `default` and 0.85 for `rigid`.
- A flat-printed bar in bending is mostly carried by its top and bottom skin, as our plates are,
  so the number fits how the parts are loaded.

### 4. Tension within a layer, along the perimeters (optional)

**Rig:** as 1a, with the flat dog-bone. **Result:** σ = F / (w × t).

**What it means:** this checks `strength_transverse_mpa` (40) for our filament. The literature
gives 42–48 MPa for good prints.

### 5. Compression proof test (optional)

**Rig:** a lever press.
- Hinge the 2×4 to the bench edge with a bolt through a bracket; this is the pivot.
- The cube sits on a steel plate under the lever, at a distance a ≈ 50 mm from the pivot.
- The bucket hangs at b ≈ 500 mm, a 10:1 ratio.
- Weigh the lever's own load on the cube with the kitchen scale: rest the lever on the scale at
  the cube's place.

**Result:** the force on the cube is (bucket × b + lever weight term) / a.

**Procedure:** measure the cube's height to 0.01 mm. Load it to the stress of the FEM's value
(48 MPa: about 31 kg on a 10:1 lever for an 8 mm cube). Hold for 1 min, unload, and measure the
height again.

**What it means:**
- A permanent set under about 0.5 % confirms the 48 MPa.
- More than that means the value is too high for our prints.

A real crushing test needs 3–4 kN; leave it to a lab.

### 6. A real mount under belt load (priority 1 for trusting the FEM)

**Rig:**
- Screw a printed `y_motor_mount_left` to a board, with its real wood screws.
- Fit the motor, or a steel dummy of the same face and screws.
- Loop a strip of belt round the pulley and pull it at the belt line, in the belt's direction,
  with the luggage scale and strap. Use 80 N, which is the belt preload case's two runs at
  40 N, then 140 N.
- Set the dial gauge on the motor body near the pulley, along the pull.

**Readings:** the pulley's movement at 0 → 80 → 140 → 0 N, and again after an hour at 80 N.

**What it means:** the FEM predicts this movement (`pulley_along_belt`, in its report). The
measured movement divided by the predicted one calibrates the whole chain at once: stiffness
factor, joints, supports.
- Within ±30 % means the FEM's displacement verdicts can be trusted as they are.
- Further out, adjust `stiffness_factor` for that profile, or look again at the supports.

The same rig works for the X motor mount and the Y idler mounts.

## Time and cost

- **Equipment:** about €40–60 beyond what's on hand (scale, dial gauge, shackles, eye bolt).
- **Printing:** about 6–10 h for all coupons in both profiles. Test 6 uses a mount that's
  printed anyway.
- **Testing:** an afternoon for tests 1, 3 and 4; an hour for test 6; two weeks of occasional
  readings for test 2.

## Recording

Record one row per coupon:
- date, filament (brand, colour, roll), profile, coupon id;
- measured width and thickness;
- the load at break, or the weights and readings for stiffness and creep;
- where and how it broke, and the room temperature.

Keep the sheet in `docs/` (or as a CSV under `fem/`), and update `materials.toml` and the
profiles from the summary, with its `source` naming the test.
