"""Suite de hotel de 2×1 crujías (10×5). Variantes 0..2."""
import cantera as c

from city.kit.base import ModuleSpec, finish
from city.kit.interior import put_door, shell
from city.kit.interior import decor
from city.palette import Palette

SPEC = ModuleSpec("suite", 2, 5, 1)
FAR = (9, 1, 4)
COLORS = ("white", "light_blue", "purple")


def build(p: Palette, variant: int) -> c.Template:
    v = variant % 6
    col = COLORS[v % 3]
    w = shell(p, SPEC, [(5, 2), (8, 2), (3, 3)])
    put_door(w, p.door, 2, 0, "south")
    if v == 0:  # cama contra el este, escritorio
        w.set((7, 1, 2), f"{col}_bed[facing=east,part=foot]")
        w.set((8, 1, 2), f"{col}_bed[facing=east,part=head]")
        w.set((8, 1, 3), "barrel[facing=up]")
        w.box((4, 1, 4), (5, 1, 4), "spruce_slab[type=bottom]")
    elif v == 1:  # cama contra el sur
        w.set((6, 1, 3), f"{col}_bed[facing=south,part=foot]")
        w.set((6, 1, 4), f"{col}_bed[facing=south,part=head]")
        w.set((5, 1, 4), "barrel[facing=up]")
        w.box((8, 1, 1), (8, 2, 1), "bookshelf")
    elif v == 2:  # dos camas pequeñas
        for z0 in (2, 3):
            w.set((7, 1, z0), f"{col}_bed[facing=east,part=foot]")
            w.set((8, 1, z0), f"{col}_bed[facing=east,part=head]")
        w.set((6, 1, 4), "flower_pot")
    elif v == 3:  # cama con alfombra y plantas
        decor.bed(w, 6, 2, "east", "light_blue")
        w.set((8, 1, 3), "barrel[facing=up]")
        decor.rug(w, 4, 2, 5, 4, "blue", 51)
        decor.plant(w, 5, 4, 1)
    elif v == 4:  # suite con rincón de lectura
        decor.bed(w, 7, 3, "west", "purple")
        w.box((5, 1, 2), (6, 1, 2), "spruce_slab[type=bottom]")
        decor.plant(w, 5, 3, 2)
        decor.rug(w, 4, 2, 5, 3, "red", 52)
    else:  # suite luminosa con escritorio
        decor.bed(w, 7, 2, "south", "white")
        decor.table(w, 5, 3, 2, 1, "oak_slab[type=bottom]")
        decor.plant(w, 5, 4, 0)
        decor.rug(w, 6, 4, 8, 4, "yellow", 53)
    w.connect()
    return finish(w, SPEC)
