"""FEM of the NEMA17 mounts (``x_motor_mount``, ``y_motor_mount_*``): the motor as a rigid body
screwed to its plate, its loads, and the limits on where it puts its pulley (docs/fem.md).

The motor is a stiff 42 mm block held by four preloaded M3 screws, so the plate can't bend or twist
under it: its screws' clamped areas on the plate's motor face move with it. Its loads act where
they really do: the belt pull at the pulley, the weight at the body's middle, the stall torque on
the body. The limits judge what the belt sees: where the pulley goes, and how far the shaft tilts.
"""

from collections.abc import Sequence

from cadder.hardware import NEMA17_SPEC, metric
from cadder.loads import BeltLoads, motor_rigid_loads
from cadder.part import LoadCase, RigidBody, RigidLimit, RigidShiftLimit, RigidTiltLimit
from cadder.regions import clamp_zone
from cadder.types import Vec3

from plotzker.loads import MOTOR_LOADS
from plotzker.params import TOL

MOTOR = "motor"  #: the rigid body's name
#: ASSUMED: pulley travel along the belt (it changes the belt tension a little; mm)
PULLEY_ALONG_BELT_MM = 0.3
#: ASSUMED: pulley travel along the shaft (the belt moves toward a flange; mm)
PULLEY_ALONG_SHAFT_MM = 0.3
#: ASSUMED: pulley travel up or down (the belt line height; mm)
PULLEY_VERTICAL_MM = 0.1
#: ASSUMED: shaft tilt; timing-belt guidance allows about 0.25-0.5° of pulley misalignment (°)
SHAFT_TILT_DEG = 0.5


def motor_body(screws: Sequence[Vec3], face_normal: Vec3, plate_thickness: float, pulley: Vec3) -> RigidBody:
    """The motor, seated on the clamped areas of its ``screws`` (centers on the plate's motor face,
    whose outward normal is ``face_normal``; the heads on the other face), with its reference at
    the ``pulley``'s belt center."""
    seats = tuple(
        clamp_zone(screw, face_normal, metric(3).head_dia, plate_thickness, TOL.bolt_hole_dia(3)) for screw in screws
    )
    return RigidBody(MOTOR, seats, pulley, "NEMA17 screwed to the plate: its 4 M3 clamped areas move with it")


def motor_cases(
    belt: BeltLoads, source: str, face_center: Vec3, pull: Vec3, shaft: Vec3, pull_words: str
) -> tuple[LoadCase, ...]:
    """Preload and jam cases: two belt runs pull the pulley toward the idler (``pull``, a unit
    vector, described as ``pull_words``), the motor's weight at the body's middle (behind
    ``face_center``, against the unit vector ``shaft``), and at a jam the stall torque about the
    shaft and the peak run tension."""
    half = NEMA17_SPEC.length / 2
    mass_center = (
        face_center[0] - shaft[0] * half,
        face_center[1] - shaft[1] * half,
        face_center[2] - shaft[2] * half,
    )
    return tuple(
        LoadCase(
            name,
            f"Two belt runs pull the pulley {pull_words}; the motor's weight; "
            + ("a jam adds the stall torque and the peak run tension" if jam else "preload tension"),
            tuple(motor_rigid_loads(MOTOR, MOTOR_LOADS, belt, jam, pull, shaft, mass_center)),
            source,
            sustained=not jam,
        )
        for name, jam in (("belt_preload", False), ("belt_peak", True))
    )


def pulley_limits(pull: Vec3, shaft: Vec3) -> tuple[RigidLimit, ...]:
    """Where the pulley may go (along the belt pull, the shaft and up) and how far its shaft may
    tilt."""
    return (
        RigidShiftLimit("pulley_along_belt", MOTOR, PULLEY_ALONG_BELT_MM, pull),
        RigidShiftLimit("pulley_along_shaft", MOTOR, PULLEY_ALONG_SHAFT_MM, shaft),
        RigidShiftLimit("pulley_vertical", MOTOR, PULLEY_VERTICAL_MM, (0, 0, 1)),
        RigidTiltLimit("shaft_tilt", MOTOR, SHAFT_TILT_DEG, shaft),
    )
