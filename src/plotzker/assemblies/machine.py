"""The whole machine (T3.7): drilled baseboard with runners, shafts, bed, PSU and loom rails,
gantry, Y and X drives, carriage, the Y loom and the v1 pen holder. The controller under the
board waits for its mount (T3.32).

Defined by connecting handles (:mod:`cadder.assembly`), in the machine frame (``params``): the
baseboard unit is grounded; the gantry rides on its shafts (checked) and the carriage sits on
the beam at their travel positions; the pen holder is screwed to the carriage's tool plate;
the loom runs from the anchor's groove to the board's hole (checked). Used for the overall fit
check (travel, clearances, 15 mm media under the head) and the renders. Not printable.
"""

from typing import TYPE_CHECKING

from cadder.assembly import Assembly, AssemblyBuilder, Fixed, Parameter

from plotzker.assemblies.baseboard import BASEBOARD_UNIT
from plotzker.assemblies.loom import UNDER_BOARD, YLoom
from plotzker.assemblies.pen_holder import PEN_HOLDER_UNIT, mount_on_carriage
from plotzker.assemblies.skeleton import SKELETON, gantry_y_at, moving_units
from plotzker.params import FRAME, LOOM

if TYPE_CHECKING:
    from pythonscad import Solid


def _define_machine(asm: AssemblyBuilder, gantry_position: float, carriage_position: float, pen_up: float) -> None:
    """Everything, with the gantry and carriage at the given travel fractions (0..1)."""
    base = asm.ground(BASEBOARD_UNIT, name="base")
    shafts = {side: base.handle(f"shaft_{side}") for side in ("left", "right")}
    gantry, carriage = moving_units(asm, shafts, gantry_position, carriage_position)
    # the loom: its end flush with the anchor groove's end, its other end through the board
    loom = asm.add(YLoom(gantry_y_at(gantry_position)), name="y_loom")
    loom.connect("anchor", gantry.handle("loom"), Fixed(aligned=True))
    below = UNDER_BOARD + LOOM.dia / 2 - FRAME.board_size[2]
    loom.connect("board", base.handle("loom_hole"), Fixed(aligned=True, offset=below), check=True)
    # the pen holder on the tool plate, screwed into its captive nuts
    mount_on_carriage(asm, asm.add(PEN_HOLDER_UNIT, name="pen_holder", pen_up=pen_up), carriage)


MACHINE = Assembly(
    name="machine",
    description="The machine at mid-travel, pen up",
    parameters=(
        *SKELETON.parameters,
        Parameter("pen_up", 1.0, "", (0, 1), "the servo's travel: 0 pen down, 1 pen up"),
    ),
    define=_define_machine,
)


def _solids(prefix: str, gantry_position: float, carriage_position: float, pen_up: float) -> list[Solid]:
    model = MACHINE.model(gantry_position=gantry_position, carriage_position=carriage_position, pen_up=pen_up)
    items = []
    for placed in model.walk():
        if placed.path.startswith(prefix):
            solid = placed.part.solid().align(placed.placement)
            items.append(solid.color(placed.color) if placed.color else solid)
    return items


def pen_holder_at(gantry_position: float = 0.5, carriage_position: float = 0.5, pen_up: bool = True) -> list[Solid]:
    """The pen holder on the carriage at the given travel fractions (0..1)."""
    return _solids("pen_holder/", gantry_position, carriage_position, float(pen_up))


def machine_assembly(gantry_position: float = 0.5, carriage_position: float = 0.5, pen_up: bool = True) -> list[Solid]:
    """Everything, with the gantry and carriage at the given travel fractions (0..1)."""
    return MACHINE.solids(gantry_position=gantry_position, carriage_position=carriage_position, pen_up=float(pen_up))


def machine() -> list[Solid]:
    """The machine at mid-travel, pen up (render)."""
    return machine_assembly()
