"""The plotter's materials (``materials.toml``) and print profiles (``profiles/*.toml``)."""

from cadder.materials import Material, MaterialLibrary, PrintProfile

LIBRARY = MaterialLibrary.beside(__file__)
DEFAULT_PROFILE = LIBRARY.default_profile


def load_material(name: str) -> Material:
    """The material called ``name`` (a table in ``materials.toml``)."""
    return LIBRARY.material(name)


def load_profile(name: str = DEFAULT_PROFILE) -> PrintProfile:
    """The print profile ``profiles/<name>.toml``."""
    return LIBRARY.profile(name)


def material_names() -> list[str]:
    """Names of all known materials."""
    return LIBRARY.material_names()


def profile_names() -> list[str]:
    """Names of all print profiles."""
    return LIBRARY.profile_names()


#: The print setup of every printed part unless it names another one (``profiles/default.toml``)
DEFAULT_PRINT = LIBRARY.profile()
#: Its material
DEFAULT_MATERIAL = LIBRARY.material(DEFAULT_PRINT.material)
#: The print setup of the parts that carry the belt pull on thin plates (``profiles/rigid.toml``):
#: more perimeters and infill, so the plates print solid
RIGID_PRINT = LIBRARY.profile("rigid")
