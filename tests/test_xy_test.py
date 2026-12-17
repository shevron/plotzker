"""The guided X + Y test (``firmware/xy_test.py``) against a simulated board and gantry."""

import re
from typing import Any

import pytest
import typer
import xy_test as xyt


class FakeGantry:
    """Marlin with dual Y, driving two Y motors that turn the gantry's ends or only their shafts."""

    def __init__(self, endstops: tuple[str, ...] = ("x_min", "y_min", "y2_min")) -> None:
        self.names = endstops
        self.steps = {"X": 80.0, "Y": 80.0}
        self.position = {"X": 200.0, "Y": 200.0}  # where Marlin thinks it is
        self.clicks = {"x_min": 0.0, "y_min": 0.0, "y2_min": 0.0, "z_min": 0.0}  # where each switch clicks
        self.held: set[str] = set()  # levers pressed by hand
        self.relative = False
        self.limits = True
        self.lose_steps_at = float("inf")  # the Y2 motor slips above this feedrate
        self.sent: list[str] = []
        self.replies: list[str] = []

    def triggered(self, name: str) -> bool:
        axis = "X" if name == "x_min" else "Y"
        return name in self.held or self.position[axis] <= self.clicks[name] + 1e-6

    def write(self, data: bytes) -> int:
        command = data.decode().strip()
        self.sent.append(command)
        word, _, rest = command.partition(" ")
        values = {m[1]: float(m[2]) for m in re.finditer(r"([A-Z])(-?[\d.]+)", rest)}
        reply: list[str] = []
        if word == "M115":
            reply = ["FIRMWARE_NAME:Marlin 2.1.2.5 (test) MACHINE_TYPE:Creality3D"]
        elif word == "M503":
            reply = [f"echo:  M92 X{self.steps['X']:.2f} Y{self.steps['Y']:.2f} Z400.00"]
        elif word == "M119":
            states = [f"{name}: {'TRIGGERED' if self.triggered(name) else 'open'}" for name in self.names]
            reply = ["Reporting endstop status", *states]
        elif word == "M114":
            reply = [f"X:{self.position['X']:.2f} Y:{self.position['Y']:.2f} Z:0.00 Count X:1 Y:2 Z:0"]
        elif word == "M92":
            self.steps |= values
        elif word in ("G90", "G91"):
            self.relative = word == "G91"
        elif word == "M211":
            self.limits = rest == "S1"
        elif word == "G28":
            assert rest in ("X", "Y"), "a bare G28 homes Z too"
            self.position[rest] = 0.0
            self.held.clear()
            reply = ["echo:busy: processing"]
        elif word == "G1":
            self.move(values)
        self.replies = [*reply, "ok"]
        return len(data)

    def move(self, values: dict[str, float]) -> None:
        if values.get("F", 0) >= self.lose_steps_at:
            self.clicks["y2_min"] = -0.8
        for axis, limit in (("X", xyt.X_MAX), ("Y", xyt.Y_MAX)):
            if axis in values:
                target = values[axis] + (self.position[axis] if self.relative else 0)
                self.position[axis] = min(max(target, 0), limit) if self.limits else target

    def readline(self) -> bytes:
        return f"{self.replies.pop(0)}\n".encode() if self.replies else b""

    def reset_input_buffer(self) -> None:
        self.replies = []

    def moves(self) -> list[str]:
        return [c for c in self.sent if c.split()[0] in ("G1", "G2", "G3")]


class User:
    """Answers the prompts and does the hand work; ``no`` lists the questions answered No."""

    def __init__(self, machine: FakeGantry, *no: str) -> None:
        self.machine = machine
        self.no = no
        self.home_gap = {"LEFT": 3.0, "RIGHT": 3.0}
        self.swapped = False  # the Y endstop plugs exchanged

    def prompt(self, text: str, **kwargs: Any) -> Any:
        plugs = {"LEFT Y": "y_min", "RIGHT Y": "y2_min", "X (left": "x_min"}
        if self.swapped:
            plugs |= {"LEFT Y": "y2_min", "RIGHT Y": "y_min"}
        if text.startswith("Hold ONLY"):
            self.machine.held = {name for place, name in plugs.items() if f"the {place}" in text}
        elif "until both Y switches" in text and "Push" in text:
            self.machine.held = {"y_min", "y2_min"}
        elif "Release the lever" in text or "Push the gantry back" in text:
            self.machine.held = set()
        elif " Y gap " in text:
            gap = self.home_gap[text.split()[0]]
            return gap if "clicked" in text else gap + self.machine.position["Y"]
        return kwargs.get("default", "")

    def confirm(self, text: str, **kwargs: Any) -> bool:
        return not any(part in text for part in self.no)


def run(
    monkeypatch: pytest.MonkeyPatch, machine: FakeGantry, user: User, steps: list[xyt.Step] | None = None
) -> xyt.Report:
    monkeypatch.setattr(typer, "prompt", user.prompt)
    monkeypatch.setattr(typer, "confirm", user.confirm)
    report = xyt.Report("XY test", "guide")
    xyt.run_tests(xyt.Board(machine), report, steps)
    return report


def test_full_run_passes(monkeypatch: pytest.MonkeyPatch) -> None:
    machine = FakeGantry()
    report = run(monkeypatch, machine, User(machine))
    assert not report.failed, report.lines
    assert "- PASS Y soft limit: asked 560, stopped at 540" in report.lines
    assert "M500" not in machine.sent  # nothing to correct
    assert machine.sent[-2:] == ["M84 S120", "M18"]
    assert machine.limits and not machine.relative


def test_single_y_firmware_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    machine = FakeGantry(endstops=("x_min", "y_min", "z_min"))
    with pytest.raises(xyt.BoardError, match="Dual-Y firmware"):
        run(monkeypatch, machine, User(machine))
    assert not machine.moves()


def test_swapped_y_endstop_plugs_stop_before_moving(monkeypatch: pytest.MonkeyPatch) -> None:
    machine = FakeGantry()
    user = User(machine)
    user.swapped = True
    with pytest.raises(xyt.BoardError, match="LEFT Y lever triggers only y_min"):
        run(monkeypatch, machine, user)
    assert not machine.moves()


@pytest.mark.parametrize("gap", [1.0, 8.0])
def test_bad_click_gap_stops_before_moving(monkeypatch: pytest.MonkeyPatch, gap: float) -> None:
    machine = FakeGantry()
    user = User(machine)
    user.home_gap["RIGHT"] = gap
    with pytest.raises(xyt.BoardError, match="RIGHT gap at the click"):
        run(monkeypatch, machine, user)
    assert not machine.moves()


@pytest.mark.parametrize(
    ("no", "fix"),
    [
        (("LEFT shaft turn",), "flip INVERT_Y_DIR and INVERT_Y2_VS_Y_DIR in"),
        (("RIGHT shaft turn",), "flip INVERT_Y2_VS_Y_DIR in"),
        (("LEFT shaft turn", "RIGHT shaft turn"), "flip INVERT_Y_DIR in"),
    ],
)
def test_wrong_rotation_names_the_setting_and_stops(
    monkeypatch: pytest.MonkeyPatch, no: tuple[str, ...], fix: str
) -> None:
    machine = FakeGantry()
    with pytest.raises(xyt.BoardError, match="Y motor rotation"):
        run(monkeypatch, machine, User(machine, *no))
    assert "G28 Y" not in machine.sent
    assert fix in xyt.wrong_rotation_fix("LEFT shaft turn" not in no, "RIGHT shaft turn" not in no)


def test_crossed_motors_stop_before_the_pulleys_are_tight(monkeypatch: pytest.MonkeyPatch) -> None:
    machine = FakeGantry()
    with pytest.raises(xyt.BoardError, match="stops its own motor"):
        run(monkeypatch, machine, User(machine, "stop at the left lever"))
    assert machine.moves() == ["G1 Y10 F600"] * 2  # only the rotation test's moves


def test_skewed_gantry_names_the_side_to_adjust(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    machine = FakeGantry()
    user = User(machine, "measure again")
    user.home_gap["RIGHT"] = 4.0
    report = run(monkeypatch, machine, user, [xyt.Step.SQUARE])
    assert "- FAIL Left and right gaps: 23 / 24 mm, difference -1" in report.lines
    assert "The LEFT side sits 1 mm too far forward" in capsys.readouterr().out


def test_lost_steps_on_one_side_fail_the_motion_test(monkeypatch: pytest.MonkeyPatch) -> None:
    machine = FakeGantry()
    machine.lose_steps_at = 100 * 60
    user = User(machine)
    monkeypatch.setattr(typer, "prompt", user.prompt)
    monkeypatch.setattr(typer, "confirm", user.confirm)
    report = xyt.Report("XY test", "guide")
    with pytest.raises(xyt.BoardError, match="lost steps at 100 mm/s"):
        xyt.run_tests(xyt.Board(machine), report, [xyt.Step.MOTION])
    assert "- FAIL y2_min after 100 mm/s: no click down to -0.5 mm" in report.lines
    assert any(line.startswith("- PASS y2_min after 50 mm/s") for line in report.lines)
    assert machine.limits


def test_motion_path_stays_inside_the_travel() -> None:
    for command in xyt.MOTION_PATH:
        for axis, limit in (("X", xyt.X_MAX), ("Y", xyt.Y_MAX)):
            if command.startswith("G1") and (match := re.search(rf"{axis}(\d+)", command)):
                assert 10 <= int(match[1]) <= limit - 10
