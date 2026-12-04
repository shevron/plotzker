"""The carriage's print plates (``cadder plates``). cadder's pytest plugin checks that every
printed part fits the project's print bed."""

from cadder.layout import pack, printed_parts

from plotzker.project import PROJECT


def test_the_carriage_prints_on_a_plate_per_profile():
    layout = pack(printed_parts(PROJECT.assemblies()["carriage"].model()), PROJECT.print_bed_mm)
    plates = {plate.setup: {part.name: n for part, n in plate.counts()} for plate in layout.plates}
    assert plates == {"petg, default": {"x_carriage": 1}, "petg, fine": {"belt_clamp": 2}}
