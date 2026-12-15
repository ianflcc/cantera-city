import cantera as c

from city import qa
from city.grid import MC_VERSION


def room(lit: bool = False, door: bool = True) -> c.World:
    w = c.World(version=MC_VERSION)
    w.box((-3, 0, -3), (12, 0, 12), "stone")
    w.box((0, 0, 0), (6, 5, 6), "stone_bricks", hollow=True)  # cuarto 7x7, interior 5x5
    w.box((1, 1, 1), (5, 4, 5), "air")
    if door:
        w.set((3, 1, 0), "oak_door[facing=south,half=lower]")
        w.set((3, 2, 0), "oak_door[facing=south,half=upper]")
    if lit:
        w.set((3, 5, 3), "stone_bricks")
        w.set((3, 4, 3), "lantern[hanging=true]")
    return w


BOX = ((-3, 0, -3), (12, 8, 12))


def test_reachable_flat():
    assert qa.reachable(room(), (3, 1, -2), (3, 1, 3), BOX)


def test_reachable_blocked():
    assert not qa.reachable(room(door=False), (3, 1, -2), (3, 1, 3), BOX)


def test_reachable_stairs():
    w = c.World(version=MC_VERSION)
    w.box((-1, 0, -1), (12, 0, 3), "stone")
    w.box((6, 5, -1), (12, 5, 3), "stone")  # piso de arriba con hueco x<6
    for i in range(5):
        w.set((1 + i, 1 + i, 1), "stone_stairs[facing=east]")
    box = ((-1, 0, -1), (12, 9, 3))
    assert qa.reachable(w, (0, 1, 1), (9, 6, 1), box)
    w2 = c.World(version=MC_VERSION)
    w2.box((-1, 0, -1), (12, 0, 3), "stone")
    w2.box((6, 5, -1), (12, 5, 3), "stone")
    assert not qa.reachable(w2, (0, 1, 1), (9, 6, 1), box)


def test_dark_cells_unlit():
    cells = qa.dark_cells(room(), ((1, 1, 1), (5, 4, 5)))
    assert len(cells) > 0


def test_dark_cells_lit():
    assert qa.dark_cells(room(lit=True), ((1, 1, 1), (5, 4, 5))) == []
