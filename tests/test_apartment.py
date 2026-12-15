import cantera as c
import pytest
from harness import assert_module

from city import qa
from city.grid import MC_VERSION
from city.kit.base import ModuleSpec
from city.kit.interior import apartment
from city.palette import PALETTES

SPEC = ModuleSpec("apartment", 2, 10, 1)
P = PALETTES["concreto_blanco"]


def world(variant: int, p=P) -> c.World:
    w = c.World(version=MC_VERSION)
    w.box((-3, -1, -3), (14, -1, 14), "stone")
    w.box((-3, 0, -3), (14, 0, -1), "stone")  # pasillo exterior
    w.paste(apartment.build(p, variant), (5, 0, 0))
    return w


@pytest.mark.parametrize("variant", range(8))
def test_apartment_fits(variant):
    assert_module(lambda p: apartment.build(p, variant), SPEC)


def test_apartment_variants_differ():
    prints = {world(v).fingerprint() for v in range(8)}
    assert len(prints) == 8


def test_apartment_deterministic():
    assert world(2).fingerprint() == world(2).fingerprint()


@pytest.mark.parametrize("variant", range(8))
def test_apartment_walkable(variant):
    w = world(variant)
    box = ((0, 0, -2), (9, 5, 9))
    assert qa.reachable(w, (2, 1, -1), (2, 1, 3), box)  # desde el pasillo hasta la sala
    assert qa.reachable(w, (2, 1, -1), apartment.NEAR_BED, box)  # hasta la cama
    assert qa.reachable(w, (2, 1, -1), apartment.NEAR_BATH, box)  # hasta el baño


@pytest.mark.parametrize("variant", range(8))
def test_apartment_lit(variant):
    assert qa.dark_cells(world(variant), ((1, 1, 1), (9, 4, 9))) == []


@pytest.mark.parametrize("variant", range(8))
def test_apartment_check_gameplay(variant):
    for p in PALETTES.values():
        assert world(variant, p).check(gameplay=True, floating=False).ok


@pytest.mark.parametrize("variant", range(8))
@pytest.mark.parametrize("mirror", ("x", "z", "xz"))
@pytest.mark.parametrize("rotate", (0, 90, 180, 270))
def test_apartment_mirrored_clean(variant, mirror, rotate):
    for p in PALETTES.values():
        w = c.World(version=MC_VERSION)
        w.box((-20, -1, -20), (20, -1, 20), "stone")
        w.paste(apartment.build(p, variant), (0, 0, 0), mirror=mirror, rotate=rotate)
        report = w.check(gameplay=True, floating=False)
        assert report.ok, f"variant={variant}, mirror={mirror}, rotate={rotate}, palette={p.name}:\n{report}"
