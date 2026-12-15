import pytest

from city.grid import BAY
from city.kit import roof
from city.kit.base import start
from city.palette import PALETTES

MAXH = {"flat": 1, "equipment": 4, "antenna": 12, "crown": 10, "garden": 3}
KINDS = tuple(MAXH)


@pytest.mark.parametrize("kind", KINDS)
def test_roof_fits(kind):
    t = roof.build(PALETTES["gris"], kind, 3, 3)
    assert tuple(t.size)[0] == 3 * BAY and tuple(t.size)[2] == 3 * BAY
    assert tuple(t.anchor) == (3 * BAY // 2, 0, 0)


@pytest.mark.parametrize("kind", KINDS)
def test_roof_heights(kind):
    t = roof.build(PALETTES["gris"], kind, 3, 3)
    assert tuple(t.size)[1] == MAXH[kind] + 1
    w = start()
    w.box((-1, -1, -1), (20, -1, 20), "stone")
    w.paste(t, (7, 0, 0))
    assert w.check(gameplay=True, floating=False).ok
    assert w.highest(7, 7) is not None
    top = w.stats().bounds.max[1]
    assert top == MAXH[kind]


def test_roof_sizes():
    for kind in KINDS:
        for wb, db in ((2, 2), (6, 4)):
            t = roof.build(PALETTES["arena"], kind, wb, db)
            assert tuple(t.size)[0] == wb * BAY and tuple(t.size)[2] == db * BAY


def test_garden_roof_clean_and_lit():
    t = roof.build(PALETTES["gris"], "garden", 6, 6)
    w = start()
    w.box((-1, -1, -1), (31, -1, 31), "stone")
    w.paste(t, (0, 0, 0))
    assert w.check(gameplay=True, floating=False).ok
    from city import qa
    assert qa.dark_cells(w, ((1, 1, 1), (28, 4, 28))) == []
    assert roof.TOP["garden"] <= roof.TOP["flat"] + 2


def test_garden_roof_height_in_limit():
    from city.grid import FLOOR, GROUND_Y
    assert GROUND_Y + 40 * FLOOR + roof.TOP["garden"] <= 319
