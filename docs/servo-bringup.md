# Pen servo bring-up guide (T2.4)

Done on 2026-11-27 (results in [`controller.md`](controller.md)); kept for rebuilding and re-testing.

**Goal:** the FT90M runs from the board's `BL_T` header, its `M280` values for horizontal, pen up
and pen down are known, and we know whether the board's 5 V rail can feed it (README §3.6).

**Not needed:** the pen holder, the Y axis, the baseboard. The X axis is used only by the last test
step, which can be skipped. Pin facts: [`controller.md`](controller.md); servo sizes:
[`hardware.md`](hardware.md).

> **Rules for the whole session.** (1) Plug or unplug the servo only with 24 V **and** USB off.
> (2) Keep a hand near the PSU switch whenever something moves. (3) Don't leave the servo stalled
> for more than a few seconds: it heats up.

## 1. What you need

FT90M with its single-sided horn and horn screw, 3 jumper wires, multimeter, tape, a phone camera, the board with the 24 V supply, micro-USB cable, microSD card.

## 2. Firmware

[`firmware/apply_config.py`](../firmware/apply_config.py) now sets `NUM_SERVOS 1`. Build and flash
as in [`x-axis-bringup.md`](x-axis-bringup.md) §4:

```bash
uv run firmware/apply_config.py
```

```bash
pio run -d vendor/Marlin -e STM32F103RE_creality
```

Copy the newest `vendor/Marlin/.pio/build/STM32F103RE_creality/firmware-….bin` to the microSD card
(as the only `.bin`), power on with it, wait 30 s. `M280 P0` in the serial monitor must answer
`Servo 0: …`.

Your saved settings stay on the board's EEPROM. If `M503` no longer shows `M92 X80`, send `M502`
and `M500`.

## 3. Wiring

> **Don't plug the servo's plug straight onto `BL_T`.** The header reads `G V IN G OUT`; the plug
> has ground, 5 V and signal next to each other, and the pins don't follow the labels (below).

On this board the servo signal (PB0) comes out on the pin labeled **`IN`**, not `OUT`.

| Servo wire (usual colors, check yours) | `BL_T` pin |
|----------------------------------------|------------|
| Brown: ground | `G` |
| Red: 5 V | `V` |
| Orange: signal | `IN` |

Use jumper wires, or move the contacts into a 5-pin housing.

Before connecting the servo, power the board and measure at the header: `G` has continuity to the
power input's − (power off for this one), and `V` to `G` reads about 5 V. Check it with 24 V on and
USB unplugged too: the servo must be fed by the board's own regulator, not only by USB.

## 4. Test

Close any serial monitor, then:

```bash
uv run firmware/servo_test.py
```

| Step | What happens | What you do |
|------|--------------|-------------|
| `center` | Servo swings S83–S97, then to S90 | Confirm it moves. Stand the servo on its base, shaft up, taped to the table, long side away from you, shaft at the near end. Fit the horn pointing left, square to the body; trim the S value |
| `range` | Center, pen up and pen down, about 23° either side | Say whether the tip moves away from you (up in the holder); photograph each position from straight above |
| `cycle` | 50 up/down cycles | Watch; feel the temperature |
| `stall` | 6 pushes of 3 s | Hold the horn; read the voltage at `V` |
| `motor` | Cycles while the X axis runs (homes first) | Watch; skip if the X axis isn't wired |

> **One `S` unit turns our FT90M about 3.3°**, not 1° (measured from photos; cause not
> established). 23.4° is 7 units: S83 and S97 around S90. Don't send values far from 90.

Put the three photos in `photos/servo/` (git-ignored). The angle between the horn in each end photo
and in the center photo should be about 23.4° (measured: 22.5° up at S83, 23.9° down at S97). If it
isn't, correct the offset from center and check it with `--only range --center … --up … --down …`. The final values are set on the
assembled pen holder.

The servo is released (`M280 P0 S-1`) when the script ends, and the report is saved in `build/`.

To repeat only part of it, give the values already found, for example:

```bash
uv run firmware/servo_test.py --only stall --center 90 --up 83 --down 97
```

## 5. Check without USB

USB may help power the board's logic and hide a weak 5 V rail. Until SD printing is enabled (T2.2)
there is only a partial check: with 24 V on, send `M280 P0 S90`, hold the horn, send `S97`, and **unplug USB while the servo pushes**. If it keeps pushing, the board survived; if it
goes limp, it reset. This misses the current peak at the start of a move, so repeat the stall from
an SD file once SD works.

## 6. If something fails

| Symptom | Check |
|---------|-------|
| `Servo support in the firmware` fails | The new `.bin` didn't flash (the bootloader ignores a repeated file name) |
| Servo doesn't move | Signal on `IN`, not `OUT`; common ground; `V` at 5 V. In the serial monitor, send `M280 P0 S83`, then `S97`: the horn should turn about 47°. If it doesn't, check the signal wire's contact at the servo end, or try the FS90 |
| Servo jitters or buzzes | Loose jumper; end value pushing against something |
| The board resets (`FAIL No reset`) | The 5 V rail can't feed the servo: add a 5 V buck converter from 24 V for the servo's red wire, with a common ground; keep the signal on `IN`. Don't join its output to the board's `V`. Then run the test again |

## 7. Record

Put the header wiring, the three `M280` values, the voltages and the 5 V decision in
[`controller.md`](controller.md) and mark T2.4 in [`STATUS.md`](../STATUS.md). While the servo is
out, also measure the **horn thickness** and the **spline height** above the boss (*assumed* 1.8 /
3 mm) for [`hardware.md`](hardware.md).
