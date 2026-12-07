"""Y idler mount with the floating idler's tower (STATUS.md T3.5, T3.23). Print ×1 left + ×1 right.

Purpose: carries the Y belt idler on the baseboard in front of the front SK10, in line with the
belt (30 mm outboard of the shaft), tensions the belt, and carries the Y endstop board. The
idler turns on an M5 axle held at both ends by the U-shaped :mod:`idler_slider`, which floats:
no rail, held only by an M3 screw along the belt line at the axle's height, through the tower at
the front of this foot (a plate with two side walls; see :mod:`floating_idler`). The screw's head
is reachable from the front. The foot is screwed to the baseboard in front of the tower plate,
right under the tension screw, and behind the tower, outboard (DESIGN (T3.5, FEM)). A second
tower carries the endstop board in the plane of the gantry bracket's trigger screw (see
``params.YEndstopMount``): the screw tip, moving −y, pushes the lever toward the board 2 mm before
the end of travel; the screw's length sets the exact trip point.

  top view (left side)
  ┌───────────────┐ ← endstop tower (the board stands on its inboard face)
  │○ ┌──┐ slider  │ ← rear wood screw
  │  │▓ walls      │ ← the idler's tower walls along the slider
  │  │▓ plate      │
  └──┴─M3 screw head
       ○ front wood screw, on a block in front of the plate

Frame: left side frame (``params.YDrive``: x from the shaft, machine y, z = baseboard
top); the part is printed foot down in the same orientation. The right-hand part is the
mirror image, except for the endstop tower's height and holes (the board is chiral, so the
lever hinge sits at the other end) and the idler tower's head pocket, which is on the other wall
so that both sides take the same unmirrored slider (:func:`idler_for`).

Hardware: see :mod:`idler_slider` (idler, M5×25 axle + nut, M3 nut) + 1 × M3×``Y_IDLER.screw_length``
ISO 4762 with a large M3 washer (tension screw, from the tower plate's front face); 2 × 4×25
countersunk wood screws into the baseboard (one through the block in front of the tower plate,
one through a 13 mm boss outboard of the tower at the rear); the endstop board with 2 × M3×12
into 2 × M3 nuts pressed into the endstop tower's outboard face.
Print: rigid profile (``profiles/rigid.toml``, D50); foot down; no supports.

FEM (left): the screw's head pushes the tower plate with the idler's whole pull; held by the two
wood screws (their countersinks) and the baseboard under the foot (D49); see :data:`PART_LEFT`.
The right mount has its own part (its endstop tower differs), with the same load path.
"""

from dataclasses import replace
from typing import TYPE_CHECKING

from cadder.component import HandleSet
from cadder.geometry import EPS, FN, FN_HOLE
from cadder.handles import Handle, compose, face_handle, frame_handle, handle, mirror_matrix
from cadder.part import PrintedPart
from cadder.regions import Box, Cylinder, Placement, bond_zone
from cadder.types import Matrix, Side
from pythonscad import circle, cube, cylinder, linear_extrude, square, union

from plotzker.foot_fem import Screw, clamped_foot
from plotzker.hardware import ENDSTOP_SPEC
from plotzker.loads import WOOD_SCREW_PRELOAD, Y_BELT_LOADS
from plotzker.materials import DEFAULT_MATERIAL, RIGID_PRINT
from plotzker.params import TOL, WOOD_SCREW, Y_AXIS, Y_DRIVE, Y_ENDSTOP, Y_IDLER, FloatingIdler
from plotzker.parts.floating_idler import mount_fem, tower
from plotzker.parts.sk10_pocket import PocketEnd, sk10_pocket
from plotzker.parts.wood_screw import wood_screw_boss, wood_screw_hole

if TYPE_CHECKING:
    from pythonscad import Solid

T = Y_IDLER
AXIS_Z = T.axle_z  #: idler axle height
SCREW_INSET = WOOD_SCREW.boss_dia / 2 + 0.5  #: the rear wood screw from the foot's rear end (y)
#: The rear wood screw's x: its boss just outboard of the tower's wall
SCREW_X = Y_DRIVE.idler_foot_x0 + WOOD_SCREW.boss_dia / 2 + 0.5
#: DESIGN (T3.5, FEM): the front wood screw sits in front of the tower plate, under the tension
#: screw, on a block as thick as a boss: the belt's pull tips the tower toward +y and lifts the
#: foot's front, which a screw beside the tower (27 mm off the belt line) did not hold. The
#: screwdriver clears the tension screw's head and washer (front face at y ≈ 10.4).
FRONT_SCREW = (Y_AXIS.belt_x, Y_DRIVE.idler_foot_y[0] - WOOD_SCREW.boss_dia / 2 - 0.5)
#: The rear wood screw
REAR_SCREW = (SCREW_X, Y_DRIVE.idler_foot_y[1] - SCREW_INSET)
#: x range of the tower's pad (under both walls) and of the front block
PAD_X = (T.belt_position - T.tower_half, T.belt_position + T.tower_half)
#: front edge of the front block (machine y; the baseboard's front edge is y = 0)
BLOCK_Y0 = FRONT_SCREW[1] - WOOD_SCREW.boss_dia / 2
#: DESIGN (FEM): fillet where the block's top meets the plate's front face. It thickens the plate's
#: root, which the belt's pull bends toward +y (interlayer tension on its front face), without the
#: sharp concave edge a chamfer leaves there (a 2 mm, then a 4 mm 45° chamfer: a peak that rose on
#: every finer mesh). The fillet's foot reaches over the front screw's countersink rim, so a bore
#: of the countersink's diameter clears the head.
BLOCK_FILLET = 4.0


def idler_for(side: Side) -> FloatingIdler:
    """The idler as built in the left side frame for ``side``. The right side is that frame's
    mirror image, so to put the axle bolt's head on the same arm of the one (unmirrored) slider
    its tower has the head on the other wall in that frame."""
    return T if side is Side.LEFT else replace(T, head_side=-T.head_side)


#: Tension screw: head seat on the tower plate's front face, shank toward +y
TENSION_SCREW: Matrix = handle([Y_AXIS.belt_x, Y_DRIVE.idler_block_y, T.screw_z], [90, 0, 0])


def to_side_frame(solid: Solid) -> Solid:
    """A solid in the tensioner's frame (x along the slide, y along the axle) in the left side
    frame: slide direction +y, axle direction -x, end block's front face at ``idler_block_y``."""
    return solid.rotate([0, 0, 90]).translate([Y_AXIS.belt_x, Y_DRIVE.idler_block_y, 0])


def y_idler_mount_installed(side: Side = Side.LEFT) -> Solid:
    """The mount in the left side frame (``side`` selects the endstop board's orientation)."""
    x0, x1 = Y_DRIVE.idler_foot_x0, Y_DRIVE.idler_foot_x1
    y0, y1 = Y_DRIVE.idler_foot_y
    foot = cube([x1 - x0, y1 - y0, Y_DRIVE.foot_thickness]).translate([x0, y0, 0])
    # the tower's pad: under both walls, along the slider
    pad_x0, width = PAD_X[0], PAD_X[1] - PAD_X[0]
    foot = foot | cube([width, T.wall_end_s - y0, Y_DRIVE.foot_thickness]).translate([pad_x0, y0, 0])
    # the front block, in front of the tower plate, carries the front wood screw (as thick as a
    # boss); a fillet fills its corner with the plate's front face
    top = WOOD_SCREW.boss_thickness
    block = cube([width, y0 - BLOCK_Y0 + 1, top]).translate([pad_x0, BLOCK_Y0, 0])
    r = BLOCK_FILLET
    cove = square([r + EPS, r + EPS]).translate([y0 - r, top - EPS]) - circle(r=r, fn=FN).translate([y0 - r, top + r])
    fillet = linear_extrude(cove, height=width).rotate([90, 0, 90]).translate([pad_x0, 0, 0])
    head_bore = cylinder(d=WOOD_SCREW.sink_dia, h=r + 1, fn=FN_HOLE).translate([*FRONT_SCREW, top])
    foot = (foot | block | fillet) - head_bore
    pocket_frame, pocket_cut = sk10_pocket(PocketEnd.FRONT, x1)
    idler_tower = to_side_frame(tower(idler_for(side)))
    holes = [wood_screw_hole(*FRONT_SCREW), wood_screw_hole(*REAR_SCREW)]
    foot = foot | wood_screw_boss(*REAR_SCREW)
    # endstop tower (not the idler's): the board stands against its inboard face
    u_z = -1 if side is Side.LEFT else 1
    z_top = Y_ENDSTOP.board_z(u_z)[1]
    endstop_tower = cube(
        [Y_ENDSTOP.tower_x[1] - Y_ENDSTOP.tower_x[0], Y_ENDSTOP.tower_y[1] - Y_ENDSTOP.tower_y[0], z_top]
    ).translate([Y_ENDSTOP.tower_x[0], Y_ENDSTOP.tower_y[0], 0])
    center_z = Y_ENDSTOP.board_z_center(u_z)
    board_holes = []
    for sign_z in (-1, 1):
        y, z = Y_ENDSTOP.board_front_y + ENDSTOP_SPEC.hole_v, center_z + sign_z * ENDSTOP_SPEC.hole_pitch / 2
        # M3 clearance through the tower, and a hex pocket for the nut in its outboard face
        # (corners up: no support needed)
        board_holes.append(
            cylinder(d=TOL.bolt_hole_dia(3), h=Y_ENDSTOP.tower_x[1] - Y_ENDSTOP.tower_x[0] + 2, fn=FN_HOLE)
            .rotate([0, 90, 0])
            .translate([Y_ENDSTOP.tower_x[0] - 1, y, z])
        )
        board_holes.append(
            cylinder(d=TOL.nut_trap_across_corners(3), h=TOL.nut_trap_height(3) + 1, fn=6)
            .rotate([0, 90, 0])
            .translate([Y_ENDSTOP.tower_x[0] - 1, y, z])
        )
    # solder relief: only a land round each board screw hole touches the board (T3.14)
    zb0, zb1 = Y_ENDSTOP.board_z(u_z)
    relief = cube(
        [Y_ENDSTOP.relief_depth + 1, Y_ENDSTOP.board_y[1] - Y_ENDSTOP.board_y[0] + 0.6, zb1 - zb0 - 0.5]
    ).translate([Y_ENDSTOP.board_x0 - Y_ENDSTOP.relief_depth, Y_ENDSTOP.board_y[0] - 0.3, zb0 - 0.3])
    lands = [
        cylinder(d=Y_ENDSTOP.land_dia, h=Y_ENDSTOP.relief_depth + 3, fn=FN_HOLE)
        .rotate([0, 90, 0])
        .translate(
            [
                Y_ENDSTOP.board_x0 - Y_ENDSTOP.relief_depth - 1,
                Y_ENDSTOP.board_front_y + ENDSTOP_SPEC.hole_v,
                center_z + sign_z * ENDSTOP_SPEC.hole_pitch / 2,
            ]
        )
        for sign_z in (-1, 1)
    ]
    mount = (
        (foot | endstop_tower | pocket_frame) - pocket_cut - holes - board_holes - (relief - union(*lands))
    ) | idler_tower
    return mount


def board_frame(side: Side) -> Matrix:
    """The endstop board's frame on its land (the board is chiral: its u axis follows the side,
    so on the right mount, the mirror image, it is right-handed again)."""
    u_z = -1 if side is Side.LEFT else 1
    center_z = Y_ENDSTOP.board_z_center(u_z)
    return frame_handle([Y_ENDSTOP.board_x0, Y_ENDSTOP.board_front_y, center_z], [0, 0, u_z], [0, 1, 0], [1, 0, 0])


#: The tensioner frame (x along the slide, y along the axle) in the left side frame
TENSIONER: Matrix = handle([Y_AXIS.belt_x, Y_DRIVE.idler_block_y, 0], [0, 0, 90])


def _handles(side: Side) -> dict[str, HandleSet]:
    """The idler tower's tension screw and slot (x up: in the mirror plane, so the slider sits
    the same way on both sides) and the endstop board's land."""
    slot = face_handle([T.plate_thickness, 0, T.screw_z], (1, 0, 0), (0, 0, 1))
    return {
        "tension_screw": Handle(TENSION_SCREW, "hole", T.screw_size, symmetric=True),
        "tension_slot": Handle(compose(TENSIONER, slot), "hole", T.screw_size, symmetric=True),
        "board": Handle(board_frame(side), "endstop_board"),
    }


# --- FEM definition (left mount, left side frame = print frame) -----------------------
PLACEMENT = Placement(1, (Y_AXIS.belt_x, Y_DRIVE.idler_block_y, 0.0))  #: the tensioner frame
_SCREWS = {"front": FRONT_SCREW, "rear": REAR_SCREW}
#: The wood screws' heads seat on the countersink cones and the boss (block) top around them
SCREW_SEATS = {
    end: Cylinder(
        center=(x, y, WOOD_SCREW.boss_thickness - WOOD_SCREW.sink_height / 2),
        axis=(0, 0, 1),
        radius=WOOD_SCREW.sink_dia / 2,
        inner_radius=WOOD_SCREW.hole_dia / 2,
        half_length=WOOD_SCREW.sink_height / 2 + 0.3,
        facing=(0, 0, 1),
        facing_tol_deg=60,
    )
    for end, (x, y) in _SCREWS.items()
}
#: The whole underside resting on the baseboard: the foot, the front block, the tower's pad and
#: the SK10 pocket's frame (it reaches x = 3)
FOOT_BEARING = Box(
    lo=(Y_DRIVE.idler_foot_x0, BLOCK_Y0, -0.3),
    hi=(-Y_DRIVE.pocket_half + Y_DRIVE.pocket_end_len, Y_DRIVE.front_pocket_y[1], 0.3),
    facing=(0, 0, -1),
)

#: Friction around each wood screw: the foot's underside, held in the plane of the baseboard
BOND_ZONES = {end: bond_zone((x, y, 0.0)) for end, (x, y) in _SCREWS.items()}

#: The foot on the baseboard, clamped by the two wood screws (loads.WOOD_SCREW_PRELOAD)
FOOT = clamped_foot(
    [
        Screw(f"wood_screw_{end}", f"screw_zone_{end}", f"the {end} wood screw", SCREW_SEATS[end], BOND_ZONES[end])
        for end in _SCREWS
    ],
    FOOT_BEARING,
    "the baseboard",
    WOOD_SCREW_PRELOAD,
)

PART_LEFT = PrintedPart(
    name="y_idler_mount_left",
    description="Y idler mount (left): foot on the baseboard with the floating idler's tower",
    builder=y_idler_mount_installed,
    handles=_handles(Side.LEFT),
    frame="installed",
    build_direction=(0, 0, 1),
    profile=RIGID_PRINT,
    material=DEFAULT_MATERIAL,
    fem=mount_fem(
        Y_IDLER,
        PLACEMENT,
        Y_BELT_LOADS,
        "loads.Y_BELT_LOADS",
        FOOT,
    ),
)

PART_RIGHT = PrintedPart(
    name="y_idler_mount_right",
    description="Y idler mount (right): foot on the baseboard (other-hand endstop tower)",
    builder=lambda: y_idler_mount_installed(Side.RIGHT),
    handles=_handles(Side.RIGHT),
    print_pose=mirror_matrix((1, 0, 0)),  # printed as the mirror image
    frame="installed",
    build_direction=(0, 0, 1),
    profile=RIGID_PRINT,
    material=DEFAULT_MATERIAL,
    fem=PART_LEFT.fem,
)
