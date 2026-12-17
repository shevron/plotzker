# X + Y bring-up guide (T2.2, T2.3, T2.5)

**Goal:** the X motor, both Y motors and the three endstops run from the Creality V4.2.2; the
gantry homes square, travels 410 × 540 mm and runs both axes together without losing steps.

**Starting point:** the gantry (no tool head) and both Y drives are assembled, and X worked on the
bench ([`x-axis-bringup.md`](x-axis-bringup.md)). Pin facts: [`controller.md`](controller.md).

> **Rules.** (1) Plug or unplug motors and endstops only with 24 V **and** USB off. (2) Keep a hand
> on the PSU switch whenever something moves: the software can't be relied on to stop a move.
> (3) **Never send a bare `G28`**: it also homes Z, which has no endstop. Use `G28 X Y`.
> (4) Move the gantry slowly by hand: turning motors feed current back into the board.
> (5) Heaters, fan and thermistor connectors stay empty.

Front is the side with the Y idlers and endstops, rear the side with the Y motors. Left and right
are as seen from the front.

## 1. Check the mechanics (power off)

1. Push the gantry over its whole travel, both ends together: smooth, nothing touches.
2. Y belts: equal tension left and right (about the same pitch when plucked), straight on the pulleys.
3. Each Y trigger screw points to the front, meets its endstop lever, and has its lock nut.
4. **Loosen the set screws of both Y motor pulleys**, so the shafts turn inside them. They stay
   loose until the test asks you to tighten them: two Y motors turning against each other would
   twist the gantry.

## 2. Firmware

This build adds the second Y motor (on the E driver) and an endstop for each Y side.

```bash
uv run firmware/apply_config.py
```

```bash
pio run -d vendor/Marlin -e STM32F103RE_creality
```

With the motors unplugged, flash the newest `firmware-….bin` from the microSD card
([`x-axis-bringup.md`](x-axis-bringup.md) §4). Then open the monitor:

```bash
pio device monitor -b 115200 --echo --filter send_on_enter
```

Send `M502`, then `M500` (X stays at 80 steps/mm). `M119` must list `x_min`, `y_min` and **`y2_min`**.
Close the monitor.

## 3. Driver current

24 V on, **no motors plugged in**. Measure from each pot's metal screw to the power input's −.

| Driver | Pot | Set to | Was |
|--------|-----|--------|-----|
| X | `RP1` | leave (0.88 V) | 0.88 V |
| Y (left) | `RP2` | leave (0.88 V) | 0.88 V |
| E (right Y) | `RP4` | **turn down to Y's value** | 1.10 V |

Use a ceramic or plastic screwdriver and small steps. Switch everything off.

## 4. Wiring (24 V and USB off)

| Device | Board connector |
|--------|-----------------|
| X motor (right end of the gantry) | X motor |
| **Left** Y motor | Y motor |
| **Right** Y motor | **E** motor |
| X endstop (left end of the beam) | X− |
| **Left** Y endstop | Y− |
| **Right** Y endstop | **Z−** |
| — | Z motor: empty |

1. **Motor cables:** check each before plugging it in. At the board end, pins 1–2 and 3–4 each read
   a few ohms, and the two pairs are open to each other. If the pairs are 1–3 and 2–4, swap the two
   middle wires in one plug.
2. **Endstop cables:** at the endstop board only **V** and **S** are wired (**G** empty).
3. Label both ends of every cable, left and right above all.
4. **X cables move with the gantry:** leave slack for the full 540 mm, tie them to the gantry's
   right bracket, and keep them off the belts, pulleys and shafts. The Y cables are static.
5. Put the board on something that doesn't conduct and strain-relieve all cables.

## 5. Test

Power up: USB first, then 24 V, gantry and carriage in the middle. First repeat X's basic checks,
since its cables were moved:

```bash
uv run firmware/x_axis_test.py --only endstop --only margin --only direction --only homing
```

Then the whole system (you need calipers, hex keys or drill bits of 1.5–7 mm as gauges, the pulley
set screw key and a marker):

```bash
uv run firmware/xy_test.py
```

The script stops at the first failed check that later moves depend on, and saves a report in `build/`.

| Step | What happens | What you do |
|------|--------------|-------------|
| `endstops` | Reads all three switches | Press each lever alone |
| `margin` | Motors off | Push the gantry to the front until both switches click; measure both gaps (1.5 to 7 mm) |
| `rotation` | Both Y shafts make a quarter turn, twice (**pulleys loose**) | Check each shaft's top turns to the rear |
| `dry-homing` | Both Y shafts turn as if homing (**pulleys loose**) | Press the left lever, then the right too; each must stop its own motor |
| `jog` | Gantry moves 10 mm to the rear | **Tighten both pulleys first**; check both ends move together |
| `homing` | Homes Y, then X, then checks where each switch clicks | Watch |
| `square` | Homes, goes to Y = 20 | Measure both gaps; turn a trigger screw if they differ by more than 0.3 mm |
| `steps` | Moves Y from 20 to 120 | Measure the left gap at both |
| `travel` | Y in steps to 540, soft limit, all four corners | Confirm each move; watch the cables |
| `motion` | Rectangle, diagonals, circles and zigzags at 50, then 100 mm/s; then checks the switches for lost steps | Keep clear; feel the motors |

**The Y gap** is always measured beside the Y shaft, from the rear face of the front SK10 to the
front face of the gantry's front bearing block (not the printed bracket).

If `rotation` fails, the script names the setting to flip in
[`firmware/apply_config.py`](../firmware/apply_config.py); then repeat §2 and continue with
`--from rotation`. To repeat other parts, use `--only`, for example:

```bash
uv run firmware/xy_test.py --only square --only motion
```

**Success:** the report has no `FAIL`. Squareness of X to Y is checked later by drawing (T5.2).

## 6. Troubleshooting

| Symptom | Check |
|---------|-------|
| `Dual-Y firmware` fails | The new `.bin` didn't flash: only `.bin` on the card, new file name |
| A lever triggers the wrong switch | Left and right Y endstop plugs swapped (left Y−, right Z−) |
| A switch always reads triggered | Cable unplugged, or wired to G instead of V and S |
| One Y shaft doesn't hold or only buzzes | Coil pairs (§4); plug not seated; that driver's Vref |
| Left lever stops the right motor | Motor plugs swapped: left on Y, right on E |
| Shaft drags the loose pulley along | Set screw not out far enough; slacken that belt |
| `Homing Failed`, board halted | No switch reached within the travel, or the levers weren't both held in `dry-homing` (about 40 s). Power-cycle, USB too |
| Gantry twists or knocks | Power off at once. One pulley slips (set screw on the flat?) or one motor stalls |
| A switch "clicks" away from 0 after `motion` | That motor lost steps: belt tension, binding, Vref, loose pulley. Run `--only motion` again |
| Gaps keep changing between homings | Loose trigger lock nut, or an SK10 or Y mount that moves |

## 7. Record

Put the results (Y rotation settings, Vref, gaps, steps/mm) in [`controller.md`](controller.md), and
update T2.2, T2.3 and T2.5 in [`STATUS.md`](../STATUS.md).
