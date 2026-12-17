"""Guided test of the assembled X + Y motion system over the board's USB serial port.

Runs the tests of docs/xy-bringup.md §5 in order, pausing wherever you have to look, press, turn
or measure something, and writes a report to ``build/``. Nothing moves without a prompt first.

The two Y motors share one axis: if they turned against each other, or stopped on each other's
switch, they would twist the gantry. So the first Y moves are made with both Y pulleys loose on
their shafts, and the pulleys are tightened only when the rotation and homing logic are right.

The software can't be relied on to stop a move: keep a hand on the PSU switch.

Usage: ``uv run firmware/xy_test.py`` (close any serial monitor first). To repeat only part of
it, ``--from jog`` runs from that step on and ``--only square --only motion`` just those.
"""

import contextlib
from collections.abc import Callable
from enum import StrEnum
from functools import partial
from typing import Annotated

import serial
import typer
from bench import (
    Board,
    BoardError,
    Report,
    calibrate_axis,
    check_marlin,
    pause,
    require,
    run_on_board,
    select_steps,
    step,
)

#: Firmware travel (``X_BED_SIZE`` and ``Y_BED_SIZE`` in apply_config.py), mm
X_MAX, Y_MAX = 410, 540
#: The endstops as ``M119`` names them, and where they are
SWITCHES = {"x_min": "X (left end of the beam)", "y_min": "LEFT Y", "y2_min": "RIGHT Y"}
#: Each axis's endstops
AXIS_SWITCHES = {"X": ("x_min",), "Y": ("y_min", "y2_min")}
#: Steps along the Y travel test, mm
TRAVEL_STEPS = (100, 200, 300, 400, 480, 510, 530, Y_MAX)
#: Y gap where the switches click, mm: below, the block hits the front SK10 before the lever is
#: pressed safely; above, the gantry reaches the rear SK10 before Y_MAX (``params.YAxis``: the
#: blocks have 548.8 mm between the SK10s, less 1.5 mm kept free at the rear)
MIN_CLICK_GAP, MAX_CLICK_GAP = 1.5, 7.0
#: Where the left and right gaps are compared, mm
SQUARE_Y = 20
#: Largest difference between the left and right gaps, mm
MAX_SKEW = 0.3
#: Pitch of the M3 trigger screws, mm per turn
TRIGGER_PITCH = 0.5
#: The switch scan creeps from SCAN_FROM to SCAN_TO (just past home, short of the lever's end
#: stop) in steps of SCAN_STEP, mm
SCAN_FROM, SCAN_TO, SCAN_STEP = 4.0, -0.5, 0.1
#: Largest shift of a switch's click, mm. One lost motor step group (4 full steps) is 0.8 mm
MAX_SHIFT = 0.3
#: Speeds of the motion test, mm/s (the second is the firmware's limit)
MOTION_SPEEDS = (50, 100)
#: The motion test: a rectangle, its diagonals, a circle of radius 100 and short zigzags
MOTION_PATH = (
    "G1 X20 Y20",
    "G1 X390 Y20",
    "G1 X390 Y520",
    "G1 X20 Y520",
    "G1 X20 Y20",
    "G1 X390 Y520",
    "G1 X20 Y520",
    "G1 X390 Y20",
    "G1 X305 Y270",
    "G2 I-100 J0",
    "G3 I-100 J0",
    *(f"G1 X{x} Y{y}" for y in range(250, 291, 5) for x in (185, 225)),
)
WHERE_TO_MEASURE = """
  THE Y GAP, on each side of the machine, close beside the Y shaft:
  FROM: the rear face of the FRONT shaft support (SK10).
  TO:   the front face of the gantry's front bearing block (SCS10UU), not the printed bracket.
  Keep the calipers parallel to the shaft, use the same spots every time, don't push the gantry.
"""


class Step(StrEnum):
    """The parts of the test, in the order they run (the connection check always runs)."""

    ENDSTOPS = "endstops"
    MARGIN = "margin"
    ROTATION = "rotation"
    DRY_HOMING = "dry-homing"
    JOG = "jog"
    HOMING = "homing"
    SQUARE = "square"
    STEPS = "steps"
    TRAVEL = "travel"
    MOTION = "motion"


#: Steps that move the gantry itself, so they need tight pulleys and a homed machine
COUPLED = (Step.HOMING, Step.SQUARE, Step.STEPS, Step.TRAVEL, Step.MOTION)


def ask_gap(position: str, side: str = "LEFT") -> float:
    """One side's Y gap, as read from the calipers or gauges."""
    return float(typer.prompt(f"{side} Y gap {position}, mm", type=float))


def check_firmware(board: Board, report: Report) -> None:
    step("Connection")
    check_marlin(board, report)
    reported = board.endstops()
    detail = ", ".join(reported) or "none reported"
    require(report, "Dual-Y firmware (endstops x_min, y_min, y2_min)", set(reported) == set(SWITCHES), detail)
    for axis in AXIS_SWITCHES:
        report.add(f"{axis} steps/mm", None, f"{board.steps_per_mm(axis):g}")


def check_endstops(board: Board, report: Report) -> None:
    """Each switch alone: a swapped left and right plug shows up here."""
    step("Endstop switches")
    pause("Move the gantry and the carriage to the middle by hand, slowly. Touch no endstop.")
    pressed = [name for name, state in board.endstops().items() if state]
    require(report, "All endstops released read open", not pressed, ", ".join(pressed))
    for name, place in SWITCHES.items():
        pause(f"Hold ONLY the {place} endstop lever pressed.")
        pressed = [other for other, state in board.endstops().items() if state]
        require(report, f"{place} lever triggers only {name}", pressed == [name], ", ".join(pressed) or "none")
        pause("Release the lever.")


def check_margin(board: Board, report: Report) -> None:
    step("Y trigger margin (motors off)")
    board.send("M18")
    typer.echo(WHERE_TO_MEASURE)
    pause("Push the gantry slowly to the FRONT, both ends together, until both Y switches have just clicked.")
    states = board.endstops()
    silent = [SWITCHES[name] for name in AXIS_SWITCHES["Y"] if not states[name]]
    require(report, "The gantry trips both Y endstops", not silent, f"open: {', '.join(silent)}" if silent else "")
    typer.echo("The gaps are small: use hex keys or drill bits as gauges if the calipers don't fit.")
    for side in ("LEFT", "RIGHT"):
        gap = ask_gap("where it clicked", side)
        detail = f"{gap:g} mm (need {MIN_CLICK_GAP:g} to {MAX_CLICK_GAP:g}; adjust the trigger screw)"
        require(report, f"{side} gap at the click", MIN_CLICK_GAP <= gap <= MAX_CLICK_GAP, detail)
    pause("Push the gantry back to the middle, slowly.")


def jog(board: Board, command: str) -> None:
    """A relative move without soft limits: nothing is homed yet."""
    board.send("M211 S0")
    try:
        board.send("G91")
        board.move(command)
    finally:
        board.send("G90")
        board.send("M211 S1")


def wrong_rotation_fix(left: bool, right: bool) -> str:
    """Which settings to change when the left or right Y motor turned the wrong way."""
    settings = {
        (False, False): "INVERT_Y_DIR",
        (True, False): "INVERT_Y2_VS_Y_DIR",
        (False, True): "INVERT_Y_DIR and INVERT_Y2_VS_Y_DIR",
    }
    return f"flip {settings[left, right]} in firmware/apply_config.py, apply, rebuild and flash"


def check_rotation(board: Board, report: Report) -> None:
    step("Y motor rotation (pulleys loose)")
    board.send("M18")
    pause(
        "Back out the set screws of BOTH Y motor pulleys, so the shafts turn inside them, and draw a\n"
        "line on each shaft's end. Gantry in the middle. Then 24 V on, hand on the PSU switch."
    )
    board.send("M17")
    require(report, "Both Y shafts hold", typer.confirm("Are BOTH Y motor shafts hard to turn by hand?"))
    pause("Both shafts will make a quarter turn. The TOP of each shaft should move to the REAR. Watch the LEFT one.")
    jog(board, "G1 Y10 F600")
    left = typer.confirm("Did the top of the LEFT shaft turn to the rear (counterclockwise, facing its end)?")
    pause("The same move again. Watch the RIGHT shaft.")
    jog(board, "G1 Y10 F600")
    right = typer.confirm("Did the top of the RIGHT shaft turn to the rear (clockwise, facing its end)?")
    correct = left and right
    require(report, "Y motor rotation", correct, "" if correct else wrong_rotation_fix(left, right))


def check_dry_homing(board: Board, report: Report) -> None:
    """Home Y with loose pulleys and the levers pressed by hand: each must stop its own motor."""
    step("Y homing logic (pulleys still loose)")
    typer.echo(
        "Both shafts will turn for up to 40 s while you play the gantry:\n"
        "  1. Press the LEFT Y lever and KEEP it pressed: only the LEFT shaft must stop.\n"
        "  2. Then press the RIGHT Y lever too and keep BOTH pressed: the right shaft stops.\n"
        "  3. Both shafts then turn back a little and stop. Release the levers."
    )
    pause("Both Y pulleys loose, gantry clear of the levers, hand near the LEFT lever?")
    board.home("Y")
    own = typer.confirm("Did the LEFT shaft stop at the left lever while the RIGHT one kept turning?")
    detail = "" if own else "left motor must be on Y and left switch on Y-, right motor on E and right switch on Z-"
    require(report, "Each Y endstop stops its own motor", own, detail)
    board.send("M18")


def check_jog(board: Board, report: Report) -> None:
    step("First gantry move")
    board.send("M18")
    pause(
        "Tighten BOTH Y pulleys, set screw on the shaft's flat, belt straight on the pulley.\n"
        "Gantry in the middle and square by eye. Then 24 V on, hand on the PSU switch."
    )
    board.send("M17")
    pause("The gantry will move 10 mm to the REAR (toward the Y motors).")
    jog(board, "G1 Y10 F600")
    moved = typer.confirm("Did BOTH ends move about 10 mm to the rear, together?")
    require(report, "Both gantry ends move together", moved)


def home_both(board: Board) -> None:
    board.home("Y")
    board.home("X")


def scan_switches(board: Board, axis: str) -> dict[str, float | None]:
    """Creep into an axis's endstops; return where each one clicked (None: it did not).

    Right after homing they click at 0. If a motor lost steps since, its switch clicks elsewhere.
    """
    clicks: dict[str, float | None] = dict.fromkeys(AXIS_SWITCHES[axis])
    board.move(f"G1 {axis}{SCAN_FROM:g} F3000")
    board.send("M211 S0")  # the scan ends just past 0
    try:
        for index in range(round((SCAN_FROM - SCAN_TO) / SCAN_STEP) + 1):
            position = round(SCAN_FROM - index * SCAN_STEP, 3)
            board.move(f"G1 {axis}{position:g} F300")
            states = board.endstops()
            for name in clicks:
                if clicks[name] is None and states[name]:
                    clicks[name] = position
            if None not in clicks.values():
                break
        board.move(f"G1 {axis}{SCAN_FROM:g} F300")
    finally:
        board.send("M211 S1")
    return clicks


def report_clicks(board: Board, report: Report, when: str) -> bool:
    """Compare every endstop's click with home; True if none has shifted."""
    steady = True
    for axis in AXIS_SWITCHES:
        for name, click in scan_switches(board, axis).items():
            passed = click is not None and abs(click) <= MAX_SHIFT
            detail = f"clicks at {click:g} mm" if click is not None else f"no click down to {SCAN_TO:g} mm"
            report.add(f"{name} {when}", passed, detail)
            steady &= passed
    return steady


def check_homing(board: Board, report: Report) -> None:
    step("Homing")
    pause("The gantry will move to the FRONT until both Y switches click, then the carriage LEFT to its switch.")
    home_both(board)
    for axis in AXIS_SWITCHES:
        position = board.position(axis)
        require(report, f"{axis} homing", abs(position) < 0.01, f"{axis} = {position:g} after G28 {axis}")
    pause("Each axis will now creep into its switches again, to check where they click.")
    require(report, "Endstops click at home", report_clicks(board, report, "after homing"))


def check_square(board: Board, report: Report) -> None:
    """Compare the gaps left and right; the trigger screws set each side's home position."""
    step("Gantry square to the shafts")
    typer.echo(WHERE_TO_MEASURE)
    while True:
        pause(f"The gantry will home, then move to Y = {SQUARE_Y}.")
        board.home("Y")
        board.move(f"G1 Y{SQUARE_Y} F3000")
        left, right = ask_gap("now", "LEFT"), ask_gap("now", "RIGHT")
        skew = round(left - right, 2)
        if abs(skew) <= MAX_SKEW:
            break
        side = "LEFT" if skew < 0 else "RIGHT"
        typer.echo(
            f"The {side} side sits {abs(skew):g} mm too far forward. Screw its trigger screw IN (toward the\n"
            f"front) by {abs(skew) / TRIGGER_PITCH:.1f} turns and lock the nut."
        )
        if not typer.confirm("Adjusted: measure again?"):
            break
    report.add("Left and right gaps", abs(skew) <= MAX_SKEW, f"{left:g} / {right:g} mm, difference {skew:g}")


def calibrate(board: Board, report: Report) -> None:
    step("Y steps/mm")
    typer.echo(WHERE_TO_MEASURE)
    calibrate_axis(board, report, "Y", ask_gap)


def check_travel(board: Board, report: Report) -> None:
    step("Y travel, soft limit and corners")
    pause("The machine will home, then move the carriage to mid-beam.")
    home_both(board)
    board.move(f"G1 X{X_MAX // 2} F3000")
    reached = 0
    for target in TRAVEL_STEPS:
        typer.echo(f"The gantry is now at Y = {reached}.")
        if not typer.confirm(f"Next move: to the rear, to Y = {target}. Room and slack cables? Move now?"):
            break
        board.move(f"G1 Y{target} F3000")
        reached = target
    report.add("Y travel", reached == Y_MAX, f"reached Y = {reached} of {Y_MAX}")
    if reached != Y_MAX:
        return
    pause(f"Soft limit: asking for Y = {Y_MAX + 20}; the gantry should not move.")
    board.move(f"G1 Y{Y_MAX + 20} F600")  # the soft limit must clamp this
    position = board.position("Y")
    report.add("Y soft limit", abs(position - Y_MAX) < 0.01, f"asked {Y_MAX + 20}, stopped at {position:g}")
    pause("The carriage will visit all four corners. Watch the X motor and endstop cables.")
    for x, y in ((X_MAX, Y_MAX), (0, Y_MAX), (0, 5), (X_MAX, 5)):
        board.move(f"G1 X{x} Y{y} F3000")
    report.add("Corners", typer.confirm("Did it reach every corner without touching or pulling anything?"))


def check_motion(board: Board, report: Report) -> None:
    """Run both axes together; the endstops then show whether a motor lost steps."""
    step("Both axes together")
    pause("The machine will home first.")
    home_both(board)
    for speed in MOTION_SPEEDS:
        pause(f"Rectangle, diagonals, circles and zigzags at {speed} mm/s. Keep clear.")
        board.send(f"G1 F{speed * 60}")
        for command in MOTION_PATH:
            board.send(command, timeout=30)
        board.send("M400", timeout=60)
        if not report_clicks(board, report, f"after {speed} mm/s"):
            raise BoardError(f"stopping: a motor lost steps at {speed} mm/s ({report.guide})")
    report.add("Motion", typer.confirm("Did it run smoothly, without knocks or stalls?"))
    report.add("Motor temperature", typer.confirm("Are all three motors at most warm to the touch?"))


def run_tests(board: Board, report: Report, steps: list[Step] | None = None) -> None:
    steps = steps or list(Step)
    checks: dict[Step, Callable[[Board, Report], None]] = {
        Step.ENDSTOPS: check_endstops,
        Step.MARGIN: check_margin,
        Step.ROTATION: check_rotation,
        Step.DRY_HOMING: check_dry_homing,
        Step.JOG: check_jog,
        Step.HOMING: check_homing,
        Step.SQUARE: check_square,
        Step.STEPS: calibrate,
        Step.TRAVEL: check_travel,
        Step.MOTION: check_motion,
    }
    check_firmware(board, report)
    if len(steps) < len(Step):
        report.add("Only these steps", None, ", ".join(steps))
    # No idle release during the pauses: a free gantry would lose its position
    board.send("M84 S0")
    try:
        # The jog step asks for this itself
        if Step.JOG not in steps and any(name in COUPLED for name in steps):
            pause("24 V on, both Y pulleys tight, everything free to move, hand on the PSU switch.")
        for name in steps:
            checks[name](board, report)
    finally:
        # Best effort: after an error the board may not answer
        with contextlib.suppress(BoardError, serial.SerialException):
            board.send("M84 S120")
            board.send("M18")


def main(
    port: Annotated[str | None, typer.Option(help="Serial port; found if omitted.")] = None,
    start: Annotated[Step | None, typer.Option("--from", help="Skip the steps before this one.")] = None,
    only: Annotated[list[Step] | None, typer.Option(help="Run just this step; repeat for several.")] = None,
) -> None:
    """Test the assembled X and Y axes, step by step."""
    steps = select_steps(Step, start, only)
    report = Report("XY test", "docs/xy-bringup.md §6")
    run_on_board(report, port, partial(run_tests, report=report, steps=steps))


if __name__ == "__main__":
    typer.run(main)
