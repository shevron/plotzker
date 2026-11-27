"""Shared parts of the bench tests: Marlin over USB serial, prompts and the report."""

import re
import time
from collections.abc import Callable
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Protocol

import serial
import typer
from serial.tools import list_ports

BAUDRATE = 115200
#: USB vendor ID of the board's CH340 serial chip
CH340_VID = 0x1A86
REPORT_DIR = Path(__file__).resolve().parents[1] / "build"


class BoardError(Exception):
    """The board reported an error or stopped answering."""


class BoardResetError(BoardError):
    """The board restarted during the test."""


class Port(Protocol):
    """The part of ``serial.Serial`` that ``Board`` uses."""

    def write(self, data: bytes, /) -> int | None: ...
    def readline(self) -> bytes: ...
    def reset_input_buffer(self) -> None: ...


class Board:
    """Marlin on a serial port: send a command, collect the reply up to its ``ok``."""

    def __init__(self, port: Port, clock: Callable[[], float] = time.monotonic) -> None:
        self.port = port
        self.clock = clock

    def send(self, command: str, timeout: float = 10.0) -> list[str]:
        """Send ``command``; return the reply lines before ``ok``.

        ``timeout`` is the longest silence: Marlin's "busy" lines restart it, so long moves
        don't time out.
        """
        self.port.write(f"{command}\n".encode())
        lines: list[str] = []
        deadline = self.clock() + timeout
        while self.clock() < deadline:
            line = self.port.readline().decode(errors="replace").strip()
            if not line:
                continue
            # Marlin's boot message, possibly after a few bytes of garbage
            if line.lstrip("\ufffd\x00") == "start":
                raise BoardResetError(f"{command}: the board reset")
            deadline = self.clock() + timeout
            if line.startswith("Error:") or line.startswith("!!"):
                raise BoardError(f"{command}: {line}")
            if line == "ok" or line.startswith("ok "):
                return lines
            if "busy:" not in line:
                lines.append(line)
        raise BoardError(f"{command}: no answer")

    def move(self, command: str) -> None:
        """Send a motion command and wait until the motion has finished."""
        self.send(command, timeout=30)
        self.send("M400", timeout=60)

    def x_triggered(self) -> bool:
        """The state of the X endstop."""
        for line in self.send("M119"):
            if line.startswith("x_min:"):
                return "TRIGGERED" in line
        raise BoardError("M119: no x_min in the reply")

    def x_position(self) -> float:
        for line in self.send("M114"):
            if match := re.match(r"X:(-?[\d.]+)", line):
                return float(match[1])
        raise BoardError("M114: no X position in the reply")

    def x_steps(self) -> float:
        """Current X steps/mm."""
        for line in self.send("M503"):
            if match := re.search(r"\bM92 X([\d.]+)", line):
                return float(match[1])
        raise BoardError("M503: no M92 line in the reply")


class Report:
    """The results, echoed as they come and saved as Markdown."""

    def __init__(self, title: str, guide: str) -> None:
        self.title = title
        self.guide = guide  # where to look when a check fails
        self.lines: list[str] = []
        self.failed = False

    def add(self, name: str, passed: bool | None, detail: str = "") -> None:
        """``passed`` None: a value recorded, not judged."""
        mark = {True: "PASS", False: "FAIL", None: "NOTE"}[passed]
        color = {True: typer.colors.GREEN, False: typer.colors.RED, None: None}[passed]
        self.failed |= passed is False
        text = f"{name}: {detail}" if detail else name
        typer.secho(f"  {mark}  {text}", fg=color)
        self.lines.append(f"- {mark} {text}")

    def save(self, folder: Path) -> Path:
        folder.mkdir(parents=True, exist_ok=True)
        now = datetime.now()
        slug = self.title.lower().replace(" ", "-")
        path = folder / f"{slug}-{now:%Y%m%d-%H%M%S}.md"
        path.write_text(f"# {self.title}, {now:%Y-%m-%d %H:%M}\n\n" + "\n".join(self.lines) + "\n")
        return path


def step(title: str) -> None:
    typer.secho(f"\n== {title}", bold=True)


def pause(message: str) -> None:
    typer.prompt(f"{message} [Enter]", default="", show_default=False, prompt_suffix=" ")


def require(report: Report, name: str, passed: bool, detail: str = "") -> None:
    """Record a check that the later, moving tests depend on; stop if it fails."""
    report.add(name, passed, detail)
    if not passed:
        raise BoardError(f"stopping: '{name}' failed ({report.guide})")


def select_steps[T: StrEnum](steps: type[T], start: T | None, only: list[T] | None) -> list[T]:
    """The steps to run, in test order."""
    if start is not None and only:
        raise typer.BadParameter("use --from or --only, not both")
    every = list(steps)
    if only:
        return [s for s in every if s in only]
    return every[every.index(start) :] if start else every


def find_port() -> str:
    ports = [p.device for p in list_ports.comports() if p.vid == CH340_VID]
    if len(ports) != 1:
        found = ", ".join(ports) or "none"
        raise BoardError(f"need exactly one CH340 port, found {found}; use --port")
    return str(ports[0])


def wait_for_board(board: Board) -> None:
    """Opening the port may reset the board: ask until it answers."""
    for _ in range(5):
        time.sleep(2)
        board.port.reset_input_buffer()
        try:
            board.send("M115", timeout=3)
            return
        except BoardError:
            continue
    raise BoardError("the board doesn't answer: USB cable, port, or a monitor still open?")


def run_on_board(report: Report, port: str | None, action: Callable[[Board], None]) -> None:
    """Connect, run ``action``, save the report and exit with the result."""
    try:
        name = port or find_port()
        typer.echo(f"Port {name}. Ctrl-C quits; to stop a move, cut the power.")
        with serial.Serial(name, BAUDRATE, timeout=1) as link:
            board = Board(link)
            wait_for_board(board)
            action(board)
    except (BoardError, serial.SerialException) as error:
        typer.secho(f"\n{error}", fg=typer.colors.RED, err=True)
        report.failed = True
    except KeyboardInterrupt, typer.Abort:
        typer.secho("\nAborted. Cut the power if anything is still moving.", fg=typer.colors.RED)
        report.failed = True
    if report.lines:
        typer.echo(f"\nReport: {report.save(REPORT_DIR)}")
    raise typer.Exit(1 if report.failed else 0)
