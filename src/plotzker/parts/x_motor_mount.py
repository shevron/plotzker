"""X motor mount (STATUS.md T3.4). Print ×1 (right gantry end).

Purpose: holds the X NEMA17 behind the beam at the right end of the gantry, shaft
pointing forward (−y) so the 20T pulley sits on the X belt line. The foot sits on the
right gantry bracket's base over the rear SCS block and is clamped by that block's front
2 × M5 (they become low-head M5×25); the motor body hangs just above the rear row's bolt heads.
A low rib under the motor rests on the base. A flange across the plate's outboard edge and a rib
under the pulley, in front of the plate and either side of the outboard M5 head, tie the plate
to the foot: the belt pull bends the plate in its own plane and lifts its outboard edge. A
fillet runs along the plate's front root, behind the M5 heads, into a second flange across
the inboard edge.

  side view (looking along x)
         plate
  pulley │┌──────┐
  ◯═════ ││ motor│
        ◢│└──────┘   ◢: the flange and the rib, in front of the plate
  ───foot┴──rib───   on the bracket base; the M5 heads on the foot's flat top

Frame: designed in the LEFT bracket-local frame (``params.XDrive``), z = 0 on the SCS
top face (:func:`x_motor_mount_left`). The printed part is the mirror image (it goes
on the right end): ``PART.print_pose``.

Hardware: 4 × M3×10 ISO 4762 (motor); 2 × M5×25 DIN 7984 (low head, 3 mm key) replacing the
rear SCS bolts of the right bracket's front row: an ISO 4762 head would reach the motor's lower M3
heads, and a counterbore for it notched the plate's root (T3.4); 20T GT2 pulley on the motor (hub
toward the motor, belt center at the X belt line — slide it on the shaft to align with the idler).
Print: rigid profile (``profiles/rigid.toml``, D50); foot down; no supports. The M5 heads bear on
the foot's top over the hole's perimeters (5 × 0.6 mm: a solid ring Ø 11.4 mm round the Ø 5.4 mm
hole, wider than the Ø 8.5 mm head) and the top solid layers (bearing checked by hand in
STATUS.md; if more is needed, a slicer modifier with more walls or 100 % infill round those holes).

FEM: the motor is a rigid body screwed to the plate (``motor_fem``), loaded by the belt pull at
the pulley, its weight and the stall torque; the foot is held by the front M5 heads and rests on
the bracket's base; see :data:`PART`.
"""

from typing import TYPE_CHECKING

from cadder.cad import circle, cube, cylinder, hull, linear_extrude, square
from cadder.component import HandleSet
from cadder.geometry import EPS, teardrop_y
from cadder.handles import FLIP, Handle, compose, face_handle, handle, mirror_matrix
from cadder.hardware import NEMA17_SPEC, PULLEY_SPEC, SCS10UU_SPEC, LowHeadScrew, metric
from cadder.part import FemSpec, PrintedPart
from cadder.regions import Box, Cylinder, bond_zone
from cadder.types import Matrix

from plotzker.foot_fem import Screw, clamped_foot
from plotzker.loads import M5_PRELOAD, X_BELT_LOADS
from plotzker.materials import DEFAULT_MATERIAL, RIGID_PRINT
from plotzker.motor_fem import motor_body, motor_cases, pulley_limits
from plotzker.params import BRACKET, LOOM, TOL, X_BELT, X_DRIVE, Y_AXIS

if TYPE_CHECKING:
    from cadder.cad import Solid

AXIS_Z = X_BELT.pulley_axis_z - Y_AXIS.scs_top_z  #: motor axis, local z
FOOT_Z0 = BRACKET.base_thickness  #: the foot sits on the bracket base
PLATE_X = (X_DRIVE.motor_x - NEMA17_SPEC.width / 2, X_DRIVE.motor_x + NEMA17_SPEC.width / 2)
PLATE_TOP = AXIS_Z + NEMA17_SPEC.width / 2
#: The foot's x extent (under the SCS block and the plate; the flange's base reaches further out)
FOOT_X = (min(-SCS10UU_SPEC.width / 2 - 1, PLATE_X[0]), max(SCS10UU_SPEC.width / 2, PLATE_X[1]))
#: The front M5 bolts: low-head (DIN 7984), their heads on the foot's flat top
FOOT_BOLT = LowHeadScrew(5, 25)
#: Room for an M5 head (its seat on the foot's top)
HEAD_R = TOL.slide_dia(metric(5).head_dia) / 2
#: The outboard flange's x extent: from short of the loom anchor to short of the -x M5 head,
#: across the plate's outboard edge
FLANGE_X = (
    min(LOOM.anchor_x[1] + X_DRIVE.flange_loom_gap, PLATE_X[0]),
    -SCS10UU_SPEC.hole_pitch_x / 2 - HEAD_R - X_DRIVE.flange_head_gap,
)
#: The flange's front edge on the base: behind the Y loom where it leaves the anchor's groove
FLANGE_Y0 = LOOM.anchor_cy + LOOM.dia / 2 + X_DRIVE.flange_loom_gap
#: The inner rib's x extent: inboard of the -x M5 head, as far from it as the flange
INNER_RIB_X0 = -SCS10UU_SPEC.hole_pitch_x / 2 + HEAD_R + X_DRIVE.flange_head_gap
INNER_RIB_X = (INNER_RIB_X0, INNER_RIB_X0 + X_DRIVE.inner_rib_width)
#: The inner rib's top, at the plate's face: below the pulley's flange
INNER_RIB_TOP = AXIS_Z - PULLEY_SPEC.flange_dia / 2 - X_DRIVE.inner_rib_pulley_gap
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


def _front_rib(x: tuple[float, float], y0: float, top: float) -> Solid:
    """A rib in front of the plate, from the base to ``top``: from ``y0`` to the motor's face on the
    foot, ``flange_top_depth`` in front of the plate at its top."""
    foot_top = FOOT_Z0 + X_DRIVE.foot_thickness
    top_y0 = X_DRIVE.plate_y0 - X_DRIVE.flange_top_depth
    profile = hull(
        square([X_DRIVE.motor_face_y - y0, foot_top - FOOT_Z0]).translate([y0, FOOT_Z0]),
        square([X_DRIVE.motor_face_y - top_y0, EPS]).translate([top_y0, top - EPS]),
    )
    return linear_extrude(profile, height=x[1] - x[0]).rotate([90, 0, 90]).translate([x[0], 0, 0])


def _root_fillet(x: tuple[float, float], r: float) -> Solid:
    """A fillet of radius ``r`` in the plate's front root on the foot, from ``x[0]`` to ``x[1]``."""
    foot_top = FOOT_Z0 + X_DRIVE.foot_thickness
    y0 = X_DRIVE.plate_y0
    cove = square([r + EPS, r + EPS]).translate([y0 - r, foot_top - EPS]) - circle(r=r).translate(
        [y0 - r, foot_top + r]
    )
    return linear_extrude(cove, height=x[1] - x[0]).rotate([90, 0, 90]).translate([x[0], 0, 0])


def x_motor_mount_left() -> Solid:
    """The mount as designed, in the left bracket-local frame (not printed like this)."""
    foot_x0, foot_x1 = FOOT_X
    foot = cube(
        [foot_x1 - foot_x0, X_DRIVE.motor_foot_y[1] - X_DRIVE.motor_foot_y[0], X_DRIVE.foot_thickness]
    ).translate([foot_x0, X_DRIVE.motor_foot_y[0], FOOT_Z0])
    plate = cube([NEMA17_SPEC.width, X_DRIVE.motor_plate_thickness, PLATE_TOP - FOOT_Z0]).translate(
        [PLATE_X[0], X_DRIVE.plate_y0, FOOT_Z0]
    )
    # the outboard flange (to the plate's top) and the inner rib (under the pulley), either side of
    # the -x M5 head: deep on the base, narrowing up the plate's front face
    flange = _front_rib(FLANGE_X, FLANGE_Y0, PLATE_TOP)
    inner_rib = _front_rib(INNER_RIB_X, X_DRIVE.motor_foot_y[0], INNER_RIB_TOP)
    # a fillet along the plate's front root, clear of the M5 heads, running into a flange at the
    # inboard end (base to top, clear of the motor's M3 heads)
    fillet = _root_fillet(PLATE_X, X_DRIVE.root_fillet)
    end_x0 = X_DRIVE.motor_x + NEMA17_SPEC.hole_pitch / 2 + metric(3).head_dia / 2 + X_DRIVE.end_flange_head_gap
    end_flange = _front_rib((end_x0, PLATE_X[1]), X_DRIVE.plate_y0 - X_DRIVE.end_flange_depth, PLATE_TOP)
    rib = cube(
        [X_DRIVE.motor_rib_thickness, X_DRIVE.foot_y[1] - X_DRIVE.motor_face_y + EPS, MOTOR_BOTTOM - 0.5 - FOOT_Z0]
    ).translate([X_DRIVE.motor_x - X_DRIVE.motor_rib_thickness / 2, X_DRIVE.motor_face_y - EPS, FOOT_Z0])
    bolts = [
        cylinder(d=TOL.bolt_hole_dia(5), h=X_DRIVE.foot_thickness + 2).translate(
            [hx * SCS10UU_SPEC.hole_pitch_x / 2, X_DRIVE.bolt_rows[0], FOOT_Z0 - 1]
        )
        for hx in (-1, 1)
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
    mount = (foot | plate | flange | inner_rib | fillet | end_flange | rib) - bolts - boss - screws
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
#: The front row's M5 heads on the foot's top (the rear row's bolts don't pass the foot)
BOLT_SEATS = [
    Cylinder(
        center=(
            hx * SCS10UU_SPEC.hole_pitch_x / 2,
            X_DRIVE.bolt_rows[0],
            FOOT_Z0 + X_DRIVE.foot_thickness,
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
    lo=(FLANGE_X[0], X_DRIVE.motor_foot_y[0], FOOT_Z0 - 0.3),
    hi=(FOOT_X[1], X_DRIVE.motor_foot_y[1], FOOT_Z0 + 0.3),
    facing=(0, 0, -1),
)


#: Friction around each front bolt: the foot's underside within BOND_RADIUS, held in the bracket's plane
BOND_ZONES = [bond_zone((hx * SCS10UU_SPEC.hole_pitch_x / 2, X_DRIVE.bolt_rows[0], FOOT_Z0)) for hx in (-1, 1)]

#: The foot on the bracket's base, clamped by the two front M5s (loads.M5_PRELOAD)
FOOT = clamped_foot(
    [
        Screw(f"front_bolt_{side}", f"front_bolt_zone_{side}", f"the {sign}x front M5", seat, zone)
        for side, sign, seat, zone in zip("ab", "-+", BOLT_SEATS, BOND_ZONES, strict=True)
    ],
    FOOT_BEARING,
    "the bracket's base",
    M5_PRELOAD,
)


PART = PrintedPart(
    name="x_motor_mount",
    description="X motor mount: plate for the NEMA17 (designed in the left bracket frame)",
    builder=x_motor_mount_left,
    handles={
        # the motor's face on the plate (z out of the plate's face, toward the motor)
        "motor": Handle(compose(MOTOR, FLIP), "nema17_face"),
        "motor_screws": tuple(Handle(m, "hole", 3, symmetric=True) for m in MOTOR_SCREWS),
        # the foot clamps the rear SCS block's front bolt row; the low heads sit on its flat top
        **_foot_holes(X_DRIVE.bolt_rows[:1], FOOT_Z0 + X_DRIVE.foot_thickness),
    },
    # printed as the right end: the mirror image, foot on the bed
    print_pose=compose(handle([0, 0, -FOOT_Z0]), mirror_matrix((1, 0, 0))),
    frame="installed",
    build_direction=(0, 0, 1),
    profile=RIGID_PRINT,
    material=DEFAULT_MATERIAL,
    fem=FemSpec(
        load_cases=motor_cases(
            X_BELT_LOADS, "loads.X_BELT_LOADS, loads.MOTOR_LOADS", FACE_POINT, PULL, SHAFT, "inboard (+x)"
        ),
        supports=FOOT,
        rigid_bodies=(MOTOR_BODY,),
        rigid_limits=pulley_limits(PULL, SHAFT),
    ),
)
