"""The machine as a FreeCAD assembly (``freecad/PenPlotter.FCStd``, see ``freecad/README.md``).

Cuts the same solid model that ``assemblies/machine.py`` draws into named components (printed
parts, purchased parts, grouped fasteners), each placed in the machine frame at the reference
pose (gantry and carriage at mid-travel, pen up), in four rigid bodies (base, gantry, carriage,
pen slide), with the joints that give the machine its motion (all numbers from ``params``).
cadder exports and builds it: ``python -m plotzker freecad``.
"""

from collections.abc import Mapping
from functools import partial
from typing import TYPE_CHECKING, Any

from cadder.freecad import Body, Components, FreeCadAssembly, Joint

from plotzker import params
from plotzker.assemblies.machine import MACHINE
from plotzker.assemblies.skeleton import carriage_x_at, gantry_y_at
from plotzker.hardware import PSU_SPEC
from plotzker.params import (
    BEAM,
    BRACKET,
    CARRIAGE,
    FRAME,
    PEN,
    X_BELT,
    X_DRIVE,
    Y_AXIS,
    Y_DRIVE,
)
from plotzker.parts.x_carriage import WHEEL_X
from plotzker.types import Side

if TYPE_CHECKING:
    from pythonscad import Solid


#: Reference pose of the export: fractions of the gantry and carriage travel, pen lifted.
GANTRY_POS = 0.5
CARRIAGE_POS = 0.5

# Display colors (RGB 0..255) by kind of component.
PRINTED = (255, 140, 0)
PRINTED_PEN = (70, 130, 180)
WOOD = (222, 184, 135)
BED = (210, 180, 140)
STEEL = (112, 128, 144)
ALU = (190, 190, 195)
SILVER = (210, 210, 215)
MOTOR = (60, 60, 65)
DARK = (30, 30, 30)
FASTENER = (150, 150, 155)
GOLD = (218, 165, 32)
GREEN = (60, 179, 113)
RED = (220, 20, 60)
BOARD = (0, 100, 60)


def _fixed_parts(components: Components, solids: Mapping[str, Solid]) -> None:
    """Baseboard and everything screwed to it (the loom rails aside); ``solids``: the
    baseboard unit's, by path."""
    components.add("baseboard", solids["board"], "base", WOOD, transparency=60)
    for i in range(len(params.BASEBOARD.runner_y)):
        components.add(f"runner_{i}", solids[f"runner_{i}"], "base", ALU, shape="vslot_2040")
    components.add("runner_fasteners", _starting(solids, "runner_screw_", "runner_tnut_"), "base", FASTENER)
    for label, side in (("L", "left"), ("R", "right")):
        components.add(f"y_shaft_{label}", solids[f"shaft_{side}"], "base", SILVER)
        for j in range(len(Y_AXIS.sk10_y)):
            components.add(f"sk10_{label}{j}", solids[f"sk10_{side}_{j}"], "base", STEEL)
    sk10_fasteners = _starting(solids, "sk10_washer_", "sk10_bolt_", "sk10_under_washer_", "sk10_nut_")
    components.add("sk10_fasteners", sk10_fasteners, "base", FASTENER)
    components.add("bed_panel", solids["bed_panel"], "base", BED, transparency=60)
    components.add("bed_steel", solids["steel_sheet"], "base", STEEL)
    components.add("bed_posts", _starting(solids, "post_"), "base", FASTENER)
    _psu_parts(components, _under(solids, "psu_mount/"), _starting(solids, "psu_wood_screw_"))


def _under(solids: Mapping[str, Solid], prefix: str) -> dict[str, Solid]:
    """The solids under ``prefix`` (a sub-assembly's path), by their paths there."""
    return {path.removeprefix(prefix): solid for path, solid in solids.items() if path.startswith(prefix)}


def _starting(solids: Mapping[str, Solid], *prefixes: str) -> list[Solid]:
    """The solids whose path starts with one of ``prefixes``, in the model's order."""
    return [solid for path, solid in solids.items() if path.startswith(prefixes)]


def _psu_parts(components: Components, solids: Mapping[str, Solid], wood_screws: list[Solid]) -> None:
    """The PSU, its brackets and its hood with the inlet and the XT60 (``solids``: the PSU
    mount's, by path), and the brackets' ``wood_screws``."""
    named = {
        "psu": ("psu", SILVER),
        "hood": ("psu_hood", PRINTED),
        "inlet": ("c14_inlet", DARK),
        "xt60": ("xt60", GOLD),
    }
    for i in range(len(PSU_SPEC.hole_y)):
        named[f"bracket_{i}"] = (f"psu_bracket_{i}", PRINTED_PEN)
    for path, (name, color) in named.items():
        components.add(name, solids[path], "base", color)
    fasteners = [s for path, s in solids.items() if path not in named] + wood_screws
    components.add("psu_fasteners", fasteners, "base", FASTENER)


def _y_drive_parts(components: Components, solids: Mapping[str, Solid]) -> None:
    """Y motor and idler ends, endstops and the static lower belt run on each side
    (``solids``: the Y drive unit's, by path)."""
    for side, label in ((Side.LEFT, "L"), (Side.RIGHT, "R")):
        s = f"_{side.name.lower()}"
        fasteners = [f"axle_screw{s}", f"axle_nut{s}", f"tension_screw{s}", f"tension_nut{s}"]
        components.add(f"y_idler_mount_{label}", solids[f"idler_mount{s}"], "base", PRINTED)
        components.add(f"y_idler_slider_{label}", solids[f"idler_slider{s}"], "base", PRINTED)
        components.add(f"y_idler_{label}", solids[f"idler{s}"], "base", ALU, shape="gt2_idler")
        components.add(f"y_idler_fasteners_{label}", [solids[n] for n in fasteners], "base", FASTENER)
        components.add(f"y_motor_mount_{label}", solids[f"motor_mount{s}"], "base", PRINTED)
        components.add(f"y_motor_{label}", solids[f"motor{s}"], "base", MOTOR, shape="nema17")
        components.add(f"y_pulley_{label}", solids[f"pulley{s}"], "base", SILVER, shape="gt2_pulley")
        screws = [solids[f"motor_screw{s}_{i}"] for i in range(4)]
        components.add(f"y_motor_screws_{label}", screws, "base", FASTENER)
        components.add(f"y_belt_lower_{label}", solids[f"belt_lower{s}"], "base", DARK)
        components.add(f"y_endstop_{label}", solids[f"endstop{s}"], "base", BOARD, shape="endstop_board")


def _gantry_parts(components: Components, solids: Mapping[str, Solid]) -> None:
    """Both gantry ends, the beam, and the X belt's upper run (``solids``: the gantry unit's, by
    path)."""
    named: dict[str, tuple[str, tuple[int, int, int]]]
    for side, label in ((Side.LEFT, "L"), (Side.RIGHT, "R")):
        end = _under(solids, f"end_{side.value}/")
        named = {
            f"gantry_end_bracket_{side.value}": (f"gantry_bracket_{label}", PRINTED),
            "scs_front": (f"scs10uu_{label}0", STEEL),
            "scs_rear": (f"scs10uu_{label}1", STEEL),
        }
        if side is Side.LEFT:
            named |= {
                "x_endstop_mount": ("x_endstop_mount", PRINTED),
                "idler_slider": ("x_idler_slider", PRINTED),
                "idler": ("x_idler", ALU),
                "axle_screw": ("x_idler_bolt", FASTENER),
                "axle_nut": ("x_idler_nut", FASTENER),
                "tension_screw": ("x_idler_tension_screw", FASTENER),
                "tension_nut": ("x_idler_tension_nut", FASTENER),
                "x_endstop": ("x_endstop", BOARD),
            }
        else:
            named |= {
                "x_motor_mount": ("x_motor_mount", PRINTED),
                "x_motor": ("x_motor", MOTOR),
                "x_pulley": ("x_pulley", SILVER),
                "loom_anchor": ("loom_anchor", PRINTED),
            }
        for path, (name, color) in named.items():
            components.add(name, end[path], "gantry", color)
        clamps = [path for path in end if path.startswith("belt_clamp_") and "nut" not in path]
        belts = [path for path in end if path.startswith("belt_end_")]
        components.add(f"y_belt_clamps_{label}", [end[path] for path in clamps], "gantry", GOLD)
        components.add(f"y_belt_clamped_{label}", [end[path] for path in belts], "gantry", DARK)
        fasteners = [solid for path, solid in end.items() if path not in {*named, *clamps, *belts}]
        fasteners += _starting(solids, f"beam_bolt_{side.value}_")
        components.add(f"gantry_fasteners_{label}", fasteners, "gantry", FASTENER)
    components.add("x_belt_upper", solids["x_belt_return"], "gantry", DARK)
    components.add("gantry_beam", solids["beam"], "gantry", ALU)


def _carriage_parts(components: Components, solids: Mapping[str, Solid]) -> None:
    """X carriage with wheels, fasteners and the pen holder (``solids``: the machine's, by path)."""
    carriage = _under(solids, "carriage/")
    named = {"x_carriage": "x_carriage"}
    components.add("x_carriage", carriage["x_carriage"], "carriage", GREEN)
    for k, label in enumerate(("L", "R")):
        for pos in ("top", "bottom"):
            named[f"wheel_{pos}_{k}"] = f"vwheel_{label}_{pos}"
            components.add(f"vwheel_{label}_{pos}", carriage[f"wheel_{pos}_{k}"], "carriage", (40, 40, 40))
    groups = {
        "x_belt_clamps": ([f"belt_clamp_{k}" for k in range(2)], GOLD),
        "x_belt_clamped": ([f"belt_end_{k}" for k in range(2)], DARK),
        "x_trigger": (["trigger_lock_nut", "trigger_nut", "trigger_screw"], FASTENER),
    }
    for name, (paths, color) in groups.items():
        components.add(name, [carriage[path] for path in paths], "carriage", color)
        named |= dict.fromkeys(paths, name)
    fasteners = [solid for path, solid in carriage.items() if path not in named]
    components.add("carriage_fasteners", fasteners, "carriage", FASTENER)

    head = _under(solids, "pen_holder/")
    components.add("pen_body", head["body"], "carriage", PRINTED_PEN)
    components.add("pen_servo", head["servo"], "carriage", MOTOR)
    components.add("pen_clamp_screws", _starting(solids, "tool_plate_screw_"), "carriage", FASTENER)
    components.add("pen_horn", [head["horn"], head["pin"]], "carriage", SILVER)
    components.add("pen_slide", head["slide"], "slide", PRINTED)
    components.add("pen_rod", head["rod"], "slide", SILVER)
    components.add("pen", head["pen"], "slide", RED)
    components.add("pen_thumbscrew", [head["thumbscrew"], head["thumbscrew_nut"]], "slide", FASTENER)


def _axes(gantry_y: float, carriage_x: float) -> dict[str, Any]:
    """Joint frames: ``origin`` in the machine frame at the reference pose, ``dir`` the axis."""
    left_x, right_x = Y_AXIS.shaft_x
    belt_x = Y_AXIS.belt_x
    beam_z = BEAM.bottom_z + BEAM.height / 2
    horn_y = carriage_x, gantry_y + CARRIAGE.plate_front_y - PEN.horn_depth[0]
    axes: dict[str, Any] = {
        "y_shaft_L": {"origin": [left_x, gantry_y, Y_AXIS.shaft_z], "dir": [0, 1, 0]},
        "y_shaft_R": {"origin": [right_x, gantry_y, Y_AXIS.shaft_z], "dir": [0, 1, 0]},
        "beam": {"origin": [carriage_x, gantry_y, beam_z], "dir": [1, 0, 0]},
        "y_idler_L": {
            "origin": [left_x + belt_x, Y_DRIVE.idler_y, Y_AXIS.pulley_axis_z],
            "dir": [1, 0, 0],
        },
        "y_idler_R": {
            "origin": [right_x - belt_x, Y_DRIVE.idler_y, Y_AXIS.pulley_axis_z],
            "dir": [1, 0, 0],
        },
        "y_pulley_L": {
            "origin": [left_x + belt_x, Y_DRIVE.motor_y, Y_AXIS.pulley_axis_z],
            "dir": [1, 0, 0],
        },
        "y_pulley_R": {
            "origin": [right_x - belt_x, Y_DRIVE.motor_y, Y_AXIS.pulley_axis_z],
            "dir": [1, 0, 0],
        },
        "x_idler": {
            "origin": [left_x + X_DRIVE.idler_x, gantry_y + X_BELT.y, X_BELT.pulley_axis_z],
            "dir": [0, 1, 0],
        },
        "x_pulley": {
            "origin": [right_x - X_DRIVE.motor_x, gantry_y + X_BELT.y, X_BELT.pulley_axis_z],
            "dir": [0, 1, 0],
        },
        "pen_horn": {"origin": [carriage_x + PEN.servo_x, horn_y[1], PEN.shaft_z], "dir": [0, 1, 0]},
        "pen_slide": {
            "origin": [carriage_x + PEN.pen_x, gantry_y + CARRIAGE.plate_front_y, 0],
            "dir": [0, 0, 1],
        },
    }
    for k, label in enumerate("LR"):
        sign = -1 if k == 0 else 1
        for z, pos in zip(CARRIAGE.wheel_z, ("top", "bottom"), strict=True):
            axes[f"vwheel_{label}_{pos}"] = {
                "origin": [carriage_x + sign * WHEEL_X, gantry_y, z],
                "dir": [0, 1, 0],
            }
    return axes


def build_components() -> Components:
    """The machine's components at the reference pose."""
    params.check_design()
    model = MACHINE.model(gantry_position=GANTRY_POS, carriage_position=CARRIAGE_POS, pen_up=1.0)
    solids = {item.path: item.part.solid().align(item.placement) for item in model.walk()}
    collected = Components()
    _fixed_parts(collected, _under(solids, "base/"))
    _y_drive_parts(collected, _under(solids, "y_drive/"))
    _gantry_parts(collected, _under(solids, "gantry/"))
    _carriage_parts(collected, solids)
    return collected


def _joint(
    axes: Mapping[str, Mapping[str, Any]], kind: str, a: str, b: str, axis: str, label: str, **kw: Any
) -> Joint:
    """A joint between ``a`` and ``b`` about the named axis."""
    return Joint(kind, a, b, tuple(axes[axis]["origin"]), tuple(axes[axis]["dir"]), label, **kw)  # type: ignore[arg-type]


def joints() -> list[Joint]:
    """The joints that give the machine its motion; travel limits from the reference pose."""
    gantry_y = gantry_y_at(GANTRY_POS)
    carriage_x = carriage_x_at(CARRIAGE_POS)
    axes = _axes(gantry_y, carriage_x)

    joint = partial(_joint, axes)

    y_lo, y_hi = Y_AXIS.gantry_y_range
    x_lo, x_hi = CARRIAGE.center_x_range
    found = [
        # Gantry on the Y shafts: one Slider (along Y) on the left shaft. The right blocks are
        # Fixed to the gantry; a second joint on the right shaft would close a loop (shaft -
        # block - gantry - block - shaft - baseboard) and over-constrain the solver, which then
        # rejects dragging ("a grounded object moved").
        joint(
            "Slider",
            "y_shaft_L",
            "scs10uu_L0",
            "y_shaft_L",
            "Gantry slides on Y shaft (Y)",
            limits=(y_lo - gantry_y, y_hi - gantry_y),
        ),
        joint(
            "Slider",
            "gantry_beam",
            "x_carriage",
            "beam",
            "Carriage slides on beam (X)",
            limits=(x_lo - carriage_x, x_hi - carriage_x),
        ),
        # pen up at the reference pose, so it can only go down
        joint("Slider", "pen_body", "pen_slide", "pen_slide", "Pen slide (Z)", limits=(-PEN.lift, 0.0)),
    ]
    for side in "LR":
        found += [
            joint(
                "Revolute",
                f"y_idler_slider_{side}",
                f"y_idler_{side}",
                f"y_idler_{side}",
                f"Y idler {side} turns",
            ),
            joint(
                "Revolute",
                f"y_motor_{side}",
                f"y_pulley_{side}",
                f"y_pulley_{side}",
                f"Y pulley {side} turns",
            ),
        ]
    found += [
        # the idler turns on the (floating) slider, T3.22
        joint("Revolute", "x_idler_slider", "x_idler", "x_idler", "X idler turns"),
        joint("Revolute", "x_motor", "x_pulley", "x_pulley", "X pulley turns"),
        joint("Revolute", "pen_servo", "pen_horn", "pen_horn", "Servo horn turns"),
    ]
    for side in "LR":
        for pos in ("top", "bottom"):
            found.append(
                joint(
                    "Revolute",
                    "x_carriage",
                    f"vwheel_{side}_{pos}",
                    f"vwheel_{side}_{pos}",
                    f"V-wheel {side} {pos} turns",
                )
            )
    return found


def metadata() -> dict[str, object]:
    """Reference pose and travel, for whoever reads the manifest."""
    return {
        "reference_pose": {
            "gantry_y": gantry_y_at(GANTRY_POS),
            "carriage_x": carriage_x_at(CARRIAGE_POS),
            "pen": "up",
        },
        "travel": {
            "gantry_y": list(Y_AXIS.gantry_y_range),
            "carriage_x": list(CARRIAGE.center_x_range),
            "pen_lift": PEN.lift,
        },
        "frame": {"board": list(FRAME.board_size), "bracket_len_y": BRACKET.length_y},
    }


#: The whole machine, at mid-travel with the pen up
PEN_PLOTTER = FreeCadAssembly(
    name="PenPlotter",
    label="Pen plotter",
    description="The machine at mid-travel, pen up: four rigid bodies and their joints",
    components=build_components,
    bodies=(
        Body("base", "baseboard", grounded=True),
        Body("gantry", "gantry_beam"),
        Body("carriage", "x_carriage"),
        Body("slide", "pen_slide"),
    ),
    joints=joints,
    metadata=metadata,
)
