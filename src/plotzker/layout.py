"""Drilling layout of the baseboard (T3.7, D31): hole list, 1:1 template, dimension sheets and
hole table.

The 1:1 template (SVG at the board's size, PDF centered on A0) is for a print shop; the A4
dimension sheets are for marking the holes by hand with a tape and square.

The holes are derived from ``params`` (the same numbers the assembly model uses), so the
drawing cannot drift from the CAD. Coordinates: machine frame, origin at the front-left
corner of the baseboard's top face, seen from above; x across, y front to back.

The Y motor and idler mounts are **not pre-drilled** (D26): they are placed around the
aligned SK10s and screwed down through their own holes. They appear as outlines only.
"""

from dataclasses import dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING

from cadder.drawing import SvgDrawing, markdown_table, stroke, write_pdf
from cadder.hardware import SK10_SPEC

from plotzker.params import (
    BASEBOARD,
    FRAME,
    LOOM,
    PSU_MOUNT,
    REQ,
    TOL,
    WOOD_SCREW,
    Y_AXIS,
)

if TYPE_CHECKING:
    from pythonscad import Solid

SIDE_TOP = "top"
SIDE_UNDER = "underside"

PAPER_A0 = (841.0, 1189.0)
PAPER_A4 = (210.0, 297.0)
SHEET_RATIO = 5  #: the A4 dimension sheets are drawn at 1 : SHEET_RATIO
SHEET_ORIGIN = (35.0, 62.0)  #: board's front-left corner on the A4 sheets


@dataclass(frozen=True)
class Hole:
    """One hole in the baseboard."""

    group: str
    x: float
    y: float
    dia: float  #: drill diameter
    side: str = SIDE_TOP  #: face the hole is drilled from
    countersink_dia: float | None = None  #: 90° countersink diameter at the face
    depth: float | None = None  #: blind depth (None = through)
    note: str = ""


def board_holes() -> list[Hole]:
    """Every hole of the baseboard, in the order of the drilling procedure."""
    m5_hole_dia = TOL.bolt_hole_dia(5)
    holes: list[Hole] = []
    for rail, shaft_x in enumerate(Y_AXIS.shaft_x):
        floating = rail == 1
        for y in Y_AXIS.sk10_y:
            for dx in BASEBOARD.sk10_hole_x:
                holes.append(
                    Hole(
                        f"SK10, {'right (oversized)' if floating else 'left (fixed)'} rail",
                        shaft_x + dx,
                        y,
                        BASEBOARD.sk10_float_hole_dia if floating else m5_hole_dia,
                        note="M5 bolt, nut + washer underneath",
                    )
                )
    for runner_y in BASEBOARD.runner_y:
        for x in BASEBOARD.runner_screw_x:
            holes.append(
                Hole(
                    "Runner screws",
                    x,
                    runner_y,
                    m5_hole_dia,
                    countersink_dia=BASEBOARD.runner_screw_head_dia + 2 * TOL.bolt,
                    note="M5 countersunk into a T-nut in the runner",
                )
            )
    for x, y in BASEBOARD.post_xy:
        holes.append(Hole("Bed posts", x, y, m5_hole_dia, note="M5 stud, head under the board"))
    holes.append(Hole("Loom hole", LOOM.hole_x, LOOM.hole_y, LOOM.hole_dia, note="Y loom to the controller; deburr"))
    for x, y in PSU_MOUNT.pilot_xy:
        holes.append(
            Hole(
                "PSU bracket screws",
                x,
                y,
                BASEBOARD.pilot_dia,
                side=SIDE_UNDER,
                depth=WOOD_SCREW.length - WOOD_SCREW.boss_thickness,
                note="pilot for a 4 × 25 wood screw, blind: do not break through the top",
            )
        )
    return holes


def _bbox(solid: Solid) -> tuple[float, float, float, float]:
    """x0, y0, x1, y1 of a solid's footprint."""
    points, _ = solid.mesh()
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def mount_zones() -> dict[str, tuple[float, float, float, float]]:
    """Footprints of the four Y mounts (x0, y0, x1, y1), which are not pre-drilled."""
    from plotzker.parts.y_idler_mount import y_idler_mount_installed
    from plotzker.parts.y_motor_mount import y_motor_mount_installed
    from plotzker.types import Side

    zones = {}
    for side, shaft_x, sign in (
        (Side.LEFT, Y_AXIS.shaft_x[0], 1),
        (Side.RIGHT, Y_AXIS.shaft_x[1], -1),
    ):
        for name, solid in (
            ("idler", y_idler_mount_installed(side)),
            ("motor", y_motor_mount_installed()),
        ):
            x0, y0, x1, y1 = _bbox(solid if side is Side.LEFT else solid.mirror([1, 0, 0]))
            xa, xb = sorted((shaft_x + sign * x0, shaft_x + sign * x1))
            zones[f"Y {name} mount, {side.value}"] = (xa, y0, xb, y1)
    return zones


def drilling_drawing(paper: tuple[float, float] | None = None) -> SvgDrawing:
    """The layout at 1 : 1, on a sheet the size of the board or centered on ``paper``."""
    board_x, board_y, _ = FRAME.board_size
    width, height = paper or (board_x, board_y)
    drawing = SvgDrawing(width, height, origin=((width - board_x) / 2, (height - board_y) / 2))
    thin = stroke("#000", 0.4)
    dashed = stroke("#06c", 0.4, "6 3")
    dotted = stroke("#888", 0.3, "2 2")

    drawing.rect(0, 0, board_x, board_y, stroke("#000", 0.8, fill="#fff"))
    bed_x, bed_y = FRAME.bed_origin
    drawing.rect(bed_x, bed_y, bed_x + FRAME.bed_size[0], bed_y + FRAME.bed_size[1], dotted)
    drawing.text(bed_x + 4, bed_y + FRAME.bed_size[1] - 6, "bed panel (on the posts)", size=6)
    a3x, a3y = REQ.media_a3
    drawing.rect(
        (board_x - a3x) / 2, (board_y - a3y) / 2, (board_x + a3x) / 2, (board_y + a3y) / 2, dotted, "A3 sheet"
    )
    for runner_y in BASEBOARD.runner_y:
        drawing.rect(
            BASEBOARD.runner_x[0],
            runner_y - BASEBOARD.runner_width / 2,
            BASEBOARD.runner_x[1],
            runner_y + BASEBOARD.runner_width / 2,
            dashed,
        )
        drawing.text(
            BASEBOARD.runner_x[0] + 3,
            runner_y - BASEBOARD.runner_width / 2 - 3,
            "runner 2040 on edge (underside)",
            size=5,
        )
    for x in Y_AXIS.shaft_x:
        drawing.line(x, Y_AXIS.shaft_y0, x, Y_AXIS.shaft_y0 + 700, "#999", 0.4)
        for y in Y_AXIS.sk10_y:
            drawing.rect(
                x - SK10_SPEC.width / 2,
                y - SK10_SPEC.length / 2,
                x + SK10_SPEC.width / 2,
                y + SK10_SPEC.length / 2,
                thin,
            )
    for name, (x0, y0, x1, y1) in mount_zones().items():
        drawing.rect(x0, y0, x1, y1, 'fill="#fde9d0" fill-opacity="0.6" stroke="#c60" stroke-width="0.4"')
        drawing.text((x0 + x1) / 2, (y0 + y1) / 2, f"{name}: not pre-drilled", anchor="middle", size=5)

    for y0 in LOOM.rail_starts:
        drawing.rect(
            LOOM.rail_x - LOOM.rail_thickness - LOOM.foot_width,
            y0,
            LOOM.rail_x,
            y0 + LOOM.rail_length,
            'fill="#dde8f5" stroke="#06c" stroke-width="0.4"',
        )
    drawing.text(
        LOOM.rail_x - 40,
        LOOM.rail_y0 - 8,
        "loom rails: not pre-drilled, wall 42 from the shaft",
        size=5,
    )
    for i, hole in enumerate(board_holes(), 1):
        color = "#c00" if hole.side == SIDE_TOP else "#06c"
        if hole.countersink_dia:
            drawing.circle(hole.x, hole.y, hole.countersink_dia / 2, stroke(color, 0.3))
        drawing.circle(hole.x, hole.y, hole.dia / 2, stroke(color, 0.5))
        drawing.crosshair(hole.x, hole.y, 6, color, 0.3)
        drawing.text(hole.x + 5, hole.y + 5, str(i), size=6)

    drawing.scale_bar(20, 20, 100)
    drawing.text(20, 27, "100 mm: print at 100 % and check this bar", size=6)
    drawing.text(
        8,
        board_y - 8,
        "Baseboard 700 × 900 × 18, top face, front-left corner = origin. "
        "Red: drill from the top. Blue: drill from the underside. Generated by "
        "`python -m plotzker layout`.",
        size=5,
    )
    return drawing


def _a4_sheet(title: str, *notes: str) -> SvgDrawing:
    """An empty A4 sheet that maps board coordinates at 1 : SHEET_RATIO, with its texts."""
    sheet = SvgDrawing(*PAPER_A4, origin=SHEET_ORIGIN, scale=1 / SHEET_RATIO)
    page = SvgDrawing(*PAPER_A4)
    page.text(12, PAPER_A4[1] - 14, title, size=5)
    for i, note in enumerate(notes):
        page.text(12, PAPER_A4[1] - 21 - 4.5 * i, note, size=3.2)
    sheet.elements += page.elements
    return sheet


def _mark_holes(sheet: SvgDrawing, numbered: list[tuple[int, Hole]], color: str) -> None:
    """Holes with guide lines to the dimensioned edges and their numbers."""
    board_x, board_y, _ = FRAME.board_size
    for x in {hole.x for _, hole in numbered}:
        sheet.line(x, 0, x, board_y, "#ccc", 0.1)
    for y in {hole.y for _, hole in numbered}:
        sheet.line(0, y, board_x, y, "#ccc", 0.1)
    for number, hole in numbered:
        sheet.circle(hole.x, hole.y, hole.dia / 2, stroke(color, 0.25))
        sheet.crosshair(hole.x, hole.y, 1.4, color, 0.15)
        near_right_edge = hole.x > board_x - 20
        label_x, anchor = (hole.x - 4, "end") if near_right_edge else (hole.x + 4, "start")
        sheet.text(label_x, hole.y + 8, str(number), anchor=anchor, size=2.2)


def _dimension_holes(sheet: SvgDrawing, holes: list[Hole]) -> None:
    """From-the-corner dimensions below and left of the board, spacings above and right."""
    board_x, board_y, _ = FRAME.board_size
    xs, ys = [hole.x for hole in holes], [hole.y for hole in holes]
    sheet.ordinate_dimensions(xs, "x", 0, -1)
    sheet.ordinate_dimensions(ys, "y", 0, -1)
    sheet.chain_dimensions([0, *xs, board_x], "x", board_y, 1)
    sheet.chain_dimensions([0, *ys, board_y], "y", board_x, 1)


def _top_sheet() -> SvgDrawing:
    board_x, board_y, _ = FRAME.board_size
    numbered = [(i, hole) for i, hole in enumerate(board_holes(), 1) if hole.side == SIDE_TOP]
    sheet = _a4_sheet(
        f"Baseboard {board_x:g} × {board_y:g}: holes drilled from the TOP",
        f"Scale 1 : {SHEET_RATIO}, dimensions in mm: use the numbers, do not measure the paper.",
        "Below and left: distance from the front-left corner. Above and right: spacing between neighbors.",
        "Hole numbers, diameters and notes: see the hole table (last page).",
    )
    sheet.rect(0, 0, board_x, board_y, stroke("#000", 0.5))
    _mark_holes(sheet, numbered, "#c00")
    _dimension_holes(sheet, [hole for _, hole in numbered])
    sheet.text(board_x / 2, 8, "FRONT edge", anchor="middle", size=3)
    sheet.text(28, board_y / 2, "LEFT edge", anchor="middle", size=3, angle=90)
    return sheet


def _underside_sheet() -> SvgDrawing:
    """The underside holes as seen with the board flipped over sideways (x mirrored)."""
    board_x, board_y, _ = FRAME.board_size
    numbered = [
        (i, replace(hole, x=board_x - hole.x)) for i, hole in enumerate(board_holes(), 1) if hole.side == SIDE_UNDER
    ]
    sheet = _a4_sheet(
        "Baseboard: holes drilled from the UNDERSIDE",
        "Board flipped over sideways, underside up: the machine's RIGHT edge is now on your left.",
        f"Scale 1 : {SHEET_RATIO}, dimensions in mm from that corner. Blind holes: do not break through.",
        "Gray: the loom hole (already drilled from the top), to check which way round the board is.",
    )
    sheet.rect(0, 0, board_x, board_y, stroke("#000", 0.5))
    sheet.circle(board_x - LOOM.hole_x, LOOM.hole_y, LOOM.hole_dia / 2, stroke("#888", 0.25))
    _mark_holes(sheet, numbered, "#06c")
    _dimension_holes(sheet, [hole for _, hole in numbered])
    sheet.text(board_x / 2, 8, "FRONT edge", anchor="middle", size=3)
    sheet.text(board_x / 2, board_y / 2, "machine's RIGHT edge is the left one here", anchor="middle", size=3)
    return sheet


def _table_sheet() -> SvgDrawing:
    sheet = SvgDrawing(*PAPER_A4)
    top = PAPER_A4[1] - 14
    sheet.text(12, top, "Baseboard hole table", size=5)
    sheet.text(
        12, top - 7, "x, y in mm from the front-left corner of the TOP face (also for underside holes).", size=3.2
    )
    columns = (12, 22, 92, 112, 132, 147)
    row_y = top - 16
    holes = board_holes()
    for column, header in zip(columns, ("#", "Group", "x", "y", "Ø", "Face"), strict=True):
        sheet.text(column, row_y, header, size=3.4)
    for i, hole in enumerate(holes, 1):
        row_y -= 5
        cells = (str(i), hole.group, f"{hole.x:g}", f"{hole.y:g}", f"{hole.dia:g}", hole.side)
        sheet.line(12, row_y + 3.8, PAPER_A4[0] - 12, row_y + 3.8, "#ccc", 0.1)
        for column, cell in zip(columns, cells, strict=True):
            sheet.text(column, row_y, cell, size=3.2)
    row_y -= 10
    for note in dict.fromkeys(f"{hole.group.split(',')[0]}: {_hole_note(hole)}" for hole in holes):
        sheet.text(12, row_y, note, size=3.2)
        row_y -= 5
    return sheet


def dimension_sheets() -> list[SvgDrawing]:
    """The A4 pages: top-face holes, underside holes, hole table."""
    return [_top_sheet(), _underside_sheet(), _table_sheet()]


def _hole_note(hole: Hole) -> str:
    note = hole.note
    if hole.countersink_dia:
        note += f"; countersink Ø{hole.countersink_dia:g}"
    if hole.depth:
        note += f"; {hole.depth:g} deep"
    return note


def hole_table() -> str:
    """Markdown table of the holes, numbered as in the drawing."""
    rows = []
    for i, hole in enumerate(board_holes(), 1):
        rows.append((i, hole.group, f"{hole.x:g}", f"{hole.y:g}", f"{hole.dia:g}", hole.side, _hole_note(hole)))
    return markdown_table(("#", "Group", "x", "y", "Ø", "Face", "Notes"), rows)


def write_layout(out_dir: Path) -> list[Path]:
    """Write the 1:1 template (SVG and A0 PDF), the A4 dimension sheets and the hole table into
    ``out_dir``."""
    out_dir.mkdir(parents=True, exist_ok=True)
    svg = out_dir / "baseboard-layout.svg"
    svg.write_text(drilling_drawing().to_svg())
    template = out_dir / "baseboard-layout-a0.pdf"
    write_pdf(template, [drilling_drawing(PAPER_A0)])
    sheets = out_dir / "baseboard-dimensions-a4.pdf"
    write_pdf(sheets, dimension_sheets())
    table = out_dir / "baseboard-holes.md"
    table.write_text(
        "# Baseboard holes (generated)\n\n"
        "Generated by `python -m plotzker layout` from `params.py`; do not edit. "
        "Coordinates in mm from the front-left corner of the top face (x across, y front to "
        "back). Drawing: [`baseboard-layout.svg`](baseboard-layout.svg).\n\n" + hole_table() + "\n"
    )
    return [svg, template, sheets, table]
