"""Every vendor-part model from :mod:`plotzker.hardware`, laid out for a visual check.

Each part is placed at fixed coordinates: nothing connects. Not printable.
"""

from cadder.assembly import Assembly, AssemblyBuilder
from cadder.handles import handle
from cadder.hardware import (
    B608,
    B623,
    B625,
    IDLER_SPEC,
    LM6UU,
    LM8UU,
    VWHEEL_SPEC,
    Gt2Belt,
    Gt2Idler,
    Gt2Pulley,
    HexNut,
    Nema17,
    Scs10uu,
    ServoFt90m,
    Shaft,
    Sk10,
    SocketHeadScrew,
    VSlot,
    VWheel,
    Washer,
)

from plotzker.hardware import Y_SHAFT
from plotzker.hardware.endstop import ENDSTOP

GRID = 60  #: spacing of the first row


def _define_gallery(asm: AssemblyBuilder) -> None:
    """All vendor-part models laid out in rows."""
    first_row = [
        (Sk10(), 0),
        (Scs10uu(), 0),
        (Nema17(), 0),
        (Gt2Pulley(), 0),
        (Gt2Idler(), IDLER_SPEC.width / 2),
        (VWheel(), VWHEEL_SPEC.outer_dia / 2),
        (ServoFt90m(), 0),
        (ENDSTOP, 0),
    ]
    for i, (part, z) in enumerate(first_row):
        asm.place(part, at=handle([i * GRID, 0, z]))
    profiles = [
        (VSlot(80, (1, 2)), 0),  # 4020 upright
        (VSlot(80, (1, 1)), 100),  # 2020
        (VSlot(80, (2, 1)), 200),  # 2040 lying flat
        (Shaft(80, Y_SHAFT.dia), 300),
        (Gt2Belt(80), 340),
    ]
    for part, x in profiles:
        asm.place(part, at=handle([x, 60, 0]))
    for i, m in enumerate((2.5, 3, 4, 5)):
        asm.place(SocketHeadScrew(m, 12), at=handle([i * 20, -60, 12]))
        asm.place(HexNut(m), at=handle([i * 20, -45, 0]))
        asm.place(Washer(m), at=handle([i * 20, -30, 0]))
    for x, bearing in ((100, B608), (130, B625), (155, B623), (180, LM8UU), (205, LM6UU)):
        asm.place(bearing, at=handle([x, -60, 0]))


HARDWARE_GALLERY = Assembly(
    name="hardware_gallery",
    description="All vendor-part models laid out in rows for a visual check",
    define=_define_gallery,
)
