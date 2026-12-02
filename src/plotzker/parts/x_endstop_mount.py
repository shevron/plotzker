"""X endstop mount (STATUS.md T3.14, T3.22). Print ×1 (left end).

Purpose: a small foot that carries the X endstop board (Creality-type microswitch board) on the
left gantry bracket's base over the rear SCS block, clamped by that block's rear row of M5 (those 2
heads sit on the foot; they become M5×25). It used to be the idler mount's foot; the idler's
tower is part of the bracket now (:mod:`gantry_end_bracket`), so this part carries no belt load.

  top view

      ┌─ board ──────┐
      │  ◯       ◯   │   ← 2 × M3 (nuts pressed into the foot's underside), solder relief
   ┌──┴──────────────┴──┐
   │  foot (clamped     │
   └────────────────────┘

Frame: LEFT bracket-local (``params.XDrive``), z = 0 on the SCS top face
(:func:`x_endstop_mount_installed`); ``PART.print_pose`` puts the foot on the bed.

Hardware: 2 × M3 nuts (pressed into the foot's underside) + 2 × M3×6 (endstop board);
2 × M5×25 ISO 4762 replacing the rear row of the left bracket's rear SCS bolts.
Print: default profile (``profiles/default.toml``); foot down; no supports.

FEM: not structural (the board's loads are a few newtons at most).
"""

from typing import TYPE_CHECKING

from cadder.component import HandleSet
from cadder.geometry import EPS, FN_HOLE
from cadder.handles import Handle, face_handle, frame_handle, handle
from cadder.hardware import SCS10UU_SPEC, metric
from cadder.part import PrintedPart
from cadder.types import Matrix
from pythonscad import cube, cylinder, union

from plotzker.hardware import ENDSTOP_SPEC
from plotzker.materials import DEFAULT_MATERIAL, DEFAULT_PRINT
from plotzker.params import BRACKET, TOL, X_DRIVE, X_ENDSTOP, Y_AXIS

if TYPE_CHECKING:
    from pythonscad import Solid

FOOT_Z0 = BRACKET.base_thickness
BOARD_YC = sum(X_ENDSTOP.board_y) / 2
#: The endstop board's frame (origin, then its u, v, w axes), left bracket-local
BOARD: Matrix = frame_handle(
    [
        X_ENDSTOP.board_front_x,
        BOARD_YC,
        X_ENDSTOP.board_bottom_z - Y_AXIS.scs_top_z,
    ],
    [0, -1, 0],
    [1, 0, 0],
    [0, 0, 1],
)


def _foot_holes(rows: tuple[float, ...], top_z: float) -> dict[str, HandleSet]:
    """The foot's M5 holes over the rear SCS block's bolts: on its underside (where it sits on
    the bracket) and at the bolt heads' seat."""
    xs = [hx * SCS10UU_SPEC.hole_pitch_x / 2 for hx in (-1, 1)]
    return {
        "foot_holes": tuple(
            Handle(face_handle([x, y, FOOT_Z0], (0, 0, -1)), "hole", 5, symmetric=True) for x in xs for y in rows
        ),
        "foot_seats": tuple(
            Handle(face_handle([x, y, top_z], (0, 0, 1)), "hole", 5, symmetric=True) for x in xs for y in rows
        ),
    }


def x_endstop_mount_installed() -> Solid:
    """The mount in the left bracket-local frame."""
    x0 = X_DRIVE.foot_x0
    foot = cube(
        [SCS10UU_SPEC.width / 2 - x0, X_DRIVE.foot_y[1] - X_DRIVE.foot_y[0], X_DRIVE.foot_thickness]
    ).translate([x0, X_DRIVE.foot_y[0], FOOT_Z0])
    # the board overhangs the foot's front edge: a shelf under it
    shelf = cube(
        [
            X_ENDSTOP.board_x[1] - X_ENDSTOP.board_x[0] + 2,
            X_DRIVE.foot_y[0] - X_ENDSTOP.board_y[0] + 1 + EPS,
            X_DRIVE.foot_thickness,
        ]
    ).translate([X_ENDSTOP.board_x[0] - 1, X_ENDSTOP.board_y[0] - 1, FOOT_Z0])
    foot = foot | shelf
    # clamped by the rear bolt row; the front row's heads stay flush with the foot top (the
    # endstop plug needs the space), in clearance holes
    bolts = [
        cylinder(d=TOL.bolt_hole_dia(5), h=X_DRIVE.foot_thickness + 2, fn=FN_HOLE).translate(
            [hx * SCS10UU_SPEC.hole_pitch_x / 2, X_DRIVE.bolt_rows[1], FOOT_Z0 - 1]
        )
        for hx in (-1, 1)
    ] + [
        cylinder(d=metric(5).head_dia + 1, h=X_DRIVE.foot_thickness + 2, fn=FN_HOLE).translate(
            [hx * SCS10UU_SPEC.hole_pitch_x / 2, X_DRIVE.bolt_rows[0], FOOT_Z0 - 1]
        )
        for hx in (-1, 1)
    ]
    # endstop board screws: clearance holes through the foot, a nut pressed into a hex pocket in
    # its underside (the foot above it takes the pull)
    nut_thickness = TOL.nut_trap_height(3)
    board_holes = []
    for sign_v in (-1, 1):
        y = BOARD_YC + sign_v * ENDSTOP_SPEC.hole_pitch / 2
        board_holes.append(
            cylinder(d=TOL.bolt_hole_dia(3), h=X_DRIVE.foot_thickness + 2, fn=FN_HOLE).translate(
                [X_ENDSTOP.hole_x, y, FOOT_Z0 - 1]
            )
        )
        board_holes.append(
            cylinder(d=TOL.nut_trap_across_corners(3), h=nut_thickness + 1, fn=6).translate(
                [X_ENDSTOP.hole_x, y, FOOT_Z0 - 1]
            )
        )
    # solder relief: the board's underside has joints and pins sticking out up to 1.8 mm, so
    # the foot under it is recessed except for a land round each screw hole (T3.14)
    relief = cube(
        [
            X_ENDSTOP.board_x[1] - X_ENDSTOP.board_x[0] + 0.6,
            X_ENDSTOP.board_y[1] - X_ENDSTOP.board_y[0] + 0.6,
            X_ENDSTOP.relief_depth + 1,
        ]
    ).translate(
        [
            X_ENDSTOP.board_x[0] - 0.3,
            X_ENDSTOP.board_y[0] - 0.3,
            FOOT_Z0 + X_DRIVE.foot_thickness - X_ENDSTOP.relief_depth,
        ]
    )
    lands = [
        cylinder(d=X_ENDSTOP.land_dia, h=X_ENDSTOP.relief_depth + 3, fn=FN_HOLE).translate(
            [
                X_ENDSTOP.hole_x,
                BOARD_YC + sign_v * ENDSTOP_SPEC.hole_pitch / 2,
                FOOT_Z0 + X_DRIVE.foot_thickness - X_ENDSTOP.relief_depth - 1,
            ]
        )
        for sign_v in (-1, 1)
    ]
    relief = relief - union(*lands)
    mount = foot - bolts - board_holes - relief
    return mount


PART = PrintedPart(
    name="x_endstop_mount",
    description="X endstop mount: foot under the endstop board, clamped by the rear bolts",
    builder=x_endstop_mount_installed,
    handles={
        "board": Handle(BOARD, "endstop_board"),  # the board's bottom face on the land
        # the foot clamps the rear SCS block's rear bolt row (the front row's heads pass through)
        **_foot_holes(X_DRIVE.bolt_rows[1:], FOOT_Z0 + X_DRIVE.foot_thickness),
    },
    print_pose=handle([0, 0, -FOOT_Z0]),  # foot on the bed
    frame="installed",
    build_direction=(0, 0, 1),
    profile=DEFAULT_PRINT,
    material=DEFAULT_MATERIAL,
    structural=False,
)
