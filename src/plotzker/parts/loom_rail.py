"""Loom rail segment (STATUS.md T3.8, D32). Print ×6.

Purpose: a short wall that keeps the folded Y loom off the Y belt: six segments in a row on
the baseboard, 100 mm apart, with the wall's loom-side face 42 mm from the right shaft axis.
The foot extends toward the belt; two 4×25 countersunk wood screws go through bosses on it.
The rails are not pre-drilled: lay them out with a tape and mark the screws through the foot.

Frame: x across (the wall's loom-side face at x = 0, wall toward -x, foot further toward -x),
y along the segment from 0, z up; printed foot down as modeled.

Hardware: 2 × 4×25 countersunk wood screws.
Print: default profile (``profiles/default.toml``); foot down; no supports.

FEM: not structural (it only keeps the loom off the belt).
"""

from typing import TYPE_CHECKING

from cadder.handles import Handle, face_handle
from cadder.part import PrintedPart
from pythonscad import cube

from plotzker.materials import DEFAULT_MATERIAL, DEFAULT_PRINT
from plotzker.params import LOOM, WOOD_SCREW, YDrive
from plotzker.parts.wood_screw import wood_screw_boss, wood_screw_hole

if TYPE_CHECKING:
    from pythonscad import Solid

FOOT_T = YDrive.foot_thickness  #: same 6 mm foot as the other baseboard parts


def screw_y() -> tuple[float, float]:
    """The two screws' y, from each end."""
    inset = WOOD_SCREW.boss_dia / 2 + 0.5
    return inset, LOOM.rail_length - inset


def loom_rail() -> Solid:
    """One rail segment."""
    thickness, width = LOOM.rail_thickness, LOOM.foot_width
    wall = cube([thickness, LOOM.rail_length, LOOM.rail_height]).translate([-thickness, 0, 0])
    foot = cube([width, LOOM.rail_length, FOOT_T]).translate([-thickness - width, 0, 0])
    screw_x = -thickness - width / 2
    body = wall | foot
    for y in screw_y():
        body = body | wood_screw_boss(screw_x, y)
    for y in screw_y():
        body = body - wood_screw_hole(screw_x, y)
    return body


PART = PrintedPart(
    name="loom_rail",
    description="Loom rail segment (×6)",
    builder=loom_rail,
    # the foot's underside at the wall's loom-side edge, on the board
    handles={"base": Handle(face_handle([0, 0, 0], (0, 0, -1)), "face")},
    build_direction=(0, 0, 1),  # modeled in print orientation, foot down
    profile=DEFAULT_PRINT,
    material=DEFAULT_MATERIAL,
    structural=False,
)
