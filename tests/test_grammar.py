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
