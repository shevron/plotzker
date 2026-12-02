"""Nuts pressed into printed parts' nut traps, for :meth:`cadder.assembly.AssemblyBuilder.fasten`."""

from cadder.assembly import AssemblyBuilder, HandleRef
from cadder.hardware import HexNut


def pressed_nuts(asm: AssemblyBuilder, traps: tuple[HandleRef, ...], name: str, size: float = 3) -> list[HandleRef]:
    """M``size`` nuts pressed into ``traps`` (``nut_trap`` handles: on the wall a nut bears on,
    the one toward the screw's head). Returns the nuts' faces toward the heads: the threads to
    fasten into."""
    faces = []
    for i, trap in enumerate(traps):
        nut = asm.add(HexNut(size), name=f"{name}_{i}" if len(traps) > 1 else name)
        nut.connect("bottom", trap)
        faces.append(nut.handle("bottom"))
    return faces
