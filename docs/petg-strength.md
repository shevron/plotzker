# PETG strength: tension, compression and print settings

What published tests say about printed PETG in tension and compression, and how print settings
change it. Also what we take from that for the FEM material (`src/plotzker/materials.toml`) and
the print profiles (`src/plotzker/profiles/`). Revised 2026-12-06. Everything here stays
*assumed* until we test our own prints.

## Summary

- **Solid printed PETG is about as strong in compression as in tension, or a little stronger:
  55–70 MPa against 40–48 MPa.** Four independent labs and the bulk value agree. One lab
  measured about a third of that, twice; we treat it as an outlier (see below).
- **Sparse infill costs compression far more than tension.** At 25–40 % infill, compression
  falls to 0.4–0.6 of tension. Every source that varied infill agrees on that.
- **For the FEM:** solid in-plane compression = **1.2 × the in-plane tension**, i.e. 48 MPa
  next to our assumed 40 MPa. That is still below every independent measurement. The caveat for
  sparse infill is in the last section.

## Sources

Quality: ★★★ = trustworthy numbers, ★★ = usable with care, ★ = trends only, ✗ = not usable.

| # | Source | What was tested | PETG results | Quality |
|---|---|---|---|---|
| 1 | Pérez Mendoza et al., *Microsc. Microanal.* 30 (S1) 2024, doi:10.1093/mam/ozae044.287 (conference abstract) | Sunlu PETG, Bambu X1C, 0.4 mm nozzle, 0.2 mm layers, 250 °C, rectilinear 45°, 0.8 mm walls; ASTM D638 / D695 / D790 | 100 % infill: tension **48.4**, compression **60.7**, flexure 82.5 MPa. 40 % infill: 35.3 / **13.4** / 71.3 MPa | ★★ (no SDs, n or orientation; its text also says 45 % for the 40 % set) |
| 2 | Azcaray, Gomez-Lendinez, Tarancón, Tejado & Braun, *Appl. Sci.* 16 (2026) 9401, doi:10.3390/app16199401 | Winkle PETG (datasheet tensile 50.4 MPa), dried 4 h at 65 °C; enclosed Ender 3 V3, 0.4 mm nozzle, 0.2 mm layers, 240 °C, 100 % rectilinear. Solid (density 1.27–1.28, no measurable voids). D695 prisms 12 × 12 × 24 mm, D638 type IV, D5045 SENB; n = 3, extensometer for tension | **Compression**, filaments along the load: **69.4 ± 0.9 MPa** (0.2 % yield 63.7), E 3.08 GPa. Load across the layers: **62.6 ± 2.3 MPa** (yield 58.0), E 2.98 GPa; failure by barrelling with whitening and delamination. **Tension**, flat, rasters along the load: **41.7 ± 1.6 MPa** (yield 33.7), E 1.89 GPa, ductile. Rasters across the load: **12.3 ± 0.1 MPa**, E 1.41 GPa, brittle. K_IC 2.98 / 1.48 MPa√m | ★★★ (one section states the compression orientation the other way round, but the failure modes and discussion settle it, and the two differ by only 10 %) |
| 3 | IOP *J. Phys.: Conf. Ser.* 3058 012008, "Enhancing Mechanical Properties of PETG by Optimization …" | 100 % infill, cubic pattern | Compressive yield **60.9 MPa**, plateau 56.4 MPa | ★ *unverified* (search summary; not read) |
| 4 | SDSU thesis, "Mechanical Properties Evaluation of 3D Printed PETG and PCTG Polymers" (openprairie.sdstate.edu, etd2/1846) | ASTM D695, two vendors, several print temperatures | Ultimate compression **51.8** and **38.2 MPa** (by vendor), up to 54.1 MPa with print temperature | ★ *unverified* (HTTP 403; search summary only). The vendor spread is the lesson |
| 5 | Budziński & Federowicz, *Materials* 18 (2025) 3794, doi:10.3390/ma18163794 | Bambu A1, 0.4 mm nozzle, 0.2 mm layers, 235 °C, rectilinear 10–50 %; 40 mm cubes, n = 6 | Peak force only: 12.4 kN at 10 %, 44.1 kN at 50 %. Over the 1600 mm² face that is **7.8 MPa** and **27.6 MPa**, linear in infill. Very low scatter | ★★ for the infill trend (no tension, orientation not stated) |
| 6 | Petousis, Vidakis et al., *Polymers* 15 (2023) 3926, doi:10.3390/polym15193926 | Their own PETG filament (Felfil pellets), 100 % infill, ASTM D695, 5 crosshead speeds | Values only in figures (not read). Strength and stiffness rise with strain rate. The D695 specimens failed by **flexural buckling**, sometimes with kinking | ★ (failure mode only) |
| 7 | Kumaresan et al., *Int J Adv Manuf Technol* (2023), doi:10.1007/s00170-023-12155-w | Polylite PETG, Raise3D N2 Plus, 0.2 mm layers, 240 °C; 5 patterns × 25/50/75 % plus 100 %; D638 dog-bones flat, D695 cylinders printed lying down; n = 5 | Solid: tension **31.9**, compression **21.1 MPa**. 75 % grid/rectilinear: 27 / 22 MPa. 25 %: 18 / 11 MPa. Moduli implausible (tensile 0.3–0.8 GPa) | ★ for absolute compression (see below); ★★ for trends with infill and pattern |
| 8 | Kumaresan & Kanny, *Polymers* 17 (2025) 3175, doi:10.3390/polym17233175 | **Same lab, printer and PETG as 7**, 0.1 mm layers, 50 % infill, rectilinear/concentric/lines at several raster angles; n = 5 | Tension 12.9–43.1 MPa, compression **20.3–25.9 MPa** | ★ (same method as 7, so not independent; abstract maxima come from different specimens) |
| 9 | Lakshman Sri et al., *Chem. Phys. Impact* 8 (2024) 100491, doi:10.1016/j.chphi.2024.100491 | Three sets that each change nozzle and bed temperature, speed, layer and infill at once | Tension 26–45, compression 73–95 MPa | ✗: every stress-strain curve is a straight line to exactly 5 % strain; its moduli contradict its own curves; one graph runs opposite to its text; several references are not real. Trends only: hotter and slower went with stronger |
| 10 | CNC Kitchen (Stefan Hermann), "TESTING 3D printed INFILL PATTERNS for their STRENGTH", YouTube, 27 Jul 2018 (youtube.com/watch?v=upELI0HmzHc); transcript and the result chart read from the video | **PLA** (Formfutura Premium), Prusa i3 Mk2s, 0.15 mm layers. 22 mm cubes with 1 perimeter and 3 top/bottom layers (0.45 mm shell), 10 % infill adjusted so all cubes weigh about the same. Crushed from the top (along the stacking axis) and from the side; one cube each. His machine stalls at about 350 kg | Failure load, top / side, in kg: rectilinear 309 / 191, grid ≥352 / ~203, triangle ≥357 / ~238, line ≥340 / ~207, honeycomb ≥343 / ~192 (≥ = stalled), cubic ~265 / ~272, 3D honeycomb ~277 / ~230, gyroid ~263 / ~263. Failure is buckling of the shell, held up by the infill | ★★ for comparing patterns (one specimen each, PLA, 10 %, values read off a chart); not a material value |
| — | Bulk PETG: Perspex/Trinseo sheet data; MakeItFrom | Extruded or molded material, not printed | Tensile yield **51.5 MPa** (ISO 527); compressive ("crushing") strength **55 MPa** (test standard not given) | ★★ tension; ★ compression |

### Why sources 7 and 8 look like outliers

- Their solid compressive strength (21 MPa) is a third of the four other measurements (52–70 MPa) and of the bulk value (55 MPa).
- It is also below their own solid tensile strength. That is the opposite of how a glassy polymer behaves: compression has no crack opening, and yield rises with pressure.
- The likely cause is the method: ASTM D695 cylinders printed lying down, with lines along the axis.
  - Source 6 saw D695 PETG specimens fail by flexural buckling. A specimen that buckles, or whose rasters kink, reports the collapse of the specimen, not the material's strength.
  - The reported "strength" may also have been read early on a ductile curve. Not proven: their papers don't show the curves or define the value.
- Their **trends** are still useful:
  - infill matters more for compression than for tension;
  - triangles are the best pattern in compression and concentric lines the worst;
  - grid, rectilinear and honeycomb behave alike.

## What the sources agree on

1. **Solid prints: compression ≥ tension.**

   | Source | Compression / tension |
   |---|---|
   | Pérez Mendoza | 1.25 |
   | Azcaray 2026 | 1.5–1.7 against tension along the rasters (1.9 at 0.2 % yield) |
   | Bulk | about 1.07 |

   Absolute solid compression is 52–70 MPa from four sources. Tension is 40–48 MPa in-plane for good prints, and 32–35 MPa in weaker studies.
2. **Sparse infill hits compression much harder than tension.**
   - Pérez Mendoza at 40 %: compression 13.4 MPa against tension 35.3 MPa (ratio 0.38).
   - Kumaresan at 25 %: ratio 0.6.
   - Budziński: compression linear in infill from 10 to 50 %, about 0.5 MPa per % of infill (40 mm cubes, so mostly infill).

   A compression-loaded region in sparse infill crushes its lattice long before solid material would yield.
3. **The infill pattern matters, oppositely for the two loads.**
   - Lines along the load (perimeters, concentric) are best in tension and worst in compression.
   - Self-bracing lattices (triangles, so probably gyroid too) are best in compression.
   - Grid, rectilinear and honeycomb are close to each other.
   - CNC Kitchen's crush test (source 10, PLA, 10 % infill, thin shell) settles the gyroid
     question for low infill:
     - **2D patterns** (rectilinear, grid, triangle, line, honeycomb) take the most crushed from
       the top, but are **30–45 % weaker from the side**.
     - **Gyroid and cubic are isotropic**: the same from the top and from the side.
     - Gyroid is about 15–25 % below the best 2D patterns from the top, but **10–40 % above
       them from the side**. 3D honeycomb is a little worse than gyroid sideways.
   - At low infill, a crushed part fails by **buckling of its shell**, which the infill holds up.
     So the walls and how well the infill braces them set the capacity, not the material's
     compressive strength.
4. **Large spread between filaments and labs.** Two vendors differed by 26 % (SDSU). Print temperature matters a little: hotter bonds better (sources 4 and 9).
5. **Our tension knockdown fits.** Infill at 20–25 % keeps about 0.55–0.6 of the solid tensile strength (Kumaresan). That supports the default profile's 0.6, with the caveat that those dog-bones are mostly solid skin.

## What none of them covers

- **Tension across the layers** (delamination), measured directly along the build axis. This is
  what fails `x_motor_mount`.
  - The closest data is Azcaray's flat specimens with the rasters across the load. There the
    load crosses the welds between neighbouring beads of a layer: **12.3 MPa**, brittle, 30 % of
    the along-raster value.
  - A weld between layers is the same kind of bond, and usually no stronger.
  - **We assume 20 MPa** (`strength_axial_mpa`): 1.6× that measurement. **This is the
    assumption most likely to be optimistic.** At 12.3 MPa, delamination readings would rise
    by 1.6×.
  - It also means in-plane tension *across* the infill lines is far below the 40 MPa we assume
    for "in-plane". That holds wherever perimeters don't run along the load. Around holes and
    along edges they do, which is why the in-plane value is defensible there.
  - Both need a decision of their own (see below).
- **Compression across the layers.** Cadder doesn't judge it, rightly: in Azcaray's tests it
  reached 62.6 MPa, only 10 % below compression along the filaments. Once the voids close,
  compression bypasses the welds.
- **Confined compression** under a screw head or in a re-entrant corner. It is stronger than any
  uniaxial test, by an amount nobody measured.
- **Creep** (our `sustained_factor` 0.5), heat, moisture, gyroid infill, and the 0.6 mm nozzle
  with 0.3 mm layers.

## Tension across welds: an open question

Azcaray's 12.3 MPa across the bead welds is a single, well-made measurement (n = 3, variation
1 %), against our 20 MPa assumed across the layers. The difference matters:
- `x_motor_mount` already fails in that mode (137 %);
- the Y motor mount's old failure mode was this one too.

Before changing `strength_axial_mpa`, find a second source for tension across the layers (Z
direction) of solid PETG, or test our own. Our profile prints hotter and slower than theirs,
in thicker layers, from a different filament. Until then, read every delamination reading as
possibly about 1.6× low.

## What we take for the FEM

Set **`strength_transverse_compression_mpa = 48`** for PETG: 1.2 × the 40 MPa in-plane tension.
- It sits between the bulk ratio (about 1.07) and the printed ones (1.25–1.7).
- As an absolute value it is below every independent solid measurement (52–70 MPa) and 17 %
  below Azcaray's 0.2 % yield across the layers (58 MPa), so it leaves room for the spread
  between vendors.
- Compression barely depends on orientation (Azcaray: 10 %), so one value for "in-plane" is
  fair. Cadder doesn't check compression across the layers, which is justified by the same
  data.
- Each profile's strength factor applies on top, as it does for tension.

| Profile | Strength factor | In-plane tension | Compression now (= tension) | **Compression, estimated** | Sustained (× 0.5) | Allowed at SF 3, sustained |
|---|---|---|---|---|---|---|
| `default` (3 perimeters, 20 % gyroid) | 0.6 | 24 MPa | 24 MPa | **28.8 MPa** | 14.4 MPa | 4.8 MPa |
| `rigid` (5 perimeters, 40 % gyroid) | 0.8 | 32 MPa | 32 MPa | **38.4 MPa** | 19.2 MPa | 6.4 MPa |
| `fine` (4 perimeters, 100 %) | 0.9 | 36 MPa | 36 MPa | **43.2 MPa** | 21.6 MPa | 7.2 MPa |

How to read these values:
- **They hold within the solid walls.** Every compressive hot spot reported so far sits at a
  surface, in a corner beside a screw seat. The walls are 1.8 mm on the default profile and
  3 mm on the rigid one.
- **A compressive peak deeper than the walls, in the infill core, is overrated.** The sources
  put 20–40 % infill at 0.4–0.6 of tension: about 10–14 MPa effective for the default profile,
  not 28.8. Cadder applies one strength factor to everything, so it can't show this. When an
  analyst reports compression deeper than one wall thickness, judge it against the lower value
  by hand. Where a part must take compression or bearing inside, give it more perimeters, or
  locally solid infill.
- **Effect on the open checks.** The compression readings fall by 40/48: about 0.83×.
  - Y motor mount: 75 % → about 63 %.
  - Y idler mounts: about 96 % → 80 % (left) and 107 % → 89 % (right).
  - These corner peaks are still singularities that grow on finer meshes. The fillets stay
    worth doing.
- **Our own test would settle it.** Crush about 13 mm cubes printed with our profiles, solid
  and with real infill, in the layer plane. Do it alongside the delamination test the strength
  factors already wait for. The plan, with coupons and home-made rigs, is in
  [`petg-tests.md`](petg-tests.md).

## What we take for print profiles

- **Infill is the lever for compression and bearing:** screw bosses, clamped feet, seats. With
  sparse infill a region loaded in compression is 2–3× weaker than its walls. Perimeters are the
  lever for tension and bending along walls and plates.
- **Make bearing regions solid,** with enough perimeters (the `rigid` profile's approach) or a
  local modifier, rather than counting on 20 % infill.
- **Keep gyroid.** It is self-bracing, the property that made triangles best in compression.
  CNC Kitchen measured it equally strong from the top and the side, while 2D patterns lose
  30–45 % from the side. Our parts are loaded in every direction, so its few percent less on
  the best axis is the right trade. Avoid concentric infill where parts take compression.
- **How much sparse infill takes in compression.** CNC Kitchen's 10 % cubes failed at 263–309 kg
  over 22 × 22 mm. That is **5–6 MPa** averaged over the section, shell included, in PLA, which
  is stiffer than PETG.
  - Budziński's 10 % PETG cubes: 7.8 MPa.
  - Our default 20 % gyroid core under a screw head or a clamped foot is in the 5–14 MPa
    range, not the 28.8 MPa of solid walls.
  - Size bearing areas accordingly, or make them solid.
- **Perimeters before infill.** CNC Kitchen's earlier video (referred to in source 10) found
  extra perimeters usually a more efficient use of plastic than extra infill. That is the
  `rigid` profile's approach.
- **More infill than about 75 % adds little** to tension. Prefer walls thick enough that
  stressed sections print solid.
- **Interlayer bonding:** print hot (about 245–250 °C), keep outer walls slow and the part
  fan low, and dry the filament. That is the only lever on across-layer strength, which
  governs `x_motor_mount`.
- **Filament brand matters**: up to 26 % between two vendors. Stick to one, and test that one.
