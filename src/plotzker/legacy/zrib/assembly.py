"""ZRIB under the baseboard: two hangers, two guard straps, the board and its screws (T3.7).

Mount frame of ``params.ZribMount`` (this package) (u along the board's 110 mm edge, v toward its rear edge,
z up with 0 at the baseboard underside). Shown with a piece of the baseboard. Not printable.
"""

from typing import TYPE_CHECKING

from cadder.handles import compose, handle, mirror_matrix
from cadder.hardware import CountersunkScrew, HexNut, SocketHeadScrew
from cadder.types import Matrix
from pythonscad import cube

from plotzker.legacy.zrib.board import zrib
from plotzker.legacy.zrib.guard import zrib_guard
from plotzker.legacy.zrib.hanger import hanger_handles, zrib_hanger_mount
from plotzker.legacy.zrib.params import ZMOUNT, ZRIB_POSITION
from plotzker.params import FRAME, WOOD_SCREW

if TYPE_CHECKING:
    from pythonscad import Solid


def zrib_mount_assembly() -> list[Solid]:
    """Hangers, straps, board and fasteners in the mount frame (without the baseboard)."""
    hanger, handles = zrib_hanger_mount(), hanger_handles()
    items: list[Solid] = []
    for side, mirror in ((hanger, handle([0, 0, 0])), (hanger.mirror([0, 1, 0]), mirror_matrix((0, 1, 0)))):

        def group(name: str, mirror: Matrix = mirror) -> list[Matrix]:
            return [compose(mirror, h) for h in handles[name]]  # type: ignore[arg-type]

        items.append(side.color("SteelBlue"))
        items += [SocketHeadScrew(3, 12).solid().align(h) for h in group("board_screws")]
        items += [HexNut(3).solid().align(h) for h in group("post_nuts")]
        items += [
            CountersunkScrew(WOOD_SCREW.dia, WOOD_SCREW.length, WOOD_SCREW.head_dia).solid().align(h)
            for h in group("wood_screws")
        ]
        items += [SocketHeadScrew(3, ZMOUNT.strap_screw_length).solid().align(h) for h in group("strap_screws")]
        items += [HexNut(3).solid().align(h) for h in group("strap_nuts")]
        strap: Matrix = handles["strap"]  # type: ignore[assignment]
        items.append(zrib_guard().align(compose(mirror, strap)).color("Orange"))
    # components down: flip the board about the v axis (y stays toward the rear edge)
    board: Matrix = handles["board"]  # type: ignore[assignment]
    items.append(zrib().align(board))
    return items


def zrib_mount_fit_check() -> list[Solid]:
    """The mount on a piece of baseboard, shown upside down (the mount faces up)."""
    wood = cube([220, 200, FRAME.board_size[2]]).translate([-110, -100, 0]).color("BurlyWood", 0.5)
    return [item.rotate([180, 0, 0]) for item in (wood, *zrib_mount_assembly())]


def zrib_mount_installed() -> list[Solid]:
    """The mount in its place under the baseboard, in the machine frame."""
    center_x, center_y = ZRIB_POSITION.center
    return [item.translate([center_x, center_y, -FRAME.board_size[2]]) for item in zrib_mount_assembly()]
