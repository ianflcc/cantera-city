from dataclasses import replace
from itertools import permutations

import cantera as c
import numpy as np
import pytest
from harness import dark_in_footprint

from city import assemble, grammar, qa
from city.grid import BAY, FLOOR, GROUND_Y, MAX_FLOORS, floor_y
from city.kit import ground, roof

LOT = (14, 14)
SHAPES = ("L", "U", "court")
TYPOLOGIES = ("apartamentos", "mixto", "torre", "hotel")
LIMIT_Y = 319  # cota máxima del mundo (altura 320 con y_offset=-64)


def build(spec, facing="south"):
    w = assemble.ground_world(spec, facing)
    box = assemble.assemble(w, spec, (assemble.MARGIN, assemble.MARGIN), facing)
    return w, box


def shaped(typology, seed, shape, floors=None):
    spec = grammar.spec_for(typology, LOT, seed)
    if floors is not None:
        spec = replace(spec, floors=floors, program=(spec.base,) + (spec.program[-1],) * (floors - 1))
    return replace(spec, shape=shape)


def assert_walkable(spec, w, box):
    bx, bz = ground.core_bays(spec.w_bays, spec.d_bays)
    f = assemble.frame(spec, (assemble.MARGIN, assemble.MARGIN), "south")
    sx, sz = f(ground.entrance_x(spec.w_bays), spec.d_bays * BAY + 2)
    cx, cz = f(bx * BAY + 2, bz * BAY + 2)
    gnd = ((box.min[0], GROUND_Y, box.min[2]), (box.max[0], GROUND_Y + FLOOR, box.max[2]))
    assert qa.reachable(w, (sx, GROUND_Y + 1, sz), (cx, GROUND_Y + 1, cz), gnd)
    tx, tz = f(bx * BAY + 3, bz * BAY + 3)
    top = floor_y(spec.floors - 1) + 1
    xs = sorted((f(bx * BAY - 1, bz * BAY - 1)[0], f(bx * BAY + 10, bz * BAY + 10)[0]))
    zs = sorted((f(bx * BAY - 1, bz * BAY - 1)[1], f(bx * BAY + 10, bz * BAY + 10)[1]))
    col = ((xs[0], GROUND_Y, zs[0]), (xs[1], top + FLOOR, zs[1]))
    assert qa.reachable(w, (cx, GROUND_Y + 1, cz), (tx, top, tz), col)


def assert_lit(spec, w, box):
    assert dark_in_footprint(spec, w, box) == []


@pytest.mark.parametrize("shape", SHAPES)
@pytest.mark.parametrize("typology", TYPOLOGIES)
@pytest.mark.parametrize("seed", (0, 1))
def test_shapes_clean(typology, seed, shape):
    spec = shaped(typology, seed, shape, floors=min(grammar.spec_for(typology, LOT, seed).floors, 14))
    assert grammar.shape_fits(shape, spec.w_bays + 1, spec.d_bays + 1)
    w, box = build(spec)
    assert w.check(box, gameplay=True).ok, f"{spec}\n{w.check(box, gameplay=True)}"
    assert_walkable(spec, w, box)
    assert_lit(spec, w, box)


@pytest.mark.parametrize("shape", SHAPES)
def test_shape_cuts_footprint(shape):
    spec = shaped("apartamentos", 0, shape, floors=6)
    m0, m1 = assemble.footprint(spec, 0), assemble.footprint(spec, 1)
    bx, bz = ground.core_bays(spec.w_bays, spec.d_bays)
    assert (m0 == m1).all() and 0 < m0.sum() < spec.w_bays * spec.d_bays
    assert m0[bx:bx + 2, :].all()  # el pasillo del núcleo atraviesa todos los pisos
    assert assemble.footprint(replace(spec, shape="rect"), 1).all()
    rect = build(replace(spec, shape="rect"))[0]
    cut, box = build(spec)
    assert cut.count(region=box) < rect.count(region=box)


@pytest.mark.parametrize("facing", ("south", "west", "north", "east"))
def test_shape_orientations(facing):
    spec = shaped("apartamentos", 1, "court", floors=5)
    w, box = build(spec, facing)
    assert w.check(box, gameplay=True).ok


def tower(floors, tiers, typology="torre", seed=0, lot=(12, 12)):
    spec = grammar.spec_for(typology, lot, seed)
    return replace(spec, floors=floors, program=(spec.base,) + ("office",) * (floors - 1), tiers=tiers, shape="rect")


def test_tiers_clean():
    spec = tower(30, ((10, 1), (20, 1)))
    w, box = build(spec)
    assert w.check(box, gameplay=True).ok, w.check(box, gameplay=True)
    assert_walkable(spec, w, box)
    assert_lit(spec, w, box)
    a, b, d = (assemble.footprint(spec, k) for k in (9, 10, 20))
    assert a.all() and b.sum() < a.sum() and d.sum() < b.sum()
    assert (b <= a).all() and (d <= b).all()  # cada retranqueo está contenido en el de abajo
    assert not assemble.footprint(spec, 29)[0].any()  # las filas exteriores se retiraron


def test_tiers_and_shape_together():
    spec = replace(shaped("torre", 2, "L", floors=24), tiers=((8, 1),))
    w, box = build(spec)
    assert w.check(box, gameplay=True).ok, w.check(box, gameplay=True)


@pytest.mark.parametrize("crown", ("crown", "antenna"))
def test_max_height_in_world_limit(crown):
    spec = replace(tower(MAX_FLOORS, ((15, 1), (28, 1)), lot=(10, 10)), crown=crown)
    w, box = build(spec)
    assert box.max[1] == floor_y(MAX_FLOORS) + roof.TOP[crown] <= LIMIT_Y
    arr = w.to_array(c.Box(tuple(box.min), (box.max[0], LIMIT_Y + 20, box.max[2])))
    air = [i for i in np.unique(arr) if qa._name(int(i)) == "air"]
    ys = np.nonzero((~np.isin(arr, air)).any(axis=(0, 2)))[0]
    assert GROUND_Y + int(ys.max()) <= LIMIT_Y
    assert GROUND_Y + int(ys.max()) == box.max[1]


# --- permutación: intercambiar módulos de la misma caja -------------------------------------------

FACADES = ("wall", "window", "balcony", "entrance", "corner_out", "corner_in", "parapet")


# `entrance` solo puede sustituir en planta baja con un vestíbulo detrás (en pisos altos o en los pilares
# de esquina su puerta da a un muro): se permuta como origen, no como destino.
@pytest.mark.parametrize("a,b", [(a, b) for a, b in permutations(FACADES, 2) if b != "entrance"])
def test_permute_facades(monkeypatch, a, b):
    spec = replace(grammar.spec_for("apartamentos", (7, 7), 0), floors=4)
    spec = replace(spec, program=spec.program[:4], facade=replace(spec.facade, balconies=True))
    real, hits = assemble._facade, []

    def swapped(name, p, style):
        hits.append(name)
        return real(b if name == a else name, p, style)

    monkeypatch.setattr(assemble, "_facade", swapped)
    w, box = build(spec)
    if a in ("wall", "window", "entrance"):
        assert a in hits  # el intercambio sí se ejerce
    assert w.check(box, gameplay=True).ok, w.check(box, gameplay=True)


ROOMS = {"apartment": ("apartamentos", 4), "office": ("torre", 3), "suite": ("hotel", 3)}


@pytest.mark.parametrize("kind,a,b", [(k, a, b) for k, (_, n) in ROOMS.items() for a, b in permutations(range(n), 2)])
def test_permute_rooms(monkeypatch, kind, a, b):
    typology = ROOMS[kind][0]
    spec = grammar.spec_for(typology, (8, 8), 0)
    spec = replace(spec, floors=4, program=spec.program[:4], shape="rect", tiers=())
    real, hits = assemble._room, []

    def swapped(k, p, variant, wb, db):
        if k == kind:
            hits.append(variant)
        return real(k, p, b if (k == kind and variant == a) else variant, wb, db)

    monkeypatch.setattr(assemble, "_room", swapped)
    w, box = build(spec)
    assert hits, f"el edificio no usa {kind}"
    assert w.check(box, gameplay=True).ok, w.check(box, gameplay=True)
