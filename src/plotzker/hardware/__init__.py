"""Plotter-specific hardware: the endstop boards as the plotter uses them, the Y shafts and the
24 V supply.

Generic vendor parts (fasteners, bearings, belts, motors, V-slot, SK10, the endstop board, the
C14 inlet and XT60 connector...) come from :mod:`cadder.hardware`. Source of values:
docs/hardware.md.
"""

from dataclasses import replace
from typing import TYPE_CHECKING

from cadder.hardware import ENDSTOP_SPEC as BOARD_SPEC
from cadder.hardware import EndstopBoard, Shaft

from plotzker.hardware.psu import PSU, PSU_SPEC, psu

if TYPE_CHECKING:
    from pythonscad import Solid

#: The Creality endstop boards (measured, T3.5 and T3.30) and how the plotter's triggers use them
ENDSTOP_SPEC = replace(
    BOARD_SPEC,
    #: DESIGN: the trigger presses this far in from the lever tip (raises the right-hand Y board
    #: enough that its plug space clears the belt)
    contact_inset=4.0,
    #: DESIGN: share of the lever's travel at the contact point that the trigger uses at the end
    #: of travel. The switch's click point is ASSUMED to lie below this.
    press_fraction=0.75,
    #: DESIGN: free space behind the connector for a plug; 15 until T3.30, shortened so the X
    #: idler tower keeps its walls
    plug_length=13.5,
    plug_clearance=2,
)
#: An endstop board, lever at rest; ``replace(ENDSTOP, pressed=True)`` at the end of travel
ENDSTOP = EndstopBoard(spec=ENDSTOP_SPEC)

#: The two Ø10 Y shafts, cut to 700 mm
Y_SHAFT = Shaft(length=700)


def y_shaft(length: float = Y_SHAFT.length) -> Solid:
    """Ø10 Y shaft. Origin: start of the shaft on its axis; runs along +Y."""
    return Shaft(length, Y_SHAFT.dia).solid()


__all__ = [
    "ENDSTOP",
    "ENDSTOP_SPEC",
    "PSU",
    "PSU_SPEC",
    "Y_SHAFT",
    "psu",
    "y_shaft",
]
