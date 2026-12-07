"""Y motor mount (STATUS.md T3.5). Print ×1 left + ×1 right (mirror image).

Purpose: holds a Y NEMA17 on the baseboard behind the rear SK10, with its shaft pointing
outboard so the 20T pulley sits on the Y belt line (30 mm outboard of the shaft). The
plate carries the motor face; the foot (screwed to the baseboard) extends outboard,
where the screws stay accessible with the motor fitted.

  top view (left side)                      side view (looking along +x)
  belt ═◯pulley┃plate┃ motor body →         ┌─────────┐
        ═══════╋     ┃ (inboard)            │ ◯ motor │ plate
  ─ foot ──────┸─────┘                      └─────────┘ ← gussets at both ends
                                            ──── foot (2 × 4×25 countersunk wood screws)

Frame: left side frame (``params.YDrive``: x from the shaft, machine y, z = baseboard
top); the part is printed foot down in the same orientation. The right-hand part is the
mirror image (``PART_RIGHT``).

Hardware: 4 × M3×10 ISO 4762 (motor, from the pulley side); 20T GT2 pulley on the motor
(hub toward the motor, belt center on the belt line); 2 × 4×25 countersunk wood screws
into the baseboard (through 9 mm bosses on the foot).
Print: default profile (``profiles/default.toml``); foot down; no supports.

FEM (left; the right is the mirror image): the motor is a rigid body screwed to the plate
(``motor_fem``), loaded by the belt pull at the pulley, its weight and the stall torque; held by
the two wood screws and the baseboard; see :data:`PART_LEFT`.
"""

import math
from typing import TYPE_CHECKING

from cadder.component import HandleSet
from cadder.geometry import EPS, FN, FN_HOLE, teardrop_x
from cadder.handles import FLIP, Handle, compose, handle, mirror_matrix
from cadder.hardware import NEMA17_SPEC
from cadder.part import FemSpec, PrintedPart
from cadder.regions import Box, Cylinder, bond_zone
from cadder.types import Matrix
from pythonscad import circle, cube, cylinder, hull, linear_extrude, polygon, rotate_extrude, square

from plotzker.foot_fem import Screw, clamped_foot
from plotzker.loads import WOOD_SCREW_PRELOAD, Y_BELT_LOADS
from plotzker.materials import DEFAULT_MATERIAL, RIGID_PRINT
from plotzker.motor_fem import motor_body, motor_cases, pulley_limits
from plotzker.params import TOL, WOOD_SCREW, Y_AXIS, Y_DRIVE
from plotzker.parts.sk10_pocket import PocketEnd, sk10_pocket
from plotzker.parts.wood_screw import wood_screw_boss, wood_screw_hole

if TYPE_CHECKING:
    from pythonscad import Solid

AXIS_Z = Y_AXIS.pulley_axis_z  #: motor axis height
SCREW_INSET = WOOD_SCREW.boss_dia / 2 + 0.5  #: the front foot screw from the plate's front end (y)
#: The wood screws through the foot (x, y): the front one out on the foot's open side, the rear one
#: close to the plate, where it holds the plate's heel down against the belt pull
WOOD_SCREWS = (
    (Y_DRIVE.motor_foot_x0 + WOOD_SCREW.boss_dia / 2, Y_DRIVE.motor_plate_y[0] + SCREW_INSET),
    (
        Y_DRIVE.motor_plate_x[0] - Y_DRIVE.rear_screw_plate_gap - WOOD_SCREW.boss_dia / 2,
        Y_DRIVE.motor_plate_y[1] - Y_DRIVE.rear_screw_inset,
    ),
)
ARC_STEPS = 24  #: facets of a gusset's run-out arc
BOSS_FILLET = 2.0  #: fillet round each wood-screw boss's base on the foot (mm)
GUSSET_TIP = 1.0  #: a gusset's thickness off the plate where its run-out ends (x)
WEB_REACH = 8.0  #: how much of each gusset's end the web to its screw boss takes in (x)
#: FEM element size near loads and supports: the default 2 mm just missed the convergence check
#: (5.5 %); a 1.3 mm diagnostic converged at 3.3 %
MESH_SIZE = 1.5

#: Motor mounting screws: on the plate's outboard face (the pulley side), axis along +x
MOTOR_SCREWS = [
    handle(
        [
            Y_DRIVE.motor_plate_x[0],
            Y_DRIVE.motor_y + dy * NEMA17_SPEC.hole_pitch / 2,
            AXIS_Z + dz * NEMA17_SPEC.hole_pitch / 2,
        ],
        [0, -90, 0],
    )
    for dy in (-1, 1)
    for dz in (-1, 1)
]
#: Motor: its face on the plate's inboard face, shaft axis along -x (outboard)
MOTOR: Matrix = handle([Y_DRIVE.motor_plate_x[1], Y_DRIVE.motor_y, AXIS_Z], [0, -90, 0])


#: The motor's face on the plate (z out of the plate's face, toward the motor) and its screws
HANDLES: dict[str, HandleSet] = {
    "motor": Handle(compose(MOTOR, FLIP), "nema17_face"),
    "motor_screws": tuple(Handle(m, "hole", 3, symmetric=True) for m in MOTOR_SCREWS),
}


def gusset(x0: float, y: float) -> Solid:
    """A gusset from the foot up the plate's outboard face (at ``x0``), ``gusset_thickness`` thick
    from ``y``. Its slope rises at 45° from the foot, ``gusset_length`` out from the plate, then
    turns up toward the plate face on an arc tangent to it (``gusset_runout_radius``)."""
    radius, z0 = Y_DRIVE.gusset_runout_radius, Y_DRIVE.foot_thickness
    toe = x0 - Y_DRIVE.gusset_length
    # the arc's center: radius from the plate face and from the 45° slope (x - z = toe - z0)
    center = (x0 - radius, z0 + Y_DRIVE.gusset_length - radius + radius * math.sqrt(2))
    # the arc stops where the gusset is still GUSSET_TIP thick: a knife edge neither meshes nor prints
    last = math.degrees(math.acos(1 - GUSSET_TIP / radius))
    arc = [
        (center[0] + radius * math.cos(a), center[1] - radius * math.sin(a))
        for a in (math.radians(45 - (45 - last) * i / ARC_STEPS) for i in range(ARC_STEPS + 1))
    ]
    profile = [(toe, z0), *arc, (x0, arc[-1][1]), (x0, z0)]
    sheet = polygon([[x, z] for x, z in profile])
    return (
        linear_extrude(sheet, height=Y_DRIVE.gusset_thickness)
        .rotate([90, 0, 0])
        .translate([0, y + Y_DRIVE.gusset_thickness, 0])
    )


def y_motor_mount_installed() -> Solid:
    """The mount in the left side frame."""
    x0, x1 = Y_DRIVE.motor_plate_x
    y0, y1 = Y_DRIVE.motor_plate_y
    foot = cube([x1 - Y_DRIVE.motor_foot_x0, y1 - y0, Y_DRIVE.foot_thickness]).translate(
        [Y_DRIVE.motor_foot_x0, y0, 0]
    )
    pocket_frame, pocket_cut = sk10_pocket(PocketEnd.REAR, Y_DRIVE.motor_foot_x0)
    plate = cube([x1 - x0, y1 - y0, Y_DRIVE.motor_top_z]).translate([x0, y0, 0])
    gussets = [gusset(x0, y) for y in (y0, y1 - Y_DRIVE.gusset_thickness)]
    plate_cx = (x0 + x1) / 2
    boss = teardrop_x(NEMA17_SPEC.boss_dia + 0.4, Y_DRIVE.motor_plate_thickness + 2).translate(
        [plate_cx, Y_DRIVE.motor_y, AXIS_Z]
    )
    screws = [
        teardrop_x(TOL.bolt_hole_dia(3), Y_DRIVE.motor_plate_thickness + 2).translate(
            [plate_cx, screw[1][3], screw[2][3]]
        )
        for screw in MOTOR_SCREWS
    ]
    # each boss runs into the foot on a fillet: the rear one, near the plate, crushed at its base
    # corner under the screw's clamp, where a chamfer left a sharp inside edge (FEM)
    r, boss_r = BOSS_FILLET, WOOD_SCREW.boss_dia / 2
    above_foot = cube([x1 - Y_DRIVE.motor_foot_x0, y1 - y0, Y_DRIVE.motor_top_z]).translate(
        [Y_DRIVE.motor_foot_x0, y0, 0]
    )
    cove = square([r + EPS, r]).translate([boss_r - EPS, 0]) - circle(r=r, fn=FN).translate([boss_r + r, r])
    fillet = rotate_extrude(cove, fn=FN_HOLE)
    bosses = [
        wood_screw_boss(x, y) | (fillet.translate([x, y, Y_DRIVE.foot_thickness - EPS]) & above_foot)
        for x, y in WOOD_SCREWS
    ]
    holes = [wood_screw_hole(x, y) for x, y in WOOD_SCREWS]
    # Each gusset lands beside a screw boss: a web joins the two, the hull of the boss and the
    # gusset's last WEB_REACH mm. Its top runs from the boss's rim up the gusset's own slope, so the
    # joint has no crevice and no sharp inside edge, which crush under the belt pull (FEM).
    gusset_end = x0 - Y_DRIVE.gusset_length
    reach = cube([WEB_REACH, y1 - y0 + 2, Y_DRIVE.motor_top_z]).translate([gusset_end - EPS, y0 - 1, 0])
    # Above each screw head the web is cut back on a 45° cone, clear for the head and the driver
    rise = Y_DRIVE.gusset_length
    head_clear = [
        cylinder(d1=WOOD_SCREW.sink_dia + 1, d2=WOOD_SCREW.sink_dia + 1 + 2 * rise, h=rise, fn=FN_HOLE).translate(
            [x, y, WOOD_SCREW.boss_thickness]
        )
        for x, y in WOOD_SCREWS
    ]
    webs = [hull(boss, brace & reach) - clear for boss, brace, clear in zip(bosses, gussets, head_clear, strict=True)]
    foot = foot | bosses[0] | bosses[1] | webs[0] | webs[1]
    mount = (foot | plate | gussets | pocket_frame) - pocket_cut - boss - screws - holes
    return mount


# --- FEM definition (left side frame = installed frame) ---------------------------------
_X0, _X1 = Y_DRIVE.motor_plate_x
_Y0, _Y1 = Y_DRIVE.motor_plate_y
#: Pulley belt center, and the middle of the motor's face on the plate (its inboard face)
PULLEY_POINT = (Y_AXIS.belt_x, Y_DRIVE.motor_y, AXIS_Z)
FACE_POINT = (_X1, Y_DRIVE.motor_y, AXIS_Z)
#: Belt pull (toward the idler: -y) and the shaft (outboard: -x)
PULL, SHAFT = (0, -1, 0), (-1, 0, 0)
#: The motor, screwed to the plate's inboard face
MOTOR_BODY = motor_body(
    [
        (_X1, Y_DRIVE.motor_y + dy * NEMA17_SPEC.hole_pitch / 2, AXIS_Z + dz * NEMA17_SPEC.hole_pitch / 2)
        for dy in (-1, 1)
        for dz in (-1, 1)
    ],
    (1, 0, 0),
    Y_DRIVE.motor_plate_thickness,
    PULLEY_POINT,
)
SCREW_SEATS = [
    Cylinder(
        center=(x, y, WOOD_SCREW.boss_thickness - WOOD_SCREW.sink_height / 2),
        axis=(0, 0, 1),
        radius=WOOD_SCREW.sink_dia / 2,
        inner_radius=WOOD_SCREW.hole_dia / 2,
        half_length=WOOD_SCREW.sink_height / 2 + 0.3,
        facing=(0, 0, 1),
        facing_tol_deg=60,
    )
    for x, y in WOOD_SCREWS
]
FOOT_BEARING = Box(lo=(Y_DRIVE.motor_foot_x0, _Y0, -0.3), hi=(_X1, _Y1, 0.3), facing=(0, 0, -1))


#: Friction around each wood screw: the foot's underside, held in the plane of the baseboard
BOND_ZONES = [bond_zone((x, y, 0.0)) for x, y in WOOD_SCREWS]

#: The foot on the baseboard, clamped by the two wood screws (loads.WOOD_SCREW_PRELOAD)
FOOT = clamped_foot(
    [
        Screw(f"wood_screw_{end}", f"screw_zone_{end}", f"the {end} wood screw", seat, zone)
        for end, seat, zone in zip(("front", "rear"), SCREW_SEATS, BOND_ZONES, strict=True)
    ],
    FOOT_BEARING,
    "the baseboard",
    WOOD_SCREW_PRELOAD,
)


PART_LEFT = PrintedPart(
    name="y_motor_mount_left",
    description="Y motor mount (left): plate for the NEMA17 behind the rear SK10",
    builder=y_motor_mount_installed,
    handles=HANDLES,
    frame="installed",
    build_direction=(0, 0, 1),
    profile=RIGID_PRINT,
    material=DEFAULT_MATERIAL,
    fem=FemSpec(
        load_cases=motor_cases(
            Y_BELT_LOADS, "loads.Y_BELT_LOADS, loads.MOTOR_LOADS", FACE_POINT, PULL, SHAFT, "forward (-y)"
        ),
        supports=FOOT,
        rigid_bodies=(MOTOR_BODY,),
        rigid_limits=pulley_limits(PULL, SHAFT),
        mesh_size_mm=MESH_SIZE,
    ),
)
PART_RIGHT = PrintedPart(
    name="y_motor_mount_right",
    description="Y motor mount (right): mirror image of the left one",
    builder=y_motor_mount_installed,
    handles=HANDLES,
    print_pose=mirror_matrix((1, 0, 0)),  # the left one's mirror image
    frame="installed",
    build_direction=(0, 0, 1),
    profile=RIGID_PRINT,
    material=DEFAULT_MATERIAL,
    mirror_of="y_motor_mount_left",
)
