"""Belt clamp cap (STATUS.md T3.2, D27). Print ×4 for Y (2 per gantry bracket) + ×2 for X.

Purpose: clamps one end of a belt against the flat underside of a gantry end bracket or of
the carriage's rear block. The cap has a groove between two rails: the groove holds the belt
sideways, its floor carries small ridges that sit in the tooth gaps so the belt can't slip,
and the rails press on the flat underside, which sets the squeeze (belt less 0.3 mm).

  section across the belt:     bracket ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓  ← flat underside (belt back)
                                  rail ▓▓▓▓└belt┘▓▓▓▓
                                  cap  ▔⊕▔▔▔ˆˆˆ▔▔▔⊕▔   ← groove 1.08 deep, ridges in the
                                                           tooth gaps

Frame: belt center at x = 0, clamp starts at y = 0 and runs +y, bottom on z = 0 (print
orientation: rails and ridges up, no supports or bridges). In an assembly the cap hangs
below the flat underside, its rails touching it.

Hardware per cap: 2 × M3×14 ISO 4762 into M3 nuts pressed into the bracket / carriage.
Print: fine profile (``profiles/fine.toml``: 0.12 mm layers for the ridges, 100 % infill);
flat side down; no supports.

FEM: not structural (the screws and the nuts in the bracket or carriage take the belt pull; the
cap is only squeezed).
"""

import math
from typing import TYPE_CHECKING

from cadder.geometry import EPS, FN_HOLE
from cadder.handles import Handle, face_handle, handle
from cadder.hardware import GT2_SPEC
from cadder.part import PartKind, PrintedPart, PurchasedPart
from pythonscad import cube, cylinder

from plotzker.materials import DEFAULT_MATERIAL, load_profile
from plotzker.params import CLAMP, TOL

if TYPE_CHECKING:
    from pythonscad import Solid


def belt_clamp() -> Solid:
    """One belt clamp cap, in print orientation."""
    belt_zone = GT2_SPEC.width - 0.4  # ridges stay inside the groove
    plate = cube([CLAMP.width, CLAMP.length, CLAMP.thickness]).translate([-CLAMP.width / 2, 0, 0])
    rail_width = (CLAMP.width - CLAMP.channel_width) / 2
    rails = [
        cube([rail_width, CLAMP.length, CLAMP.channel_depth + EPS]).translate(
            [sx * (CLAMP.channel_width + rail_width) / 2 - rail_width / 2, 0, CLAMP.thickness - EPS]
        )
        for sx in (-1, 1)
    ]
    ridges = [
        cube([belt_zone, CLAMP.ridge_width, CLAMP.ridge_height + EPS]).translate(
            [-belt_zone / 2, i * GT2_SPEC.pitch + (GT2_SPEC.pitch - CLAMP.ridge_width) / 2, CLAMP.thickness - EPS]
        )
        for i in range(math.floor(CLAMP.length / GT2_SPEC.pitch))
    ]
    holes = [
        cylinder(d=TOL.bolt_hole_dia(3), h=CLAMP.total_thickness + 2, fn=FN_HOLE).translate(
            [sx * CLAMP.screw_dx, CLAMP.length / 2, -1]
        )
        for sx in (-1, 1)
    ]
    return (plate | rails | ridges) - holes


#: The cap; ``mount`` is on the rail tops, facing the flat underside it clamps against, x along
#: the belt (in a mirrored part's mirror plane, so a clamp isn't turned round there); the
#: screws' heads seat on the cap's bottom
PART = PrintedPart(
    name="belt_clamp",
    description="Belt clamp cap: clamps a belt end (×4 for Y, ×2 for X)",
    builder=belt_clamp,
    handles={
        "mount": Handle(handle([0, 0, CLAMP.total_thickness], [0, 0, 90]), "belt_clamp"),  # x along the belt
        "screw_seats": tuple(
            Handle(face_handle([sx * CLAMP.screw_dx, CLAMP.length / 2, 0], (0, 0, -1)), "hole", 3, symmetric=True)
            for sx in (-1, 1)
        ),
    },
    build_direction=(0, 0, 1),  # modeled in print orientation, rails up
    profile=load_profile("fine"),
    material=DEFAULT_MATERIAL,
    structural=False,
)

#: A belt's end under a clamp, its back (z = 0) against the flat underside the clamp presses on
BELT_END = PurchasedPart(
    name="belt_end",
    description="A GT2 belt's end under a clamp",
    kind=PartKind.REFERENCE,  # shown, not bought: the belt's length is in the belt lines
    builder=lambda: cube([GT2_SPEC.width, CLAMP.length, GT2_SPEC.thickness]).translate(
        [-GT2_SPEC.width / 2, 0, -GT2_SPEC.thickness]
    ),
    handles={"back": Handle(handle([0, 0, 0], [0, 0, 90]))},  # x along the belt
)
