"""Parques y plazas: caminos, árboles dispersos, bancas, estanque contenido, juegos y fuente."""
import cantera as c
import numpy as np

from city.grid import BAY, GROUND_Y
from city.urban import props
from city.urban.plan import LotPlan

PATH = "stone_bricks"
PATH_HALF = 1  # camino de 3 bloques
LAMP_EVERY = 8  # a 8 de otra farola y 6 de lado, toda celda del camino queda con luz >= 4
POND_SIZE = (10, 7)
TREE_SPACING = 7
Y = GROUND_Y + 1  # primera capa sobre el suelo


def _box(w: c.World, a: tuple[int, int, int], b: tuple[int, int, int], block: str) -> None:
    w.box(a, b, block)


def park_center(lot: LotPlan) -> tuple[int, int]:
    """Centro (x, z) del parque: por ahí pasan los dos caminos cruzados."""
    return lot.x0 + lot.w_bays * BAY // 2, lot.z0 + lot.d_bays * BAY // 2


def build(w: c.World, lot: LotPlan, seed: int) -> None:
    rng = np.random.default_rng([seed, lot.x0, lot.z0])
    x0, z0 = lot.x0, lot.z0
    x1, z1 = x0 + lot.w_bays * BAY - 1, z0 + lot.d_bays * BAY - 1
    cx, cz = park_center(lot)
    tpl = props.build_templates()

    _box(w, (x0, GROUND_Y, cz - PATH_HALF), (x1, GROUND_Y, cz + PATH_HALF), PATH)
    _box(w, (cx - PATH_HALF, GROUND_Y, z0), (cx + PATH_HALF, GROUND_Y, z1), PATH)

    # estanque en un cuadrante y juegos en el opuesto
    sx, sz = (1, -1)[int(rng.integers(2))], (1, -1)[int(rng.integers(2))]
    pw, pd = POND_SIZE
    px = cx + sx * (4 + pw // 2 + 2)
    pz = cz + sz * (4 + pd // 2 + 2)
    pond = ((px - pw // 2, pz - pd // 2), (px + pw // 2, pz + pd // 2))
    _box(w, (pond[0][0] - 1, GROUND_Y, pond[0][1] - 1), (pond[1][0] + 1, GROUND_Y, pond[1][1] + 1), "stone_bricks")
    _box(w, (pond[0][0], GROUND_Y, pond[0][1]), (pond[1][0], GROUND_Y, pond[1][1]), "water")
    _playground(w, cx - sx * (4 + 6), cz - sz * (4 + 6))

    lamps, benches = [], []
    reach = max(x1 - cx, cx - x0, z1 - cz, cz - z0)
    for k in sorted({*range(0, reach, LAMP_EVERY), reach - 2}):
        for s in (-1, 1):
            lamps += [(cx + s * k, Y, cz + 3), (cx + 3, Y, cz + s * k)]
    for s in (-1, 1):
        benches += [(cx + 3, Y, cz + s * 5 - 1), (cx + s * 5 - 1, Y, cz - 3)]
    inside = lambda p: x0 + 1 <= p[0] <= x1 - 1 and z0 + 1 <= p[2] <= z1 - 1
    w.paste_many(tpl["lamp"], np.array([p for p in lamps if inside(p)]), mode="only_air")
    w.paste_many(tpl["bench"], np.array([p for p in benches if inside(p)]), mode="only_air")

    # árboles dispersos fuera de caminos, estanque y juegos
    pts = np.asarray(w.scatter(TREE_SPACING, region=((x0 + 2, GROUND_Y, z0 + 2), (x1 - 2, GROUND_Y + 1, z1 - 2)), seed=seed))
    if len(pts):
        away_x, away_z = np.abs(pts[:, 0] - cx) > 5, np.abs(pts[:, 2] - cz) > 5
        in_pond = ((pts[:, 0] >= pond[0][0] - 3) & (pts[:, 0] <= pond[1][0] + 3)
                   & (pts[:, 2] >= pond[0][1] - 3) & (pts[:, 2] <= pond[1][1] + 3))
        near_play = (np.abs(pts[:, 0] - (cx - sx * 10)) < 7) & (np.abs(pts[:, 2] - (cz - sz * 10)) < 7)
        pts = pts[away_x & away_z & ~in_pond & ~near_play]
        w.paste_many(tpl["tree"], pts, rotate="random", seed=seed, mode="only_air")


def _playground(w: c.World, qx: int, qz: int) -> None:
    """Arenero con borde y un columpio de dos asientos."""
    _box(w, (qx - 2, GROUND_Y, qz - 2), (qx + 2, GROUND_Y, qz + 2), "oak_planks")
    _box(w, (qx - 1, GROUND_Y, qz - 1), (qx + 1, GROUND_Y, qz + 1), "sand")
    fx = qx + 5
    for z in (qz - 3, qz + 3):
        _box(w, (fx, Y, z), (fx, Y + 3, z), "oak_log")
    _box(w, (fx, Y + 3, qz - 3), (fx, Y + 3, qz + 3), "oak_planks")
    for z in (qz - 1, qz + 1):
        _box(w, (fx, Y + 1, z), (fx, Y + 2, z), "iron_bars")
        w.set((fx, Y, z), "oak_slab")


def plaza(w: c.World, center: tuple[int, int]) -> None:
    """Plaza de 31x31 con una fuente de agua contenida y farolas en las esquinas."""
    cx, cz = center
    h = 15
    _box(w, (cx - h, GROUND_Y, cz - h), (cx + h, GROUND_Y, cz + h), "smooth_stone")
    for k in range(-h, h + 1, 2):  # trama de adoquín
        _box(w, (cx + k, GROUND_Y, cz - h), (cx + k, GROUND_Y, cz + h), "stone_bricks")
    _box(w, (cx - 4, GROUND_Y, cz - 4), (cx + 4, GROUND_Y + 1, cz + 4), "stone_bricks")
    _box(w, (cx - 3, GROUND_Y + 1, cz - 3), (cx + 3, GROUND_Y + 1, cz + 3), "air")
    _box(w, (cx - 3, GROUND_Y, cz - 3), (cx + 3, GROUND_Y, cz + 3), "water")
    _box(w, (cx, GROUND_Y, cz), (cx, Y + 2, cz), "stone_bricks")
    w.set((cx, Y + 3, cz), "sea_lantern")
    lamp = props.build_templates()["lamp"]
    corners = np.array([(cx + a * 12, Y, cz + b * 12) for a in (-1, 1) for b in (-1, 1)])
    w.paste_many(lamp, corners, mode="only_air")
