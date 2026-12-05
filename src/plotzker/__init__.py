"""Parametric CAD for the DIY pen plotter, written for PythonSCAD.

Layout:
    hardware     vendor-part dimensions and simple models (docs/hardware.md)
    params       shared design parameters, derived values, design checks
    parts        printable parts, one module each, in print orientation
    assemblies   fit-check assemblies (parts + hardware)
    layout       the baseboard's drilling template

The command line is cadder's: ``cadder COMMAND`` (``[tool.cadder]`` in ``pyproject.toml``).
"""

__version__ = "0.1.0"
