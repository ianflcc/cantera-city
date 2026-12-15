import cantera as c
import pytest

from city import qa
from city.grid import MC_VERSION
from city.kit.interior import decor
from city.palette import PALETTES

P = PALETTES["gris"]


def room() -> c.World:
    w = c.World(version=MC_VERSION)
    w.box((-3, -1, -3), (12, -1, 12), "stone")
    w.box((0, 0, 0), (8, 0, 8), "stone")
    return w


PIECES = {
    "rug": lambda w: decor.rug(w, 2, 2, 5, 4, "red", 1),
    "floor_lamp": lambda w: decor.floor_lamp(w, 3, 3),
    "plant0": lambda w: decor.plant(w, 3, 3, 0),
    "plant1": lambda w: decor.plant(w, 3, 3, 1),
    "plant2": lambda w: decor.plant(w, 3, 3, 2),
    "shelf_wall": lambda w: decor.shelf_wall(w, 1, 1, 5, 1),
    "sofa_n": lambda w: decor.sofa(w, 2, 5, 3, "north"),
    "sofa_e": lambda w: decor.sofa(w, 2, 2, 3, "east"),
    "table": lambda w: decor.table(w, 3, 3, 3, 2, "spruce_slab[type=bottom]"),
    "bed": lambda w: decor.bed(w, 3, 3, "south", "red"),
    "curtains": lambda w: (w.box((0, 1, 4), (8, 4, 4), "stone_bricks"), decor.curtains(w, 3, 3, "north", "red")),
    "kitchen_row": lambda w: decor.kitchen_row(w, 2, 2, ("furnace[facing=south]", "crafting_table", "barrel[facing=up]")),
}


@pytest.mark.parametrize("name", PIECES)
def test_piece_clean(name):
    w = room()
    PIECES[name](w)
    assert w.check(gameplay=True, floating=False).ok


def test_bed_has_both_halves():
    for facing, (dx, dz) in {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}.items():
        w = room()
        decor.bed(w, 4, 4, facing, "blue")
        assert "part=foot" in str(w.get((4, 1, 4)))
        assert "part=head" in str(w.get((4 + dx, 1, 4 + dz)))


def test_floor_lamp_lights():
    w = room()
    w.box((0, 1, 0), (8, 4, 0), "stone")
    decor.floor_lamp(w, 4, 4)
    assert qa.dark_cells(w, ((3, 1, 3), (5, 3, 5))) == []


def test_rug_deterministic():
    def fp(seed):
        w = room()
        decor.rug(w, 1, 1, 6, 6, "red", seed)
        return w.fingerprint()

    assert fp(1) == fp(1)
    assert fp(1) != fp(2)


def test_sofa_back_is_away_from_seat_direction():
    w = room()
    decor.sofa(w, 2, 5, 3, "north")
    assert "facing=south" in str(w.get((3, 1, 5)))
