import pytest
from harness import assert_module

from city.grid import BAY
from city.kit.base import ModuleSpec
from city.kit.interior import filler


@pytest.mark.parametrize("size", ((1, 1), (1, 3), (2, 1), (3, 2), (5, 3)))
def test_filler_fits(size):
    wb, db = size
    assert_module(lambda p: filler.build(p, wb, db, 0), ModuleSpec("filler", wb, db * BAY, 1))


def test_filler_variants_differ():
    import cantera as c
    from city.grid import MC_VERSION
    from city.palette import PALETTES

    fingerprints = set()
    for v in range(4):
        w = c.World(version=MC_VERSION)
        w.paste(filler.build(PALETTES["gris"], 2, 2, v), (0, 0, 0))
        fingerprints.add(w.fingerprint())
    assert len(fingerprints) == 4


@pytest.mark.parametrize("variant", range(4))
@pytest.mark.parametrize("mirror", ("x", "z", "xz"))
@pytest.mark.parametrize("rotate", (0, 90, 180, 270))
def test_filler_mirrored_clean(variant, mirror, rotate):
    import cantera as c
    from city.grid import MC_VERSION
    from city.palette import PALETTES

    t = filler.build(PALETTES["gris"], 2, 2, variant)
    w = c.World(version=MC_VERSION)
    w.box((-32, -1, -32), (32, -1, 32), "stone")
    w.paste(t, (0, 0, 0), mirror=mirror, rotate=rotate)
    assert w.check(gameplay=True, floating=False).ok, f"filler v{variant} mirror={mirror} rotate={rotate}"
