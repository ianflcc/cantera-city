"""Apartamento 2×2 crujías: ocho distribuciones compactas y amuebladas."""
import cantera as c

from city.kit.base import ModuleSpec, finish
from city.kit.interior import put_door, shell
from city.kit.interior import decor
from city.palette import Palette

SPEC = ModuleSpec("apartment", 2, 10, 1)
NEAR_BED = (3, 1, 8)
NEAR_BATH = (8, 1, 8)
COLORS = ("red", "blue", "green", "yellow", "purple", "cyan", "orange", "magenta")
KITCHENS = (
    ("furnace[facing=south]", "crafting_table", "cauldron", "barrel[facing=up]"),
    ("crafting_table", "furnace[facing=south]", "barrel[facing=up]", "cauldron"),
    ("barrel[facing=up]", "cauldron", "furnace[facing=south]", "crafting_table"),
    ("cauldron", "barrel[facing=up]", "crafting_table", "furnace[facing=south]"),
    ("smoker[facing=south]", "crafting_table", "barrel[facing=up]", "cauldron"),
    ("blast_furnace[facing=south]", "barrel[facing=up]", "crafting_table", "cauldron"),
    ("crafting_table", "smoker[facing=south]", "cauldron", "barrel[facing=up]"),
    ("barrel[facing=up]", "blast_furnace[facing=south]", "cauldron", "crafting_table"),
)
BATHS = (
    ("water_cauldron[level=3]", "quartz_slab[type=bottom]"),
    ("water_cauldron[level=2]", "smooth_stone_slab[type=bottom]"),
    ("water_cauldron[level=1]", "stone_brick_slab[type=bottom]"),
    ("cauldron", "polished_andesite_slab[type=bottom]"),
    ("water_cauldron[level=3]", "brick_slab[type=bottom]"),
    ("water_cauldron[level=2]", "quartz_slab[type=bottom]"),
    ("cauldron", "smooth_quartz_slab[type=bottom]"),
    ("water_cauldron[level=1]", "polished_andesite_slab[type=bottom]"),
)


def build(p: Palette, variant: int) -> c.Template:
    v = variant % 8
    col = COLORS[v]
    w = shell(p, SPEC, [(5, 3), (2, 8), (8, 8), (8, 3), (3, 8)])
    put_door(w, p.door, 2, 0, "south")

    # Variants 0..3 retain the divided plan; the later variants open or
    # reshape the living area while preserving the bedroom and bath access.
    if v != 4:
        w.box((1, 1, 6), (9, 4, 6), p.wall)
        put_door(w, p.door, 2, 6, "south")
    else:
        w.box((7, 1, 6), (9, 3, 6), p.wall)
    w.box((6, 1, 7), (6, 4, 9), p.wall)
    put_door(w, p.door, 6, 8, "east")

    decor.kitchen_row(w, 5, 1, KITCHENS[v])
    # Living room: rug and a short sofa leave the doorway lane open.
    decor.rug(w, 3, 3, 5, 4, col, v)
    decor.sofa(w, 3, 5, 3 if v in (2, 6) else 4, "north")
    w.set((3, 1, 3), "spruce_slab[type=bottom]")
    decor.plant(w, 1, 5, v)
    decor.floor_lamp(w, 9, 3)
    if v in (1, 5):
        decor.shelf_wall(w, 9, 2, 9, 4)
    if v == 2:
        decor.table(w, 7, 3, 2, 2, "oak_slab[type=top]")
    elif v == 6:
        decor.table(w, 7, 3, 2, 2, "spruce_slab[type=top]")
    elif v == 7:
        decor.plant(w, 9, 5, 2)

    # Two-bedroom variant adds a second bed within the sleeping zone.
    decor.bed(w, 4, 8, "south", col)
    w.set((5, 1, 9), "barrel[facing=up]")
    w.chest((1, 1, 9), [("bread", 3)], facing="east")
    if v == 5:
        decor.bed(w, 8, 7, "west", "white")
    # Variant-specific bath fixtures and tile accents.
    bath, shelf = BATHS[v]
    w.set((9, 1, 9), bath)
    w.set((8, 1, 9), shelf)
    if v in (3, 7):
        w.set((9, 1, 8), "flower_pot")
    w.connect()
    return finish(w, SPEC)
