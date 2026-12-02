"""The plotter's parts expose usable handles."""

import pytest
from cadder.handles import compose, handle, mate
from cadder.testing import bounding_box

from plotzker.params import BRACKET, CLAMP
from plotzker.parts import belt_clamp
from plotzker.parts.gantry_end_bracket import PART_LEFT, PART_RIGHT, Side


def printed_handles(side: Side, name: str) -> list[list[list[float]]]:
    """The matrices of a bracket's handle group as printed (the right one is the mirror image)."""
    part = PART_LEFT if side is Side.LEFT else PART_RIGHT
    pose = part.print_pose or handle([0, 0, 0])
    return [compose(pose, found.matrix) for found in part.handle_group(name)]


@pytest.mark.parametrize("side", Side)
def test_bracket_block_bolts_sit_on_the_base_top(side):
    for name in ("block_bolts_front", "block_bolts_rear"):
        bolts = printed_handles(side, name)
        assert len(bolts) == 4
        assert all(b[2][3] == pytest.approx(BRACKET.base_thickness) for b in bolts)


def test_right_bracket_handles_are_mirrored():
    left = printed_handles(Side.LEFT, "beam_bolts")
    right = printed_handles(Side.RIGHT, "beam_bolts")
    assert [r[0][3] for r in right] == pytest.approx([-x[0][3] for x in left])
    assert [r[2][3] for r in right] == pytest.approx([x[2][3] for x in left])


def test_belt_clamp_mounts_flush_under_the_bracket():
    """The clamp's ``mount`` handle on a bracket clamp handle hangs it below the underside."""
    part = belt_clamp.PART
    clamp = mate(part.solid(), part.handle("mount"), PART_LEFT.handle("belt_clamps", 0))
    low, high = bounding_box(clamp)
    assert high[2] == pytest.approx(0, abs=1e-9)
    assert low[2] == pytest.approx(-CLAMP.total_thickness)
