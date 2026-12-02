"""PSU terminal hood: closes the supply's terminal end and carries the mains inlet and the DC
connector (T3.31, D38). Print ×1.

Purpose: a box over the terminal end, so nothing live can be touched. It reaches back over the
case: a sleeve over the fan face past the open strip in front of the cover (the terminal screws
are reached from there), a short one over the bottom face, and narrow screw tabs over the label
and switch walls to the y = 32 M4 holes, which hold the hood (three M4, so it only comes off
with a tool); the case's own vents beside the tabs stay open.

There is no partition between the mains and the 24 V wiring (agreed after the first print):
that rests on the insulated fork lugs, push-on sleeves and wire insulation.

The C14 inlet (fuse, lighted switch) sits in the outer wall, facing out from the machine, its
long side across the case, clear of the XT60 behind it; its flange reaches onto the fan-side
sleeve. The XT60H-F female sits low in the board-side wall, below the board's underside, so its
plug and cable run under the board straight to the controller. It is pushed in from inside the open
hood, chamfered side toward the PSU (the window is keyed), until its collar stops on a 0.8 lip;
its front section then stands 7.4 out (measured). It is a press fit in the window and pocket,
tuned on test pieces; add a drop of hot glue behind it if plugging in pushes it back.

  section in front of the PSU (PSU frame: x down the PSU from the label wall, z out of the
  bottom face; the board is to the left)

     z = -2 (board side)        z = 52 (outer wall)
     ┌────────────────────────────┐ x = -2 (label wall, up)
     │                            │
     │                     ┌──────┤
     │                     │inlet ▶   (switch faces out)
     ◀ XT60                └──────┤
     └────────────────────────────┘ x = 115 (switch wall, down)

Frame: the PSU frame (``hardware/psu.py``). :func:`psu_hood_installed` returns the hood there;
``PART.print_pose`` turns it front wall down.

Hardware:
  3 × M4×6 ISO 4762 through the tabs into the case (they enter 4 mm): 1 in the label wall,
      2 in the switch wall
  1 × C14 inlet with fuse and switch; 2 × M3×10 ISO 4762 + 2 × M3 nuts (pressed into the
      bosses from inside)
  1 × XT60 female (pushed through the board-side wall from inside)

Fit: print the XT60 test piece first when changing the fit (``params.PSU_MOUNT.xt60_*``).

Print: default profile (``profiles/default.toml``); front wall down; no supports: the walls
are vertical, the XT60 sleeve has a 45° underside; the only bridges are the inlet cutout's top
edge (48 mm), the XT60 pocket's (10 mm) and the teardrop holes.

FEM: not structural (the brackets carry the supply; the hood only covers its terminal end).
"""

from typing import TYPE_CHECKING

from cadder.component import HandleSet
from cadder.geometry import EPS, FN_HOLE, box, teardrop
from cadder.handles import Handle, face_handle, handle
from cadder.part import PrintedPart
from pythonscad import circle, cylinder, hull, linear_extrude, polygon, square, union

from plotzker.hardware import C14_INLET_SPEC, PSU_SPEC
from plotzker.materials import DEFAULT_MATERIAL, DEFAULT_PRINT
from plotzker.params import PSU_MOUNT, TOL

if TYPE_CHECKING:
    from pythonscad import Solid

HOOD_SCREW_Y = PSU_SPEC.hole_y[0]


def _hole_x(dia: float, x0: float, x1: float, y: float, z: float) -> Solid:
    """Hole along x (teardrop pointing +y, up in the print)."""
    return linear_extrude(teardrop(dia), height=x1 - x0).rotate([0, 90, 0]).translate([x0, y, z])


def _hole_z(dia: float, x: float, y: float, z0: float, z1: float) -> Solid:
    """Hole along z (teardrop pointing +y)."""
    return linear_extrude(teardrop(dia), height=z1 - z0).translate([x, y, z0])


def _inlet_holes() -> list[tuple[float, float]]:
    """The inlet's screw holes in PSU (x, y): its long side runs along x, its short side (where
    the holes are) along y."""
    return [(PSU_MOUNT.inlet_x + long, PSU_MOUNT.inlet_y + short) for long, short in C14_INLET_SPEC.hole_xy]


def _xt60_window(z0: float, z1: float) -> Solid:
    """The lip's window: the front section's outline, its +y corners chamfered (the key); the
    top (+y, up in the print) raised by the sag relief."""
    size_x, size_y = PSU_MOUNT.xt60_window
    k = PSU_MOUNT.xt60_key
    top = size_y / 2 + PSU_MOUNT.xt60_window_relief
    outline = polygon(
        [
            [-size_x / 2, -size_y / 2],
            [size_x / 2, -size_y / 2],
            [size_x / 2, top - k],
            [size_x / 2 - k, top],
            [-size_x / 2 + k, top],
            [-size_x / 2, top - k],
        ]
    )
    return linear_extrude(outline, height=z1 - z0).translate([PSU_MOUNT.xt60_x, PSU_MOUNT.xt60_y, z0])


def _xt60_collar_pocket(z0: float, z1: float) -> Solid:
    """The pocket gripping the collar: its +y corners rounded, as the collar's; the top (+y)
    raised by the sag relief."""
    size_x, size_y = PSU_MOUNT.xt60_pocket
    radius = PSU_MOUNT.xt60_pocket_radius
    top = size_y / 2 + PSU_MOUNT.xt60_pocket_relief
    corners = union(*(circle(r=radius, fn=32).translate([s * (size_x / 2 - radius), top - radius]) for s in (-1, 1)))
    outline = hull(union(square([size_x, top - radius + size_y / 2]).translate([-size_x / 2, -size_y / 2]), corners))
    return linear_extrude(outline, height=z1 - z0).translate([PSU_MOUNT.xt60_x, PSU_MOUNT.xt60_y, z0])


def _handles() -> dict[str, HandleSet]:
    """Where the PSU and the hardware connect (PSU frame)."""
    ox0, ix0, ix1, ox1 = PSU_MOUNT.hood_x
    oz0, _, iz1, oz1 = PSU_MOUNT.hood_z
    m3, m4 = C14_INLET_SPEC.hole_screw_size, PSU_SPEC.hole_screw_size
    y, label_z, switch_z = HOOD_SCREW_Y, PSU_SPEC.label_hole_z, PSU_SPEC.switch_hole_z
    return {
        # the tabs' inner faces at the M4 holes, on the case's walls
        "label_hole": Handle(face_handle([ix0, y, label_z], (1, 0, 0), (0, 0, 1)), "hole", m4, True),
        "switch_holes": tuple(
            Handle(face_handle([ix1, y, z], (-1, 0, 0), (0, 0, -1)), "hole", m4, True) for z in switch_z
        ),
        # the M4 heads on the tabs' outer faces
        "label_screws": (Handle(face_handle([ox0, y, label_z], (-1, 0, 0), (0, 0, 1)), "hole", m4, True),),
        "switch_screws": tuple(
            Handle(face_handle([ox1, y, z], (1, 0, 0), (0, 0, -1)), "hole", m4, True) for z in switch_z
        ),
        # the outer wall's face at the inlet's screw holes, under its flange
        "inlet_holes": tuple(
            Handle(face_handle([x, hy, oz1], (0, 0, 1)), "hole", m3, True) for x, hy in _inlet_holes()
        ),
        # the nut traps' entrances on the bosses' inner faces (a corner of each nut points +y)
        "inlet_nuts": tuple(
            Handle(face_handle([x, hy, iz1 - PSU_MOUNT.inlet_boss_thickness], (0, 0, -1), (0, 1, 0)), "nut_trap", m3)
            for x, hy in _inlet_holes()
        ),
        # the lip's inner face round the window, where the XT60's collar stops (x across the
        # window toward its keyed side)
        "xt60": Handle(
            face_handle([PSU_MOUNT.xt60_x, PSU_MOUNT.xt60_y, oz0 + PSU_MOUNT.xt60_lip], (0, 0, 1), (0, 1, 0)),
            "xt60_collar",
        ),
    }


def _shell() -> Solid:
    """The box in front of the wall ends, the sleeves over the fan and bottom faces and the
    side screw tabs."""
    ox0, ix0, ix1, ox1 = PSU_MOUNT.hood_x
    oz0, iz0, iz1, oz1 = PSU_MOUNT.hood_z
    depth, thickness = PSU_MOUNT.depth, PSU_MOUNT.wall_thickness
    front = box(ox0, -depth, oz0, ox1, 0, oz1) - box(ix0, -depth + thickness, iz0, ix1, 1, iz1)
    fan = box(ox0, -EPS, iz1, ox1, PSU_MOUNT.sleeve_fan, oz1)
    bottom = box(ox0, -EPS, oz0, ox1, PSU_MOUNT.sleeve_bottom, iz0)
    tab_margin = PSU_MOUNT.tab_margin
    label = box(
        ox0, -EPS, PSU_SPEC.label_hole_z - tab_margin, ix0, PSU_MOUNT.sleeve_side, PSU_SPEC.label_hole_z + tab_margin
    )
    switch_z = PSU_SPEC.switch_hole_z
    switch = box(ix1, -EPS, min(switch_z) - tab_margin, ox1, PSU_MOUNT.sleeve_side, max(switch_z) + tab_margin)
    return union(front, fan, bottom, label, switch)


def _xt60_sleeve() -> Solid:
    """Sleeve round the XT60's collar inside the board-side wall, with a 45° underside (-y,
    down in the print)."""
    iz0 = PSU_MOUNT.hood_z[1]
    sleeve_wall, thickness = PSU_MOUNT.xt60_sleeve, PSU_MOUNT.wall_thickness
    size_x, size_y = PSU_MOUNT.xt60_pocket
    top = PSU_MOUNT.xt60_y + size_y / 2 + PSU_MOUNT.xt60_pocket_relief + thickness
    sleeve = box(
        PSU_MOUNT.xt60_x - size_x / 2 - thickness,
        PSU_MOUNT.xt60_y - size_y / 2 - thickness,
        iz0 - EPS,
        PSU_MOUNT.xt60_x + size_x / 2 + thickness,
        top,
        iz0 + sleeve_wall,
    )
    y0 = PSU_MOUNT.xt60_y - size_y / 2 - thickness
    wedge = (
        linear_extrude(
            polygon([[y0 + EPS, iz0 - EPS], [y0 + EPS, iz0 + sleeve_wall], [y0 - sleeve_wall, iz0 - EPS]]),
            height=size_x + 2 * thickness,
        )
        .rotate([90, 0, 90])
        .translate([PSU_MOUNT.xt60_x - size_x / 2 - thickness, 0, 0])
    )
    return sleeve | wedge


def _inlet_bosses() -> Solid:
    """Bosses inside the outer wall for the inlet's M3 nuts."""
    iz1 = PSU_MOUNT.hood_z[2]
    return union(
        *(
            cylinder(d=C14_INLET_SPEC.ear_dia, h=PSU_MOUNT.inlet_boss_thickness + EPS, fn=FN_HOLE).translate(
                [x, y, iz1 - PSU_MOUNT.inlet_boss_thickness]
            )
            for x, y in _inlet_holes()
        )
    )


def psu_hood_installed() -> Solid:
    """The hood in the PSU frame."""
    ox0, ix0, ix1, ox1 = PSU_MOUNT.hood_x
    oz0, iz0, iz1, oz1 = PSU_MOUNT.hood_z
    body = _shell() | _xt60_sleeve() | _inlet_bosses()
    # inlet cutout in the outer wall: long side along x
    cutout_long, cutout_short = C14_INLET_SPEC.cutout
    f = 0.25
    body = body - box(
        PSU_MOUNT.inlet_x - cutout_long / 2 - f,
        PSU_MOUNT.inlet_y - cutout_short / 2 - f,
        iz1 - PSU_MOUNT.inlet_boss_thickness - 1,
        PSU_MOUNT.inlet_x + cutout_long / 2 + f,
        PSU_MOUNT.inlet_y + cutout_short / 2 + f,
        oz1 + 1,
    )
    nut_across_corners, nut_thickness = (
        TOL.nut_trap_across_corners(C14_INLET_SPEC.hole_screw_size),
        TOL.nut_trap_height(C14_INLET_SPEC.hole_screw_size),
    )
    for x, y in _inlet_holes():
        body = body - _hole_z(
            TOL.bolt_hole_dia(C14_INLET_SPEC.hole_screw_size), x, y, iz1 - PSU_MOUNT.inlet_boss_thickness - 1, oz1 + 1
        )
        # nut pressed in from inside; a corner points +y (up in the print)
        body = body - cylinder(d=nut_across_corners, h=nut_thickness + 1, fn=6).rotate([0, 0, 90]).translate(
            [x, y, iz1 - PSU_MOUNT.inlet_boss_thickness - 1]
        )
    # XT60: the keyed window through the lip, then the pocket for its collar and rim
    lip = oz0 + PSU_MOUNT.xt60_lip
    body = body - _xt60_window(oz0 - 1, lip + EPS)
    body = body - _xt60_collar_pocket(lip, iz0 + PSU_MOUNT.xt60_sleeve + 1)
    # M4 through the tabs into the case
    m4_hole_dia = TOL.bolt_hole_dia(PSU_SPEC.hole_screw_size)
    body = body - _hole_x(m4_hole_dia, ox0 - 1, ix0 + 1, HOOD_SCREW_Y, PSU_SPEC.label_hole_z)
    for z in PSU_SPEC.switch_hole_z:
        body = body - _hole_x(m4_hole_dia, ix1 - 1, ox1 + 1, HOOD_SCREW_Y, z)
    return body


PART = PrintedPart(
    name="psu_hood",
    description="PSU terminal hood with the C14 inlet and the XT60 (×1)",
    builder=psu_hood_installed,
    print_pose=handle([0, 0, PSU_MOUNT.depth], [90, 0, 0]),  # front wall down
    handles=_handles(),
    frame="installed",
    build_direction=(0, 1, 0),
    profile=DEFAULT_PRINT,
    material=DEFAULT_MATERIAL,
    structural=False,
)
