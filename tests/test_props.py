import cantera as c
import pytest

from city import qa
from city.grid import GROUND_Y, MC_VERSION
from city.urban import parks, props, streets
from city.urban.plan import split_block

Y = GROUND_Y + 1


def _name(w, x, y, z):
    return w.get((x, y, z)).name.removeprefix("minecraft:")


def _district(zone, seed=3):
    w = c.World(version=MC_VERSION)
    streets.paint_ground(w, 0, 0, blocks=1)
    return w, split_block(0, 0, zone, seed)


def test_street_furniture_is_placed_and_clean():
    w, lots = _district("res_low")
    props.place(w, lots, 0, 0, seed=3)
    assert _name(w, 2, Y + 3, 28) == "lantern"  # farola cada 20 en la acera oeste
    assert _name(w, 1, Y, 23) == "oak_log"  # árbol cada 10
    assert _name(w, 28, Y + 3, 2) == "lantern"  # y la misma regla en la calle que corre a lo largo de x
    assert _name(w, 1, Y + 6, 1) == "red_concrete"  # semáforo en la esquina
    report = w.check(gameplay=True)
    assert report.ok, report


def test_props_never_overwrite_blocks():
    w, lots = _district("res_low")
    w.box((1, Y, 23), (1, Y + 3, 23), "stone")
    props.place(w, lots, 0, 0, seed=3)
    assert _name(w, 1, Y, 23) == "stone"


def test_props_deterministic():
    a, lots = _district("res_low")
    b, _ = _district("res_low")
    props.place(a, lots, 0, 0, seed=5)
    props.place(b, lots, 0, 0, seed=5)
    assert a.fingerprint() == b.fingerprint()


def test_extra_street_furniture_templates_are_placed_cleanly():
    w, lots = _district("res_low", seed=8)
    templates = props.build_templates()
    assert {"mailbox", "bin", "planter", "bike_rack", "sign", "cone", "bollard", "cabinet", "taco"} <= set(templates)
    props.place(w, lots, 0, 0, seed=8)
    assert _name(w, 0, Y, 31) == "blue_concrete"
    assert _name(w, 17, Y, 43) == "cauldron"
    report = w.check(gameplay=True)
    assert report.ok, report


@pytest.fixture(scope="module")
def park():
    w, (lot,) = _district("park")
    parks.build(w, lot, seed=4)
    return w, lot


def test_park_check_clean(park):
    w, _ = park
    report = w.check(gameplay=True)
    assert report.ok, report  # incluye loose_fluid del estanque


def test_park_pond_holds_water(park):
    w, _ = park
    assert w.count("water") > 0


def test_park_reachable_from_sidewalk(park):
    w, lot = park
    cx, cz = parks.park_center(lot)
    region = ((lot.x0 - 1, GROUND_Y, lot.z0 - 1), (lot.x0 + lot.w_bays * 5, GROUND_Y + 8, lot.z0 + lot.d_bays * 5))
    assert qa.reachable(w, (lot.x0 - 1, Y, cz), (cx, Y, cz), region)
    assert qa.reachable(w, (cx, Y, lot.z0 - 1), (cx, Y, cz), region)


def test_park_paths_are_lit(park):
    w, lot = park
    cx, cz = parks.park_center(lot)
    x1, z1 = lot.x0 + lot.w_bays * 5 - 1, lot.z0 + lot.d_bays * 5 - 1
    dark = qa.dark_cells(w, ((lot.x0, Y, lot.z0), (x1, Y + 4, z1)))  # la región incluye las farolas
    assert [p for p in dark if abs(p[2] - cz) <= 1 or abs(p[0] - cx) <= 1] == []


def test_plaza_clean_and_has_fountain():
    w = c.World(version=MC_VERSION)
    w.box((0, 0, 0), (60, GROUND_Y - 1, 60), "stone")
    parks.plaza(w, (30, 30))
    assert _name(w, 30, GROUND_Y, 32) == "water"
    assert _name(w, 30, Y + 3, 30) == "sea_lantern"
    report = w.check(gameplay=True)
    assert report.ok, report
