"""The plotter's parts in detail; cadder's pytest plugin checks that every part is a sane,
printable solid with its handles on its faces, and that the STL export writes them all."""

import pytest
from cadder.render import export_stls
from cadder.testing import volume

from plotzker.project import PROJECT


def test_stl_export_rejects_unknown_names(tmp_path):
    with pytest.raises(SystemExit, match="Unknown name"):
        export_stls(PROJECT, ["no_such_part"], out_dir=tmp_path)


def test_x_carriage_clamp_nuts_each_have_a_pocket_and_a_roof():
    """T3.13: each belt clamp nut fits its own pocket (flat-first) and has plastic above it."""
    from cadder.hardware import HexNut, metric
    from pythonscad import cube

    from plotzker.params import CLAMP, TOL, X_BELT
    from plotzker.parts.x_carriage import CLAMP_X, x_carriage_installed

    carriage = x_carriage_installed()
    nut_z = X_BELT.back_z - CLAMP.nut_z - TOL.nut_trap_height(3) / 2
    nut = HexNut(3).solid().translate([0, 0, -metric(3).nut_height / 2])  # corners along x
    for sx in (-1, 1):
        for sy in (-1, 1):
            # rear nut: flat toward the back (corners along x); front nut: flat toward the end
            placed = nut if sy > 0 else nut.rotate([0, 0, 90])
            at = [sx * CLAMP_X, X_BELT.y + sy * CLAMP.screw_dx, nut_z]
            assert volume(placed.translate(at) & carriage) < 1e-3, "nut collides"
            # just above the pocket, near its far corner (the front one is under the 45° ramp)
            roof = cube([1, 1, 1]).translate([at[0] - 3, at[1] - 3, X_BELT.back_z - 3.9])
            assert volume(roof & carriage) > 0.9, "no roof above the nut"


def test_one_slider_serves_all_three_idlers():
    """T3.26: the X idler and both Y idlers use the same unmirrored slider: the part's shape
    doesn't depend on where the idler is, and on both Y sides the axle bolt's head is on the
    arm the slider has for it (the right mount's tower is flipped instead)."""
    from cadder.types import Side

    from plotzker.params import X_IDLER, Y_IDLER
    from plotzker.parts.floating_idler import slider_for_print
    from plotzker.parts.y_idler_mount import idler_for

    assert X_IDLER.head_side == Y_IDLER.head_side
    reference = slider_for_print(X_IDLER)
    other = slider_for_print(Y_IDLER)
    assert volume(other - reference) < 1e-3 and volume(reference - other) < 1e-3
    assert idler_for(Side.RIGHT).head_side == -idler_for(Side.LEFT).head_side


@pytest.mark.parametrize("side", ["left", "right"])
def test_y_idler_front_wood_screw_can_be_driven(side):
    """T3.5: the front wood screw, in front of the tower plate, sits on the baseboard (front edge
    at y = 0) and a screwdriver (Ø6 shaft) reaches it straight down: it clears the mount and the
    tension screw's head on its large washer (DIN 9021, 0.8 mm)."""
    from cadder.hardware import metric
    from cadder.types import Side
    from pythonscad import cylinder

    from plotzker.params import WOOD_SCREW, Y_DRIVE
    from plotzker.parts.y_idler_mount import BLOCK_Y0, FRONT_SCREW, y_idler_mount_installed

    assert BLOCK_Y0 >= 0
    x, y = FRONT_SCREW
    driver = cylinder(d=6, h=80, fn=24).translate([x, y, WOOD_SCREW.boss_thickness + 0.1])
    assert volume(driver & y_idler_mount_installed(Side(side))) < 1e-3
    head_front = Y_DRIVE.idler_block_y - 0.8 - metric(3).head_height
    assert y + 3 < head_front
