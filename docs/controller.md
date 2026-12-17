# Controller: Creality V4.2.2

The plotter's controller (STATUS D41). Facts from the user's photo of the board (2026-11-25) and
Marlin 2.1.2.5's `pins_CREALITY_V422.h`. On the bench only the X driver,
the X− input and the servo output are verified.

## What the board has

| Feature | Observed | Notes |
|---------|----------|-------|
| MCU | GigaDevice **GD32F303** | STM32F103 compatible; the `STM32F103RE_creality` build runs on it (flashed 2026-11-26) |
| USB | micro-USB, CH340 serial chip | 115200 baud |
| Drivers | 4 soldered (X, Y, Z, E), sticker on the SD slot **`H8`** | HR4988 per Marlin's key (chips under heatsinks, unread); `X_DRIVER_TYPE A4988`; 1/16 microstepping |
| Current setting | trim pots RP1 (X), RP2 (Y), RP3 (Z), RP4 (E) | sense resistors `R150` (0.15 Ω): I = Vref / 1.2 |
| Motor supply | 100 µF **35 V** capacitors, TVS diodes, blade fuse | input marked 24 V DC |
| Endstops | X−, Y−, Z−: **2-pin** (user) | Ender 3 cable: 2 pins at the board; at the endstop module wire **V** and **S** (G empty): normally closed |
| `BL_T` header | `G V IN G OUT` | Measured: SERVO0 (PB0) is on the pin labeled `IN` (not `OUT`, as the labels and pin file suggest); `OUT` didn't follow PB0 or PB1 |
| Other | microSD (flashing and files), I²C EEPROM, 10-pin LCD connector | heater, fan and thermistor connectors stay empty |

Board outline, holes and height: not measured yet (T3.32).

## Pins (`BOARD_CREALITY_V422`)

| Function | Pins |
|----------|------|
| X step / dir | PC2 / PB9 |
| Y step / dir | PB8 / PB7 |
| Z step / dir | PB6 / PB5 |
| E step / dir (Marlin: `E0`) | PB4 / PB3 |
| Enable (all drivers share it) | PC3 |
| X−, Y−, Z− | PA5, PA6, PA7 |
| SERVO0 / probe input | PB0 / PB1 |
| Heater, bed, fan | PA1, PA2, PA0 |
| UART3 TX / RX (LCD connector) | PB10 / PB11 |

## Planned allocation

| Function | Driver / pin | Marlin setting |
|----------|-------------|----------------|
| X motor | X driver | — |
| Y motor (left) | Y driver | — |
| Y2 motor (right) | E driver | `Y2_DRIVER_TYPE`, `INVERT_Y2_VS_Y_DIR` (the Y motors face opposite ways) |
| X home | X− | `X_HOME_DIR -1` |
| Y home (left) | Y− | `Y_DUAL_ENDSTOPS` |
| Y2 home (right) | Z− input | `Y2_USE_ENDSTOP _ZMIN_`; Z then has no endstop, so never send a bare `G28` |
| Pen lift servo | `BL_T` IN (PB0) | `NUM_SERVOS 1`, `M280 P0 S<angle>` |
| Optional stepper Z | Z driver; endstop input to be chosen (`BL_T` IN carries the servo) | |
| Optional solenoid | fan or heater MOSFET | `M42`; flyback diode |
| Heaters | **disabled**: `EXTRUDERS 0`, `TEMP_SENSOR_* 0`; nothing connected | |

All motors share one enable line: they hold and release together. There are no spare drivers
for a pen changer.

## Factory Vref

Read by the user (2026-11-27), before any adjustment (I = Vref / 1.2):

| Driver | Pot | Vref | Current |
|--------|-----|------|---------|
| X | RP1 | 0.88 V | 0.73 A |
| Y | RP2 | 0.88 V | 0.73 A |
| Z | RP3 | 0.90 V | 0.75 A |
| E (Y2) | RP4 | 1.10 V | 0.92 A |

## Bench results (X axis, 2026-11-26)

- Flashed from microSD; X motor on the X driver holds and moves; direction right
  (`INVERT_X_DIR false`).
- X driver Vref **0.88 V** (0.73 A), the factory setting.
- X endstop on X−: reads `open` released, `TRIGGERED` pressed once wired to V and S on the
  module (`X_MIN_ENDSTOP_INVERTING false`). With the cable's wires as delivered it read inverted.
- `G28 X` homes.
- X motor label: `42H-22012L-23BD`, `YUX 20180912`; rated current unknown (no datasheet found).
- Guided test (`firmware/x_axis_test.py`): trigger gap 6.2 mm; ten homings within 0.1 mm; travel
  reaches X = 410 and the soft limit holds. The distance readings (100 mm move) are consistent with
  the design 80 steps/mm to within the caliper method's few tenths of a mm; **80 is saved** on the
  board (`M92 X80`, `M500`).

## Bench results (pen servo, 2026-11-27)

- FT90M on `BL_T`: signal on `IN`, 5 V on `V`, ground on `G`; the signal measures as 3.3 V logic.
- Measured from top-down photos (by eye, about ±2°): one `M280` unit turns the horn about **3.3°**
  (nominal 1°; cause not established).
- Bare horn, servo standing shaft up with the horn pointing left: **S90** horizontal, **S83** pen up
  (22.5°, away from the shaft end of the body), **S97** pen down (23.9°). Design: ±23.4°. Set the final
  values on the assembled pen holder (the horn's position on the spline changes the center).
- 5 V at the header: 4.97 V idle, **4.6 V** lowest during six 3 s stalls (multimeter, which can
  miss short dips); no board reset, also none in 50 up/down cycles. USB was connected. **No
  separate 5 V supply.** Not checked: a stall without USB, and cycling while a motor runs.

## To verify on the bench

Items 1 and 2: [`xy-bringup.md`](xy-bringup.md). The compiled firmware's pins match the tables above
(checked 2026-12-16); the wiring and motors are not tested yet.

1. Y− and Z− inputs: which connector, endstop logic (`M119`, `M43 W`).
2. The Y and E drivers drive the expected motors (E as Y2).
3. Servo stall without USB, and the servo cycling while the X axis moves (T2.2).

## TFT35-E3 (optional)

Touch mode talks serial: UART3 on the LCD connector (`SERIAL_PORT_2 3`), through an adapter
cable. The connector's 5 V and GND positions are to be checked first.

## Option for later: BTT SKR Mini E3 V3.0

A second board on hand. **Not switching now** (user, 2026-11-28): v1 stays on the Creality
V4.2.2. Nothing here is built, flashed or bench-tested.

**The board** (user, 2026-11-28): silkscreen `Version: V3.0`; looks fine, probably little used (not
certain). Outline, holes, USB, SD slot, DC input terminals and most headers are identical or very
close to the Ender 3 board's (not measured). Endstop connectors have 2 pins, `GND` marked on each
pair. The motor connectors have no pin-order marking.

**From Marlin 2.1.2.5** (`pins_BTT_SKR_MINI_E3_V3_0.h`, `ini/stm32g0.ini`) and BIGTREETECH's
[user manual](https://grobotronics.com/images/companies/1/BTT%20SKR%20MINI%20E3%20V3.0%20user%20manual.pdf)
and [wiki](https://global.bttwiki.com/SKR%20MINI%20E3.html):

- `MOTHERBOARD BOARD_BTT_SKR_MINI_E3_V3_0`, environment `STM32G0B1RE_btt`; flash `firmware.bin`
  (this exact name) from microSD.
- STM32G0B1RET6, 12/24 V, 103.75 × 70.25 mm, micro-USB.
- 4 soldered TMC2209 in UART mode on one serial port (addresses X 0, Y 2, Z 1, E 3); the two Z
  motor sockets share one driver.
- 5 V for the probe, TFT and RGB headers: a jumper selects the on-board supply or an external module.
- Sensorless homing is selected by jumpers; with it, that axis can't use an external endstop.

| Function | Pins (step / dir / enable where three) |
|----------|----------------------------------------|
| X driver | PB13 / PB12 / PB14 |
| Y driver | PB10 / PB2 / PB11 |
| Z driver | PB0 / PC5 / PB1 |
| E driver | PB3 / PB4 / PD1 |
| X, Y, Z stop | PC0, PC1, PC2 |
| Probe, E0 stop | PC14, PC15 |
| Servo | PA1 |
| Heater, bed, fans 0-2 | PC8, PC9, PC6, PC7, PB15 |

**Compared with the Creality V4.2.2**

| | Creality V4.2.2 (in use) | SKR Mini E3 V3.0 |
|---|---|---|
| Drivers | HR4988, current by trim pots | TMC2209, current set in firmware |
| Motor enable | one shared | one per driver |
| Switch inputs | X−, Y−, Z−, probe | X, Y, Z, probe, E0 stop |
| USB | CH340 serial chip | native |
| TFT35-E3 | needs an adapter cable | has a TFT connector |
| Status | X axis, endstop, servo, 5 V tested | untested |

**Pros:** quieter and smoother motion (general TMC2209 knowledge, not tested here); no Vref
adjustment, so Y and Y2 are matched by one setting; Y2 can home on E0 stop, leaving Z stop for a
stepper Z.

**Cons:** firmware script, pin map and docs to redo; bench tests to repeat; still four drivers, so
no spare motor for a pen changer; drivers not replaceable.

**Later versions:** suits X + dual Y + stepper Z, a larger bed, or Klipper with a host computer.
A servo pen changer looks possible (with no LCD, the EXP1 header has free pins; extra servos
likely need their own 5 V supply). Not for a fifth independent motor. No official grblHAL or
FluidNC support was found (2026-11-28).

**Before switching**

1. Check the motor connectors' coil pairs against our motors and cables.
2. Check the endstop cables: `GND` side and logic (`M119`).
3. Find the 5 V jumper, then repeat the servo stall test and the X-axis test.
4. Remove the sensorless homing (DIAG) jumpers on axes with endstops.
5. Measure the board against the Creality one (T3.32).
6. Tag the last Creality state in git and log the decision in `STATUS.md`.

## Set aside: Zonestar ZRIB v5.8

Primary until 2026-11-25; the full notes (pin map, allocation, drivers) are in this file at git tag
`pre-creality-board`. **Do not power it from 24 V:**

- After smoke at a power-up, the electrolytic capacitor under the **E1** socket, marked
  **100 25V VT** (100 µF, 25 V), has burn marks. 25 V leaves almost no margin at 24 V.
- The white E1 driver above it ran very hot with no motor: treat it as faulty.
- The X socket's `RST`/`SLP` read about 1.7 V, so the driver stayed disabled (cause not found).
- The first motor had its coils on pins 1–3 and 2–4: a likely contributor.

Its board is 95 × 110 mm, 22 mm to the heat sink tops, with 4 × Ø3 holes 80 × 100 mm apart; the
ZRIB mount that uses these is kept in `src/plotzker/legacy/zrib/`.
