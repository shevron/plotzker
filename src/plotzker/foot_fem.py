"""FEM supports of a foot screwed to its base (the Y mounts on the baseboard, the X motor mount on
the gantry bracket's base; docs/fem.md, D49).

The foot rests on its base, which only pushes it up. Each screw's preload first squeezes the foot
onto the base at its head's seat, which then stays put (the screw is far stiffer than PETG).
Friction holds a zone round each screw in the plane of the base. So the foot stays down round the
screws until a load lifts it off against the preload.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from cadder.part import Support
from cadder.regions import Region

IN_PLANE = (True, True, False)  #: held across the screw, free along it


@dataclass(frozen=True)
class Screw:
    """One screw clamping the foot: its support names, words for the descriptions, the seat of its
    head and the friction zone round it on the foot's underside."""

    seat_name: str
    zone_name: str
    words: str
    seat: Region
    zone: Region


def clamped_foot(screws: Sequence[Screw], bearing: Region, base: str, preload_n: float) -> tuple[Support, ...]:
    """The foot whose underside ``bearing`` rests on ``base`` (words), held by ``screws`` each
    preloaded to ``preload_n`` (N)."""
    supports = [
        Support(
            s.seat_name,
            s.seat,
            f"Head seat of {s.words}: preloaded to {preload_n:g} N, then held where it settled",
            preload=(0, 0, -preload_n),
        )
        for s in screws
    ]
    supports.append(
        Support(
            "foot_bearing",
            bearing,
            f"Foot resting on {base}: pushes up only",
            constrain=(False, False, True),
            pushes=(0, 0, 1),
        )
    )
    supports += [
        Support(s.zone_name, s.zone, f"Friction round {s.words}: held in the plane of the base", constrain=IN_PLANE)
        for s in screws
    ]
    return tuple(supports)
