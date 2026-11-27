"""Guided pen-servo and 5 V test over the board's USB serial port (docs/servo-bringup.md).

Centers the horn, shows pen up and pen down for top-down photos that check the angles, cycles the
servo, stalls it by hand and cycles it while the X axis moves, watching for a board reset, and
writes a report to ``build/``. Nothing moves without a prompt first.

Usage: ``uv run firmware/servo_test.py`` (close any serial monitor first). To repeat only part of
it, give the values already found: ``--only stall --center 90 --up 113 --down 67``.
"""

import contextlib
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from functools import partial
from typing import Annotated

import serial
import typer
from bench import Board, BoardError, BoardResetError, Report, pause, require, run_on_board, select_steps, step

from plotzker.params import PEN

#: Horn degrees per ``M280`` unit, measured on our FT90M from photos (2026-11-27, ±2° over the swing).
#: Far more than the nominal 1°: don't send values far from the center
DEG_PER_UNIT = 3.3
#: Units from the center to pen up or down
SWING = round(PEN.horn_swing_deg / DEG_PER_UNIT)
#: ``M280`` values accepted: about 66° either side of S90
S_MIN, S_MAX = 70, 110
#: How far from the held position the servo is commanded in the stall test
STALL_OFFSET = SWING
#: Length of one stall; longer ones only heat the servo
STALL_SECONDS = 3
STALLS = 6
#: X positions the carriage runs between while the servo cycles, mm
X_FROM, X_TO = 20, 120


class Step(StrEnum):
    """The parts of the test, in the order they run (the connection check always runs)."""

    CENTER = "center"
    RANGE = "range"
    CYCLE = "cycle"
    STALL = "stall"
    MOTOR = "motor"


@dataclass
class Angles:
    """The ``M280`` values: horn horizontal, pen up and pen down."""

    center: int = 90
    up: int | None = None
    down: int | None = None

    def ends(self) -> tuple[int, int]:
        """Pen up and pen down."""
        if self.up is None or self.down is None:
            raise BoardError("pen up and down are unknown: run the range step, or give --up and --down")
        return self.up, self.down


def move_servo(board: Board, value: int) -> None:
    if not S_MIN <= value <= S_MAX:
        raise BoardError(f"servo value {value} is outside {S_MIN}..{S_MAX}")
    board.send(f"M280 P0 S{value}")


def check_firmware(board: Board, report: Report) -> None:
    step("Connection")
    info = " ".join(board.send("M115"))
    require(report, "Firmware", "FIRMWARE_NAME:Marlin" in info, info.split(" SOURCE_CODE_URL")[0])
    reply = " ".join(board.send("M280 P0"))
    require(report, "Servo support in the firmware", "Servo 0" in reply, reply)


def check_movement(board: Board, report: Report) -> None:
    """A swing large enough to see: the servo may already sit at the first value sent."""
    pause("Put a horn on the shaft. The servo will swing from side to side.")
    for value in (90 - SWING, 90 + SWING, 90 - SWING, 90 + SWING, 90):
        move_servo(board, value)
    require(report, "The servo moves", typer.confirm("Did the horn swing back and forth?"))


def center_horn(board: Board, report: Report, angles: Angles) -> None:
    check_movement(board, report)
    step("Center the horn")
    typer.echo(
        "Stand the servo on its base, output shaft up, and tape the body to the table. Look from above\n"
        "with the body's long side running away from you and the shaft at the near end. Take the horn off."
    )
    pause(f"The servo will turn to S{angles.center}.")
    move_servo(board, angles.center)
    pause("Fit the single-sided horn pointing LEFT, square to the body, as closely as the spline allows.")
    while True:
        value = int(
            typer.prompt(
                f"S value that makes the horn square to the body (Enter keeps {angles.center})",
                default=angles.center,
                type=int,
            )
        )
        if value == angles.center:
            break
        if S_MIN <= value <= S_MAX:
            angles.center = value
            move_servo(board, value)
        else:
            typer.echo(f"Use {S_MIN}..{S_MAX}.")
    report.add("Horn horizontal", None, f"S{angles.center}")


def find_range(board: Board, report: Report, angles: Angles) -> None:
    """Show the center and both ends for a top-down photo of each; the angles are read from the photos."""
    step("Pen up and down (photos)")
    if angles.up is None or angles.down is None:
        pause("The horn will turn a little from horizontal.")
        move_servo(board, angles.center + SWING)
        away = "Did the horn tip move AWAY from you (that is up in the holder)?"
        offset = SWING if typer.confirm(away) else -SWING
        angles.up, angles.down = angles.center + offset, angles.center - offset
    up, down = angles.ends()
    typer.echo(
        "Take a photo from straight above at each position, with the horn and the whole servo body\n"
        "in the frame. Don't move the servo, and move the phone as little as possible."
    )
    for name, value in (("center", angles.center), ("up", up), ("down", down)):
        pause(f"The servo will turn to {name} (S{value}).")
        move_servo(board, value)
        pause(f"Take the '{name}' photo.")
    move_servo(board, angles.center)
    report.add("Pen up / down", None, f"M280 P0 S{up} / S{down}, horizontal S{angles.center}")
    report.add("Swing check", None, f"from the photos: should be {PEN.horn_swing_deg:.1f}° each side of center")


def cycle_servo(board: Board, report: Report, angles: Angles, cycles: int) -> None:
    step(f"Up/down cycles ({cycles})")
    up, down = angles.ends()
    pause("The servo will move up and down repeatedly.")
    for _ in range(cycles):
        move_servo(board, up)
        move_servo(board, down)
    move_servo(board, angles.center)
    report.add("Cycling", typer.confirm("Did it move normally every time, without getting hot?"), f"{cycles} cycles")


def stall_servo(board: Board, report: Report, angles: Angles) -> None:
    step(f"Stall ({STALLS} × {STALL_SECONDS} s)")
    typer.echo(
        "Meter on the BL_T header: black on G, red on V. Keep a hand on the 24 V switch.\n"
        "Hold the horn horizontal with your fingers so that it can't turn while the servo pushes."
    )
    move_servo(board, angles.center)
    report.add("5 V idle", None, f"{typer.prompt('Voltage at V now, V', type=float):g} V")
    for number in range(1, STALLS + 1):
        target = angles.center + (STALL_OFFSET if number % 2 else -STALL_OFFSET)
        pause(f"Stall {number}/{STALLS}: hold the horn.")
        move_servo(board, min(max(target, S_MIN), S_MAX))
        board.send(f"G4 S{STALL_SECONDS}", timeout=STALL_SECONDS + 10)
        move_servo(board, angles.center)
    require(report, "The servo pushed against your fingers", typer.confirm("Did you feel it push every time?"))
    board.send("M115")  # a reset during the last stall shows up here
    report.add("5 V lowest during a stall", None, f"{typer.prompt('Lowest voltage seen, V', type=float):g} V")
    report.add("No reset while stalled", True, f"{STALLS} stalls")


def cycle_with_motor(board: Board, report: Report, angles: Angles, cycles: int) -> None:
    step(f"Cycles while the X axis moves ({cycles})")
    up, down = angles.ends()
    if not typer.confirm("Is the X axis wired, and free to home and move?"):
        report.add("Cycles with the X axis moving", None, "skipped")
        return
    pause("24 V on, hand on the PSU switch. The carriage will home, then run back and forth.")
    board.send("G28 X", timeout=60)
    for _ in range(cycles):
        # M280 doesn't wait for queued moves, so the servo starts while the carriage runs
        board.send(f"G1 X{X_TO} F6000", timeout=30)
        move_servo(board, up)
        board.send(f"G1 X{X_FROM} F6000", timeout=30)
        move_servo(board, down)
    board.send("M400", timeout=120)
    move_servo(board, angles.center)
    report.add("Cycles with the X axis moving", typer.confirm("Did both move normally?"), f"{cycles} cycles")


def run_tests(board: Board, report: Report, angles: Angles, cycles: int, steps: list[Step] | None = None) -> None:
    steps = steps or list(Step)
    checks: dict[Step, Callable[[], None]] = {
        Step.CENTER: lambda: center_horn(board, report, angles),
        Step.RANGE: lambda: find_range(board, report, angles),
        Step.CYCLE: lambda: cycle_servo(board, report, angles, cycles),
        Step.STALL: lambda: stall_servo(board, report, angles),
        Step.MOTOR: lambda: cycle_with_motor(board, report, angles, cycles),
    }
    check_firmware(board, report)
    if len(steps) < len(Step):
        report.add("Only these steps", None, ", ".join(steps))
    try:
        for name in steps:
            try:
                checks[name]()
            except BoardResetError:
                report.add("No reset", False, f"the board reset in the '{name}' step")
                raise
    finally:
        # Best effort: after an error the board may not answer
        with contextlib.suppress(BoardError, serial.SerialException):
            board.send("M280 P0 S-1")
            board.send("M18")


def main(
    port: Annotated[str | None, typer.Option(help="Serial port; found if omitted.")] = None,
    cycles: Annotated[int, typer.Option(min=1, help="Up/down cycles.")] = 50,
    start: Annotated[Step | None, typer.Option("--from", help="Skip the steps before this one.")] = None,
    only: Annotated[list[Step] | None, typer.Option(help="Run just this step; repeat for several.")] = None,
    center: Annotated[int, typer.Option(min=S_MIN, max=S_MAX, help="S value of a horizontal horn.")] = 90,
    up: Annotated[int | None, typer.Option(min=S_MIN, max=S_MAX, help="S value of pen up.")] = None,
    down: Annotated[int | None, typer.Option(min=S_MIN, max=S_MAX, help="S value of pen down.")] = None,
) -> None:
    """Test the pen servo and the board's 5 V rail, step by step."""
    steps = select_steps(Step, start, only)
    angles = Angles(center, up, down)
    if Step.RANGE not in steps and (Step.CYCLE in steps or Step.MOTOR in steps) and (up is None or down is None):
        raise typer.BadParameter("give --up and --down when skipping the range step")
    report = Report("Servo test", "docs/servo-bringup.md §6")
    run_on_board(report, port, partial(run_tests, report=report, angles=angles, cycles=cycles, steps=steps))


if __name__ == "__main__":
    typer.run(main)
