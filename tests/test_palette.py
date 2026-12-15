import cantera as c

from city.grid import MC_VERSION
from city.palette import PALETTES, ROLES, Palette


def test_eight_palettes():
    assert len(PALETTES) == 8
    assert all(isinstance(p, Palette) for p in PALETTES.values())
    assert all(k == p.name for k, p in PALETTES.items())


def test_all_roles_filled():
    for p in PALETTES.values():
        for role in ROLES:
            assert isinstance(getattr(p, role), str) and getattr(p, role)


def test_blocks_exist_in_target_version():
    for p in PALETTES.values():
        for role in ROLES:
            block = getattr(p, role)
            w = c.World(version=MC_VERSION)
            if role == "door":
                w.set((0, 0, 0), f"{block}[half=lower]")
            else:
                w.set((0, 0, 0), block)
            kinds = {i.kind for i in w.check(floating=False).issues}
            assert "too_new" not in kinds, (p.name, role, block)
