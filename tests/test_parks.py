import cantera as c
import pytest

from city import qa
from city.grid import GROUND_Y, MC_VERSION
from city.urban import parks, streets
from city.urban.plan import split_block

Y = GROUND_Y + 1


def _park(seed):
    w = c.World(version=MC_VERSION)
    streets.paint_ground(w, 0, 0, blocks=1)
    lot, = split_block(0, 0, "park", seed)
    parks.build(w, lot, seed)
    return w, lot


@pytest.mark.parametrize("seed", range(6))
def test_parks_are_clean_reachable_and_lively(seed):
    w, lot = _park(seed)
    report = w.check(gameplay=True)
    assert report.ok, report
    assert w.count("water") > 0
    assert w.count("sea_lantern") >= 2
    assert any(w.count(n) for n in ("poppy", "dandelion", "azure_bluet", "allium", "red_tulip", "rose_bush", "lilac", "peony"))
    assert w.count("oak_slab") + w.count("spruce_slab") > 0
    cx, cz = parks.park_center(lot)
    region = ((lot.x0-1, GROUND_Y, lot.z0-1), (lot.x0+lot.w_bays*5, GROUND_Y+8, lot.z0+lot.d_bays*5))
    assert qa.reachable(w, (lot.x0-1,Y,cz), (cx,Y,cz), region)
    assert qa.reachable(w, (cx,Y,lot.z0-1), (cx,Y,cz), region)


def test_park_seed_is_deterministic():
    a, _ = _park(17)
    b, _ = _park(17)
    assert a.fingerprint() == b.fingerprint()


def test_plaza_has_fountain_statue_and_four_minis():
    w = c.World(version=MC_VERSION)
    w.box((0,0,0),(60,GROUND_Y-1,60),"stone")
    parks.plaza(w,(30,30))
    assert w.count("water") >= 30
    assert w.count("sea_lantern") >= 5
    assert w.count("chiseled_quartz_block") == 1
    assert w.check(gameplay=True).ok
