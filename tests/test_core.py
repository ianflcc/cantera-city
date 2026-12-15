import cantera as c
import pytest
from harness import assert_module

from city import qa
from city.grid import BAY, MC_VERSION
from city.kit import core
from city.kit.base import ModuleSpec
from city.palette import PALETTES


@pytest.mark.parametrize("ground", (True, False))
def test_core_fits(ground):
    assert_module(lambda p: core.stairs_core(p, ground=ground), ModuleSpec("core", 2, 10, 1))


@pytest.mark.parametrize("n", (1, 2, 4))
def test_corridor_fits(n):
    assert_module(lambda p: core.corridor(p, n), ModuleSpec("corridor", 1, n * BAY, 1))


def test_core_climbs():
    p = PALETTES["gris"]
    w = c.World(version=MC_VERSION)
    w.box((-3, -1, -3), (14, -1, 14), "stone")
    w.paste(core.stairs_core(p, ground=True), (5, 0, 0))
    w.paste(core.stairs_core(p, ground=False), (5, 5, 0))
    box = ((0, 0, 0), (9, 9, 9))
    assert qa.reachable(w, (2, 1, 2), (3, 6, 3), box)
    assert w.check(gameplay=True, floating=False).ok


def test_core_without_upper_does_not_climb():
    p = PALETTES["gris"]
    w = c.World(version=MC_VERSION)
    w.box((-3, -1, -3), (14, -1, 14), "stone")
    w.paste(core.stairs_core(p, ground=True), (5, 0, 0))
    w.paste(core.stairs_core(p, ground=True), (5, 5, 0))  # losa maciza: no hay paso
    assert not qa.reachable(w, (2, 1, 2), (3, 6, 3), ((0, 0, 0), (9, 9, 9)))


def test_core_lit():
    p = PALETTES["gris"]
    w = c.World(version=MC_VERSION)
    w.box((-3, -1, -3), (14, -1, 14), "stone")
    w.paste(core.stairs_core(p, ground=True), (5, 0, 0))
    w.box((0, 5, 0), (9, 5, 9), "stone")
    assert qa.dark_cells(w, ((0, 1, 0), (9, 4, 9))) == []
