"""The 24 V supply (Cheng Liang P360W24V). Its C14 mains inlet and XT60 DC connector are
:class:`cadder.hardware.C14Inlet` and :class:`cadder.hardware.Xt60Female`.

Source of values: docs/hardware.md (the user's caliper readings, the rest from photos by the
photo-metrologist, ``photos/psu/report.md``).

PSU frame (as in docs/hardware.md): origin at the corner where the terminal end, the label
wall and the bottom face meet; ``x`` across toward the switch wall (0..113), ``y`` from the
terminal end (the side walls' ends) to the fan end (0..215), ``z`` from the bottom face (the
face without the fan) to the fan face (0..50). The terminal block's screws point +z; the wire
lugs leave it toward -y.
"""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from cadder.component import HandleSet
from cadder.geometry import box
from cadder.handles import Handle, face_handle
from cadder.naming import BomInfo
from cadder.part import PurchasedPart
from pythonscad import cube, cylinder, union

if TYPE_CHECKING:
    from pythonscad import Solid


@dataclass(frozen=True)
class PsuSpec:
    """The supply's case, holes, terminals and keep-outs (PSU frame)."""

    size: tuple[float, float, float] = (113, 215, 50)  #: x × y × z (measured)
    mass_kg: float = 0.77  #: with the inlet and its wires (weighed by the user)
    # M4 mounting holes (measured)
    hole_screw_size: float = 4
    hole_y: tuple[float, float] = (32, 182)  #: the same two lines on every face
    bottom_hole_x: tuple[float, float] = (31.5, 81.5)  #: bottom face (z = 0)
    label_hole_z: float = 10.5  #: label wall (x = 0): one hole per line
    switch_hole_z: tuple[float, float] = (11.5, 36.5)  #: switch wall (x = 113)
    #: DESIGN: how deep a screw may enter the case past the sheet (parts sit behind it)
    max_screw_depth: float = 5
    #: DESIGN: the least a screw must enter the case to hold (the hood screws' 2.5 mm)
    min_screw_depth: float = 2.5
    # Terminal end (photo except where marked)
    terminal_count: int = 9  #: +V ×3, -V ×3, PE, N, L from the label wall
    terminal_x0: float = 27.4  #: first screw's x
    terminal_pitch: float = 9.6
    block_x: tuple[float, float] = (21.5, 108.5)
    block_front_y: float = 1.6  #: the walls stick out this far past the block (measured)
    block_back_y: float = 15.5
    block_z: tuple[float, float] = (6, 20)
    screw_top_z: float = 18  #: terminal screw heads (measured: ~32 below the fan face)
    cover_setback: float = 18.4  #: the fan-face cover stops this far from the wall ends
    #: wire lugs and wires leave the block toward -y: keep-out in front of the wall ends
    crimp_reach: float = 8.5  #: past the wall ends (y = 0)
    crimp_x: tuple[float, float] = (22, 110)
    crimp_z: tuple[float, float] = (5, 20)
    lug_width: float = 6.5  #: width of one blue fork lug's barrel
    #: terminals with a wire: +V3, -V1, PE, N, L (the user's wiring; indices from the label wall)
    wired: tuple[int, ...] = (2, 3, 6, 7, 8)
    hole_depth: float = 6  #: modeled depth of the M4 holes (sheet and the nut behind it)
    # 115/230 V selector on the switch wall (measured)
    selector_y: tuple[float, float] = (122, 137)
    selector_z: tuple[float, float] = (11, 19)
    # Vents to keep open (photo): rows of slots along both long edges of the bottom face
    bottom_vent_y: tuple[float, float] = (35, 188.5)
    bottom_vent_width: float = 20  #: from each long edge, running round the bend

    @property
    def terminal_xs(self) -> tuple[float, ...]:
        """Screw centers across the block (+V1 ... L)."""
        return tuple(self.terminal_x0 + i * self.terminal_pitch for i in range(self.terminal_count))

    @property
    def dc_mains_gap_x(self) -> float:
        """Midway between the last -V terminal and PE: where DC and mains part."""
        terminal_x = self.terminal_xs
        return (terminal_x[5] + terminal_x[6]) / 2


PSU_SPEC = PsuSpec()


def psu() -> Solid:
    """The supply in the PSU frame: case, terminal block and the lugs' keep-out."""
    size_x, size_y, size_z = PSU_SPEC.size
    case = cube([size_x, size_y, size_z])
    # open end: the cover stops short on the fan side, the block sits inside the walls
    pocket = box(1, -1, 1, size_x - 1, PSU_SPEC.cover_setback, size_z + 1)
    block = box(
        PSU_SPEC.block_x[0],
        PSU_SPEC.block_front_y,
        PSU_SPEC.block_z[0],
        PSU_SPEC.block_x[1],
        PSU_SPEC.block_back_y,
        PSU_SPEC.block_z[1],
    )
    terminal_x = PSU_SPEC.terminal_xs
    lugs = union(
        *(
            box(
                terminal_x[i] - PSU_SPEC.lug_width / 2,
                -PSU_SPEC.crimp_reach,
                PSU_SPEC.crimp_z[0],
                terminal_x[i] + PSU_SPEC.lug_width / 2,
                PSU_SPEC.block_front_y,
                PSU_SPEC.crimp_z[1],
            )
            for i in PSU_SPEC.wired
        )
    )
    case = case - pocket
    depth, radius = PSU_SPEC.hole_depth, PSU_SPEC.hole_screw_size / 2
    for y in PSU_SPEC.hole_y:
        for x in PSU_SPEC.bottom_hole_x:
            case = case - cylinder(r=radius, h=depth + 1, fn=16).translate([x, y, -1])
        for z in (PSU_SPEC.label_hole_z,):
            case = case - cylinder(r=radius, h=depth + 1, fn=16).rotate([0, 90, 0]).translate([-1, y, z])
        for z in PSU_SPEC.switch_hole_z:
            case = case - cylinder(r=radius, h=depth + 1, fn=16).rotate([0, 90, 0]).translate([size_x - depth, y, z])
    return union(case.color("Silver"), block.color("#222"), lugs.color("RoyalBlue", 0.5))


def _psu_handles() -> dict[str, HandleSet]:
    """The M4 holes on the bottom face and the side walls, line by line (y), PSU frame."""
    size_x = PSU_SPEC.size[0]
    m4 = PSU_SPEC.hole_screw_size
    # the screws must bite into the case, but not reach the parts behind its walls
    depths = {"engage": PSU_SPEC.min_screw_depth, "depth": PSU_SPEC.max_screw_depth}
    return {
        "bottom_holes": tuple(
            Handle(face_handle([x, y, 0], (0, 0, -1)), "threaded_hole", m4, True, depths)
            for y in PSU_SPEC.hole_y
            for x in PSU_SPEC.bottom_hole_x
        ),
        "label_holes": tuple(
            Handle(
                face_handle([0, y, PSU_SPEC.label_hole_z], (-1, 0, 0), (0, 0, 1)), "threaded_hole", m4, True, depths
            )
            for y in PSU_SPEC.hole_y
        ),
        "switch_holes": tuple(
            Handle(face_handle([size_x, y, z], (1, 0, 0), (0, 0, -1)), "threaded_hole", m4, True, depths)
            for y in PSU_SPEC.hole_y
            for z in PSU_SPEC.switch_hole_z
        ),
    }


#: The supply. Handles: ``bottom_holes`` (4), ``label_holes`` (2), ``switch_holes`` (4).
PSU = PurchasedPart(
    name="psu",
    description="Cheng Liang P360W24V: 24 V, 360 W supply",
    bom=BomInfo(
        name="Cheng Liang P360W24V PSU 24V 360W",
        description="Cheng Liang P360W24V power supply, 24 V, 360 W",
        ipn="VEND-ELEC-PSU-P360W24V",
        manufacturer="Cheng Liang",
        mpn="P360W24V",
    ),
    builder=psu,
    handles=_psu_handles(),
)
