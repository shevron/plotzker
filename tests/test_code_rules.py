"""Rules of CODING_STANDARDS.md §2 that no linter checks, in the firmware scripts. cadder's
pytest plugin checks the project's sources and tests; cadder's tests check cadder."""

from pathlib import Path

from cadder.testing.code_rules import shadowing_offenders

ROOT = Path(__file__).parents[1]


def test_no_local_name_in_the_firmware_shadows_a_module_level_name() -> None:
    assert shadowing_offenders(ROOT, ["firmware"]) == []
