"""Y loom (T3.8, D32): the loom as a chain of capsules (:class:`YLoom`), and the rail segments
beside the belt.

The loom runs from the anchor on the right bracket, out and down to the baseboard, along the
moving leg to the U fold, back along the static leg and through the baseboard hole to the controller.
Machine frame (``params``). Not printable.
"""

import itertools
import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

from cadder.cad import cylinder, sphere, union
from cadder.component import HandleSet
from cadder.geometry import EPS
from cadder.handles import Handle, face_handle
from cadder.hardware.model import Hardware
from cadder.naming import VEND, num

from plotzker.params import LOOM, Y_AXIS

if TYPE_CHECKING:
    from cadder.cad import Solid

Point = list[float]

BEND_STEP_DEG = 15
#: How far under the baseboard the loom model reaches (it leaves through the hole)
UNDER_BOARD = 30


def _arc(
    center: tuple[float, float, float],
    axes: tuple[Sequence[float], Sequence[float]],
    start_deg: float,
    end_deg: float,
) -> list[Point]:
    """Points of an arc of radius ``LOOM.bend_radius`` around ``center``, in the plane spanned by
    the unit vectors ``axes`` (angle measured from the first toward the second)."""
    u, v = axes
    point_count = max(2, round(abs(end_deg - start_deg) / BEND_STEP_DEG) + 1)
    points = []
    for i in range(point_count):
        angle = math.radians(start_deg + (end_deg - start_deg) * i / (point_count - 1))
        points.append(
            [center[k] + LOOM.bend_radius * (math.cos(angle) * u[k] + math.sin(angle) * v[k]) for k in range(3)]
        )
    return points


def y_loom_path(gantry_y: float) -> list[Point]:
    """Axis of the loom for the gantry at ``gantry_y``, from the anchor groove to the hole."""
    radius, z0 = LOOM.bend_radius, LOOM.lying_z
    moving_x, static_x = LOOM.moving_x, LOOM.hole_x
    exit_y = gantry_y + LOOM.exit_dy  #: the anchor's groove axis (y)
    shaft_x = Y_AXIS.shaft_x[1]
    groove_x0 = shaft_x - LOOM.anchor_x[1]  #: inboard end of the groove (right bracket: mirrored)
    groove_z = Y_AXIS.scs_top_z + LOOM.groove_z
    fold_y = LOOM.fold_y(gantry_y)
    path: list[Point] = [[groove_x0, exit_y, groove_z], [moving_x - radius, exit_y, groove_z]]
    path += _arc((moving_x - radius, exit_y, groove_z - radius), ((0, 0, 1), (1, 0, 0)), 0, 90)  # out, then down
    path += _arc((moving_x, exit_y + radius, z0 + radius), ((0, -1, 0), (0, 0, -1)), 0, 90)  # down, then back (+y)
    path.append([moving_x, fold_y, z0])
    path += _arc(((moving_x + static_x) / 2, fold_y, z0), ((-1, 0, 0), (0, 1, 0)), 0, 180)  # U fold
    path += [[static_x, LOOM.hole_y, z0], [static_x, LOOM.hole_y, -UNDER_BOARD]]
    return path


def _capsule(start: Point, end: Point, round_start: bool = True) -> Solid:
    """A loom-thick rod from ``start`` to ``end`` with round ends (flat at ``start`` without
    ``round_start``): the hull of a ball at each, built of a cylinder and the balls so that the
    solid is exact."""
    ball = sphere(d=LOOM.dia + EPS)  # a hair proud: a ball flush with its rod breaks OCCT booleans
    length = math.dist(start, end)
    if length < 1e-6:
        return ball.translate(start)
    dx, dy, dz = (b - a for a, b in zip(start, end, strict=True))
    tilt, turn = math.degrees(math.acos(dz / length)), math.degrees(math.atan2(dy, dx))
    rod = cylinder(d=LOOM.dia, h=length).rotate([0, tilt, turn]).translate(start)
    balls = [ball.translate(start), ball.translate(end)] if round_start else [ball.translate(end)]
    return union(rod, *balls)


def y_loom(gantry_y: float) -> list[Solid]:
    """The loom as capsules along :func:`y_loom_path`. It starts flat: the cable runs on from the
    anchor, and a round end there would stand back into the end bracket."""
    segments = enumerate(itertools.pairwise(y_loom_path(gantry_y)))
    return [_capsule(a, b, round_start=i > 0).color("#333") for i, (a, b) in segments]


@dataclass(frozen=True)
class YLoom(Hardware):
    """The Y loom for the gantry at ``gantry_y``: its shape follows the gantry. Model frame:
    the machine frame.

    Handles: ``anchor`` (its end in the anchor's groove, flush with the groove's inboard end;
    z along the loom out of that end), ``board`` (its end under the baseboard, z down).
    """

    CATEGORY = "cable"
    SOURCING = VEND

    gantry_y: float

    def bom_name(self) -> str:
        return f"Y Loom D{num(LOOM.dia)}"

    def bom_description(self) -> str:
        return f"Y cable loom, {num(LOOM.dia)} mm diameter, shaped to follow the gantry"

    def ipn_parts(self) -> tuple[str, ...]:
        return ("YLOOM", f"D{num(LOOM.dia)}")

    def standard_handles(self) -> dict[str, HandleSet]:
        path = y_loom_path(self.gantry_y)
        x, y, z = path[-1]
        return {
            "anchor": Handle(face_handle(path[0], (-1, 0, 0), (0, 0, 1)), "loom"),
            "board": Handle(face_handle([x, y, z - LOOM.dia / 2], (0, 0, -1)), "loom"),
        }

    def build(self) -> Solid:
        return union(*y_loom(self.gantry_y)).color("#333")


def rails() -> list[Solid]:
    """The six inner rail segments on the baseboard, wall face 42 mm from the shaft (they are
    part of :data:`~plotzker.assemblies.baseboard.BASEBOARD_UNIT`)."""
    from plotzker.assemblies.baseboard import loom_rails

    return loom_rails()
