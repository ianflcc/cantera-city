"""Techos: losa y parapeto, equipos, antena y corona. Altura total del template = 1 + salida."""
from typing import Literal

import cantera as c

from city.grid import BAY
from city.kit.base import start
from city.palette import Palette

Kind = Literal["flat", "equipment", "antenna", "crown", "garden"]
TOP = {"flat": 1, "equipment": 4, "antenna": 12, "crown": 10, "garden": 3}


def build(p: Palette, kind: Kind, w_bays: int, d_bays: int) -> c.Template:
    W, D = w_bays * BAY, d_bays * BAY
    w = start()
    w.box((0, 0, 0), (W - 1, 0, D - 1), p.roof)
    for a, b in (((0, 1, 0), (W - 1, 1, 0)), ((0, 1, D - 1), (W - 1, 1, D - 1)),
                 ((0, 1, 0), (0, 1, D - 1)), ((W - 1, 1, 0), (W - 1, 1, D - 1))):
        w.box(a, b, p.trim)  # parapeto de 1 bloque
    cx, cz = W // 2, D // 2
    if kind == "equipment":
        w.box((5, 1, 5), (6, 2, 6), "iron_block")
        w.box((5, 3, 5), (6, 3, 6), "iron_trapdoor[half=bottom,open=false]")
        w.box((W - 5, 1, D - 5), (W - 3, 3, D - 3), "iron_block")
        w.set((W - 4, 4, D - 4), "stone_brick_wall")
        w.box((cx, 1, 2), (cx, 2, 2), "stone_brick_wall")
    elif kind == "antenna":
        w.box((cx, 1, cz), (cx, 11, cz), "iron_bars")
        w.set((cx, 12, cz), "lightning_rod[facing=up]")
    elif kind == "crown":
        top, inset = 0, 2
        for h in (4, 3, 2):
            if W - 2 * inset < 2 or D - 2 * inset < 2 or top + h > 9:
                break
            w.box((inset, top + 1, inset), (W - 1 - inset, top + h, D - 1 - inset), p.trim)
            top += h
            for x in (inset, W - 1 - inset):
                for z in (inset, D - 1 - inset):
                    w.set((x, top, z), p.light)
            inset += 2
        w.box((cx, top + 1, cz), (cx, 9, cz), "iron_bars")
        w.set((cx, 10, cz), "lightning_rod[facing=up]")
    elif kind == "garden":
        # Camino central con iluminación, césped, árboles bajos y bancas.
        w.box((cx - 1, 1, 2), (cx, 1, D - 3), "stone_bricks")
        for x, z in ((3, 3), (W - 4, 3), (3, D - 4), (W - 4, D - 4)):
            if 1 < x < W - 2 and 1 < z < D - 2:
                w.box((x - 1, 1, z - 1), (x + 1, 1, z + 1), "grass_block")
                w.set((x, 1, z), "oak_log")
                w.box((x - 1, 2, z - 1), (x + 1, 3, z + 1), "oak_leaves[persistent=true]")
        for z in range(4, D - 3, 6):
            w.set((cx - 1, 1, z), p.light)
        for x in (max(2, cx - 5), min(W - 3, cx + 5)):
            z = cz
            if 1 < z < D - 2:
                w.box((x - 1, 1, z), (x + 1, 1, z), "spruce_stairs[facing=south]")
    xs, zs = sorted({1, W - 2, *range(2, W - 1, 6)}), sorted({1, D - 2, *range(2, D - 1, 6)})
    for x in xs:  # luces embebidas, solo donde el aire de arriba queda libre
        for z in zs:
            if w.get((x, 1, z)).name == "minecraft:air":
                w.set((x, 0, z), p.light)
    w.connect()
    box = ((0, 0, 0), (W - 1, TOP[kind], D - 1))
    return w.copy(box, anchor=(W // 2, 0, 0))
