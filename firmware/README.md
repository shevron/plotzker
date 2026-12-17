# Firmware

Marlin 2.1.x for the Creality V4.2.2 (`BOARD_CREALITY_V422`, GD32F303). We keep a script that
applies our settings to a stock Marlin checkout instead of a copy of Marlin's files.
Marlin is GPL-3.0: any Marlin file or diff added here stays under that license (README §8).

**Tested:** tag `2.1.2.5` with `apply_config.py`: `pio run -e STM32F103RE_creality` compiles
(with the servo: flash 15.2 %, RAM 7.6 %; flashed 2026-11-27). Flashed from microSD to the GD32F303 board; `M115` answers, the X motor moves and `G28 X` homes
(2026-11-26). Repeatability, travel and steps/mm are measured too (results in
[`docs/controller.md`](../docs/controller.md)).

Run from the project folder; `vendor/` is git-ignored.

```bash
uv tool install platformio                     # once
git clone --branch 2.1.2.5 https://github.com/MarlinFirmware/Marlin.git vendor/Marlin
uv run firmware/apply_config.py                # configures vendor/Marlin
pio run -d vendor/Marlin -e STM32F103RE_creality
```

Flash from a FAT32 microSD card: copy `vendor/Marlin/.pio/build/STM32F103RE_creality/firmware-….bin` to its top
folder and power the board on (guide [`x-axis-bringup.md`](../docs/x-axis-bringup.md) §4). Then
`pio device monitor -b 115200`, and `M502`, `M500`.

## X-axis test and calibration

`uv run firmware/x_axis_test.py` walks through the bring-up tests over USB (endstop, trigger margin,
direction, homing, steps/mm with `M92`/`M500`, repeatability, travel and soft limit) and writes a
report to `build/`. Distances are caliper readings of the gap between the left bracket and the
carriage plate ([picture](../docs/x-axis-measure.svg)). `--from STEP` and `--only STEP` repeat part
of the test. `--port` and `--cycles` override the defaults. Close the serial monitor first.
Run on the real board; also tested against a simulated one (`tests/test_x_axis_test.py`).

## X + Y test

`uv run firmware/xy_test.py` tests the assembled machine (guide
[`xy-bringup.md`](../docs/xy-bringup.md)): endstops, Y motor rotation and homing logic with the Y
pulleys loose, homing, gantry squareness, Y steps/mm, travel, and both axes together with a check
for lost steps. Same options and [`bench.py`](bench.py) as the X-axis test. Not run on the real
board yet; tested against a simulated one (`tests/test_xy_test.py`).

## Pen servo and 5 V test

`uv run firmware/servo_test.py` centers the horn, shows pen up and down for top-down photos,
cycles and stalls the servo and watches for a board reset (guide
[`servo-bringup.md`](../docs/servo-bringup.md)). It takes the same `--port`, `--from` and `--only`
options and shares [`bench.py`](bench.py) with the X-axis test. The signal wire goes on the
`BL_T` pin labeled `IN`. Run on the real board (all but the
`motor` step); also tested against a simulated one (`tests/test_servo_test.py`).

## What `apply_config.py` sets (X, dual Y and pen servo)

| Setting | Value | Why |
|---------|-------|-----|
| `MOTHERBOARD` | `BOARD_CREALITY_V422` | the board |
| `SERIAL_PORT`, `BAUDRATE` | `1`, `115200` | the CH340 USB port |
| `EXTRUDERS`, `TEMP_SENSOR_0`, `TEMP_SENSOR_BED` | `0` | heaters stay disabled (README §7.1) |
| `X_`, `Y_`, `Y2_`, `Z_DRIVER_TYPE` | `A4988` | HR4988 (sticker `H8`); Marlin has no HR4988 type |
| `FAN_SOFT_PWM` | on | required by the board's pin definition |
| `EEPROM_SETTINGS` | on | `M500` saves to the board's EEPROM |
| `DEFAULT_AXIS_STEPS_PER_UNIT` | `{ 80, 80, 400 }` | GT2, 20T, 1/16 |
| `DEFAULT_MAX_FEEDRATE` / `_ACCELERATION` | `{ 100, 100, 5 }` mm/s / `{ 500, 500, 100 }` mm/s² | gentle |
| `HOMING_FEEDRATE_MM_M` | 20 mm/s on X and Y | slow homing |
| `X_BED_SIZE`, `Y_BED_SIZE` | 410, 540 | travel (`X_MAX_POS`, `Y_MAX_POS` follow) |
| `INVERT_Y_DIR` | `false` | *assumed*: the left Y motor is wired and turns like the X motor (rotation test) |
| `INVERT_Y2_VS_Y_DIR` | on | the right Y motor faces the other way (rotation test) |
| `Y_DUAL_ENDSTOPS`, `Y2_USE_ENDSTOP` | on, `_ZMIN_` | each Y side homes to its own switch; the right one is on Z−. Z has no endstop: never send a bare `G28` |
| `NUM_SERVOS` | 1 | the pen servo on `BL_T` (SERVO0, `M280 P0`) |
| `PINS_DEBUGGING` | on | `M43` |
| `AXIS_RELATIVE_MODES` | 3 elements | required when `EXTRUDERS` is 0 |

With `EXTRUDERS 0` Marlin wants **3-element** axis arrays (no E value); a 4th one fails the build.

**Bench results (2026-11-26):** `X_MIN_ENDSTOP_INVERTING false` and `INVERT_X_DIR false` (both
Marlin defaults) are right, with the endstop wired normally closed (module pins V and S,
[`docs/controller.md`](../docs/controller.md)).
**Dual Y** compiles (2026-12-16: flash 15.4 %, RAM 7.7 %); not flashed yet. **Later (T2.2):** SD card.
