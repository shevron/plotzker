"""Y gantry: 2 × gantry end bracket on 4 × SCS10UU, the 4020 beam, Y belt clamps,
the X motor / idler / endstop mounts and fasteners (fit check, T3.2 + T3.4).

Machine frame (``params``). Not printable.
"""

from typing import TYPE_CHECKING

from cadder.handles import frame_axes, get_handle, get_handles, handle, place_in_frame, shift_handle
from cadder.hardware import (
    GT2_SPEC,
    PULLEY_SPEC,
    SCS10UU_SPEC,
    Gt2Idler,
    Gt2Pulley,
    HexNut,
    Nema17,
    Scs10uu,
    SocketHeadScrew,
    VSlot,
)
from pythonscad import cube, mirror, translate

from plotzker.hardware import endstop_keepout, endstop_placed, y_shaft
from plotzker.params import (
    BEAM,
    BRACKET,
    CLAMP,
    FRAME,
    LOOM,
    TOL,
    X_BELT,
    X_DRIVE,
    X_IDLER,
    Y_AXIS,
)
from plotzker.parts.belt_clamp import belt_clamp
from plotzker.parts.gantry_end_bracket import gantry_end_bracket_local
from plotzker.parts.idler_slider import x_idler_slider_installed
from plotzker.parts.loom_anchor import loom_anchor_installed
from plotzker.parts.x_endstop_mount import x_endstop_mount_installed
from plotzker.parts.x_motor_mount import x_motor_mount_left
from plotzker.types import Side

if TYPE_CHECKING:
    from pythonscad import Solid


def x_endstop_keepout() -> Solid:
    """Space that must stay free for the X endstop's plug, in the left bracket-local frame."""
    return place_in_frame(endstop_keepout(), *frame_axes(get_handle(x_endstop_mount_installed(), "board")))


def x_drive_local(side: Side) -> list[Solid]:
    """X motor (right) or idler + endstop (left) at one gantry end, left-local frame."""
    if side is Side.RIGHT:
        mount = x_motor_mount_left()
        return [
            mount.color("DarkOrange"),
            Nema17().solid().align(get_handle(mount, "motor")),
            Gt2Pulley().solid().align(get_handle(mount, "pulley")),
            *[SocketHeadScrew(3, 10).solid().align(h) for h in get_handles(mount, "motor_screws")],
        ]
    mount = x_endstop_mount_installed()
    slider = x_idler_slider_installed()
    axle = get_handle(slider, "axle")
    screw_seat = handle([X_IDLER.tower_s0, X_BELT.y, X_IDLER.screw_z], [0, -90, 0])  # head on the tower's face
    return [
        mount.color("DarkOrange"),
        slider.color("Orange"),
        Gt2Idler().solid().rotate([90, 0, 0]).translate([X_DRIVE.idler_x, X_BELT.y, X_IDLER.axle_z]),
        SocketHeadScrew(X_IDLER.axle_screw_size, X_IDLER.axle_length).solid().align(axle),
        HexNut(X_IDLER.axle_screw_size)
        .solid()
        .rotate([0, 0, 90])
        .rotate([-90, 0, 0])
        .translate([X_DRIVE.idler_x, X_BELT.y + X_IDLER.nut_seat_y, X_IDLER.axle_z]),
        SocketHeadScrew(X_IDLER.screw_size, X_IDLER.screw_length).solid().align(screw_seat),
        HexNut(X_IDLER.screw_size)
        .solid()
        .rotate([0, 0, 90])
        .rotate([0, 90, 0])
        .translate([X_IDLER.slider_s0 + TOL.nut_wall, X_BELT.y, X_IDLER.screw_z]),
        endstop_placed(*frame_axes(get_handle(mount, "board"))),
    ]


def gantry_end_local(side: Side = Side.LEFT) -> list[Solid]:
    """One gantry end in the left bracket-local frame (the caller mirrors the right end).

    ``side`` selects the X drive hardware: LEFT = idler + endstop, RIGHT = motor.
    """
    bracket = gantry_end_bracket_local(side)
    items = [bracket.color("DarkOrange")]
    items += [
        Scs10uu().solid().translate([0, block * Y_AXIS.scs_pitch / 2, -SCS10UU_SPEC.height]) for block in (-1, 1)
    ]
    # 8 × M5 into the blocks; the rear block's bolts also clamp the X motor/endstop foot (2 × M5×25)
    items += [SocketHeadScrew(5, 20).solid().align(bolt) for bolt in get_handles(bracket, "block_bolts_front")]
    foot_top = X_DRIVE.foot_thickness
    recess = X_DRIVE.foot_head_recess if side is Side.RIGHT else 0  # motor mount: counterbored
    for bolt in get_handles(bracket, "block_bolts_rear"):
        # the endstop mount's foot clamps the rear row; the motor mount's the front row
        rear_row = bolt[1][3] > Y_AXIS.scs_pitch / 2
        clamped = rear_row if side is Side.LEFT else not rear_row
        items.append(
            SocketHeadScrew(5, 25 if clamped else 20)
            .solid()
            .align(shift_handle(bolt, [0, 0, foot_top - recess if clamped else 0]))
        )
    items += x_drive_local(side)
    items += [SocketHeadScrew(5, 20).solid().align(bolt) for bolt in get_handles(bracket, "beam_bolts")]
    for mount in get_handles(bracket, "belt_clamps"):
        clamp = belt_clamp()
        items.append(clamp.align(mount, get_handle(clamp, "mount")).color("Gold"))
        items.append(
            cube([GT2_SPEC.width, CLAMP.length, GT2_SPEC.thickness])
            .translate([-GT2_SPEC.width / 2, 0, -GT2_SPEC.thickness])
            .align(mount)
            .color("#111")
        )
    items.append(SocketHeadScrew(3, BRACKET.trigger_screw_length).solid().align(get_handle(bracket, "trigger_screw")))
    if side is Side.RIGHT:
        items.append(loom_anchor_installed().color("DarkOrange"))
        items += [
            SocketHeadScrew(3, LOOM.anchor_screw_length).solid().align(shift_handle(h, [0, 0, LOOM.anchor_height]))
            for h in get_handles(bracket, "loom_anchor")
        ]
    return items


def gantry_assembly(gantry_y: float) -> list[Solid]:
    """The whole gantry with its center (midway between the blocks) at machine y = ``gantry_y``."""
    left_x, right_x = Y_AXIS.shaft_x
    belt_return = (
        cube([Y_AXIS.shaft_spacing - X_DRIVE.idler_x - X_DRIVE.motor_x, GT2_SPEC.width, GT2_SPEC.thickness])
        .translate(
            [
                left_x + X_DRIVE.idler_x,
                gantry_y + X_BELT.y - GT2_SPEC.width / 2,
                X_BELT.pulley_axis_z + PULLEY_SPEC.pitch_dia / 2 - GT2_SPEC.pitch_line_from_back,
            ]
        )
        .color("#111")
    )  # X belt upper (return) run, idler to pulley
    return [
        translate(gantry_end_local(Side.LEFT), [left_x, gantry_y, Y_AXIS.scs_top_z]),
        translate(mirror(gantry_end_local(Side.RIGHT), [1, 0, 0]), [right_x, gantry_y, Y_AXIS.scs_top_z]),
        belt_return,
        VSlot(BEAM.length, BEAM.size)
        .solid()
        .translate([left_x + BEAM.end_offset, gantry_y - BEAM.depth / 2, BEAM.bottom_z]),
    ]


def gantry_fit_check() -> list[Solid]:
    """The gantry at mid-board on 400 mm stubs of the Y shafts."""
    mid_y = FRAME.board_size[1] / 2
    shafts = [y_shaft(400).translate([x, mid_y - 200, Y_AXIS.shaft_z]) for x in Y_AXIS.shaft_x]
    return [*gantry_assembly(mid_y), *shafts]
