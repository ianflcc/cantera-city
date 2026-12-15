import cantera as c
import pytest
from harness import assert_module, assert_pair

from city.grid import MC_VERSION
from city.kit.base import ModuleSpec, finish, start

TOY = ModuleSpec("toy", 1, 3, 1)


def toy_wall(p):
    w = start()
    w.box((0, 0, 0), (4, 4, 0), p.wall)
    return finish(w, TOY)


def toy_wrong_size(p):
    w = start()
    w.box((0, 0, 0), (4, 4, 0), p.wall)
    return w.copy(((0, 0, 0), (4, 4, 1)), anchor=(2, 0, 0))


def test_toy_passes():
    assert_module(toy_wall, TOY)
    assert_pair(toy_wall, toy_wall, TOY, TOY)


def test_wrong_size_fails():
    with pytest.raises(AssertionError):
        assert_module(toy_wrong_size, TOY)


def test_finish_size_and_anchor():
    t = toy_wall(__import__("city.palette", fromlist=["x"]).PALETTES["gris"])
    assert tuple(t.size) == (5, 5, 3)
    assert tuple(t.anchor) == (2, 0, 0)
    assert isinstance(start(), c.World)
    assert MC_VERSION
