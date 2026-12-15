"""Restaurante de 3×2 crujías (15×10), con cocina posterior y tres comedores."""
import cantera as c

from city.kit.base import ModuleSpec, finish
from city.kit.interior import put_door, shell
from city.palette import Palette

SPEC = ModuleSpec("restaurant", 3, 10, 1)
FAR = (13, 1, 8)
_LIGHTS = [(x, z) for x in (2, 7, 12) for z in (2, 5, 8)]
_KITCHEN = ("smoker[facing=south]", "barrel[facing=up]", "crafting_table", "cauldron", "smoker[facing=south]")


def build(p: Palette, variant: int) -> c.Template:
    v = variant % 3
    w = shell(p, SPEC, _LIGHTS)
    put_door(w, p.door, 2, 0, "south")
    for x, block in enumerate(_KITCHEN, start=5):
        w.set((x, 1, 1), block)
    if v == 0:  # mesas de cuatro
        for x, z in ((6, 4), (10, 4), (6, 7), (10, 7)):
            w.box((x, 2, z), (x + 1, 2, z), "oak_slab[type=top]")
            w.set((x, 1, z), "oak_fence")
            for cx in (x - 1, x + 2):
                w.set((cx, 1, z), "oak_stairs[facing=west]")
    elif v == 1:  # barra y taburetes
        w.box((6, 2, 4), (12, 2, 4), "dark_oak_slab[type=top]")
        for x in (6, 8, 10, 12):
            w.set((x, 1, 4), "oak_fence")
            w.set((x, 1, 5), "oak_stairs[facing=south]")
        w.set((13, 1, 6), "lectern[facing=west]")
    else:  # comedor largo con bancas
        w.box((5, 2, 5), (12, 2, 6), "spruce_slab[type=top]")
        for x in range(5, 13):
            if x % 2 == 1:
                w.set((x, 1, 5), "oak_fence")
                w.set((x, 1, 6), "oak_fence")
        for x in (6, 8, 10, 12):
            w.set((x, 1, 4), "spruce_stairs[facing=north]")
            w.set((x, 1, 7), "spruce_stairs[facing=south]")
    w.connect()
    return finish(w, SPEC)
