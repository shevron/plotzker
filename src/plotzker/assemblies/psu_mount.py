"""The 24 V supply beside the baseboard's right edge: PSU, two brackets, the terminal hood with
the C14 inlet and the XT60, and their screws (T3.31, D38).

Defined by connecting handles (:mod:`cadder.assembly`), in the machine frame: the PSU is
grounded with its frame (``hardware/psu.py``) turned +90° about y (its x points down, its z out
of the board's edge) at ``PSU_MOUNT.origin``; the brackets and the hood connect to its holes.
The wood screws join it to the board: :func:`fasten_to_board` adds them.
Not printable.
"""

from typing import TYPE_CHECKING

from cadder.assembly import Assembly, AssemblyBuilder, Fixed, HandleRef, InstanceRef
from cadder.handles import Handle, face_handle, handle
from cadder.hardware import (
    C14_INLET_SPEC,
    XT60_SPEC,
    C14Inlet,
    CountersunkScrew,
    HexNut,
    SocketHeadScrew,
    Xt60Female,
)
from cadder.part import PurchasedPart
from pythonscad import cube

from plotzker.hardware import PSU, PSU_SPEC
from plotzker.params import FRAME, PSU_MOUNT, WOOD_SCREW
from plotzker.parts import psu_bracket, psu_hood

if TYPE_CHECKING:
    from pythonscad import Solid

#: The PSU frame in the machine frame
PSU_FRAME = handle(list(PSU_MOUNT.origin), [0, 90, 0])


def _define_psu_mount(asm: AssemblyBuilder) -> None:
    """The PSU, its brackets and the hood with the inlet, the XT60 and all their screws."""
    supply = asm.ground(PSU, at=PSU_FRAME, name="psu")
    bottom_holes = supply.handles("bottom_holes")
    per_line = len(PSU_SPEC.bottom_hole_x)
    for i in range(len(PSU_SPEC.hole_y)):
        # each bracket on one line of the PSU's bottom holes, screwed in from below
        bracket = asm.add(psu_bracket.PART, name=f"bracket_{i}", color="SteelBlue")
        line = bottom_holes[i * per_line : (i + 1) * per_line]
        bracket.connect(bracket.handle("psu_holes", 0), line[0])
        asm.check_group(bracket.handles("psu_holes"), line)
        for k, seat in enumerate(bracket.handles("psu_screws")):
            screw = SocketHeadScrew(PSU_SPEC.hole_screw_size, PSU_MOUNT.psu_screw_length)
            asm.fasten(screw, seat, thread=line, name=f"bracket_{i}_psu_screw_{k}")
        # where the flanges meet the board's underside, at the wood screws (the pilot holes),
        # and the wood screws' countersinks: the screws go in with the board (fasten_to_board)
        screws_per_bracket = len(PSU_MOUNT.wood_screw_z)
        for k, hole in enumerate(bracket.handles("board_holes")):
            asm.expose(f"board_holes[{i * screws_per_bracket + k}]", hole)
        for k, sink in enumerate(bracket.handles("wood_screws")):
            asm.expose(f"wood_screws[{i * screws_per_bracket + k}]", sink)
    # the hood's tabs on the case's walls at the first line of side holes
    hood = asm.add(psu_hood.PART, name="hood", color="Orange")
    hood.connect("label_hole", supply.handle("label_holes", 0))
    switch_holes = supply.handles("switch_holes")[: len(PSU_SPEC.switch_hole_z)]
    asm.check_group(hood.handles("switch_holes"), switch_holes)
    inlet = asm.add(C14Inlet(), name="inlet")
    inlet.connect(inlet.handle("holes", 0), hood.handle("inlet_holes", 0))
    inlet.connect(inlet.handle("holes", 1), hood.handle("inlet_holes", 1), check=True)
    nuts = []
    for k, trap in enumerate(hood.handles("inlet_nuts")):  # pressed in flush with the boss
        nut = asm.add(HexNut(C14_INLET_SPEC.hole_screw_size), name=f"inlet_nut_{k}")
        nut.connect("bottom", trap, Fixed(aligned=True))
        nuts.append(nut.handle("top"))
    for k, seat in enumerate(inlet.handles("screw_seats")):
        screw = SocketHeadScrew(C14_INLET_SPEC.hole_screw_size, 10)
        asm.fasten(screw, seat, thread=nuts, name=f"inlet_screw_{k}")
    xt60 = asm.add(Xt60Female(), name="xt60")
    xt60.connect(xt60.handle("holes", 0), hood.handle("xt60_holes", 0))
    xt60.connect(xt60.handle("holes", 1), hood.handle("xt60_holes", 1), check=True)
    xt60_nuts = []
    for k, trap in enumerate(hood.handles("xt60_nuts")):  # pressed into the bosses, on the wall
        nut = asm.add(HexNut(XT60_SPEC.hole_screw_size), name=f"xt60_nut_{k}")
        nut.connect("bottom", trap, Fixed(aligned=True))
        xt60_nuts.append(nut.handle("top"))  # the screw enters it from the wall
    for k, sink in enumerate(xt60.handles("countersinks")):
        cs_screw = CountersunkScrew(XT60_SPEC.hole_screw_size, PSU_MOUNT.xt60_screw_length, XT60_SPEC.countersink_dia)
        asm.fasten(cs_screw, sink, thread=xt60_nuts, name=f"xt60_screw_{k}")
    case_holes = (*supply.handles("label_holes"), *supply.handles("switch_holes"))
    for k, seat in enumerate((*hood.handles("label_screws"), *hood.handles("switch_screws"))):
        screw = SocketHeadScrew(PSU_SPEC.hole_screw_size, PSU_MOUNT.hood_screw_length)
        asm.fasten(screw, seat, thread=case_holes, name=f"hood_screw_{k}")


def pilot_handles(under: float) -> tuple[Handle, ...]:
    """The wood screws' blind pilot holes in the baseboard's underside (at z = ``under``): the
    screws may go no deeper than ``WOOD_SCREW.tip_margin`` short of the board's top."""
    depth = FRAME.board_size[2] - WOOD_SCREW.tip_margin
    return tuple(
        Handle(face_handle([x, y, under], (0, 0, -1)), "hole", WOOD_SCREW.dia, extra={"depth": depth})
        for x, y in PSU_MOUNT.pilot_xy
    )


def fasten_to_board(asm: AssemblyBuilder, mount: InstanceRef, pilots: tuple[HandleRef, ...]) -> None:
    """The mount's brackets on the board's underside (``pilots``) and their wood screws."""
    mount.connect(mount.handle("board_holes", 0), pilots[0])
    for k in range(1, len(pilots)):
        mount.connect(mount.handle("board_holes", k), pilots[k], check=True)
    for k, sink in enumerate(mount.handles("wood_screws")):
        wood_screw = CountersunkScrew(WOOD_SCREW.dia, WOOD_SCREW.length, WOOD_SCREW.head_dia)
        asm.fasten(wood_screw, sink, thread=pilots, name=f"psu_wood_screw_{k}")


PSU_MOUNT_UNIT = Assembly(
    name="psu_mount_unit",
    description="The PSU on its brackets, with the terminal hood, inlet, XT60 and screws",
    define=_define_psu_mount,
)


def psu_mount_assembly() -> list[Solid]:
    """Everything in the machine frame."""
    return PSU_MOUNT_UNIT.solids()


def board_piece() -> Solid:
    """The corner of the baseboard the mount hangs from (machine frame)."""
    board_x, _, board_thickness = FRAME.board_size
    y0 = PSU_MOUNT.terminal_y - PSU_MOUNT.depth - 20
    length = PSU_SPEC.size[1] + PSU_MOUNT.depth + 40
    return cube([120, length, board_thickness]).translate([board_x - 120, y0, -board_thickness])


#: The baseboard's corner, for the fit check (see plotzker.assemblies.baseboard for the board)
BOARD_PIECE = PurchasedPart(
    name="baseboard_piece",
    description="The baseboard's corner",
    builder=board_piece,
    handles={"psu_pilots": pilot_handles(-FRAME.board_size[2])},
)


def _define_fit_check(asm: AssemblyBuilder) -> None:
    board = asm.ground(BOARD_PIECE, name="baseboard", color="BurlyWood")
    fasten_to_board(asm, asm.add(PSU_MOUNT_UNIT, name="psu_mount_unit"), board.handles("psu_pilots"))


PSU_MOUNT_FIT_CHECK = Assembly(
    name="psu_mount",
    description="The PSU on its brackets beside a piece of the baseboard, hood and inlet",
    define=_define_fit_check,
)


def psu_mount_fit_check() -> list[Solid]:
    """The mount on a piece of the baseboard."""
    return PSU_MOUNT_FIT_CHECK.solids()
