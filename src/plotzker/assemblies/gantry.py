"""Y gantry: 2 × gantry end bracket on 4 × SCS10UU, the 4020 beam, Y belt clamps,
the X motor / idler / endstop mounts and fasteners (fit check, T3.2 + T3.4).

Defined by connecting handles (:mod:`cadder.assembly`). Each gantry end is built in its
bracket-local frame; the right one's is the left one's mirror image (x → -x), and its bracket
(modeled in the left frame, printed mirrored) is grounded mirrored there. All other parts
connect to it as they are: real, unmirrored hardware. Machine frame (``params``). Not
printable.
"""

from typing import TYPE_CHECKING

from cadder.assembly import Assembly, AssemblyBuilder, Fixed, InstanceRef, Parameter, Revolute, Slider
from cadder.handles import frame_axes, handle, mirror_matrix, place_in_frame
from cadder.hardware import (
    GT2_SPEC,
    IDLER_SPEC,
    NEMA17_SPEC,
    PULLEY_SPEC,
    Gt2Idler,
    Gt2Pulley,
    HexNut,
    Nema17,
    Scs10uu,
    Shaft,
    SocketHeadScrew,
    VSlot,
)
from cadder.part import PartKind, PurchasedPart
from cadder.types import Side
from pythonscad import cube

from plotzker.hardware import ENDSTOP, Y_SHAFT
from plotzker.params import BEAM, BRACKET, CLAMP, FRAME, LOOM, X_BELT, X_DRIVE, X_IDLER, Y_AXIS, FloatingIdler
from plotzker.parts import belt_clamp, gantry_end_bracket, idler_slider, loom_anchor, x_endstop_mount, x_motor_mount

if TYPE_CHECKING:
    from pythonscad import Solid


def x_endstop_keepout() -> Solid:
    """Space that must stay free for the X endstop's plug, in the left bracket-local frame."""
    return place_in_frame(ENDSTOP.keepout(), *frame_axes(x_endstop_mount.BOARD))


def _x_motor(asm: AssemblyBuilder, mount: InstanceRef) -> None:
    """The X motor on its mount, the pulley on its shaft, the motor screws."""
    motor = asm.add(Nema17(), name="x_motor")
    motor.connect("face", mount.handle("motor"))
    # the pulley's hub this far out from the boss along the shaft
    hub_gap = X_DRIVE.motor_face_y - NEMA17_SPEC.boss_height - X_DRIVE.pulley_hub_y
    asm.add(Gt2Pulley(), name="x_pulley").connect("bottom", motor.handle("boss"), Revolute(offset=hub_gap))
    for i, hole in enumerate(mount.handles("motor_screws")):
        asm.fasten(SocketHeadScrew(3, 10), hole, thread=motor.handles("holes"), name=f"motor_screw_{i}")


def floating_idler(asm: AssemblyBuilder, idler: FloatingIdler, tower: InstanceRef, suffix: str = "") -> None:
    """A floating idler on its tower (T3.26): the slider facing the tower plate at mid-travel,
    the idler between its arms, the axle and tension screws and their nuts. ``tower`` has the
    ``tension_slot`` and ``tension_screw`` handles."""
    slider = asm.add(idler_slider.PART, name=f"idler_slider{suffix}", color="Orange")
    slider.connect("rear", tower.handle("tension_slot"), Fixed(offset=idler.rear_mid - idler.plate_thickness))
    # the idler's flange faces the slider's head-side arm, half the spare gap from it
    flange = "bottom" if X_IDLER.head_side > 0 else "top"  # the slider's own head side
    asm.add(Gt2Idler(), name=f"idler{suffix}").connect(
        flange, slider.handle("idler_seat"), Revolute(offset=(idler.gap_y - IDLER_SPEC.width) / 2)
    )
    axle_nut = asm.add(HexNut(idler.axle_screw_size), name=f"axle_nut{suffix}")
    axle_nut.connect("top", slider.handle("axle_nut"))
    axle_screw = SocketHeadScrew(idler.axle_screw_size, idler.axle_length)
    asm.fasten(axle_screw, slider.handle("axle"), thread=axle_nut.handle("top"), name=f"axle_screw{suffix}")
    tension_nut = asm.add(HexNut(idler.screw_size), name=f"tension_nut{suffix}")
    tension_nut.connect("bottom", slider.handle("tension_nut"))
    tension_screw = SocketHeadScrew(idler.screw_size, idler.screw_length)
    asm.fasten(
        tension_screw,
        tower.handle("tension_screw"),
        thread=tension_nut.handle("bottom"),
        name=f"tension_screw{suffix}",
    )


def _define_end(asm: AssemblyBuilder, side: Side) -> None:
    """One gantry end in its bracket-local frame. ``side`` selects the X drive hardware:
    LEFT = idler + endstop, RIGHT = motor."""
    if side is Side.LEFT:
        bracket = asm.ground(gantry_end_bracket.PART_LEFT, color="DarkOrange")
    else:
        bracket = asm.ground(gantry_end_bracket.PART_RIGHT, at=mirror_matrix((1, 0, 0)), color="DarkOrange")
    blocks = {}
    for i, row in enumerate(("front", "rear")):
        # each SCS block on its seat; its four top holes must line up with the bracket's
        blocks[row] = block = asm.add(Scs10uu(), name=f"scs_{row}")
        block.connect("top", bracket.handle("scs_seats", i))
        asm.check_group(block.handles("top_holes"), bracket.handles(f"scs_holes_{row}"))
    for k, bolt in enumerate(bracket.handles("block_bolts_front")):
        front_holes = blocks["front"].handles("top_holes")
        asm.fasten(SocketHeadScrew(5, 20), bolt, thread=front_holes, name=f"block_bolt_front_{k}")
    # the X motor / endstop mount's foot sits on the rear block's bolts: the motor mount's on
    # the front row, the endstop mount's on the rear row; those bolts are 5 mm longer
    rear_bolts = bracket.handles("block_bolts_rear")
    if side is Side.RIGHT:
        mount = asm.add(x_motor_mount.PART, color="DarkOrange")
        clamped = (0, 2)
    else:
        mount = asm.add(x_endstop_mount.PART, color="DarkOrange")
        clamped = (1, 3)
    for j, k in enumerate(clamped):
        mount.connect(mount.handle("foot_holes", j), rear_bolts[k], check=j > 0)
    rear_holes = blocks["rear"].handles("top_holes")
    for k, bolt in enumerate(rear_bolts):
        if k in clamped:  # through the mount's foot
            seat = mount.handle("foot_seats", clamped.index(k))
            bolt_part = x_motor_mount.FOOT_BOLT if side is Side.RIGHT else SocketHeadScrew(5, 25)
            asm.fasten(bolt_part, seat, thread=rear_holes, name=f"block_bolt_rear_{k}")
        else:
            asm.fasten(SocketHeadScrew(5, 20), bolt, thread=rear_holes, name=f"block_bolt_rear_{k}")
    if side is Side.RIGHT:
        _x_motor(asm, mount)
    else:
        floating_idler(asm, X_IDLER, bracket)
        asm.add(ENDSTOP, name="x_endstop").connect("bottom", mount.handle("board"))
    clamp_nuts = asm.press_nuts(bracket.handles("belt_clamp_nuts"), "belt_clamp_nut")
    for k, mount_face in enumerate(bracket.handles("belt_clamps")):
        clamp = asm.add(belt_clamp.PART, name=f"belt_clamp_{k}", color="Gold")
        clamp.connect("mount", mount_face)
        asm.add(belt_clamp.BELT_END, name=f"belt_end_{k}", color="#111").connect("back", mount_face)
        for j, seat in enumerate(clamp.handles("screw_seats")):
            asm.fasten(SocketHeadScrew(3, CLAMP.screw_length), seat, thread=clamp_nuts, name=f"clamp_screw_{k}_{j}")
    trigger_nut = asm.press_nuts(bracket.handles("trigger_nut"), "trigger_nut")
    trigger = SocketHeadScrew(3, BRACKET.trigger_screw_length)
    asm.fasten(trigger, bracket.handle("trigger_screw"), thread=trigger_nut, name="trigger_screw")
    if side is Side.RIGHT:
        anchor = asm.add(loom_anchor.PART, color="DarkOrange")
        anchor.connect("base", bracket.handle("loom_anchor_seat"))
        asm.check_group(anchor.handles("screw_holes"), bracket.handles("loom_anchor"))
        anchor_nuts = asm.press_nuts(bracket.handles("loom_anchor_nuts"), "anchor_nut")
        for k, seat in enumerate(anchor.handles("screw_seats")):
            screw = SocketHeadScrew(3, LOOM.anchor_screw_length)
            asm.fasten(screw, seat, thread=anchor_nuts, name=f"anchor_screw_{k}")
        asm.expose("loom", anchor.handle("loom"))
    # the beam bolts go into the beam's end bores (GANTRY_UNIT adds them)
    for k, bolt in enumerate(bracket.handles("beam_bolts")):
        asm.expose(f"beam_bolts[{k}]", bolt)
    asm.expose("beam_seat", bracket.handle("beam_seat"))
    asm.expose("bore", blocks["front"].handle("bore_front"))  # where the end rides on its shaft


GANTRY_END_LEFT = Assembly(
    name="gantry_end_left",
    description="Close-up of the left gantry end: X idler and endstop",
    define=lambda asm: _define_end(asm, Side.LEFT),
)
GANTRY_END_RIGHT = Assembly(
    name="gantry_end_right",
    description="Close-up of the right gantry end: X motor",
    define=lambda asm: _define_end(asm, Side.RIGHT),
)
GANTRY_END = {Side.LEFT: GANTRY_END_LEFT, Side.RIGHT: GANTRY_END_RIGHT}

#: The X belt's upper (return) run, idler to pulley
X_BELT_RETURN = PurchasedPart(
    name="x_belt_return",
    description="The X belt's upper run, idler to pulley",
    builder=lambda: cube(
    kind=PartKind.REFERENCE,  # shown, not bought: the belt's length is in the belt lines
        [Y_AXIS.shaft_spacing - X_DRIVE.idler_x - X_DRIVE.motor_x, GT2_SPEC.width, GT2_SPEC.thickness]
    ),
)


def _define_gantry(asm: AssemblyBuilder, gantry_y: float) -> None:
    """Both ends on their blocks and the beam between them, centered (midway between the
    blocks) at machine y = ``gantry_y``."""
    left_x, right_x = Y_AXIS.shaft_x
    left = asm.ground(GANTRY_END_LEFT, at=handle([left_x, gantry_y, Y_AXIS.scs_top_z]), name="end_left")
    right = asm.ground(GANTRY_END_RIGHT, at=handle([right_x, gantry_y, Y_AXIS.scs_top_z]), name="end_right")
    beam = asm.add(VSlot(BEAM.length, BEAM.size), name="beam")
    beam.connect("start", left.handle("beam_seat"))
    beam.connect("end", right.handle("beam_seat"), check=True)  # the beam fits between the ends
    for side, end, bores in ((Side.LEFT, left, "start_bores"), (Side.RIGHT, right, "end_bores")):
        for k, seat in enumerate(end.handles("beam_bolts")):
            bolt = SocketHeadScrew(BRACKET.beam_bolt_size, BRACKET.beam_bolt_length)
            asm.fasten(bolt, seat, thread=beam.handles(bores), name=f"beam_bolt_{side.value}_{k}")
    belt_z = X_BELT.pulley_axis_z + PULLEY_SPEC.pitch_dia / 2 - GT2_SPEC.pitch_line_from_back
    asm.place(
        X_BELT_RETURN,
        at=handle([left_x + X_DRIVE.idler_x, gantry_y + X_BELT.y - GT2_SPEC.width / 2, belt_z]),
        color="#111",
    )
    asm.expose("bore_left", left.handle("bore"))
    asm.expose("bore_right", right.handle("bore"))
    asm.expose("loom", right.handle("loom"))  # the loom anchor's groove end
    asm.expose("beam_start", beam.handle("start"))  # the carriage slides from here


GANTRY_UNIT = Assembly(
    name="gantry_unit",
    description="The gantry: both ends on their SCS blocks and the beam",
    parameters=(Parameter("gantry_y", FRAME.board_size[1] / 2, "mm", None, "machine y of the gantry's center"),),
    define=_define_gantry,
)


def _define_fit_check(asm: AssemblyBuilder) -> None:
    mid_y = FRAME.board_size[1] / 2
    gantry = asm.ground(GANTRY_UNIT, gantry_y=mid_y)
    for side, x in zip(("left", "right"), Y_AXIS.shaft_x, strict=True):
        shaft = asm.place(Shaft(400, Y_SHAFT.dia), at=handle([x, mid_y - 200, Y_AXIS.shaft_z]), name=f"shaft_{side}")
        # the blocks ride on the shafts: their bores line up with the shafts' axes
        gantry.connect(f"bore_{side}", shaft.handle("start"), Slider(aligned=True), check=True)


GANTRY_FIT_CHECK = Assembly(
    name="gantry",
    description="The gantry at mid-board on 400 mm stubs of the Y shafts",
    define=_define_fit_check,
)


def gantry_end_local(side: Side = Side.LEFT) -> list[Solid]:
    """One gantry end's solids in the left bracket-local frame."""
    return GANTRY_END[side].solids()


def gantry_assembly(gantry_y: float) -> list[Solid]:
    """The gantry's solids with its center at machine y = ``gantry_y``."""
    return GANTRY_UNIT.solids(gantry_y=gantry_y)


def gantry_fit_check() -> list[Solid]:
    """The gantry at mid-board on 400 mm stubs of the Y shafts."""
    return GANTRY_FIT_CHECK.solids()
