"""Tienda de 3×2 crujías (15×10). Variantes 0..2."""
import cantera as c

from city.kit.base import ModuleSpec, finish
from city.kit.interior import put_door, shell
from city.kit.interior import decor
from city.palette import Palette

SPEC = ModuleSpec("shop", 3, 10, 1)
FAR = (13, 1, 8)


def build(p: Palette, variant: int) -> c.Template:
    v = variant % 5
    w = shell(p, SPEC, [(x, z) for x in (3, 8, 13) for z in (3, 8)])
    put_door(w, p.door, 2, 0, "south")
    w.box((5, 1, 1), (13, 2, 1), "bookshelf")  # estantes al fondo
    if v == 0:  # mostrador central
        w.box((7, 1, 5), (11, 1, 5), "quartz_slab[type=bottom]")
        w.set((9, 1, 4), "barrel[facing=up]")
    elif v == 1:  # góndolas con hueco de paso
        for x in (6, 7, 8, 10, 11, 12):
            w.set((x, 1, 4), "barrel[facing=up]")
            w.set((x, 1, 6), "barrel[facing=up]")
    elif v == 2:  # mostrador en L
        w.box((5, 1, 4), (9, 1, 4), "smooth_stone_slab[type=bottom]")
        w.box((9, 1, 5), (9, 1, 7), "smooth_stone_slab[type=bottom]")
        w.chest((12, 1, 3), [("emerald", 5)], facing="south")
    elif v == 3:  # tienda de ropa con probadores abiertos
        for x in (6, 10):
            w.box((x, 1, 4), (x, 2, 5), "barrel[facing=up]")
        w.box((5, 1, 7), (9, 1, 7), "smooth_stone_slab[type=bottom]")
        decor.rug(w, 11, 4, 13, 7, "magenta", 41)
        decor.plant(w, 5, 8, 1)
    else:  # floristería con mesa de exhibición
        decor.table(w, 7, 4, 3, 2, "oak_slab[type=bottom]")
        decor.plant(w, 7, 4, 0)
        decor.plant(w, 9, 4, 1)
        decor.plant(w, 7, 5, 2)
        decor.rug(w, 10, 5, 12, 7, "green", 42)
        w.set((5, 3, 1), "lectern[facing=south]")
    w.set((14, 1, 8), "lectern[facing=west]")
    w.connect()
    return finish(w, SPEC)
