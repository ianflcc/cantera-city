import cantera as c
import pytest
from harness import assert_module

from city import qa
from city.grid import BAY, MC_VERSION
from city.kit.interior import gym, restaurant
from city.palette import PALETTES

PROGRAMS = {"gym": gym, "restaurant": restaurant}
CASES = [(name, variant) for name, mod in PROGRAMS.items() for variant in range(3)]


def world(mod, variant, p=PALETTES["gris"]):
    spec = mod.SPEC
    w = c.World(version=MC_VERSION)
    w.box((-3, -1, -3), (spec.w_bays * BAY + 3, -1, spec.depth + 3), "stone")
    w.box((-3, 0, -3), (spec.w_bays * BAY + 3, 0, -1), "stone")
    w.paste(mod.build(p, variant), (spec.w_bays * BAY // 2, 0, 0))
    return w


@pytest.mark.parametrize("name,variant", CASES)
def test_modules_fit(name, variant):
    mod = PROGRAMS[name]
    assert_module(lambda p: mod.build(p, variant), mod.SPEC)


@pytest.mark.parametrize("name,variant", CASES)
def test_modules_reachable_to_far(name, variant):
    mod = PROGRAMS[name]
    spec = mod.SPEC
    box = ((0, 0, -2), (spec.w_bays * BAY - 1, 5, spec.depth - 1))
    assert qa.reachable(world(mod, variant), (2, 1, -1), mod.FAR, box)


@pytest.mark.parametrize("name,variant", CASES)
def test_modules_have_no_dark_cells(name, variant):
    mod = PROGRAMS[name]
    spec = mod.SPEC
    assert qa.dark_cells(world(mod, variant), ((1, 1, 1), (spec.w_bays * BAY - 1, 4, spec.depth - 1))) == []


@pytest.mark.parametrize("name,variant", CASES)
@pytest.mark.parametrize("mirror", [None, "x", "z", "xz"])
@pytest.mark.parametrize("rotate", [0, 90, 180, 270])
def test_mirrored_clean(name, variant, mirror, rotate):
    mod = PROGRAMS[name]
    for p in PALETTES.values():
        w = c.World(version=MC_VERSION)
        w.box((-80, -1, -80), (80, -1, 80), "stone")
        w.paste(mod.build(p, variant), (0, 0, 0), mirror=mirror, rotate=rotate)
        assert w.check(gameplay=True, floating=False).ok


@pytest.mark.parametrize("name", PROGRAMS)
def test_variants_are_distinct(name):
    mod = PROGRAMS[name]
    assert len({world(mod, v).fingerprint() for v in range(3)}) == 3
