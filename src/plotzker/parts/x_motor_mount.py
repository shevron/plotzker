"""X motor mount (STATUS.md T3.4). Print ×1 (right gantry end).

Purpose: holds the X NEMA17 behind the beam at the right end of the gantry, shaft
pointing forward (−y) so the 20T pulley sits on the X belt line. The foot sits on the
right gantry bracket's base over the rear SCS block and is clamped by that block's front
2 × M5 (they become M5×25); the motor body hangs just above the rear row's bolt heads.
A low rib under the motor rests on the base and carries its weight.

  side view (looking along x)          top view
       plate                               ┌─motor─┐
  pulley │┌──────┐                    beam │       │
  ◯═════ ││ motor│                    ═════│plate  │
         │└──────┘                         ├──rib──┤
  ───foot┴──rib───  on the bracket base    └─foot──┘

Frame: designed in the LEFT bracket-local frame (``params.XDrive``), z = 0 on the SCS
top face (:func:`x_motor_mount_left`). The printed part is the mirror image (it goes
on the right end): ``PART.print_pose``.

Hardware: 4 × M3×10 ISO 4762 (motor); 2 × M5×25 ISO 4762 replacing the rear SCS bolts
of the right bracket's front row; 20T GT2 pulley on the motor (hub toward the motor, belt center
at the X belt line — slide it on the shaft to align with the idler).
Print: default profile (``profiles/default.toml``); foot down; no supports.

FEM: the motor is a rigid body screwed to the plate (``motor_fem``), loaded by the belt pull at
the pulley, its weight and the stall torque; the foot is held by the front M5 heads and rests on
the bracket's base; see :data:`PART`.
"""

from typing import TYPE_CHECKING

from cadder.component import HandleSet
from cadder.geometry import EPS, FN_HOLE, teardrop_y
from cadder.handles import FLIP, Handle, compose, face_handle, handle, mirror_matrix
from cadder.hardware import NEMA17_SPEC, SCS10UU_SPEC, metric
from cadder.part import FemSpec, PrintedPart, Support
from cadder.regions import Box, Cylinder, bond_zone
from cadder.types import Matrix
from pythonscad import cube, cylinder, hull

from plotzker.loads import X_BELT_LOADS
from plotzker.materials import DEFAULT_MATERIAL, DEFAULT_PRINT
from plotzker.motor_fem import motor_body, motor_cases, pulley_limits
from plotzker.params import BRACKET, LOOM, TOL, X_BELT, X_DRIVE, Y_AXIS

if TYPE_CHECKING:
    from pythonscad import Solid

AXIS_Z = X_BELT.pulley_axis_z - Y_AXIS.scs_top_z  #: motor axis, local z
FOOT_Z0 = BRACKET.base_thickness  #: the foot sits on the bracket base
PLATE_X = (X_DRIVE.motor_x - NEMA17_SPEC.width / 2, X_DRIVE.motor_x + NEMA17_SPEC.width / 2)
PLATE_TOP = AXIS_Z + NEMA17_SPEC.width / 2
#: Outboard end of the plate's root wedge, short of the loom anchor (never inside the plate)
ROOT_X0 = min(LOOM.anchor_x[1] + X_DRIVE.root_wedge_gap, PLATE_X[0])
#: The foot's x extent (under the SCS block and the plate; the root wedge reaches further out, in
#: the plate's thickness only, clear of the Y loom leaving its anchor)
FOOT_X = (min(-SCS10UU_SPEC.width / 2 - 1, PLATE_X[0]), max(SCS10UU_SPEC.width / 2, PLATE_X[1]))
MOTOR_BOTTOM = AXIS_Z - NEMA17_SPEC.width / 2
#: Motor: its face on the plate's front face, shaft axis along -y toward the beam
MOTOR: Matrix = handle([X_DRIVE.motor_x, X_DRIVE.motor_face_y, AXIS_Z], [90, 0, 0])
#: The 4 motor M3 screws: heads on the plate's beam side (rear face), shanks toward +y
MOTOR_SCREWS: list[Matrix] = [
    handle(
        [
            X_DRIVE.motor_x + dx * NEMA17_SPEC.hole_pitch / 2,
            X_DRIVE.plate_y0,
            AXIS_Z + dz * NEMA17_SPEC.hole_pitch / 2,
        ],
        [90, 0, 0],
    )
    for dx in (-1, 1)
    for dz in (-1, 1)
]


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


def x_motor_mount_left() -> Solid:
    """The mount as designed, in the left bracket-local frame (not printed like this)."""
    foot_x0, foot_x1 = FOOT_X
    foot = cube(
        [foot_x1 - foot_x0, X_DRIVE.motor_foot_y[1] - X_DRIVE.motor_foot_y[0], X_DRIVE.foot_thickness]
    ).translate([foot_x0, X_DRIVE.motor_foot_y[0], FOOT_Z0])
    plate = cube([NEMA17_SPEC.width, X_DRIVE.motor_plate_thickness, PLATE_TOP - FOOT_Z0]).translate(
        [PLATE_X[0], X_DRIVE.plate_y0, FOOT_Z0]
    )
    foot_top = FOOT_Z0 + X_DRIVE.foot_thickness
    wedge = hull(
        cube([PLATE_X[0] - ROOT_X0 + EPS, X_DRIVE.motor_plate_thickness, foot_top - FOOT_Z0]).translate(
            [ROOT_X0, X_DRIVE.plate_y0, FOOT_Z0]
        ),
        cube([EPS, X_DRIVE.motor_plate_thickness, EPS]).translate(
            [PLATE_X[0], X_DRIVE.plate_y0, foot_top + X_DRIVE.root_wedge_height]
        ),
    )
    rib = cube(
        [X_DRIVE.motor_rib_thickness, X_DRIVE.foot_y[1] - X_DRIVE.motor_face_y + EPS, MOTOR_BOTTOM - 0.5 - FOOT_Z0]
    ).translate([X_DRIVE.motor_x - X_DRIVE.motor_rib_thickness / 2, X_DRIVE.motor_face_y - EPS, FOOT_Z0])
    bolts = [
        cylinder(d=TOL.bolt_hole_dia(5), h=X_DRIVE.foot_thickness + 2, fn=FN_HOLE).translate(
            [hx * SCS10UU_SPEC.hole_pitch_x / 2, y, FOOT_Z0 - 1]
        )
        for hx in (-1, 1)
        for y in X_DRIVE.bolt_rows[:1]
    ]
    recess = [
        cylinder(d=TOL.slide_dia(metric(5).head_dia), h=X_DRIVE.foot_head_recess + 1, fn=FN_HOLE).translate(
            [hx * SCS10UU_SPEC.hole_pitch_x / 2, y, FOOT_Z0 + X_DRIVE.foot_thickness - X_DRIVE.foot_head_recess]
        )
        for hx in (-1, 1)
        for y in X_DRIVE.bolt_rows[:1]
    ]
    plate_mid_y = X_DRIVE.plate_y0 + X_DRIVE.motor_plate_thickness / 2
    boss = teardrop_y(NEMA17_SPEC.boss_dia + 0.4, X_DRIVE.motor_plate_thickness + 2).translate(
        [X_DRIVE.motor_x, plate_mid_y, AXIS_Z]
    )
    screws = [
        teardrop_y(TOL.bolt_hole_dia(3), X_DRIVE.motor_plate_thickness + 2).translate(
            [
                X_DRIVE.motor_x + dx * NEMA17_SPEC.hole_pitch / 2,
                plate_mid_y,
                AXIS_Z + dz * NEMA17_SPEC.hole_pitch / 2,
            ]
        )
        for dx in (-1, 1)
        for dz in (-1, 1)
    ]
    mount = (foot | plate | wedge | rib) - bolts - recess - boss - screws
    return mount


# --- FEM definition (left bracket-local frame = installed frame) --------------------
#: Pulley belt center, and the middle of the motor's face on the plate (the plate's back)
PULLEY_POINT = (X_DRIVE.motor_x, X_BELT.y, AXIS_Z)
FACE_POINT = (X_DRIVE.motor_x, X_DRIVE.motor_face_y, AXIS_Z)
#: Belt pull (toward the idler: +x in this frame) and the shaft (toward the beam)
PULL, SHAFT = (1, 0, 0), (0, -1, 0)
#: The motor, screwed to the plate's back face
MOTOR_BODY = motor_body(
    [
        (
            X_DRIVE.motor_x + dx * NEMA17_SPEC.hole_pitch / 2,
            X_DRIVE.motor_face_y,
            AXIS_Z + dz * NEMA17_SPEC.hole_pitch / 2,
        )
        for dx in (-1, 1)
        for dz in (-1, 1)
    ],
    (0, 1, 0),
    X_DRIVE.motor_plate_thickness,
    PULLEY_POINT,
)
#: The front row's M5 heads in their recesses (the rear row's bolts don't pass the foot)
BOLT_SEATS = [
    Cylinder(
        center=(
            hx * SCS10UU_SPEC.hole_pitch_x / 2,
            X_DRIVE.bolt_rows[0],
            FOOT_Z0 + X_DRIVE.foot_thickness - X_DRIVE.foot_head_recess,
        ),
        axis=(0, 0, 1),
        radius=metric(5).head_dia / 2,
        inner_radius=TOL.bolt_hole_dia(5) / 2,
        half_length=0.3,
        facing=(0, 0, 1),
    )
    for hx in (-1, 1)
]
FOOT_BEARING = Box(
    lo=(FOOT_X[0], X_DRIVE.motor_foot_y[0], FOOT_Z0 - 0.3),
    hi=(FOOT_X[1], X_DRIVE.motor_foot_y[1], FOOT_Z0 + 0.3),
    facing=(0, 0, -1),
)


#: Friction around each front bolt: the foot's underside is bonded to the bracket within BOND_RADIUS
BOND_ZONES = [bond_zone((hx * SCS10UU_SPEC.hole_pitch_x / 2, X_DRIVE.bolt_rows[0], FOOT_Z0)) for hx in (-1, 1)]


PART = PrintedPart(
    name="x_motor_mount",
    description="X motor mount: plate for the NEMA17 (designed in the left bracket frame)",
    builder=x_motor_mount_left,
    handles={
        # the motor's face on the plate (z out of the plate's face, toward the motor)
        "motor": Handle(compose(MOTOR, FLIP), "nema17_face"),
        "motor_screws": tuple(Handle(m, "hole", 3, symmetric=True) for m in MOTOR_SCREWS),
        # the foot clamps the rear SCS block's front bolt row; the heads sit in counterbores
        **_foot_holes(X_DRIVE.bolt_rows[:1], FOOT_Z0 + X_DRIVE.foot_thickness - X_DRIVE.foot_head_recess),
    },
    # printed as the right end: the mirror image, foot on the bed
    print_pose=compose(handle([0, 0, -FOOT_Z0]), mirror_matrix((1, 0, 0))),
    frame="installed",
    build_direction=(0, 0, 1),
    profile=DEFAULT_PRINT,
    material=DEFAULT_MATERIAL,
    fem=FemSpec(
        load_cases=motor_cases(
            X_BELT_LOADS, "loads.X_BELT_LOADS, loads.MOTOR_LOADS", FACE_POINT, PULL, SHAFT, "inboard (+x)"
        ),
        supports=(
            Support("front_bolt_a", BOLT_SEATS[0], "Front M5 head, -x side: recess floor, fixed"),
            Support("front_bolt_b", BOLT_SEATS[1], "Front M5 head, +x side: recess floor, fixed"),
            Support(
                "foot_bearing",
                FOOT_BEARING,
                "Foot resting on the bracket's base: pushes up only",
                constrain=(False, False, True),
                pushes=(0, 0, 1),
            ),
            Support("front_bolt_zone_a", BOND_ZONES[0], "Friction round the -x front bolt: bonded"),
            Support("front_bolt_zone_b", BOND_ZONES[1], "Friction round the +x front bolt: bonded"),
        ),
        rigid_bodies=(MOTOR_BODY,),
        rigid_limits=pulley_limits(PULL, SHAFT),
    ),
)
