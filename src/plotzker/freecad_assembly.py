"""The machine as a FreeCAD assembly (``freecad/PenPlotter.FCStd``, see ``freecad/README.md``).

Derived from the machine's assembly model (:func:`cadder.freecad.from_model.from_assembly`) at
the reference pose (gantry and carriage at mid-travel, pen up): every part is a component, the
model's moving connections (the gantry on its shaft, the carriage on the beam, the pen slide,
the pulleys, idlers, wheels and servo horn) are its joints, the rest the rigid bodies. What
the model doesn't say is here: which parts to see through, and the manifest's notes.
``python -m plotzker freecad``.
"""

from cadder.freecad import FreeCadAssembly
from cadder.freecad.from_model import from_assembly

from plotzker import params
from plotzker.assemblies.machine import MACHINE
from plotzker.assemblies.skeleton import carriage_x_at, gantry_y_at
from plotzker.params import BRACKET, CARRIAGE, FRAME, PEN, Y_AXIS

#: Reference pose of the export: fractions of the gantry and carriage travel, pen lifted.
GANTRY_POS = 0.5
CARRIAGE_POS = 0.5


def metadata() -> dict[str, object]:
    """Reference pose and travel, for whoever reads the manifest."""
    params.check_design()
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
PEN_PLOTTER: FreeCadAssembly = from_assembly(
    MACHINE,
    name="PenPlotter",
    label="Pen plotter",
    description="The machine at mid-travel, pen up: its parts, rigid bodies and joints",
    values={"gantry_position": GANTRY_POS, "carriage_position": CARRIAGE_POS, "pen_up": 1.0},
    transparency={"baseboard": 60, "bed_panel": 60},
    metadata=metadata,
)
