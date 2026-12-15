"""Paletas de materiales por rol; los módulos del kit son función de una paleta."""
from dataclasses import dataclass

ROLES = ("wall", "pier", "trim", "glass", "slab", "roof", "floor", "light", "door")


@dataclass(frozen=True)
class Palette:
    name: str
    wall: str
    pier: str
    trim: str
    glass: str
    slab: str
    roof: str
    floor: str
    light: str
    door: str  # bloque de la puerta sin estado (ver kit.base.door)


def _p(name, wall, pier, trim, glass, slab, roof, floor, door, light="sea_lantern") -> Palette:
    return Palette(name, wall, pier, trim, glass, slab, roof, floor, light, door)


PALETTES: dict[str, Palette] = {
    p.name: p
    for p in (
        _p("concreto_blanco", "white_concrete", "smooth_quartz", "light_gray_concrete", "glass",
           "light_gray_concrete", "gray_concrete", "birch_planks", "birch_door"),
        _p("gris", "light_gray_concrete", "gray_concrete", "white_concrete", "light_gray_stained_glass",
           "gray_concrete", "black_concrete", "oak_planks", "spruce_door"),
        _p("arena", "cut_sandstone", "smooth_sandstone", "sandstone", "glass",
           "smooth_sandstone", "sandstone", "spruce_planks", "jungle_door"),
        _p("ladrillo", "bricks", "stone_bricks", "polished_andesite", "glass",
           "stone_bricks", "stone_bricks", "dark_oak_planks", "dark_oak_door"),
        _p("cuarzo_azul", "quartz_block", "smooth_quartz", "quartz_pillar", "blue_stained_glass",
           "smooth_quartz", "light_gray_concrete", "white_terracotta", "warped_door"),
        _p("terracota", "white_terracotta", "orange_terracotta", "terracotta", "glass",
           "terracotta", "brown_terracotta", "acacia_planks", "acacia_door"),
        _p("piedra_oscura", "deepslate_bricks", "polished_deepslate", "deepslate_tiles", "tinted_glass",
           "polished_blackstone", "deepslate_tiles", "spruce_planks", "crimson_door"),
        _p("madera_clara", "birch_planks", "stripped_birch_log", "stripped_oak_log", "glass",
           "stripped_birch_log", "oak_planks", "oak_planks", "oak_door"),
    )
}
