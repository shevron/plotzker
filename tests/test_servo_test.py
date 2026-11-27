"""The guided servo test (``firmware/servo_test.py``) against a simulated Marlin board."""

from typing import Any

import bench
import pytest
import servo_test as st
import typer


class FakeServoBoard:
    """Replies like Marlin to the servo test."""

    def __init__(self, resets_on: str | None = None, servo: bool = True) -> None:
        self.resets_on = resets_on  # the command that browns the board out
        self.servo = servo
        self.value = 90
        self.sent: list[str] = []
        self.replies: list[str] = []

    def write(self, data: bytes) -> int:
        command = data.decode().strip()
        self.sent.append(command)
        reply: list[str] = []
        if self.resets_on and command.startswith(self.resets_on):
            self.replies = ["\x00start"]
            return len(data)
        if command == "M115":
            reply = ["FIRMWARE_NAME:Marlin 2.1.2.5 (test) SOURCE_CODE_URL:x"]
        elif command == "M280 P0":
            reply = [f"echo: Servo 0: {self.value}"] if self.servo else ['echo:Unknown command: "M280 P0"']
        elif command.startswith("M280 P0 S") and not command.endswith("S-1"):
            self.value = int(command.removeprefix("M280 P0 S"))
        self.replies = [*reply, "ok"]
        return len(data)

    def readline(self) -> bytes:
        return f"{self.replies.pop(0)}\n".encode() if self.replies else b""

    def reset_input_buffer(self) -> None:
        self.replies = []


class User:
    """Answers the prompts and notes where the servo is at each photo."""

    def __init__(self, board: FakeServoBoard) -> None:
        self.board = board
        self.photos: list[int] = []

    def prompt(self, text: str, **kwargs: Any) -> Any:
        if text.startswith("Take the '"):
            self.photos.append(self.board.value)
        elif "olt" in text:
            return 5.0
        return kwargs.get("default", "")

    def confirm(self, text: str, **kwargs: Any) -> bool:
        return True


def run(
    monkeypatch: pytest.MonkeyPatch,
    board: FakeServoBoard,
    report: bench.Report,
    angles: st.Angles,
    steps: list[st.Step] | None = None,
) -> User:
    user = User(board)
    monkeypatch.setattr(typer, "prompt", user.prompt)
    monkeypatch.setattr(typer, "confirm", user.confirm)
    st.run_tests(bench.Board(board), report, angles, cycles=2, steps=steps)
    return user


def test_full_run_passes_and_releases_the_servo(monkeypatch: pytest.MonkeyPatch) -> None:
    board, report, angles = FakeServoBoard(), bench.Report("Servo test", "guide"), st.Angles()
    run(monkeypatch, board, report, angles)
    assert not report.failed, report.lines
    assert angles.up is not None and angles.down is not None and angles.up > angles.down
    assert board.sent[-2:] == ["M280 P0 S-1", "M18"]


def test_photos_are_taken_at_the_center_and_both_given_ends(monkeypatch: pytest.MonkeyPatch) -> None:
    board, report = FakeServoBoard(), bench.Report("Servo test", "guide")
    user = run(monkeypatch, board, report, st.Angles(92, 99, 85), [st.Step.RANGE])
    assert user.photos == [92, 99, 85]


def test_reset_during_a_stall_fails_the_test(monkeypatch: pytest.MonkeyPatch) -> None:
    board, report = FakeServoBoard(resets_on="G4"), bench.Report("Servo test", "guide")
    with pytest.raises(bench.BoardResetError):
        run(monkeypatch, board, report, st.Angles(), [st.Step.STALL])
    assert report.failed
    assert "- FAIL No reset: the board reset in the 'stall' step" in report.lines


def test_firmware_without_servo_support_stops_before_moving(monkeypatch: pytest.MonkeyPatch) -> None:
    board = FakeServoBoard(servo=False)
    with pytest.raises(bench.BoardError, match="Servo support"):
        run(monkeypatch, board, bench.Report("Servo test", "guide"), st.Angles())
    assert not any(c.startswith("M280 P0 S") and c != "M280 P0 S-1" for c in board.sent)


def test_a_servo_that_does_not_move_stops_the_test(monkeypatch: pytest.MonkeyPatch) -> None:
    board = FakeServoBoard()
    monkeypatch.setattr(typer, "prompt", User(board).prompt)
    monkeypatch.setattr(typer, "confirm", lambda text, **kwargs: False)
    with pytest.raises(bench.BoardError, match="The servo moves"):
        st.run_tests(bench.Board(board), bench.Report("Servo test", "guide"), st.Angles(), cycles=2)


def test_values_outside_the_safe_range_are_not_sent() -> None:
    board = FakeServoBoard()
    with pytest.raises(bench.BoardError, match="outside"):
        st.move_servo(bench.Board(board), st.S_MAX + 1)
    assert not board.sent
