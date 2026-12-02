"""v1 pen holder on the carriage: body, slide, rod, servo, horn, screws and a pen (T3.6).
The tool plate's screws join it to the carriage: :func:`mount_on_carriage` adds them.

Defined by connecting handles (:mod:`cadder.assembly`), in the carriage-local frame. The two
printed parts are modeled in the head frame of ``params.PenHolder``, the carriage frame's
mirror image (d = −y), and printed mirrored: the body is grounded mirrored, and everything
else connects to it as it is. Not printable.
"""

import math
from typing import TYPE_CHECKING

from cadder.assembly import Assembly, AssemblyBuilder, Fixed, InstanceRef, Parameter, Revolute, Slider
from cadder.handles import compose, handle, mirror_matrix
from cadder.hardware import HexNut, ServoFt90m, ServoHorn, Shaft, SocketHeadScrew, horn_hole_radii

from plotzker.assemblies.carriage import CARRIAGE_UNIT, carriage_beam
from plotzker.hardware.pen import HORN_PIN, Pen
from plotzker.params import CARRIAGE, FRAME, PEN, REQ, TOOL_PLATE
from plotzker.parts import pen_holder_body, pen_slide

if TYPE_CHECKING:
    from pythonscad import Solid

#: The horn hole the pin goes through (``PEN.horn_radius`` from the shaft)
PIN_HOLE = min(range(len(horn_hole_radii())), key=lambda i: abs(horn_hole_radii()[i] - PEN.horn_radius))


def horn_angle(pin_z: float) -> float:
    """The horn arm's angle above the horizontal (toward +x) with the pin at height ``pin_z``."""
    return math.degrees(math.asin((pin_z - PEN.shaft_z) / PEN.horn_radius))


def _define_pen_holder(asm: AssemblyBuilder, pen_up: float, pen_dia: float) -> None:
    """The pen holder with the servo ``pen_up`` of its way from pen down (0) to pen up (1): the
    pin first takes up the slot's float, then lifts the slide."""
    pin_travel = pen_up * PEN.pin_travel
    lift = max(0.0, pin_travel - PEN.float_travel)
    # the head frame's origin is on the carriage's front face, d = −y
    head_frame = compose(handle([0, CARRIAGE.plate_front_y, 0]), mirror_matrix((0, 1, 0)))
    body = asm.ground(pen_holder_body.PART, at=head_frame, name="body", color="SteelBlue")
    rod = asm.add(Shaft(PEN.rod_length, PEN.rod_dia), name="rod", color="Silver")
    rod.connect("start", body.handle("rod_seat"))
    # the servo's tabs on the wall's front face; the horn on its spline, the pin in a hole
    servo = asm.add(ServoFt90m(), name="servo")
    servo.connect(servo.handle("tab_tops", 0), body.handle("servo_holes", 0))
    servo.connect(servo.handle("tab_tops", 1), body.handle("servo_holes", 1), check=True)
    horn = asm.add(ServoHorn(), name="horn")
    # the arm turned from along the servo (down) to its angle (the mirrored frame turns it the
    # other way round the axis)
    horn.connect("servo", servo.handle("horn"), Revolute(value=-(90 + horn_angle(PEN.pin_down_z + pin_travel))))
    asm.add(HORN_PIN, name="pin", color="DimGray").connect("horn", horn.handle("holes", PIN_HOLE))
    # the slide on the rod, from the rod's bottom end; the pen in its V, tip on the bed at contact
    slide = asm.add(pen_slide.PART, name="slide", color="Orange")
    rod_to_slide = PEN.slide_z0 - (PEN.upper_arm_top - PEN.rod_length)
    travel = (rod_to_slide, rod_to_slide + PEN.lift)  # pen at contact .. lifted
    slide.connect("sleeve", rod.handle("start"), Slider(aligned=True, value=rod_to_slide + lift, limits=travel))
    held_at = pen_slide.PEN_V[2][3] - FRAME.bed_top_z
    pen = Pen(dia=pen_dia, held_at=held_at)
    asm.add(pen, name="pen", color="Crimson").connect("v_block", slide.handle("pen_v"))
    # the thumbscrew's tip on the pen, through the nut in the yoke bar
    nut = asm.add(HexNut(5), name="thumbscrew_nut")
    nut.connect("bottom", slide.handle("thumbscrew_nut"))
    pen_front = PEN.pen_axis_depth(pen_dia) + pen_dia / 2
    head_out = pen_front + PEN.clamp_screw_length - PEN.yoke_bar_depth[1]
    thumbscrew = SocketHeadScrew(5, PEN.clamp_screw_length)
    asm.fasten(
        thumbscrew,
        slide.handle("thumbscrew"),
        thread=nut.handle("bottom"),
        joint=Fixed(offset=head_out),
        name="thumbscrew",
    )
    for i, hole in enumerate(body.handles("screw_holes")):
        asm.expose(f"screw_holes[{i}]", hole)
    for i, seat in enumerate(body.handles("clamp_screws")):
        asm.expose(f"clamp_screws[{i}]", seat)


def mount_on_carriage(asm: AssemblyBuilder, head: InstanceRef, carriage: InstanceRef) -> None:
    """The pen holder on the carriage's tool plate (its plate's back ``PEN.plate_depth[0]`` off
    the carriage's face), screwed into the carriage's captive nuts."""
    gap = Fixed(offset=PEN.plate_depth[0])
    head.connect(head.handle("screw_holes", 0), carriage.handle("tool_plate_holes", 0), gap)
    head.connect(head.handle("screw_holes", 1), carriage.handle("tool_plate_holes", 1), gap, check=True)
    nuts = carriage.handles("tool_plate_nuts")
    for i, seat in enumerate(head.handles("clamp_screws")):
        screw = SocketHeadScrew(TOOL_PLATE.screw_size, TOOL_PLATE.screw_length)
        asm.fasten(screw, seat, thread=nuts, name=f"tool_plate_screw_{i}")


PEN_HOLDER_UNIT = Assembly(
    name="pen_holder_unit",
    description="The v1 pen holder: body, rod, slide, servo and horn, screws and a pen",
    parameters=(
        Parameter("pen_up", 0.0, "", (0, 1), "the servo's travel: 0 pen down, 1 pen up"),
        Parameter("pen_dia", 10.0, "mm", REQ.pen_dia_range, "the pen's diameter"),
    ),
    define=_define_pen_holder,
)


def _define_fit_check(asm: AssemblyBuilder) -> None:
    """The carriage on its beam, the pen holder screwed to its tool plate, pen up."""
    carriage = asm.ground(CARRIAGE_UNIT)
    carriage_beam(asm)
    mount_on_carriage(asm, asm.add(PEN_HOLDER_UNIT, name="pen_holder", pen_up=1), carriage)


PEN_HOLDER_FIT_CHECK = Assembly(
    name="pen_holder",
    description="The carriage with its pen holder on a piece of the beam, pen up",
    define=_define_fit_check,
)


def pen_holder_assembly(pen_up: bool = False, pen_dia: float = 10.0) -> list[Solid]:
    """The pen holder in the carriage-local frame (carriage front face at y = plate_front_y)."""
    return PEN_HOLDER_UNIT.solids(pen_up=float(pen_up), pen_dia=pen_dia)


def pen_holder_fit_check() -> list[Solid]:
    """The carriage with its pen holder on a piece of the beam, pen up."""
    return PEN_HOLDER_FIT_CHECK.solids()
