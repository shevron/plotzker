"""The 24 V supply (Cheng Liang P360W24V), its C14 mains inlet and the XT60 DC connector.

Source of values: docs/hardware.md (PSU: the user's caliper readings, the rest from photos by
the photo-metrologist, ``photos/psu/report.md``). The inlet is measured (its push-on tabs are
ASSUMED); the XT60H-F's cross-sections are measured.

PSU frame (as in docs/hardware.md): origin at the corner where the terminal end, the label
wall and the bottom face meet; ``x`` across toward the switch wall (0..113), ``y`` from the
terminal end (the side walls' ends) to the fan end (0..215), ``z`` from the bottom face (the
face without the fan) to the fan face (0..50). The terminal block's screws point +z; the wire
lugs leave it toward -y.

Inlet frame: origin at the center of the cutout on the panel's outer face, the long side of the
cutout along ``x``, the body behind the panel along -z. XT60 frame: origin at the center of the
mating face, the body along -y (toward the wires).
"""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from cadder.component import HandleSet
from cadder.geometry import box
from cadder.handles import Handle, face_handle
from cadder.part import PurchasedPart
from pythonscad import circle, cube, cylinder, hull, linear_extrude, polygon, square, union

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


@dataclass(frozen=True)
class C14InletSpec:
    """Screw-mounted C14 inlet with fuse drawer and lighted rocker switch (measured by the user,
    T3.31, except where marked).

    The flange is an elongated hexagon with rounded corners: flat ends across the body's long
    side, pointed across its short side, where the two screw holes sit. Behind the flange the
    body's side walls turn diagonal at the bottom (the C14 socket's shape) and narrow to 15.2;
    the push-on tabs stand out behind that (not measured).
    """

    cutout: tuple[float, float] = (47.3, 27.3)  #: the body: long × short side (measured)
    body_height: float = 16.7  #: body behind the flange (measured)
    tabs: float = 9  #: ASSUMED: the push-on tabs behind the body
    flange: tuple[float, float] = (58.8, 49.5)  #: across the flats (long) × across the points
    flange_flat: float = 32  #: ASSUMED: length of the flat ends (the hexagon's short sides)
    flange_thickness: float = 2.2
    #: screw holes: (long, short) offsets from the center: at the pointed ends, 40 apart
    hole_xy: tuple[tuple[float, float], ...] = ((0, 20), (0, -20))
    hole_dia: float = 4  #: the flange's holes (measured): M3 screws
    hole_screw_size: float = 3
    ear_dia: float = 9  #: boss round each screw inside the hood
    #: room the push-on connectors and the bends of their wires need behind the tabs (ASSUMED)
    connector_room: float = 15

    @property
    def depth(self) -> float:
        """Body plus tabs behind the panel."""
        return self.body_height + self.tabs


C14_INLET_SPEC = C14InletSpec()


@dataclass(frozen=True)
class Xt60Spec:
    """Amass XT60H-F, the female on the PSU side. Cross-sections measured by the user (caliper,
    after the first test piece); lengths and the rim from photos (photos/xt60/report.md) and the
    Amass drawing. Sizes are width (across the long side) × height; positions run from the
    mating face back toward the wires.
    """

    front: tuple[float, float] = (13.9, 6.4)  #: the mating section (measured)
    front_length: float = 8.0  #: to the collar's shoulder (7.2 proud of a 0.8 lip, measured)
    chamfer: float = 2.2  #: 45°, both corners of one short side (2.0 flat between, measured)
    collar: tuple[float, float] = (15.5, 8.1)  #: the lettered collar (measured)
    collar_radius: float = 1.5  #: its two corners on the chamfered side (measured, roughly)
    collar_length: float = 3.8  #: its front shoulder to the rim (measured)
    flange: tuple[float, float] = (16.4, 9.2)  #: the rim behind the collar (Amass drawing)
    flange_length: float = 0.8
    cap: tuple[float, float] = (15.6, 6.5)  #: black rear cap (photo, ±1)
    length: float = 23.4  #: mating face to the back of the cap
    wire_room: float = 10  #: straight wire behind the cap before it may bend


XT60_SPEC = Xt60Spec()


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


def c14_inlet() -> Solid:
    """The inlet in its own frame: flange on the panel (z ≥ 0), body behind it (z < 0)."""
    half_x, half_y = C14_INLET_SPEC.flange[0] / 2, C14_INLET_SPEC.flange[1] / 2
    flat_y = C14_INLET_SPEC.flange_flat / 2
    outline = polygon(
        [[-half_x, -flat_y], [0, -half_y], [half_x, -flat_y], [half_x, flat_y], [0, half_y], [-half_x, flat_y]]
    )
    flange = linear_extrude(outline, height=C14_INLET_SPEC.flange_thickness)
    for x, y in C14_INLET_SPEC.hole_xy:
        flange = flange - cylinder(d=C14_INLET_SPEC.hole_dia, h=C14_INLET_SPEC.flange_thickness + 2, fn=16).translate(
            [x, y, -1]
        )
    body = cube([*C14_INLET_SPEC.cutout, C14_INLET_SPEC.body_height]).translate(
        [-C14_INLET_SPEC.cutout[0] / 2, -C14_INLET_SPEC.cutout[1] / 2, -C14_INLET_SPEC.body_height]
    )
    tabs = cube([C14_INLET_SPEC.cutout[0] - 10, 15.2, C14_INLET_SPEC.tabs]).translate(
        [-C14_INLET_SPEC.cutout[0] / 2 + 5, -7.6, -C14_INLET_SPEC.depth]
    )
    return (flange | body | tabs).color("#111")


def _xt60_section(size: tuple[float, float], start: float, length: float) -> Solid:
    """A rectangular slice of the XT60 body, ``start`` behind its front face."""
    return cube([size[0], length, size[1]]).translate([-size[0] / 2, -start - length, -size[1] / 2])


def xt60_female() -> Solid:
    """The XT60H-F in its own frame: mating face at y = 0, body toward -y, width along x (the
    chamfered short side toward +x), height along z."""
    width, height, chamfer = *XT60_SPEC.front, XT60_SPEC.chamfer
    outline = polygon(
        [
            [-width / 2, -height / 2],
            [width / 2 - chamfer, -height / 2],
            [width / 2, -height / 2 + chamfer],
            [width / 2, height / 2 - chamfer],
            [width / 2 - chamfer, height / 2],
            [-width / 2, height / 2],
        ]
    )
    front = linear_extrude(outline, height=XT60_SPEC.front_length).rotate([90, 0, 0])

    # the collar, its two corners on the chamfered (+x) side rounded
    collar_width, collar_height, radius = *XT60_SPEC.collar, XT60_SPEC.collar_radius
    corners = union(
        *(
            circle(r=radius, fn=32).translate([collar_width / 2 - radius, sz * (collar_height / 2 - radius)])
            for sz in (-1, 1)
        )
    )
    collar_2d = hull(
        union(
            square([collar_width - radius, collar_height]).translate([-collar_width / 2, -collar_height / 2]), corners
        )
    )
    collar = (
        linear_extrude(collar_2d, height=XT60_SPEC.collar_length)
        .rotate([90, 0, 0])
        .translate([0, -XT60_SPEC.front_length, 0])
    )

    collar_end = XT60_SPEC.front_length + XT60_SPEC.collar_length
    rear = collar_end + XT60_SPEC.flange_length
    return union(
        front,
        collar,
        _xt60_section(XT60_SPEC.flange, collar_end, XT60_SPEC.flange_length),
        _xt60_section(XT60_SPEC.cap, rear, XT60_SPEC.length - rear),
    ).color("Gold")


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
    builder=psu,
    handles=_psu_handles(),
)

#: The inlet. Handles: ``holes`` (the flange's screw holes on its underside, on the panel) and
#: ``screw_seats`` (the same holes on the flange's top face).
C14_INLET = PurchasedPart(
    name="c14_inlet",
    description="C14 mains inlet with fuse drawer and lighted switch",
    builder=c14_inlet,
    handles={
        "holes": tuple(
            Handle(face_handle([x, y, 0], (0, 0, -1)), "hole", C14_INLET_SPEC.hole_screw_size, symmetric=True)
            for x, y in C14_INLET_SPEC.hole_xy
        ),
        "screw_seats": tuple(
            Handle(
                face_handle([x, y, C14_INLET_SPEC.flange_thickness], (0, 0, 1)),
                "hole",
                C14_INLET_SPEC.hole_screw_size,
                symmetric=True,
            )
            for x, y in C14_INLET_SPEC.hole_xy
        ),
    },
)

#: The DC connector. Handle ``collar``: the collar's front shoulder (it stops on a lip), x along
#: the connector's width toward the chamfered side.
XT60_FEMALE = PurchasedPart(
    name="xt60_female",
    description="Amass XT60H-F female connector",
    builder=xt60_female,
    handles={"collar": Handle(face_handle([0, -XT60_SPEC.front_length, 0], (0, 1, 0)), "xt60_collar")},
)
