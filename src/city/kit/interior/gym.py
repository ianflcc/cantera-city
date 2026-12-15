"""Gimnasio de 3×3 crujías (15×15), con pesas, cardio y yoga."""
import cantera as c

from city.kit.base import ModuleSpec, finish
from city.kit.interior import put_door, shell
from city.palette import Palette

SPEC = ModuleSpec("gym", 3, 15, 1)
FAR = (13, 1, 13)
_LIGHTS = [(x, z) for x in (2, 7, 12) for z in (2, 7, 12)]


def build(p: Palette, variant: int) -> c.Template:
    v = variant % 3
    w = shell(p, SPEC, _LIGHTS)
    put_door(w, p.door, 2, 0, "south")
    if v == 0:  # zona de pesas y bancos
        for x, z in ((5, 4), (9, 4), (5, 9), (9, 9)):
            w.set((x, 1, z), "anvil[facing=north]")
            w.set((x + 1, 1, z), "barrel[facing=up]")
            w.set((x, 1, z + 1), "dark_oak_slab[type=bottom]")
    elif v == 1:  # máquinas de cardio en filas
        for x, z in ((5, 4), (8, 4), (11, 4), (5, 9), (8, 9), (11, 9)):
            w.set((x, 1, z), "smooth_stone_slab[type=bottom]")
            w.set((x, 2, z), "iron_bars")
            w.set((x, 1, z + 1), "quartz_stairs[facing=north]")
    else:  # colchonetas y zona tranquila
        for x, z, color in ((5, 4, "blue"), (9, 4, "purple"), (5, 9, "green"), (9, 9, "red")):
            w.box((x, 1, z), (x + 2, 1, z + 1), f"{color}_carpet")
            w.set((x + 1, 1, z + 2), "flower_pot")
    w.connect()
    return finish(w, SPEC)
