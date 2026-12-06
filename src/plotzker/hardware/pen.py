"""The pen the v1 pen holder clamps, and the pin on the servo horn that lifts the slide (T3.6).

Model frames: the pen's axis along +z, its tip at the origin; the pin's axis along +z, from
the end in the slide's lug (origin) to the end flush with the horn's servo side.
"""

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

from cadder.component import HandleSet
from cadder.geometry import FN
from cadder.handles import Handle, face_handle
from cadder.hardware import FT90M_SPEC
from cadder.hardware.model import Hardware
from cadder.naming import BomInfo, num
from cadder.part import PurchasedPart
from pythonscad import cylinder

from plotzker.params import PEN

if TYPE_CHECKING:
    from pythonscad import Solid


@dataclass(frozen=True)
class Pen(Hardware):
    """A pen, as a plain cylinder. ``held_at`` is how far above its tip it lies in a 90°
    V-block (where the user clamps it).

    Handles: ``v_block`` (the V-block's apex line, ``held_at`` above the tip: the pen's axis is
    ``dia/√2`` from it; z from the axis toward the apex, x along the pen toward its end).
    """

    CATEGORY = "tool"

    dia: float = 10.0
    length: float = 120.0  #: the model's length
    held_at: float = 0.0

    def bom_name(self) -> str:
        return f"Pen D{num(self.dia)}"

    def bom_description(self) -> str:
        return f"Pen, {num(self.dia)} mm diameter, as the pen holder clamps it"

    def ipn_parts(self) -> tuple[str, ...]:
        return ("PEN", f"D{num(self.dia)}")

    def standard_handles(self) -> dict[str, HandleSet]:
        apex = face_handle([0, -self.dia / math.sqrt(2), self.held_at], (0, -1, 0), (0, 0, 1))
        return {"v_block": Handle(apex, "v_block")}

    def build(self) -> Solid:
        return cylinder(d=self.dia, h=self.length, fn=FN)


#: The servo horn's lift pin: an M2 screw through a horn hole, its shank reaching into the
#: slide's lug (modeled as a plain pin). ``horn``: where it passes the horn arm's outer face.
HORN_PIN = PurchasedPart(
    name="horn_pin",
    description="M2 screw through the servo horn: the pin that lifts the pen slide",
    bom=BomInfo(
        name="M2 Screw Horn Pin",
        description="M2 screw through the servo horn: the pin that lifts the pen slide",
        ipn="COTS-FAST-M2-HORN-PIN",
    ),
    builder=lambda: cylinder(d=PEN.pin_dia, h=PEN.pin_reach + FT90M_SPEC.horn_thickness, fn=16),
    handles={"horn": Handle(face_handle([0, 0, PEN.pin_reach], (0, 0, 1)), "shaft", PEN.pin_dia, symmetric=True)},
)
