"""Baseboard with its fixings (T3.7, D31): drilled board, runners, SK10 bolts, shafts, bed
panel on its posts, steel sheet, the PSU mount and the loom rails. Everything that does not
move.

Defined by connecting handles (:mod:`cadder.assembly`): the board is grounded and everything
is fixed to it through its holes (runners on their T-nuts, SK10s on their bolts, the bed on its
post springs, the PSU brackets on their pilot holes); the loom rails sit on their marks. Machine
frame (``params``): the board's top face is z = 0. Not printable.
"""

import math
from collections.abc import Callable
from typing import TYPE_CHECKING

from cadder.assembly import Assembly, AssemblyBuilder, Fixed, Slider
from cadder.component import HandleSet
from cadder.geometry import FN_HOLE
from cadder.handles import Handle, face_handle
from cadder.hardware import (
    SK10_SPEC,
    CountersunkScrew,
    HexNut,
    Shaft,
    Sk10,
    SocketHeadScrew,
    Spring,
    TNut,
    VSlot,
    Washer,
)
from cadder.part import Part, PurchasedPart
from pythonscad import cube, cylinder

from plotzker.assemblies.psu_mount import PSU_MOUNT_UNIT, fasten_to_board, pilot_handles
from plotzker.hardware import Y_SHAFT
from plotzker.layout import SIDE_UNDER, Hole, board_holes
from plotzker.params import BASEBOARD, FRAME, LOOM, PSU_MOUNT, Y_AXIS
from plotzker.parts import loom_rail

if TYPE_CHECKING:
    from pythonscad import Solid

_RUNNER_SIZE = (1, 2)  #: 2040 on edge: 20 wide along y, 40 tall
UP, DOWN = (0, 0, 1), (0, 0, -1)
#: the bed panel's post holes
POST_HOLE_DIA = 5.4


def _drill(hole: Hole) -> Solid:
    """The material a hole removes from the baseboard."""
    board_thickness = FRAME.board_size[2]
    if hole.side == SIDE_UNDER:
        assert hole.depth is not None
        return cylinder(d=hole.dia, h=hole.depth + 1, fn=FN_HOLE).translate([hole.x, hole.y, -board_thickness - 1])
    cutter = cylinder(d=hole.dia, h=board_thickness + 2, fn=FN_HOLE).translate([hole.x, hole.y, -board_thickness - 1])
    if hole.countersink_dia:
        depth = (hole.countersink_dia - hole.dia) / 2
        cutter = cutter | cylinder(d1=hole.dia, d2=hole.countersink_dia, h=depth, fn=FN_HOLE).translate(
            [hole.x, hole.y, -depth]
        )
    return cutter


def baseboard() -> Solid:
    """The plywood with every hole of the drilling layout, and the right edge's underside eased
    45° for the PSU brackets' corner fillet (T3.31)."""
    board_x, board_y, board_thickness = FRAME.board_size
    board = cube([board_x, board_y, board_thickness]).translate([0, 0, -board_thickness])
    for hole in board_holes():
        board = board - _drill(hole)
    chamfer = PSU_MOUNT.corner_radius * math.sqrt(2)
    ease = cube([chamfer, board_y + 2, chamfer]).translate([-chamfer / 2, -1, -chamfer / 2]).rotate([0, 45, 0])
    board = board - ease.translate([board_x, 0, -board_thickness])
    return board.color("BurlyWood", 0.5)


def _on_top(points: list[tuple[float, float]], kind: str, size: float | None = None) -> tuple[Handle, ...]:
    """Handles on the board's top face at ``points``."""
    return tuple(Handle(face_handle([x, y, 0], UP), kind, size, symmetric=True) for x, y in points)


def _under(points: list[tuple[float, float]], kind: str, size: float | None = None) -> tuple[Handle, ...]:
    """Handles on the board's underside at ``points``."""
    under = -FRAME.board_size[2]
    return tuple(Handle(face_handle([x, y, under], DOWN), kind, size, symmetric=True) for x, y in points)


def _board_handles() -> dict[str, HandleSet]:
    """The board's holes on both faces, and the marks for the parts that aren't pre-drilled."""
    sk10_holes = [(x + dx, y) for x in Y_AXIS.shaft_x for y in Y_AXIS.sk10_y for dx in BASEBOARD.sk10_hole_x]
    runner_holes = [(x, y) for y in BASEBOARD.runner_y for x in BASEBOARD.runner_screw_x]
    posts = list(BASEBOARD.post_xy)
    under = -FRAME.board_size[2]
    return {
        "sk10_holes": _on_top(sk10_holes, "hole", 5),
        "sk10_nuts": _under(sk10_holes, "hole", 5),
        # the runners' top faces at their front ends, centered under their screws
        "runner_seats": tuple(
            Handle(face_handle([BASEBOARD.runner_x[0], y, under], DOWN), "vslot_face") for y in BASEBOARD.runner_y
        ),
        "runner_screws": _on_top(runner_holes, "countersink", 5),
        "runner_tnuts": _under(runner_holes, "hole", 5),
        "spring_seats": _on_top(posts, "spring", BASEBOARD.spring_id),
        "post_heads": _under(posts, "hole", 5),
        # the PSU brackets' wood screws, up into blind pilot holes
        "psu_pilots": pilot_handles(under),
        "loom_hole": Handle(face_handle([LOOM.hole_x, LOOM.hole_y, under], DOWN), "loom"),
        # the loom rails' marks: the wall's loom-side face at each segment's start
        "loom_rails": tuple(Handle(face_handle([LOOM.rail_x, y, 0], UP), "face") for y in LOOM.rail_starts),
    }


BOARD = Part(
    name="baseboard",
    description="The plywood baseboard, drilled to the layout (docs/layout)",
    builder=baseboard,
    handles=_board_handles(),
    stl=False,
)


def bed_panel() -> Solid:
    """The bed panel with its post holes. Frame: its underside's front-left corner."""
    bed_x, bed_y = FRAME.bed_size
    x0, y0 = FRAME.bed_origin
    panel = cube([bed_x, bed_y, FRAME.bed_panel_thickness])
    for x, y in BASEBOARD.post_xy:
        panel = panel - cylinder(d=POST_HOLE_DIA, h=FRAME.bed_panel_thickness + 2, fn=FN_HOLE).translate(
            [x - x0, y - y0, -1]
        )
    return panel.color("Tan", 0.8)


def _panel_handles() -> dict[str, HandleSet]:
    x0, y0 = FRAME.bed_origin
    holes = [(x - x0, y - y0) for x, y in BASEBOARD.post_xy]
    top = FRAME.bed_panel_thickness
    return {
        "springs": tuple(
            Handle(face_handle([x, y, 0], DOWN), "spring", BASEBOARD.spring_id, symmetric=True) for x, y in holes
        ),
        "post_nuts": tuple(Handle(face_handle([x, y, top], UP), "hole", 5, symmetric=True) for x, y in holes),
        "steel_seat": Handle(face_handle([FRAME.steel_margin, FRAME.steel_margin, top], UP), "face"),
    }


BED_PANEL = Part(
    name="bed_panel",
    description="The bed panel, cut to size and drilled for its four posts",
    builder=bed_panel,
    handles=_panel_handles(),
    stl=False,
)

STEEL_SHEET = PurchasedPart(
    name="steel_sheet",
    description="The steel sheet on the bed (magnets hold the media)",
    builder=lambda: cube([*FRAME.steel_size, FRAME.bed_steel_thickness]).color("SlateGray"),
    handles={"bottom": Handle(face_handle([0, 0, 0], DOWN), "face")},
)


def _define_baseboard(asm: AssemblyBuilder) -> None:
    """The board and everything fixed to it."""
    board = asm.ground(BOARD, name="board")
    # the runners: M5 countersunk screws through the board into T-nuts against the slot's lips
    per_runner = len(BASEBOARD.runner_screw_x)
    for i in range(len(BASEBOARD.runner_y)):
        runner = asm.add(VSlot(BASEBOARD.runner_length, _RUNNER_SIZE), name=f"runner_{i}")
        runner.connect("top", board.handle("runner_seats", i))
        for k in range(i * per_runner, (i + 1) * per_runner):
            tnut = asm.add(TNut(5, BASEBOARD.tnut_thickness), name=f"runner_tnut_{k}")
            tnut.connect("top", board.handle("runner_tnuts", k), Fixed(offset=BASEBOARD.slot_lip_thickness))
            screw = CountersunkScrew(5, BASEBOARD.runner_screw_length, BASEBOARD.runner_screw_head_dia)
            asm.fasten(screw, board.handle("runner_screws", k), thread=tnut.handle("top"), name=f"runner_screw_{k}")
    # the shafts in their SK10s; each SK10 on two M5 bolts, a washer and a nut under the board
    sk10_holes, sk10_nuts = board.handles("sk10_holes"), board.handles("sk10_nuts")
    per_sk10 = len(BASEBOARD.sk10_hole_x)
    for side, label in enumerate(("left", "right")):
        shaft = asm.add(Shaft(Y_SHAFT.length, Y_SHAFT.dia), name=f"shaft_{label}")
        supports = []
        for j in range(len(Y_AXIS.sk10_y)):
            support = asm.add(Sk10(), name=f"sk10_{label}_{j}")
            supports.append(support)
            first = (side * len(Y_AXIS.sk10_y) + j) * per_sk10
            for n, base_hole in enumerate(support.handles("base_holes")):
                support.connect(base_hole, sk10_holes[first + n], check=n > 0)
            for n, hole in enumerate(support.handles("holes")):
                tag = f"{label}_{j}_{n}"
                washer = asm.add(Washer(5), name=f"sk10_washer_{tag}")
                washer.connect("bottom", hole)
                under = asm.add(Washer(5), name=f"sk10_under_washer_{tag}")
                under.connect("top", sk10_nuts[first + n])
                nut = asm.add(HexNut(5), name=f"sk10_nut_{tag}")
                nut.connect("top", under.handle("bottom"))
                bolt = SocketHeadScrew(5, BASEBOARD.sk10_bolt_length)
                asm.fasten(bolt, washer.handle("top"), thread=nut.handle("top"), name=f"sk10_bolt_{tag}")
        # the shaft reaches this far past the first support's front face
        overhang = Y_AXIS.sk10_y[0] - SK10_SPEC.length / 2 - Y_AXIS.shaft_y0
        shaft.connect("start", supports[0].handle("bore_front"), Slider(aligned=True, value=-overhang))
        for support in supports[1:]:
            support.connect("bore_front", shaft.handle("start"), Slider(aligned=True), check=True)
        asm.expose(f"shaft_{label}", shaft.handle("start"))
    # the bed panel on four springs, each over a stud from under the board, nut and washer on top
    panel = asm.add(BED_PANEL, name="bed_panel")
    asm.add(STEEL_SHEET, name="steel_sheet").connect("bottom", panel.handle("steel_seat"))
    springs = []
    for k in range(len(BASEBOARD.post_xy)):
        washer = asm.add(Washer(5), name=f"post_washer_{k}")
        washer.connect("top", board.handle("post_heads", k))
        spring = asm.add(
            Spring(BASEBOARD.spring_outer_dia, BASEBOARD.spring_id, FRAME.bed_adjust_gap), name=f"post_spring_{k}"
        )
        spring.connect("bottom", board.handle("spring_seats", k))
        springs.append(spring)
        top_washer = asm.add(Washer(5), name=f"post_top_washer_{k}")
        top_washer.connect("bottom", panel.handle("post_nuts", k))
        nut = asm.add(HexNut(5), name=f"post_nut_{k}")
        nut.connect("bottom", top_washer.handle("top"))
        # the stud from under the board through the nut (at its highest setting: a params design check)
        stud = SocketHeadScrew(5, BASEBOARD.post_bolt_length)
        asm.fasten(stud, washer.handle("bottom"), thread=nut.handle("bottom"), name=f"post_stud_{k}")
    for k, spring in enumerate(springs):
        panel.connect(panel.handle("springs", k), spring.handle("top"), check=k > 0)
    # the PSU brackets' flanges against the board's underside, screwed into the pilot holes
    fasten_to_board(asm, asm.add(PSU_MOUNT_UNIT, name="psu_mount"), board.handles("psu_pilots"))
    for k, mark in enumerate(board.handles("loom_rails")):
        asm.add(loom_rail.PART, name=f"loom_rail_{k}", color="SteelBlue").connect("base", mark)
    asm.expose("loom_hole", board.handle("loom_hole"))


BASEBOARD_UNIT = Assembly(
    name="baseboard_unit",
    description="The baseboard and everything fixed to it: runners, shafts, bed, PSU, loom rails",
    define=_define_baseboard,
)


def _solids(keep: Callable[[str], bool]) -> list[Solid]:
    """The solids of the instances whose path passes ``keep``, in the model's order."""
    model = BASEBOARD_UNIT.model()
    items = []
    for placed in model.walk():
        if keep(placed.path):
            solid = placed.part.solid().align(placed.placement)
            items.append(solid.color(placed.color) if placed.color else solid)
    return items


def runners() -> list[Solid]:
    """The three runners with their M5 countersunk screws and T-nuts."""
    return _solids(lambda path: path.startswith("runner_"))


def shafts_and_supports() -> list[Solid]:
    """Y shafts, SK10 supports and the SK10 bolts with their nuts and washers underneath."""
    return _solids(lambda path: path.startswith(("shaft_", "sk10_")))


def bed() -> list[Solid]:
    """Bed panel, steel sheet and the four adjustment posts (studs, springs, nuts)."""
    return _solids(lambda path: path.startswith(("bed_panel", "steel_sheet", "post_")))


def loom_rails() -> list[Solid]:
    """The six loom rail segments on the board."""
    return _solids(lambda path: path.startswith("loom_rail_"))


def fixed_assembly() -> list[Solid]:
    """Everything that stays put: board, runners, shafts and supports, bed, PSU, loom rails."""
    return BASEBOARD_UNIT.solids()
