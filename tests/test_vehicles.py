import cantera as c

from city.grid import BLOCK, GROUND_Y, MC_VERSION
from city.urban import props, streets, vehicles
from city.urban.plan import split_block


def _name(w, x, y, z):
    return w.get((x, y, z)).name.removeprefix("minecraft:")


def _street(seed=6):
    w = c.World(version=MC_VERSION)
    streets.paint_ground(w, 0, 0, blocks=1)
    props.place(w, split_block(0, 0, "res_low", seed), 0, 0, seed)
    return w


def test_vehicle_template_dimensions():
    assert {k: tuple(v[1]) for k, v in vehicles.TEMPLATES.items()} == {
        "sedan": (2, 3, 4), "hatchback": (2, 3, 4), "taxi": (2, 3, 4),
        "pickup": (2, 3, 6), "police": (2, 4, 4), "bus": (2, 4, 9),
    }
    assert set(vehicles.build_templates()) == set(vehicles.TEMPLATES)


def test_street_has_traffic_in_both_lanes_and_avoids_crossings():
    w = _street()
    # Carriles del tramo a lo largo de z; la mediana ocupa x=8 y 9.
    assert any(_name(w, 5, GROUND_Y + 2, z) == "blue_concrete" for z in range(20, BLOCK - 8))
    assert any(_name(w, 11, GROUND_Y + 2, z) == "green_concrete" for z in range(20, BLOCK - 8))
    for z in list(range(0, 3)) + list(range(BLOCK - 3, BLOCK)):
        assert all(_name(w, x, GROUND_Y + 1, z) not in {"black_concrete", "blue_concrete", "green_concrete", "yellow_concrete", "red_concrete", "white_concrete"} for x in range(4, 14))
    report = w.check(gameplay=True)
    assert report.ok, report


def test_props_are_deterministic_and_keep_sidewalk_clear():
    a, b = _street(8), _street(8)
    assert a.fingerprint() == b.fingerprint()
    # Árboles y farolas no quedan cubiertos por vehículos.
    assert _name(a, 1, GROUND_Y + 1, 23) == "oak_log"
    assert _name(a, 2, GROUND_Y + 4, 28) == "lantern"
    assert _name(a, 0, GROUND_Y + 1, 31) == "blue_concrete"
    assert _name(a, 2, GROUND_Y + 1, 35) == "air"
