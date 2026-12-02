"""The machine's printed parts fit the project's print bed, every one of them (``cadder plates``)."""

import pytest
from cadder.layout import pack, printed_parts

from plotzker.project import PROJECT


@pytest.mark.parametrize("name", ["carriage", "machine"])
def test_printed_parts_fit_the_bed(name):
    model = PROJECT.assemblies()[name].model()
    parts = printed_parts(model)
    layout = pack(parts, PROJECT.print_bed_mm, height=PROJECT.print_height_mm)
    assert layout.too_big == ()
    placed = [p.part for plate in layout.plates for p in plate.parts]
    assert {part: placed.count(part) for part, _ in parts} == dict(parts)
    for plate in layout.plates:
        for p in plate.parts:
            assert p.x >= 0 and p.x + p.size[0] <= PROJECT.print_bed_mm[0] + 1e-6
            assert p.y >= 0 and p.y + p.size[1] <= PROJECT.print_bed_mm[1] + 1e-6


def test_the_carriage_prints_on_a_plate_per_profile():
    layout = pack(printed_parts(PROJECT.assemblies()["carriage"].model()), PROJECT.print_bed_mm)
    plates = {plate.setup: {part.name: n for part, n in plate.counts()} for plate in layout.plates}
    assert plates == {"petg, default": {"x_carriage": 1}, "petg, fine": {"belt_clamp": 2}}
