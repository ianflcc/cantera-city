"""Oficina abierta de 3×3 crujías (15×15). Variantes 0..2."""
import cantera as c

from city.kit.base import ModuleSpec, finish
from city.kit.interior import put_door, shell
from city.palette import Palette

SPEC = ModuleSpec("office", 3, 15, 1)
FAR = (13, 1, 13)  # celda de pie al fondo (para pruebas)


def build(p: Palette, variant: int) -> c.Template:
    v = variant % 3
    w = shell(p, SPEC, [(x, z) for x in (3, 8, 13) for z in (3, 8, 13)])
    put_door(w, p.door, 2, 0, "south")
    if v == 0:  # filas de escritorios
        for z in (4, 8, 12):
            for x0 in (5, 10):
                w.box((x0, 1, z), (x0 + 2, 1, z), "spruce_slab[type=bottom]")
                w.set((x0 + 1, 1, z + 1), "birch_stairs[facing=north]")
        w.set((14, 1, 1), "flower_pot")
    elif v == 1:  # islas de 2×2
        for x0, z0 in ((5, 4), (10, 4), (5, 10), (10, 10)):
            w.box((x0, 1, z0), (x0 + 1, 1, z0 + 1), "quartz_slab[type=bottom]")
            w.set((x0 - 1, 1, z0), "birch_stairs[facing=east]")
            w.set((x0 + 2, 1, z0 + 1), "birch_stairs[facing=west]")
        w.box((5, 1, 1), (13, 2, 1), "bookshelf")
    else:  # sala de juntas
        w.box((4, 1, 6), (11, 1, 8), "dark_oak_slab[type=bottom]")
        for x in range(4, 12):
            w.set((x, 1, 5), "birch_stairs[facing=south]")
            w.set((x, 1, 9), "birch_stairs[facing=north]")
        w.box((5, 1, 1), (13, 2, 1), "bookshelf")
        w.box((14, 1, 4), (14, 2, 12), "bookshelf")
    w.connect()
    return finish(w, SPEC)
