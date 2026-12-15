import cantera as c
import pytest
from harness import assert_module

from city import qa
from city.grid import BAY, MC_VERSION
from city.kit import facade, ground
from city.kit.base import ModuleSpec
from city.palette import PALETTES

KINDS = ("lobby", "retail", "house", "garage")
SIZES = ((4, 4), (8, 6), (12, 12))
CASES = [(k, s) for k in KINDS for s in SIZES]


def world(kind, wb, db, p=PALETTES["gris"]) -> c.World:
    """Base + fachada sur (entrada en la crujía central) + acera."""
    W, D = wb * BAY, db * BAY
    w = c.World(version=MC_VERSION)
    w.box((-3, -1, -3), (W + 3, -1, D + 6), "stone")
    w.box((-3, 0, D), (W + 3, 0, D + 6), "stone")
    w.paste(ground.base(p, kind, wb, db), (W // 2, 0, 0))
    st = facade.FacadeStyle()
    for i in range(wb):
        fn = facade.entrance if i == wb // 2 else facade.wall
        w.paste(fn(p, st), (i * BAY + 2, 0, D), mode="ignore_air")
    return w


@pytest.mark.parametrize("kind,size", CASES)
def test_fits(kind, size):
    wb, db = size
    assert_module(lambda p: ground.base(p, kind, wb, db), ModuleSpec(kind, wb, db * BAY, 1))


@pytest.mark.parametrize("kind,size", CASES)
def test_walk_from_sidewalk(kind, size):
    wb, db = size
    w = world(kind, wb, db)
    box = ((0, 0, 0), (wb * BAY - 1, 6, db * BAY + 4))
    start = (ground.entrance_x(wb), 1, db * BAY + 3)
    bx, bz = ground.core_bays(wb, db)
    assert qa.reachable(w, start, (bx * BAY + 2, 1, bz * BAY + 2), box)  # núcleo
    if kind in ("retail", "house", "garage", "lobby"):
        assert qa.reachable(w, start, ground.far_cell(wb, db), box)  # fondo


@pytest.mark.parametrize("kind,size", CASES)
def test_lit(kind, size):
    wb, db = size
    assert qa.dark_cells(world(kind, wb, db), ((1, 1, 1), (wb * BAY - 1, 4, db * BAY - 1))) == []


@pytest.mark.parametrize("kind,size", CASES)
def test_check_gameplay(kind, size):
    wb, db = size
    for p in PALETTES.values():
        report = world(kind, wb, db, p).check(gameplay=True, floating=False)
        assert report.ok, f"{kind} {size} {p.name}\n{report}"


def test_garage_cars_present():
    w = c.World(version=MC_VERSION)
    w.paste(ground.base(PALETTES["gris"], "garage", 8, 8), (0, 0, 0))
    blocks = [w.get((x, y, z)) for x in range(40) for y in range(4) for z in range(40)]
    blocks = [b for b in blocks if b.name == "minecraft:black_concrete"]
    assert 8 <= len(blocks) <= 24  # 2..6 coches, cuatro ruedas por coche


def test_garage_cars_walkable():
    wb, db = 8, 8
    w = world("garage", wb, db)
    bx, bz = ground.core_bays(wb, db)
    start = (ground.entrance_x(wb), 1, db * BAY + 3)
    box = ((0, 0, 0), (wb * BAY - 1, 6, db * BAY + 4))
    assert qa.reachable(w, start, (bx * BAY + 2, 1, bz * BAY + 2), box)


def test_lobby_desk_clear():
    wb, db = 8, 6
    w = world("lobby", wb, db)
    bx, bz = ground.core_bays(wb, db)
    start = (ground.entrance_x(wb), 1, db * BAY + 3)
    box = ((0, 0, 0), (wb * BAY - 1, 6, db * BAY + 4))
    assert qa.reachable(w, start, (bx * BAY + 2, 1, bz * BAY + 2), box)
