"""Loom anchor (STATUS.md T3.8, D32). Print ×1, for the right gantry bracket.

Purpose: holds the gantry loom where it leaves the gantry: a block on the right bracket's
base, outboard of the X motor mount. The loom lies in an open groove along x and leaves
outboard (toward +x in the machine), then drops to the baseboard. A zip tie around the loom
goes up one slot, over the loom and back down the other, under the block through a channel.

Frame: left bracket-local frame (the assembly mirrors the right end): x inboard, y back,
z up with 0 at the SCS top-face plane; the block sits on the base top (z = base thickness).
:func:`loom_anchor` is the same part in print orientation (bottom on z = 0).

Hardware: 2 × M3×16 ISO 4762 (heads sunk 0.5 mm in counterbores) into M3 nuts pressed into the
bracket (see ``gantry_end_bracket.py``); 1 zip tie (≤ 3.6 mm wide).
Print: default profile (``profiles/default.toml``); bottom down; no supports (the tie channel
is a 2 mm bridge).

FEM: not structural (it only holds the loom).
"""

import itertools
from typing import TYPE_CHECKING

from cadder.geometry import EPS, FN_HOLE
from cadder.handles import Handle, face_handle, handle
from cadder.part import PrintedPart
from pythonscad import cube, cylinder, hull, sphere

from plotzker.materials import DEFAULT_MATERIAL, DEFAULT_PRINT
from plotzker.params import BRACKET, LOOM, TOL

if TYPE_CHECKING:
    from pythonscad import Solid

TIE_SLOT_DY = LOOM.dia / 2 + 3  #: tie slots, either side of the loom axis
CHANNEL_H = 2.0  #: tie channel height under the block


def loom_anchor_installed() -> Solid:
    """The anchor on the right bracket, in the bracket-local frame."""
    x0, x1 = LOOM.anchor_x
    y0, y1 = LOOM.anchor_y
    z0, z1 = BRACKET.base_thickness, BRACKET.base_thickness + LOOM.anchor_height
    center_y, groove_z = LOOM.anchor_cy, LOOM.groove_z
    block = cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])
    groove_dia = TOL.slide_dia(LOOM.dia)
    groove = cylinder(d=groove_dia, h=x1 - x0 + 2, fn=FN_HOLE).rotate([0, 90, 0]).translate(
        [x0 - 1, center_y, groove_z]
    ) | cube([x1 - x0 + 2, groove_dia, z1 - groove_z + 1]).translate([x0 - 1, center_y - groove_dia / 2, groove_z])
    center_x = (x0 + x1) / 2
    tie_length = LOOM.tie_width + 1
    tie_width = LOOM.tie_thickness + 0.5
    slots = [
        cube([tie_length, tie_width, LOOM.anchor_height + 2]).translate(
            [center_x - tie_length / 2, center_y + s * TIE_SLOT_DY - tie_width / 2, z0 - 1]
        )
        for s in (-1, 1)
    ]
    channel = cube([tie_length, 2 * TIE_SLOT_DY + tie_width, CHANNEL_H + EPS]).translate(
        [center_x - tie_length / 2, center_y - TIE_SLOT_DY - tie_width / 2, z0 - EPS]
    )
    # M3 holes, the heads sunk in counterbores (they open the block's ends a little at the top)
    holes = [
        (
            cylinder(d=TOL.bolt_hole_dia(3), h=LOOM.anchor_height + 2, fn=FN_HOLE).translate([0, 0, z0 - 1])
            | cylinder(d=TOL.counterbore_dia(3), h=LOOM.anchor_head_recess + 1, fn=FN_HOLE).translate(
                [0, 0, z1 - LOOM.anchor_head_recess]
            )
        ).translate([LOOM.anchor_screw_x, y, 0])
        for y in LOOM.anchor_screw_y
    ]
    # the loom starts to bend down inside the block: carve its path
    ball = sphere(d=groove_dia, fn=16)
    arc = [ball.translate([x, center_y, z]) for x, z in LOOM.drop_arc()]
    relief = [hull(a, b) for a, b in itertools.pairwise(arc)]
    return block - groove - relief - slots - channel - holes


def loom_anchor() -> Solid:
    """The anchor in print orientation."""
    return loom_anchor_installed().translate([0, 0, -BRACKET.base_thickness])


#: The anchor; its seat and screws' holes on its underside (on the bracket), the screw heads' seats
#: on its top. Modeled in the left bracket frame: on the (mirrored) right bracket it sits turned
#: round, which for this block, symmetric across its groove, is its mirror image
PART = PrintedPart(
    name="loom_anchor",
    description="Loom anchor on the right gantry bracket",
    builder=loom_anchor_installed,
    print_pose=handle([0, 0, -BRACKET.base_thickness]),
    handles={
        # the underside's center (x along the groove): where it sits on the bracket
        "base": Handle(
            face_handle([sum(LOOM.anchor_x) / 2, LOOM.anchor_cy, BRACKET.base_thickness], (0, 0, -1)), "loom_anchor"
        ),
        # the groove's end on the bracket's inboard side, where the loom leaves along it
        "loom": Handle(face_handle([LOOM.anchor_x[1], LOOM.anchor_cy, LOOM.groove_z], (1, 0, 0), (0, 0, 1)), "loom"),
        "screw_holes": tuple(
            Handle(face_handle([LOOM.anchor_screw_x, y, BRACKET.base_thickness], (0, 0, -1)), "hole", 3, True)
            for y in LOOM.anchor_screw_y
        ),
        "screw_seats": tuple(
            Handle(
                face_handle(
                    [LOOM.anchor_screw_x, y, BRACKET.base_thickness + LOOM.anchor_height - LOOM.anchor_head_recess],
                    (0, 0, 1),
                ),
                "hole",
                3,
                True,
            )
            for y in LOOM.anchor_screw_y
        ),
    },
    frame="installed",
    build_direction=(0, 0, 1),
    profile=DEFAULT_PRINT,
    material=DEFAULT_MATERIAL,
    structural=False,
)
