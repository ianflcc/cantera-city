import pytest

from city import grammar
from city.grid import MAX_FLOORS
from city.palette import PALETTES

TYPES = ("casa", "adosada", "apartamentos", "mixto", "torre", "hotel")


def test_six_typologies():
    assert set(grammar.TYPOLOGIES) == set(TYPES)


def test_make_spec_deterministic():
    assert grammar.make_spec("core", (12, 12), 7) == grammar.make_spec("core", (12, 12), 7)
    assert grammar.make_spec("core", (12, 12), 7) != grammar.make_spec("core", (12, 12), 8)


@pytest.mark.parametrize("typology", TYPES)
def test_floors_in_range(typology):
    lo, hi = grammar.TYPOLOGIES[typology].floors
    lot = (max(grammar.TYPOLOGIES[typology].min_lot) + 4,) * 2
    seen = set()
    for seed in range(50):
        s = grammar.spec_for(typology, lot, seed)
        assert s.typology == typology
        assert lo <= s.floors <= hi and s.floors <= MAX_FLOORS
        assert s.palette in PALETTES
        seen.add(s.floors)
    assert len(seen) > 1


@pytest.mark.parametrize("typology", TYPES)
def test_footprint_fits_lot(typology):
    for lot in ((5, 5), (8, 8), (12, 9), (22, 22)):
        for seed in range(10):
            lo = grammar.TYPOLOGIES[typology].min_lot
            if lot[0] < lo[0] or lot[1] < lo[1]:
                continue
            s = grammar.spec_for(typology, lot, seed)
            assert 2 <= s.w_bays <= lot[0] - 1 and 2 <= s.d_bays <= lot[1] - 1


@pytest.mark.parametrize("lot", ((4, 4), (3, 3), (5, 4)))
def test_tiny_lot_falls_back(lot):
    s = grammar.make_spec("core", lot, 1)
    assert s.typology in ("casa", "park")
    assert grammar.make_spec("park", (12, 12), 1).typology == "park"


@pytest.mark.parametrize("zone", ("core", "commercial", "res_high", "res_low", "park"))
def test_program_length_matches_floors(zone):
    for seed in range(20):
        s = grammar.make_spec(zone, (10, 10), seed)
        assert len(s.program) == s.floors
        if s.floors:
            assert s.program[0] in ("lobby", "retail", "house", "garage")


def test_zone_rules():
    for seed in range(30):
        assert grammar.make_spec("core", (22, 22), seed).typology in ("torre", "hotel", "mixto", "apartamentos")
        assert grammar.make_spec("res_low", (8, 8), seed).typology in ("casa", "adosada")


def test_shape_and_tiers_valid():
    shapes, tiered = set(), 0
    for typology in TYPES:
        for lot in ((8, 8), (14, 14), (22, 22)):
            lo = grammar.TYPOLOGIES[typology].min_lot
            if lot[0] < lo[0] or lot[1] < lo[1]:
                continue
            for seed in range(40):
                s = grammar.spec_for(typology, lot, seed)
                assert s.shape in ("rect", "L", "U", "court")
                assert grammar.shape_fits(s.shape, s.w_bays + 1, s.d_bays + 1)
                shapes.add(s.shape)
                floors_from = [f for f, _ in s.tiers]
                assert floors_from == sorted(floors_from) and all(1 <= f < s.floors for f in floors_from)
                assert sum(b for _, b in s.tiers) <= grammar.max_inset(s.w_bays, s.d_bays)
                assert not (s.tiers and s.shape != "rect")
                tiered += bool(s.tiers)
                if typology in ("casa", "adosada") or s.floors < 2:
                    assert s.shape == "rect" and s.tiers == ()
    assert shapes == {"rect", "L", "U", "court"} and tiered > 0


def test_shape_fits_needs_room():
    assert not grammar.shape_fits("L", 6, 6) and not grammar.shape_fits("court", 5, 5)
    assert grammar.shape_fits("L", 14, 14) and grammar.shape_fits("U", 14, 14) and grammar.shape_fits("court", 14, 14)
    assert grammar.shape_fits("rect", 3, 3) and not grammar.shape_fits("O", 14, 14)
