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
sleeve. The XT60E-F (flanged female) sits low on the board-side wall, below the board's
underside, so its plug and cable run under the board straight to the controller. Its flange
lies on the wall's outer face, long side across the hood's depth, its body through a cutout;
two countersunk M3 screws through the flange and the wall take nuts pressed into bosses on the
wall's inner face (plain nuts were hard to hold while screwing). Each trap has a flat toward
the body (it clears by only 0.25) and opens into the cutout: put the connector in first, then
the nuts; the body closes the traps. The cutout follows the
body, its two rounded corners at the top (toward the PSU), so the connector goes in one way
only: wire the polarity to suit.

  section in front of the PSU (PSU frame: x down the PSU from the label wall, z out of the
  bottom face; the board is to the left)

     z = -2 (board side)        z = 52 (outer wall)
     ┌────────────────────────────┐ x = -2 (label wall, up)
     │                            │
     │                     ┌──────┤
     │                     │inlet ▶   (switch faces out)
    ▕◀ XT60E-F             └──────┤
     └────────────────────────────┘ x = 115 (switch wall, down)

Frame: the PSU frame (``hardware/psu.py``). :func:`psu_hood_installed` returns the hood there;
``PART.print_pose`` turns it front wall down.

Hardware:
  3 × M4×6 ISO 4762 through the tabs into the case (they enter 4 mm): 1 in the label wall,
      2 in the switch wall
  1 × C14 inlet with fuse and switch; 2 × M3×10 ISO 4762 + 2 × M3 nuts (pressed into the
      bosses from inside)
  1 × XT60E-F female; 2 × M3×8 countersunk (supplied with it) + 2 × M3 nuts (pressed into the
      bosses from inside, after the connector)

Print: default profile (``profiles/default.toml``); front wall down; no supports: the walls
are vertical; the only bridges are the inlet cutout's top edge (48 mm), the XT60 cutout's
(5.6 mm between its rounded corners), the upper XT60 nut trap's top flat (3.2 mm), the
teardrop holes and the lower XT60 hole's flat top (its point would leave only 0.6 of wall under
the cutout).

FEM: not structural (the brackets carry the supply; the hood only covers its terminal end).
"""

from typing import TYPE_CHECKING

from cadder.component import HandleSet
from cadder.geometry import EPS, FN_HOLE, box, teardrop_between
from cadder.handles import Handle, face_handle, handle
from cadder.hardware import C14_INLET_SPEC, XT60_SPEC, xt60_body_section
from cadder.part import PrintedPart
from pythonscad import cylinder, linear_extrude, union

from plotzker.hardware import PSU_SPEC
from plotzker.materials import DEFAULT_MATERIAL, DEFAULT_PRINT
from plotzker.params import PSU_MOUNT, TOL

if TYPE_CHECKING:
    from pythonscad import Solid

HOOD_SCREW_Y = PSU_SPEC.hole_y[0]


def _inlet_holes() -> list[tuple[float, float]]:
    """The inlet's screw holes in PSU (x, y): its long side runs along x, its short side (where
    the holes are) along y."""
    return [(PSU_MOUNT.inlet_x + long, PSU_MOUNT.inlet_y + short) for long, short in C14_INLET_SPEC.hole_xy]


def _handles() -> dict[str, HandleSet]:
    """Where the PSU and the hardware connect (PSU frame)."""
    ox0, ix0, ix1, ox1 = PSU_MOUNT.hood_x
    oz0, iz0, iz1, oz1 = PSU_MOUNT.hood_z
    m3, m4 = C14_INLET_SPEC.hole_screw_size, PSU_SPEC.hole_screw_size
    xt60_m3 = XT60_SPEC.hole_screw_size
    xt60_trap_z = iz0 + PSU_MOUNT.xt60_boss_thickness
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
        # the outer wall face at the XT60's screw holes, under its flange (x along its long side)
        "xt60_holes": tuple(
            Handle(face_handle([PSU_MOUNT.xt60_x, y, oz0], (0, 0, -1), (0, 1, 0)), "hole", xt60_m3, True)
            for y in PSU_MOUNT.xt60_hole_ys
        ),
        # the nut traps' entrances on the bosses' faces (x toward a corner: a flat faces the body)
        "xt60_nuts": tuple(
            Handle(face_handle([PSU_MOUNT.xt60_x, y, xt60_trap_z], (0, 0, 1), (1, 0, 0)), "nut_trap", xt60_m3)
            for y in PSU_MOUNT.xt60_hole_ys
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


def _inlet_bosses() -> Solid:
    """Bosses inside the outer wall for the inlet's M3 nuts."""
    iz1 = PSU_MOUNT.hood_z[2]
    return union(
        *(
            cylinder(d=PSU_MOUNT.inlet_ear_dia, h=PSU_MOUNT.inlet_boss_thickness + EPS, fn=FN_HOLE).translate(
                [x, y, iz1 - PSU_MOUNT.inlet_boss_thickness]
            )
            for x, y in _inlet_holes()
        )
    )


def _xt60_bosses() -> Solid:
    """Bosses on the board-side wall's inner face for the XT60's M3 nuts."""
    iz0 = PSU_MOUNT.hood_z[1]
    return union(
        *(
            cylinder(d=PSU_MOUNT.xt60_boss_dia, h=PSU_MOUNT.xt60_boss_thickness + EPS, fn=FN_HOLE).translate(
                [PSU_MOUNT.xt60_x, y, iz0 - EPS]
            )
            for y in PSU_MOUNT.xt60_hole_ys
        )
    )


def _xt60_nut_traps() -> Solid:
    """The XT60 nuts' traps, from the wall's inner face through the bosses: a flat toward the
    body, opened into the cutout (the body closes them; the sliver left would not print)."""
    iz0 = PSU_MOUNT.hood_z[1]
    size = XT60_SPEC.hole_screw_size
    across_corners = TOL.nut_trap_across_corners(size)
    height = PSU_MOUNT.xt60_boss_thickness + 1
    traps = []
    for y in PSU_MOUNT.xt60_hole_ys:
        toward_cutout = PSU_MOUNT.xt60_y - y  # signed: the cutout's side
        reach = abs(toward_cutout) - PSU_MOUNT.xt60_cutout[1] / 2 + 1
        y0, y1 = sorted((y, y + reach * (1 if toward_cutout > 0 else -1)))
        hex_trap = cylinder(d=across_corners, h=height, fn=6).translate([PSU_MOUNT.xt60_x, y, iz0])
        channel = box(
            PSU_MOUNT.xt60_x - across_corners / 2, y0, iz0, PSU_MOUNT.xt60_x + across_corners / 2, y1, iz0 + height
        )
        traps.append(hex_trap | channel)
    return union(*traps)


def psu_hood_installed() -> Solid:
    """The hood in the PSU frame."""
    ox0, ix0, ix1, ox1 = PSU_MOUNT.hood_x
    oz0, iz0, iz1, oz1 = PSU_MOUNT.hood_z
    body = _shell() | _inlet_bosses() | _xt60_bosses()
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
        body = body - teardrop_between(
            TOL.bolt_hole_dia(C14_INLET_SPEC.hole_screw_size),
            "z",
            iz1 - PSU_MOUNT.inlet_boss_thickness - 1,
            oz1 + 1,
            (x, y, 0),
            (0, 1, 0),
        )
        # nut pressed in from inside; a corner points +y (up in the print)
        body = body - cylinder(d=nut_across_corners, h=nut_thickness + 1, fn=6).rotate([0, 0, 90]).translate(
            [x, y, iz1 - PSU_MOUNT.inlet_boss_thickness - 1]
        )
    # XT60: the body's cutout and the flange's screw holes through the wall
    cut_x, cut_y = PSU_MOUNT.xt60_cutout
    cutout = xt60_body_section(cut_y, cut_x, PSU_MOUNT.xt60_cutout_radius)  # width, rounded end → +y
    cut_height = iz0 + PSU_MOUNT.xt60_boss_thickness - oz0 + 2  # through the wall and the nut bosses
    body = body - linear_extrude(cutout, height=cut_height).rotate([0, 0, 90]).translate(
        [PSU_MOUNT.xt60_x, PSU_MOUNT.xt60_y, oz0 - 1]
    )
    xt60_hole_dia = TOL.bolt_hole_dia(XT60_SPEC.hole_screw_size)
    for y in PSU_MOUNT.xt60_hole_ys:
        hole = teardrop_between(xt60_hole_dia, "z", oz0 - 1, iz0 + 1, (PSU_MOUNT.xt60_x, y, 0), (0, 1, 0))
        if y < PSU_MOUNT.xt60_y:  # below the cutout: flat top, so wall is left under the cutout
            hole = hole & box(
                PSU_MOUNT.xt60_x - xt60_hole_dia,
                y - xt60_hole_dia,
                oz0 - 2,
                PSU_MOUNT.xt60_x + xt60_hole_dia,
                y + xt60_hole_dia / 2,
                iz0 + 2,
            )
        body = body - hole
    body = body - _xt60_nut_traps()
    # M4 through the tabs into the case
    m4_hole_dia = TOL.bolt_hole_dia(PSU_SPEC.hole_screw_size)
    body = body - teardrop_between(
        m4_hole_dia, "x", ox0 - 1, ix0 + 1, (0, HOOD_SCREW_Y, PSU_SPEC.label_hole_z), (0, 1, 0)
    )
    for z in PSU_SPEC.switch_hole_z:
        body = body - teardrop_between(m4_hole_dia, "x", ix1 - 1, ox1 + 1, (0, HOOD_SCREW_Y, z), (0, 1, 0))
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
