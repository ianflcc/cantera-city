import cantera as c
import pytest
from harness import assert_module

from city import qa
from city.grid import BAY, MC_VERSION
from city.kit.base import ModuleSpec
from city.kit.interior import office, shop, suite
from city.palette import PALETTES

MODULES = {"office": office, "shop": shop, "suite": suite}
CASES = [(n, v) for n in MODULES for v in range(3)]


def world(mod, variant: int, p=PALETTES["gris"]) -> c.World:
    s = mod.SPEC
    w = c.World(version=MC_VERSION)
    w.box((-3, -1, -3), (s.w_bays * BAY + 3, -1, s.depth + 3), "stone")
    w.box((-3, 0, -3), (s.w_bays * BAY + 3, 0, -1), "stone")
    w.paste(mod.build(p, variant), (s.w_bays * BAY // 2, 0, 0))
    return w


@pytest.mark.parametrize("name,variant", CASES)
def test_fits(name, variant):
    mod = MODULES[name]
    assert_module(lambda p: mod.build(p, variant), mod.SPEC)


@pytest.mark.parametrize("name,variant", CASES)
def test_walkable_to_far_end(name, variant):
    mod = MODULES[name]
    s = mod.SPEC
    box = ((0, 0, -2), (s.w_bays * BAY - 1, 5, s.depth - 1))
    assert qa.reachable(world(mod, variant), (2, 1, -1), mod.FAR, box)


@pytest.mark.parametrize("name,variant", CASES)
def test_lit(name, variant):
    mod = MODULES[name]
    s = mod.SPEC
    assert qa.dark_cells(world(mod, variant), ((1, 1, 1), (s.w_bays * BAY - 1, 4, s.depth - 1))) == []


@pytest.mark.parametrize("name", MODULES)
def test_variants_differ(name):
    mod = MODULES[name]
    assert len({world(mod, v).fingerprint() for v in range(3)}) == 3


@pytest.mark.parametrize("name,variant", CASES)
def test_check_gameplay_all_palettes(name, variant):
    mod = MODULES[name]
    for p in PALETTES.values():
        assert world(mod, variant, p).check(gameplay=True, floating=False).ok
    assert isinstance(mod.SPEC, ModuleSpec)
