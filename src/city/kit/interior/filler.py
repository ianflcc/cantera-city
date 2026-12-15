"""Cuarto genérico amueblado de cualquier tamaño, para lo que sobra al llenar una franja."""
import cantera as c

from city.grid import BAY
from city.kit.base import ModuleSpec, finish
from city.kit.interior import put_door, shell
from city.kit.interior import decor
from city.palette import Palette


def build(p: Palette, w_bays: int, d_bays: int, variant: int = 0) -> c.Template:
    spec = ModuleSpec("filler", w_bays, d_bays * BAY, 1)
    W, D = w_bays * BAY, d_bays * BAY
    w = shell(p, spec, [(x, z) for x in range(2, W, BAY) for z in range(2, D, BAY)])
    put_door(w, p.door, 2, 0, "south")
    accents = ("barrel[facing=up]", "chest[facing=north,type=single,waterlogged=false]", "flower_pot", "bookshelf")
    w.set((W - 2, 1, D - 2), accents[variant % 4])
    if W > 5 and D > 5:
        w.chest((W - 2, 1, 1), [("bread", 2)], facing="south")
        w.set((1, 1, D - 2), "flower_pot")
    elif variant % 2:
        w.set((1, 1, D - 2), "flower_pot")
    if W > 5 and D > 5:
        colors = ("blue", "green", "red", "yellow")
        decor.rug(w, 1, 2, min(W - 2, 3), min(D - 2, 3), colors[variant % 4], 60 + variant)
    return finish(w, spec)
