"""Y drive: motor and idler mounts, endstop mounts, motors, pulleys, idlers, endstop
boards, fasteners and belts (fit check, T3.5).

Defined by connecting handles (:mod:`cadder.assembly`), in the machine frame (``params``).
Each side's mounts are grounded beside its shaft; the right ones, modeled in the left side
frame and printed mirrored, are grounded mirrored. Everything else connects to them as it is:
real, unmirrored hardware. Not printable.
"""

from typing import TYPE_CHECKING

from cadder.assembly import Assembly, AssemblyBuilder, InstanceRef, Parameter, Revolute, Slider
from cadder.handles import compose, frame_axes, frame_handle, handle, mirror_matrix, place_in_frame
from cadder.hardware import (
    GT2_SPEC,
    NEMA17_SPEC,
    PULLEY_SPEC,
    Gt2Belt,
    Gt2Pulley,
    Nema17,
    Shaft,
    Sk10,
    SocketHeadScrew,
)
from cadder.part import PurchasedPart
from cadder.types import Matrix
from pythonscad import cube

from plotzker.assemblies.gantry import GANTRY_UNIT, floating_idler
from plotzker.hardware import Y_SHAFT, endstop_keepout
from plotzker.hardware.endstop import EndstopBoard
from plotzker.params import BRACKET, FRAME, Y_AXIS, Y_DRIVE, Y_IDLER
from plotzker.parts import y_idler_mount, y_motor_mount
from plotzker.types import Side

if TYPE_CHECKING:
    from pythonscad import Solid

#: A belt run lies along +y, its width along x and its back on top: GT2Belt's axes turned so
BELT_RUN_AXES = ((0, 1, 0), (0, 0, 1), (1, 0, 0))


def gantry_y_at(position: float) -> float:
    """Gantry center along Y; ``position`` 0 = front end of travel, 1 = back end."""
    return Y_DRIVE.gantry_front_y + BRACKET.length_y / 2 + position * Y_AXIS.travel_avail


def _y_motor(asm: AssemblyBuilder, mount: InstanceRef, suffix: str) -> None:
    """The Y motor on its mount, the pulley on its shaft, the motor screws."""
    motor = asm.add(Nema17(), name=f"motor{suffix}")
    motor.connect("face", mount.handle("motor"))
    hub_gap = Y_DRIVE.motor_plate_x[1] - NEMA17_SPEC.boss_height - Y_DRIVE.pulley_hub_x
    asm.add(Gt2Pulley(), name=f"pulley{suffix}").connect("bottom", motor.handle("boss"), Revolute(offset=hub_gap))
    for i, hole in enumerate(mount.handles("motor_screws")):
        asm.fasten(SocketHeadScrew(3, 10), hole, thread=motor.handles("holes"), name=f"motor_screw{suffix}_{i}")


def _belt_runs(asm: AssemblyBuilder, side: Side, gantry_y: float) -> None:
    """Both runs of one side's belt for the gantry at ``gantry_y``. The top run is cut under
    the gantry: it runs from each pulley to the outer end of that end's belt clamp (the gantry
    draws the belt inside the clamps)."""
    shaft_x = Y_AXIS.shaft_x[0 if side is Side.LEFT else 1]
    offset = Y_AXIS.belt_x - GT2_SPEC.width / 2  # the run's inboard edge, from the shaft (left)
    x0 = shaft_x + offset if side is Side.LEFT else shaft_x - offset - GT2_SPEC.width
    lower_z = Y_AXIS.pulley_axis_z - PULLEY_SPEC.pitch_dia / 2 - GT2_SPEC.pitch_line_from_back
    upper_z = Y_AXIS.belt_back_z - GT2_SPEC.thickness
    runs = (
        ("lower", Y_DRIVE.idler_y, Y_DRIVE.motor_y, lower_z),
        ("upper_front", Y_DRIVE.idler_y, gantry_y - BRACKET.length_y / 2, upper_z),
        ("upper_rear", gantry_y + BRACKET.length_y / 2, Y_DRIVE.motor_y, upper_z),
    )
    for name, y0, y1, z in runs:
        at = frame_handle([x0, y0, z], *BELT_RUN_AXES)
        asm.place(Gt2Belt(y1 - y0), at=at, name=f"belt_{name}_{side.name.lower()}", color="#111")


def _define_y_drive(asm: AssemblyBuilder, gantry_y: float) -> None:
    """Both sides' Y drives for the gantry at ``gantry_y``."""
    pressed = gantry_y <= gantry_y_at(0) + 1e-6  # the gantry at its front end presses the levers
    for side, shaft_x in zip(Side, Y_AXIS.shaft_x, strict=True):
        suffix = f"_{side.name.lower()}"
        at: Matrix = handle([shaft_x, 0, 0])
        if side is Side.RIGHT:  # the right mounts are the left side frame's mirror image
            at = compose(at, mirror_matrix((1, 0, 0)))
        idler_part = y_idler_mount.PART_LEFT if side is Side.LEFT else y_idler_mount.PART_RIGHT
        motor_part = y_motor_mount.PART_LEFT if side is Side.LEFT else y_motor_mount.PART_RIGHT
        idler_mount = asm.ground(idler_part, at=at, name=f"idler_mount{suffix}", color="DarkOrange")
        motor_mount = asm.ground(motor_part, at=at, name=f"motor_mount{suffix}", color="DarkOrange")
        floating_idler(asm, Y_IDLER, idler_mount, suffix)
        _y_motor(asm, motor_mount, suffix)
        asm.add(EndstopBoard(pressed=pressed), name=f"endstop{suffix}").connect("bottom", idler_mount.handle("board"))
        _belt_runs(asm, side, gantry_y)


Y_DRIVE_UNIT = Assembly(
    name="y_drive_unit",
    description="Both Y drives: idler and motor mounts, idlers, motors, endstop boards and belts",
    parameters=(Parameter("gantry_y", gantry_y_at(0), "mm", None, "machine y of the gantry's center"),),
    define=_define_y_drive,
)

#: The baseboard, for the fit check (see plotzker.assemblies.baseboard for the real one)
BOARD_STAND_IN = PurchasedPart(
    name="baseboard_stand_in",
    description="The baseboard's outline",
    builder=lambda: cube(list(FRAME.board_size)).translate([0, 0, -FRAME.board_size[2]]).color("BurlyWood", 0.5),
)


def _define_fit_check(asm: AssemblyBuilder, position: float) -> None:
    """Baseboard, shafts, SK10s, the gantry and both Y drives, the gantry at ``position``."""
    gantry_y = gantry_y_at(position)
    asm.place(BOARD_STAND_IN, at=handle([0, 0, 0]), name="baseboard")
    gantry = asm.ground(GANTRY_UNIT, gantry_y=gantry_y)
    for side, x in zip(("left", "right"), Y_AXIS.shaft_x, strict=True):
        shaft = asm.place(
            Shaft(Y_SHAFT.length, Y_SHAFT.dia), at=handle([x, Y_AXIS.shaft_y0, Y_AXIS.shaft_z]), name=f"shaft_{side}"
        )
        for i, y in enumerate(Y_AXIS.sk10_y):
            support = asm.place(Sk10(), at=handle([x, y, 0]), name=f"sk10_{side}_{i}")
            support.connect("bore_front", shaft.handle("start"), Slider(aligned=True), check=True)
        # the gantry's blocks ride on the shafts
        gantry.connect(f"bore_{side}", shaft.handle("start"), Slider(aligned=True), check=True)
    asm.ground(Y_DRIVE_UNIT, gantry_y=gantry_y)


Y_DRIVE_FIT_CHECK = Assembly(
    name="y_drive",
    description="Baseboard, shafts, SK10s, gantry and both Y drives",
    parameters=(Parameter("position", 0.0, "", (0, 1), "the gantry's travel: 0 front end, 1 back end"),),
    define=_define_fit_check,
)


def y_drive_assembly(gantry_y: float) -> list[Solid]:
    """Both sides' Y drives for the gantry at ``gantry_y``, in the machine frame."""
    return Y_DRIVE_UNIT.solids(gantry_y=gantry_y)


def y_drive_fit_check(position: float = 0.0) -> list[Solid]:
    """Baseboard, shafts, SK10s, gantry and both Y drives, gantry at ``position`` (0..1)."""
    return Y_DRIVE_FIT_CHECK.solids(position=position)


def _endstop_placement(side: Side, gantry_y: float | None = None) -> Matrix:
    model = Y_DRIVE_UNIT.model() if gantry_y is None else Y_DRIVE_UNIT.model(gantry_y=gantry_y)
    return model.placement(f"endstop_{side.name.lower()}")


def y_endstop_board(side: Side, gantry_y: float | None = None) -> Solid:
    """The endstop board of one side in the machine frame. With ``gantry_y`` the lever is
    drawn pressed if the gantry is at its front end."""
    pressed = gantry_y is not None and gantry_y <= gantry_y_at(0) + 1e-6
    return EndstopBoard(pressed=pressed).solid().align(_endstop_placement(side, gantry_y))


def y_endstop_keepout(side: Side) -> Solid:
    """Space that must stay free for the Y endstop's plug, in the machine frame."""
    return place_in_frame(endstop_keepout(), *frame_axes(_endstop_placement(side)))
