"""Machine layout skeleton: baseboard, Y axis, bed, media envelope, gantry and carriage.

Quick layout check of the height stack-up, travel and clearances, with plain boxes for the
baseboard and the bed. The full machine (drilled board, runners, bed posts, pen holder)
is ``machine.py`` (T3.7).

Defined by connecting handles (:mod:`cadder.assembly`), in the machine frame (``params``): the
shafts lie in their SK10s and the gantry rides on them (both checked); the Y drives stand
beside the shafts; the carriage sits on the beam at its travel position. Not printable.
"""

from typing import TYPE_CHECKING

import numpy as np
from cadder.assembly import Assembly, AssemblyBuilder, HandleRef, InstanceRef, Parameter, Slider
from cadder.handles import compose, handle
from cadder.hardware import Shaft, Sk10
from cadder.part import PurchasedPart
from cadder.types import Matrix
from pythonscad import cube

from plotzker.assemblies.carriage import CARRIAGE_UNIT
from plotzker.assemblies.gantry import GANTRY_UNIT
from plotzker.assemblies.y_drive import BOARD_STAND_IN, Y_DRIVE_UNIT
from plotzker.hardware import Y_SHAFT
from plotzker.params import CARRIAGE, FRAME, REQ, TOOL_PLATE, Y_AXIS

if TYPE_CHECKING:
    from pythonscad import Solid

#: Paths (prefixes) of the moving parts in the skeleton and the machine
MOVING = ("gantry/", "y_drive/", "carriage/")


def gantry_y_at(position: float) -> float:
    """Gantry center along Y; ``position`` 0 = front end of travel, 1 = back end."""
    front, back = Y_AXIS.gantry_y_range
    return front + position * (back - front)


def carriage_x_at(position: float) -> float:
    """Carriage center along X; ``position`` 0 = left end of travel, 1 = right end."""
    left, right = CARRIAGE.center_x_range
    return left + position * (right - left)


def moving_units(
    asm: AssemblyBuilder, shafts: dict[str, HandleRef], gantry_position: float, carriage_position: float
) -> tuple[InstanceRef, InstanceRef]:
    """The gantry on the Y ``shafts`` (their start handles, by side), both Y drives and the
    carriage, at the given travel fractions (0..1); returns the gantry and the carriage. The
    gantry slides on the left shaft (checked on the right one) and the carriage on the beam,
    each within its travel; both units are modeled at their position in the machine frame, so
    the slides only say how far along they are."""
    gantry_y = gantry_y_at(gantry_position)
    gantry = asm.add(GANTRY_UNIT, name="gantry", gantry_y=gantry_y)
    shaft = asm.instance(shafts["left"].instance)
    shaft_start = compose(shaft.placement, shaft.handle(shafts["left"].name).matrix)
    depth = _depth(asm.instance("gantry").handle("bore_left").matrix, shaft_start)
    along = -shaft_start[1][2]  # into the shaft per mm of y
    travel = sorted(depth + (y - gantry_y) * along for y in Y_AXIS.gantry_y_range)
    gantry.connect("bore_left", shafts["left"], Slider(aligned=True, value=depth, limits=(travel[0], travel[1])))
    gantry.connect("bore_right", shafts["right"], Slider(aligned=True), check=True)
    asm.ground(Y_DRIVE_UNIT, name="y_drive", gantry_y=gantry_y)
    carriage_x = carriage_x_at(carriage_position)
    carriage = asm.add(CARRIAGE_UNIT, name="carriage")
    seat = compose(handle([carriage_x, gantry_y, 0]), asm.instance("carriage").handle("beam").matrix)
    beam_start = asm.instance("gantry").handle("beam_start").matrix
    depth = _depth(seat, beam_start)
    along = -beam_start[0][2]  # into the beam per mm of x
    travel = sorted(depth + (x - carriage_x) * along for x in CARRIAGE.center_x_range)
    carriage.connect(
        "beam", gantry.handle("beam_start"), Slider(aligned=True, value=depth, limits=(travel[0], travel[1]))
    )
    return gantry, carriage


def _depth(own: Matrix, target: Matrix) -> float:
    """How far a Slider takes ``own`` into ``target`` (both frames in one frame): along the
    target's -z."""
    offset = np.subtract(np.array(own)[:3, 3], np.array(target)[:3, 3])
    return float(np.dot(offset, -np.array(target)[:3, 2]))


#: Plain boxes for the skeleton's bed, the thickest media and the tool plate's area
BED_STAND_IN = PurchasedPart(
    name="bed_panel_stand_in",
    description="The bed panel's outline",
    builder=lambda: cube([*FRAME.bed_size, FRAME.bed_panel_thickness]).color("Tan", 0.8),
)
STEEL_STAND_IN = PurchasedPart(
    name="steel_sheet_stand_in",
    description="The steel sheet's outline (as large as the bed)",
    builder=lambda: cube([*FRAME.bed_size, FRAME.bed_steel_thickness]).color("SlateGray"),
)
MEDIA_ENVELOPE = PurchasedPart(
    name="media_envelope",
    description="The thickest media at A3",
    builder=lambda: cube([*REQ.media_a3, REQ.media_max_thickness]).color("Orange", 0.25),
)
TOOL_PLATE_AREA = PurchasedPart(
    name="tool_plate_area",
    description="The tool plate's area on the carriage's front face",
    builder=lambda: cube([TOOL_PLATE.width, 1, TOOL_PLATE.height]).color("Crimson", 0.5),
)


def _define_skeleton(asm: AssemblyBuilder, gantry_position: float, carriage_position: float) -> None:
    """Board, shafts in their SK10s, bed, media envelope, the moving parts and the tool plate."""
    board_x, board_y, _ = FRAME.board_size
    asm.place(BOARD_STAND_IN, at=handle([0, 0, 0]), name="baseboard")
    shafts = {}
    for side, x in zip(("left", "right"), Y_AXIS.shaft_x, strict=True):
        shaft = asm.place(
            Shaft(Y_SHAFT.length, Y_SHAFT.dia), at=handle([x, Y_AXIS.shaft_y0, Y_AXIS.shaft_z]), name=f"shaft_{side}"
        )
        shafts[side] = shaft.handle("start")
        for i, y in enumerate(Y_AXIS.sk10_y):
            support = asm.place(Sk10(), at=handle([x, y, 0]), name=f"sk10_{side}_{i}")
            support.connect("bore_front", shaft.handle("start"), Slider(aligned=True), check=True)
    bed_x0, bed_y0 = FRAME.bed_origin
    asm.place(BED_STAND_IN, at=handle([bed_x0, bed_y0, FRAME.bed_adjust_gap]), name="bed_panel")
    steel_z = FRAME.bed_adjust_gap + FRAME.bed_panel_thickness
    asm.place(STEEL_STAND_IN, at=handle([bed_x0, bed_y0, steel_z]), name="steel_sheet")
    a3_x, a3_y = REQ.media_a3
    media_at = handle([(board_x - a3_x) / 2, (board_y - a3_y) / 2, FRAME.bed_top_z])
    asm.place(MEDIA_ENVELOPE, at=media_at, name="media")
    moving_units(asm, shafts, gantry_position, carriage_position)
    # the tool plate's area marked in red, on the carriage's front face
    plate_x = carriage_x_at(carriage_position) - TOOL_PLATE.width / 2
    plate_y = gantry_y_at(gantry_position) + CARRIAGE.plate_front_y - 1
    asm.place(TOOL_PLATE_AREA, at=handle([plate_x, plate_y, TOOL_PLATE.bottom_z]), name="tool_plate_area")


SKELETON = Assembly(
    name="skeleton",
    description="Frame, Y axis, gantry and carriage",
    parameters=(
        Parameter("gantry_position", 0.5, "", (0, 1), "the gantry's travel: 0 front end, 1 back end"),
        Parameter("carriage_position", 0.5, "", (0, 1), "the carriage's travel: 0 left end, 1 right end"),
    ),
    define=_define_skeleton,
)


def moving_parts(gantry_position: float = 0.5, carriage_position: float = 0.5) -> list[Solid]:
    """Gantry, Y drive and X carriage at the given travel fractions (0..1)."""
    model = SKELETON.model(gantry_position=gantry_position, carriage_position=carriage_position)
    items = []
    for placed in model.walk():
        if placed.path.startswith(MOVING):
            solid = placed.part.solid().align(placed.placement)
            items.append(solid.color(placed.color) if placed.color else solid)
    return items


def skeleton(gantry_position: float = 0.5, carriage_position: float = 0.5) -> list[Solid]:
    """Frame, Y axis, gantry and carriage at the given travel fractions (0..1)."""
    return SKELETON.solids(gantry_position=gantry_position, carriage_position=carriage_position)


def clearance_report() -> str:
    """One-line report of the gap between carriage and media."""
    gap = CARRIAGE.bottom_z - FRAME.media_top_z
    return f"Carriage bottom {CARRIAGE.bottom_z:g} vs media top {FRAME.media_top_z:g} → gap {gap:g}"
