import cantera as c
import pytest
from harness import dark_in_footprint

from city import assemble, grammar, qa
from city.grid import BAY, FLOOR, GROUND_Y, MC_VERSION, floor_y
from city.kit import ground, roof

LOTS = {"casa": (5, 5), "adosada": (6, 5), "apartamentos": (7, 7), "mixto": (7, 6), "torre": (9, 9), "hotel": (8, 8)}
CASES = [(t, s) for t in LOTS for s in range(5)]
FACINGS = ("south", "west", "north", "east")


def built(typology, seed, facing="south"):
    spec = grammar.spec_for(typology, LOTS[typology], seed)
    w = assemble.ground_world(spec, facing)
    box = assemble.assemble(w, spec, (assemble.MARGIN, assemble.MARGIN), facing)
    return spec, w, box


@pytest.mark.parametrize("typology,seed", CASES)
def test_check_clean(typology, seed):
    spec, w, box = built(typology, seed)
    report = w.check(box, gameplay=True)
    assert report.ok, f"{spec}\n{report}"


@pytest.mark.parametrize("typology,seed", CASES)
def test_box_dimensions(typology, seed):
    spec, w, box = built(typology, seed)
    top = floor_y(spec.floors) + roof.TOP[spec.crown]
    assert tuple(box.size) == ((spec.w_bays + 1) * BAY, top - GROUND_Y + 1, (spec.d_bays + 1) * BAY)
    assert tuple(box.min)[1] == GROUND_Y


@pytest.mark.parametrize("typology,seed", CASES)
def test_walk_from_street_to_top(typology, seed):
    spec, w, box = built(typology, seed)
    bx, bz = ground.core_bays(spec.w_bays, spec.d_bays)
    f = assemble.frame(spec, (assemble.MARGIN, assemble.MARGIN), "south")
    ex = ground.entrance_x(spec.w_bays)
    sx, sz = f(ex, spec.d_bays * BAY + 2)
    cx, cz = f(bx * BAY + 2, bz * BAY + 2)
    gnd = ((box.min[0], GROUND_Y, box.min[2]), (box.max[0], GROUND_Y + FLOOR, box.max[2]))
    assert qa.reachable(w, (sx, GROUND_Y + 1, sz), (cx, GROUND_Y + 1, cz), gnd)
    tx, tz = f(bx * BAY + 3, bz * BAY + 3)
    top = floor_y(spec.floors - 1) + 1
    xs = sorted((f(bx * BAY - 1, bz * BAY - 1)[0], f(bx * BAY + 10, bz * BAY + 10)[0]))
    zs = sorted((f(bx * BAY - 1, bz * BAY - 1)[1], f(bx * BAY + 10, bz * BAY + 10)[1]))
    col = ((xs[0], GROUND_Y, zs[0]), (xs[1], top + FLOOR, zs[1]))
    assert qa.reachable(w, (cx, GROUND_Y + 1, cz), (tx, top, tz), col)


@pytest.mark.parametrize("typology,seed", [(t, 0) for t in LOTS])
def test_no_dark_cells(typology, seed):
    spec, w, box = built(typology, seed)
    assert dark_in_footprint(spec, w, box) == []


@pytest.mark.parametrize("typology", ("casa", "apartamentos"))
@pytest.mark.parametrize("facing", FACINGS)
def test_orientations(typology, facing):
    spec, w, box = built(typology, 1, facing)
    lx, lz = (spec.w_bays + 1) * BAY, (spec.d_bays + 1) * BAY
    want = (lx, lz) if facing in ("south", "north") else (lz, lx)
    assert (box.size[0], box.size[2]) == want
    assert w.check(box, gameplay=True).ok
    # la puerta de entrada está en la cara que mira a `facing`
    f = assemble.frame(spec, (assemble.MARGIN, assemble.MARGIN), facing)
    dx, dz = f(ground.entrance_x(spec.w_bays), spec.d_bays * BAY)
    assert "door" in w.get((dx, GROUND_Y + 1, dz)).name


@pytest.mark.parametrize("typology", LOTS)
def test_deterministic(typology):
    a = built(typology, 2)[1].fingerprint()
    b = built(typology, 2)[1].fingerprint()
    assert a == b
    assert c.World(version=MC_VERSION).fingerprint() != a


def test_floor_slab_complete():
    spec, w, box = built("apartamentos", 0)
    f = assemble.frame(spec, (assemble.MARGIN, assemble.MARGIN), "south")
    (x0, z0), (x1, z1) = f(0, 0), f(spec.w_bays * BAY - 1, spec.d_bays * BAY - 1)
    for k in range(spec.floors):
        region = ((min(x0, x1), floor_y(k), min(z0, z1)), (max(x0, x1), floor_y(k), max(z0, z1)))
        opening = 5 if k >= 1 else 0  # hueco de la escalera que llega desde abajo
        assert w.count(region=region) == (abs(x1 - x0) + 1) * (abs(z1 - z0) + 1) - opening, k


NVARIANTS = {"apartment": 8, "office": 6, "shop": 5, "suite": 6}


def test_module_variant_counts_match():
    for key, (kind, _, nvar) in assemble.MODULES.items():
        if kind in NVARIANTS:
            assert nvar == NVARIANTS[kind], key


def test_buildings_use_new_variants(monkeypatch):
    seen, orig = set(), assemble._room

    def spy(kind, p, variant, wb, db):
        if kind == "apartment":
            seen.add(variant)
        return orig(kind, p, variant, wb, db)

    monkeypatch.setattr(assemble, "_room", spy)
    for typology in ("apartamentos", "mixto"):
        for seed in range(30):
            spec = grammar.spec_for(typology, LOTS[typology], seed)
            assert assemble.build_one(spec).fingerprint() == assemble.build_one(spec).fingerprint()
    assert len(seen) >= 5
