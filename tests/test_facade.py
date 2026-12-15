import itertools

import pytest
from harness import assert_module, assert_pair

from city.grid import MC_VERSION
from city.kit import facade
from city.kit.base import ModuleSpec, start
from city.palette import PALETTES

SPEC = ModuleSpec("facade", 1, 3, 1)
NAMES = ("wall", "window", "balcony", "entrance", "corner_out", "corner_in", "parapet")
STYLES = (
    facade.FacadeStyle(),
    facade.FacadeStyle(window="wide", balconies=True, pilasters=True, bands=True),
)


def builder(name, style):
    return lambda p: getattr(facade, name)(p, style)


@pytest.mark.parametrize("style", STYLES)
@pytest.mark.parametrize("name", NAMES)
def test_facade_fits(name, style):
    assert_module(builder(name, style), SPEC)


@pytest.mark.parametrize("a,b", list(itertools.combinations(NAMES, 2)))
def test_facade_pairs(a, b):
    assert_pair(builder(a, STYLES[0]), builder(b, STYLES[1]), SPEC, SPEC)


@pytest.mark.parametrize("window", ("narrow", "wide"))
def test_window_centered(window):
    p = PALETTES["gris"]
    t = facade.window(p, facade.FacadeStyle(window=window))
    w = start()
    w.paste(t, (2, 0, 0))
    glass = [x for x in range(5) if w.get((x, 2, 0)).name == f"minecraft:{p.glass}"]
    assert glass == [1, 2, 3]
    assert w.get((0, 2, 0)).name == f"minecraft:{p.pier}"
    assert w.get((4, 2, 0)).name == f"minecraft:{p.pier}"
    assert MC_VERSION
