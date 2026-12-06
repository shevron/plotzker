# PETG strength: tension, compression and print settings

What two papers say about printed PETG's strength, and what we take from them for the FEM
material (`src/plotzker/materials.toml`) and the print profiles (`src/plotzker/profiles/`).
Written 2026-12-06. Everything here stays *assumed* until we test our own prints.

## The sources, and how far to trust them

**[B] Kumaresan et al., "Effects of printing parameters on the mechanical characteristics and
mathematical modeling of FDM-printed PETG"**, Int J Adv Manuf Technol (2023),
doi:10.1007/s00170-023-12155-w. **Usable.**
- Polylite PETG on a Raise3D N2 Plus, 240 °C nozzle, 75 °C bed, 0.2 mm layers, 0° raster.
  Solid skins: 7 bottom and 5 top layers.
- Tension: ASTM D638 type I dog-bones printed flat, loaded in the layer plane. Compression:
  ASTM D695 cylinders printed lying down (the photos show the flat on their side), so they were
  also loaded **in the layer plane**.
- Five patterns (grid, rectilinear, honeycomb, concentric, triangle) at 25, 50 and 75 % infill,
  with 5 specimens each. Plus a 100 % reference.
- Its strengths are consistent. Its moduli are not:
  - Tensile E is 0.3–0.8 GPa at partial infill and 1.48 GPa solid. Bulk PETG is about 2 GPa.
    That looks like strain taken from the crosshead.
  - Compressive E is 3–3.7 GPa, twice the tensile.
  - **Use its strengths, not its moduli.**
- Perimeter count, print speed ("30 mm/min" is surely mm/s) and how compressive "strength" was
  read off a ductile curve are not reported.

**[A] Lakshman Sri et al., "Evaluation of mechanical properties of 3D printed PETG and Polyamide
(6) polymers"**, Chemical Physics Impact 8 (2024) 100491, doi:10.1016/j.chphi.2024.100491.
**Not usable for numbers; qualitative trends only.**
- Each of its three specimen sets changes five settings at once:
  - nozzle 230/240/250 °C, bed 60/70/80 °C;
  - speed 60/50/40 mm/s;
  - layers 0.4/0.3/0.2 mm;
  - infill 50/70/90 %.

  No effect can be attributed to any one of them.
- Its PETG values are implausible:
  - Tension is 26 / 40 / 45 MPa, compression 73 / 82 / 95 MPa, so compression/tension is 2.1–2.8.
  - The moduli in its text are 5–9 GPa in tension and 15–19 GPa in compression, while its own
    stress-strain curves have slopes of about 1.9 GPa.
  - Every curve is a straight line to exactly 5 % strain and then breaks. PETG yields and
    flows; it doesn't do that.
  - Its "parameters vs compressive strength" graph shows strength falling as infill rises, the
    opposite of its own text.
  - Several references are clearly not real (for example "J. Doe et al.", "A. Smith, B. Jones").
- What survives: in both materials, hotter nozzle and bed, slower printing and thinner layers
  went with stronger parts. Other work agrees with that for interlayer bonding. It also dried
  the filament before printing.

## What [B] measured (in the layer plane)

| Infill | Pattern | Tension (MPa) | Compression (MPa) | Compression / tension |
|---|---|---|---|---|
| 100 % | — | 31.9 | 21.1 | 0.66 |
| 75 % | grid / rectilinear / honeycomb | 27.0–27.3 | 21.8–22.5 | 0.80–0.83 |
| 75 % | triangle | 22.2 | 24.0 | 1.08 |
| 75 % | concentric | 28.5 | 19.0 | 0.66 |
| 50 % | grid / rectilinear / honeycomb | 23.2–24.3 | 16.8–17.5 | 0.70–0.73 |
| 50 % | triangle | 19.8 | 18.2 | 0.92 |
| 25 % | grid / rectilinear / honeycomb | 17.4–18.5 | 10.5–11.3 | 0.59–0.61 |
| 25 % | triangle | 14.6 | 12.6 | 0.86 |
| 25 % | concentric | 19.3 | 8.2 | 0.42 |

What follows from it:
- **Printed PETG is not stronger in compression than in tension, at least in the layer plane.**
  The ratio is 0.6–0.83 for the line patterns, 0.66 for solid, and only reaches 1 for triangles
  at high infill. A bulk amorphous polymer yields at about 1.2–1.3× its tensile stress in
  compression, but printed lines buckle and split apart sideways. That is general polymer
  knowledge, not from these papers. The rigid-profile FEM reports suggested 1.5× tension or 50
  MPa; that is not supported.
- **Infill matters more for compression than for tension.** From 25 to 75 % infill, tension
  rises by about 1.5× and compression by about 2×. Infill accounts for about 75 % of the
  variation in tension and about 90 % in compression; the pattern accounts for most of the rest.
- **The pattern matters, oppositely for the two loads.**
  - Lines along the load (concentric, which is what perimeters are) are best in tension and
    worst in compression.
  - Triangles, a lattice that braces itself, are best in compression and worst in tension.
  - Grid, rectilinear and honeycomb behave almost the same.
  - Gyroid wasn't tested. Like triangles, it is a self-bracing lattice, so it should be at least
    as good in compression as the line patterns. That is an expectation, not data.
- **The returns diminish.** All of [B]'s fits have a negative quadratic term in infill.
- **The knockdown on tensile strength matches ours.** Relative to [B]'s solid 31.9 MPa,
  grid/rectilinear tension is 0.55–0.58 at 25 %, 0.73–0.76 at 50 % and 0.85 at 75 %. That
  supports the default profile's 0.6 at 20 % gyroid. For a part whose plates print solid (the
  rigid profile), 0.8 sits between the 75 % and solid values. One caveat: [B]'s dog-bones are
  3.2 mm thick with 2.4 mm of solid skin, so its "25 %" specimens are mostly solid. A block
  that is mostly infill would lose more.

## What neither paper covers

- **Tension across the layers** (delamination). This is what fails `x_motor_mount`, and it's
  where printed parts are weakest. We assume 20 MPa solid, half the in-plane value.
- **Compression across the layers.** Cadder doesn't judge it, which is reasonable: it pushes
  the layers together.
- **Confined compression**, for example under a screw head or in a re-entrant corner. Material
  held on all sides takes more than an unconfined cylinder does. That makes the in-plane
  figures conservative for local bearing, by an amount nobody measured.
- **Creep** (our `sustained_factor` 0.5), temperature, moisture, and gyroid infill.
- **The 0.6 mm nozzle and 0.3 mm layers.** [B] printed 0.2 mm layers. Wider lines in thicker
  layers usually bond at least as well per area, but that is not shown here.

## What we take for the FEM

Cadder's PETG material has a single in-plane strength, used for tension and, by default, for
compression. Each profile's strength factor scales both. Set the compression value from [B]'s
ratio: **`strength_transverse_compression_mpa = 28` (0.7 × the 40 MPa in-plane tension)**.
- 0.7 sits between [B]'s solid 0.66 and its 75 % grid/rectilinear 0.80–0.83.
- It is conservative for gyroid, which is probably better than the line patterns.
- Its plausible range is 0.6–0.85.

| Profile | Strength factor | In-plane tension | Compression now (= tension) | **Compression, estimated** | Sustained (× 0.5) | Allowed at SF 3, sustained |
|---|---|---|---|---|---|---|
| `default` (3 perimeters, 20 % gyroid) | 0.6 | 24 MPa | 24 MPa | **16.8 MPa** | 8.4 MPa | 2.8 MPa |
| `rigid` (5 perimeters, 40 % gyroid) | 0.8 | 32 MPa | 32 MPa | **22.4 MPa** | 11.2 MPa | 3.7 MPa |
| `fine` (4 perimeters, 100 %) | 0.9 | 36 MPa | 36 MPa | **25.2 MPa** | 12.6 MPa | 4.2 MPa |

How to read these numbers:
- **Default profile:** the 16.8 MPa holds near a surface, inside the 1.8 mm walls. A
  compressive peak deep in the 20 % infill core would be overrated: [B]'s 25 % specimens
  suggest about 13–14 MPa when scaled to our tension. The single strength factor can't show
  that compression loses more to sparse infill than tension does.
- **Compressive hot spots** reported so far sit in sharp re-entrant corners beside screw seats
  (Y motor mount, Y idler mounts).
  - They grow with every finer mesh. They are singularities, not real stress: a fillet fixes
    them, a material number doesn't.
  - The material there is confined, which this estimate ignores.
  - Under the 0.7 ratio they read 1/0.7 ≈ 1.43× higher than now, so their checks get worse.
- **What would replace this estimate:** a compression test of our own print. Cubes of about
  13 mm, printed with our profiles, crushed in the layer plane. Do it alongside the delamination
  test the strength factors already wait for.

## What we take for print profiles

- **Infill is the lever for compression and bearing:** around screw bosses and on feet that
  get clamped. Perimeters are the lever for tension and bending along walls and plates.
- **Gyroid stays the right pattern.** It is self-bracing like triangles (best in compression in
  [B]), has no weak direction in the plane, and doesn't stack lines exactly on each other.
  Avoid concentric infill in parts that take compression.
- **More than about 75 % infill adds little.** For dense regions, use enough perimeters that
  the stressed sections print solid (the `rigid` profile's idea) rather than 100 % infill.
- **Interlayer bonding:** print hot (about 245–250 °C), keep the outer walls slow, keep the
  part cooling fan low, and dry the filament. This is qualitative, from [A] and common
  practice. It is the only lever on the across-layer strength, which governs `x_motor_mount`.
