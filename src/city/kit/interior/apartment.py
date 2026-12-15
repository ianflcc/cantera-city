"""Apartamento 2×2 crujías: entrada, sala, cocina, dormitorio y baño. Variantes 0..3."""
import cantera as c

from city.kit.base import ModuleSpec, finish
from city.kit.interior import put_door, shell
from city.palette import Palette

SPEC = ModuleSpec("apartment", 2, 10, 1)
NEAR_BED = (3, 1, 8)  # celdas de pie junto a la cama y dentro del baño (para pruebas)
NEAR_BATH = (8, 1, 8)
COLORS = ("red", "blue", "green", "yellow")
KITCHEN = (("furnace[facing=south]", "crafting_table", "cauldron", "barrel[facing=up]"),
           ("crafting_table", "furnace[facing=south]", "barrel[facing=up]", "cauldron"),
           ("barrel[facing=up]", "cauldron", "furnace[facing=south]", "crafting_table"),
           ("cauldron", "barrel[facing=up]", "crafting_table", "furnace[facing=south]"))


def build(p: Palette, variant: int) -> c.Template:
    v = variant % 4
    col = COLORS[v]
    w = shell(p, SPEC, [(5, 3), (2, 8), (8, 8), (8, 3), (3, 8)])
    # puerta de entrada y particiones
    put_door(w, p.door, 2, 0, "south")
    w.box((1, 1, 6), (9, 4, 6), p.wall)
    put_door(w, p.door, 2, 6, "south")
    w.box((6, 1, 7), (6, 4, 9), p.wall)
    put_door(w, p.door, 6, 8, "east")
    # cocina contra la pared norte
    for i, blk in enumerate(KITCHEN[v]):
        w.set((5 + i, 1, 1), blk)
    # sala: alfombra con mezcla, sofá, mesa
    w.box((2, 1, 3), (5, 1, 4), c.mix({f"{col}_carpet": 5, "white_carpet": 2}, seed=v))
    w.set((3, 1, 3), "spruce_slab[type=bottom]")
    for x in range(3, 6 if v % 2 == 0 else 5):
        w.set((x, 1, 5), f"quartz_stairs[facing=north]")
    if v == 1:
        w.box((9, 1, 2), (9, 2, 4), "bookshelf")
    if v == 2:
        w.set((9, 1, 4), "flower_pot")
    if v == 3:
        w.set((9, 1, 5), "lectern[facing=west]")
    # dormitorio
    w.set((4, 1, 8), f"{col}_bed[facing=south,part=foot]")
    w.set((4, 1, 9), f"{col}_bed[facing=south,part=head]")
    w.set((5, 1, 9), "barrel[facing=up]")
    w.chest((1, 1, 9), [("bread", 3)], facing="east")
    w.set((3, 1, 9), "oak_fence")
    w.set((3, 2, 9), "lantern[hanging=false]")
    # baño
    w.set((9, 1, 9), "water_cauldron[level=3]")
    w.box((7, 1, 9), (8, 1, 9), "quartz_slab[type=bottom]")
    w.connect()
    return finish(w, SPEC)
