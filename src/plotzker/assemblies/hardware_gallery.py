"""Every vendor-part model from :mod:`plotzker.hardware`, laid out for a visual check.

Not printable.
"""

from typing import TYPE_CHECKING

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
    Sk10,
    SocketHeadScrew,
    VSlot,
    VWheel,
    Washer,
)

from plotzker.hardware import endstop, y_shaft

if TYPE_CHECKING:
    from pythonscad import Solid

GRID = 60  #: spacing of the first row


def hardware_gallery() -> list[Solid]:
    """All vendor-part models laid out in rows for a visual check."""
    first_row = [
        Sk10().solid(),
        Scs10uu().solid(),
        Nema17().solid(),
        Gt2Pulley().solid(),
        Gt2Idler().solid().translate([0, 0, IDLER_SPEC.width / 2]),
        VWheel().solid().translate([0, 0, VWHEEL_SPEC.outer_dia / 2]),
        ServoFt90m().solid(),
        endstop(),
    ]
    items = [model.translate([i * GRID, 0, 0]) for i, model in enumerate(first_row)]

    profiles = [
        VSlot(80, (1, 2)).solid(),  # 4020 upright
        VSlot(80, (1, 1)).solid().translate([100, 0, 0]),  # 2020
        VSlot(80, (2, 1)).solid().translate([200, 0, 0]),  # 2040 lying flat
        y_shaft(80).translate([300, 0, 0]),
        Gt2Belt(80).solid().translate([340, 0, 0]),
    ]
    items += [p.translate([0, 60, 0]) for p in profiles]

    small = []
    for i, m in enumerate((2.5, 3, 4, 5)):
        small += [
            SocketHeadScrew(m, 12).solid().translate([i * 20, 0, 12]),
            HexNut(m).solid().translate([i * 20, 15, 0]),
            Washer(m).solid().translate([i * 20, 30, 0]),
        ]
    for x, b in ((100, B608), (130, B625), (155, B623), (180, LM8UU), (205, LM6UU)):
        small.append(b.solid().translate([x, 0, 0]))
    items += [s.translate([0, -60, 0]) for s in small]
    return items
