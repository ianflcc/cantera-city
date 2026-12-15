import numpy as np

from city.grid import BAY, BLOCK, DISTRICTS, STREET, block_origin
from city.urban.plan import BLOCKS, CENTER, MIN_BAYS, USEFUL, ZONES, plan_district, split_block, zone_map

SEED = 7


def _local(lot):
    ox, oz = block_origin(*lot.block)
    return (lot.x0 - ox) // BAY, (lot.z0 - oz) // BAY


def _cells(lot):
    x, z = _local(lot)
    return {(x + i, z + j) for i in range(lot.w_bays) for j in range(lot.d_bays)}


def _all_lots():
    zones = zone_map(SEED)
    return [lot for bz in range(BLOCKS) for bx in range(BLOCKS)
            for lot in split_block(bx, bz, ZONES[zones[bz, bx]], SEED)]


def test_lots_tile_buildable():
    for zone in ZONES:
        for bx, bz in [(0, 0), (3, 5), (23, 23)]:
            cells = [c for lot in split_block(bx, bz, zone, SEED) for c in _cells(lot)]
            assert len(cells) == len(set(cells)) == USEFUL * USEFUL


def test_lot_min_size():
    assert all(l.w_bays >= MIN_BAYS and l.d_bays >= MIN_BAYS for l in _all_lots())


def test_every_lot_faces_a_street():
    for lot in _all_lots():
        x, z = _local(lot)
        edge = {"west": x == 0, "north": z == 0, "east": x + lot.w_bays == USEFUL,
                "south": z + lot.d_bays == USEFUL}
        assert edge[lot.facing], lot
        if lot.block[0] == BLOCKS - 1:  # sin calle de cierre en el borde este y sur
            assert lot.facing != "east"
        if lot.block[1] == BLOCKS - 1:
            assert lot.facing != "south"


def test_corner_tie_is_deterministic():
    # esquina cuadrada (toca oeste, norte, este y sur con igual frente): gana el orden fijo
    (lot,) = split_block(0, 0, "park", 1)
    assert lot.facing == split_block(0, 0, "park", 99)[0].facing == "south"
    # esquina de la ciudad: sin calle este ni sur, el empate es entre norte y oeste
    (lot,) = split_block(BLOCKS - 1, BLOCKS - 1, "park", 1)
    assert lot.facing == "north"
    # lotes de esquina no cuadrados: gana el frente más largo
    rect = [l for l in _all_lots() if _local(l) == (0, 0) and l.w_bays != l.d_bays
            and l.block[0] < BLOCKS - 1 and l.block[1] < BLOCKS - 1]
    assert rect
    for l in rect:
        want = "west" if l.d_bays > l.w_bays else "north"
        assert l.facing == want, l
    assert _all_lots() == _all_lots()


def test_zone_core_is_center():
    z = zone_map(SEED)
    assert z.shape == (BLOCKS, BLOCKS)
    assert ZONES[z[CENTER, CENTER]] == "core"
    assert len(np.unique(z)) >= 4  # hay variedad de zonas


def test_plan_deterministic():
    assert plan_district(2, 3, 5) == plan_district(2, 3, 5)
    assert plan_district(2, 3, 5) != plan_district(2, 3, 6)


def test_districts_independent():
    solo = plan_district(2, 3, 5)
    full = [l for dz in range(DISTRICTS) for dx in range(DISTRICTS) for l in plan_district(dx, dz, 5)]
    assert [l for l in full if 8 <= l.block[0] < 12 and 12 <= l.block[1] < 16] == solo
    assert all(BLOCK * 8 <= l.x0 < BLOCK * 12 and BLOCK * 12 <= l.z0 < BLOCK * 16 for l in solo)
    assert all(l.x0 >= BLOCK * l.block[0] + STREET for l in solo)
