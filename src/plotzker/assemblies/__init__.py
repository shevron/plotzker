"""Assemblies: parts placed with hardware models for fit checks and renders.

Each assembly function returns a list of colored solids. :data:`ASSEMBLIES` maps a
render name (``renders/<name>.png``) to its :class:`~cadder.assembly.Assembly`.
"""

from cadder.assembly import Assembly
from cadder.hardware.gallery import hardware_gallery

from plotzker.assemblies import (
    carriage,
    gantry,
    machine,
    pen_holder,
    psu_mount,
    skeleton,
    y_drive,
)

ASSEMBLIES: dict[str, Assembly] = {
    a.name: a
    for a in (
        carriage.CARRIAGE_FIT_CHECK,
        gantry.GANTRY_FIT_CHECK,
        gantry.GANTRY_END_LEFT,
        gantry.GANTRY_END_RIGHT,
        hardware_gallery(),
        machine.MACHINE,
        pen_holder.PEN_HOLDER_FIT_CHECK,
        psu_mount.PSU_MOUNT_FIT_CHECK,
        skeleton.SKELETON,
        y_drive.Y_DRIVE_FIT_CHECK,
    )
}
