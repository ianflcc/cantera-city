import pytest
from harness import assert_module

from city.grid import BAY
from city.kit.base import ModuleSpec
from city.kit.interior import filler


@pytest.mark.parametrize("size", ((1, 1), (1, 3), (2, 1), (3, 2), (5, 3)))
def test_filler_fits(size):
    wb, db = size
    assert_module(lambda p: filler.build(p, wb, db, 0), ModuleSpec("filler", wb, db * BAY, 1))
