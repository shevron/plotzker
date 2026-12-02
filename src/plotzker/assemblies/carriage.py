"""X carriage with wheels, eccentric spacers, bolts and X belt clamps (fit check, T3.3).

Carriage-local frame (``params.Carriage``), defined by connecting handles
(:mod:`cadder.assembly`): the carriage is grounded, everything else is connected to it.
Not printable.
"""

from typing import TYPE_CHECKING

from cadder.assembly import Assembly, AssemblyBuilder, Fixed, HandleRef, InstanceRef, Parameter, Revolute
from cadder.handles import handle
from cadder.hardware import ECCENTRIC_SPEC, EccentricSpacer, HexNut, SocketHeadScrew, VSlot, VWheel, metric

from plotzker.assemblies.nuts import pressed_nuts
from plotzker.params import BEAM, CARRIAGE, CLAMP
from plotzker.parts import belt_clamp, x_carriage

if TYPE_CHECKING:
    from pythonscad import Solid


AXLE_BOLT_L = 42  #: M5 axle bolt length (washer and head sit in the counterbore)


def _define_carriage(asm: AssemblyBuilder, ecc_rot: float) -> None:
    """Carriage, wheels, spacers, axle bolts and nuts, X belt clamps and their screws, the
    endstop trigger and the nuts pressed into the carriage."""
    carriage = asm.ground(x_carriage.PART, color="MediumSeaGreen")
    # the bolt head and its washer sit in the 2 mm counterbore: the head's underside is
    # (recess - washer) below the front face
    head_in = Fixed(offset=metric(5).washer_thickness - CARRIAGE.head_recess)
    # a bottom bolt runs through the plate into the spacer's bore: its head on the washer in
    # the counterbore, the plate (less the counterbore and the spacer's boss) from the bore
    bolt_in_bore = Fixed(
        offset=CARRIAGE.plate_thickness
        - CARRIAGE.head_recess
        + metric(5).washer_thickness
        - ECCENTRIC_SPEC.boss_length
    )
    for i in range(2):
        top = asm.add(VWheel(), name=f"wheel_top_{i}")
        top.connect("front", carriage.handle("wheel_seats_top", i), Revolute())
        _axle_bolt(asm, f"top_{i}", carriage.handle("wheel_axles_top", i), head_in, top)
        # bottom wheels on eccentric spacers: the boss sits in the plate, the wheel and its
        # bolt on the spacer's bore, ECCENTRIC_SPEC.offset beside the boss axis (at ecc_rot = 0
        # along the beam: the wheel at its design height, mid-way in the adjustment)
        spacer = asm.add(EccentricSpacer(ecc_rot), name=f"spacer_{i}")
        spacer.connect("plate", carriage.handle("spacer_holes", i))
        wheel = asm.add(VWheel(), name=f"wheel_bottom_{i}")
        wheel.connect("front", spacer.handle("wheel"), Revolute())
        _axle_bolt(asm, f"bottom_{i}", spacer.handle("bore"), bolt_in_bore, wheel)
    clamp_nuts = pressed_nuts(asm, carriage.handles("belt_clamp_nuts"), "belt_clamp_nut")
    for i, mount in enumerate(carriage.handles("belt_clamps")):
        clamp = asm.add(belt_clamp.PART, name=f"belt_clamp_{i}", color="Gold")
        clamp.connect("mount", mount)
        asm.add(belt_clamp.BELT_END, name=f"belt_end_{i}", color="#111").connect("back", mount)
        for k, seat in enumerate(clamp.handles("screw_seats")):
            asm.fasten(SocketHeadScrew(3, CLAMP.screw_length), seat, thread=clamp_nuts, name=f"clamp_screw_{i}_{k}")
    # X endstop trigger: the screw head outside the rear block's left end touches the
    # switch; a lock nut sits between head and block (shown at the end of its
    # adjustment, as params.XEndstopMount.head_x_min assumes), a captive nut inside
    lock_nut = asm.add(HexNut(3), name="trigger_lock_nut")
    lock_nut.connect("top", carriage.handle("trigger_screw"))
    (captive,) = pressed_nuts(asm, carriage.handles("trigger_nut"), "trigger_nut")
    trigger = SocketHeadScrew(3, CARRIAGE.trigger_screw_length)
    asm.fasten(trigger, lock_nut.handle("bottom"), thread=captive, name="trigger_screw")
    # the tool plate's captive nuts: the tool head's screws reach into them
    for i, nut in enumerate(pressed_nuts(asm, carriage.handles("tool_plate_nuts"), "tool_plate_nut")):
        asm.expose(f"tool_plate_nuts[{i}]", nut)
    for i, hole in enumerate(carriage.handles("tool_plate_holes")):
        asm.expose(f"tool_plate_holes[{i}]", hole)
    asm.expose("beam", carriage.handle("beam"))  # where it rides on the beam


def _axle_bolt(asm: AssemblyBuilder, suffix: str, seat: HandleRef, joint: Fixed, wheel: InstanceRef) -> None:
    """A wheel's axle bolt from ``seat`` through the wheel, into the nut on its back."""
    nut = asm.add(HexNut(5), name=f"axle_nut_{suffix}")
    nut.connect("bottom", wheel.handle("back"))
    bolt = SocketHeadScrew(5, AXLE_BOLT_L)
    asm.fasten(bolt, seat, thread=nut.handle("bottom"), joint=joint, name=f"axle_bolt_{suffix}")


CARRIAGE_UNIT = Assembly(
    name="carriage_unit",
    description="The X carriage with its wheels, eccentric spacers, axle bolts, belt clamps and trigger",
    parameters=(Parameter("ecc_rot", 0, "°", (0, 360), "the eccentric spacers' adjustment"),),
    define=_define_carriage,
)


def carriage_beam(asm: AssemblyBuilder) -> None:
    """A 240 mm piece of the beam under the carriage, for fit checks in the carriage frame."""
    asm.place(VSlot(240, BEAM.size), at=handle([-120, -BEAM.depth / 2, BEAM.bottom_z]), name="beam")


def _define_fit_check(asm: AssemblyBuilder) -> None:
    asm.ground(CARRIAGE_UNIT)
    carriage_beam(asm)


CARRIAGE_FIT_CHECK = Assembly(
    name="carriage",
    description="The carriage assembly on a 240 mm piece of the beam",
    define=_define_fit_check,
)


def carriage_assembly(ecc_rot: float = 0) -> list[Solid]:
    """The carriage unit's solids, for assemblies still built from lists of solids."""
    return CARRIAGE_UNIT.solids(ecc_rot=ecc_rot)


def carriage_fit_check() -> list[Solid]:
    """The carriage assembly on a 240 mm piece of the beam."""
    return CARRIAGE_FIT_CHECK.solids()
