"""The plotter's part definitions: the print profile and FEM loads. cadder's pytest plugin checks
that every material part serializes with its FEM status and that its FEM regions touch it."""

from plotzker.materials import load_profile
from plotzker.params import X_DRIVE, Y_DRIVE
from plotzker.parts import PARTS


def test_default_profile_is_the_agreed_print_setup():
    profile = load_profile()
    assert (profile.nozzle_mm, profile.layer_height_mm, profile.perimeters) == (0.6, 0.3, 3)
    assert (profile.infill_percent, profile.infill_pattern) == (20, "gyroid")
    assert profile.material == "petg"


def test_the_rigid_profile_prints_the_mounts_thin_plates_solid():
    profile = load_profile("rigid")
    assert profile.material == "petg"
    assert 2 * profile.wall_mm >= max(Y_DRIVE.motor_plate_thickness, X_DRIVE.motor_plate_thickness)
    for name in ("x_motor_mount", "y_motor_mount_left", "y_motor_mount_right", "y_idler_mount_left"):
        assert PARTS[name].profile == profile, name


def test_strength_only_parts_state_no_default_displacement_limit():
    data = PARTS["pen_holder_body"].to_dict()
    assert data["fem"]["default_displacement_limit_mm"] is None  # type: ignore[index]
