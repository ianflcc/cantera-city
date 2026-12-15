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
    _fountain(w, cx + sx * 8, cz - sz * 7, 2)
    _mini_fountains(w, cx, cz)
    _garden(w, cx + sx * 13, cz + sz * 11, 5, int(rng.integers(6)))
    _gazebo(w, cx - sx * 12, cz + sz * 11)
    _picnic(w, cx - sx * 12, cz - sz * 11)
    _paths(w, cx, cz, sx, sz)
    _amenities(w, cx, cz, x0, x1, z0, z1, int(rng.integers(10000)))
    _pond_details(w, px, pz, pw, pd)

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
        varieties = ("oak_log", "birch_log", "cherry_log", "spruce_log")
        for i, p in enumerate(pts):
            wood = varieties[int(rng.integers(len(varieties)))]
            leaves = {"oak_log": LEAVES, "birch_log": "birch_leaves[persistent=true]", "cherry_log": "cherry_leaves[persistent=true]", "spruce_log": "spruce_leaves[persistent=true]"}[wood]
            _tree_at(w, tuple(map(int, p)), wood, leaves)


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
    # Fuente central escalonada y cuatro surtidores menores en las esquinas del cruce.
    for y, r in ((Y, 3), (Y + 1, 2), (Y + 2, 1)):
        _box(w, (cx-r, y, cz-r), (cx+r, y, cz+r), "stone_bricks")
        if y == Y:
            _box(w, (cx-r+1, y, cz-r+1), (cx+r-1, y, cz+r-1), "water")
    w.set((cx, Y + 3, cz), "sea_lantern")
    _mini_fountains(w, cx, cz, offset=9)
    for dx, dz in ((-10,0),(10,0),(0,-10),(0,10)):
        _bench_at(w, cx+dx, cz+dz, "spruce_slab")
    _garden(w, cx-10, cz-10, 5, 1)
    _garden(w, cx+10, cz+10, 5, 3)
    _statue(w, cx, cz-10)
    lamp = props.build_templates()["lamp"]
    corners = np.array([(cx + a * 12, Y, cz + b * 12) for a in (-1, 1) for b in (-1, 1)])
    w.paste_many(lamp, corners, mode="only_air")


LEAVES = "oak_leaves[persistent=true]"


def _fountain(w: c.World, cx: int, cz: int, radius: int = 2) -> None:
    _box(w, (cx-radius, GROUND_Y, cz-radius), (cx+radius, GROUND_Y, cz+radius), "stone_bricks")
    _box(w, (cx-radius+1, GROUND_Y, cz-radius+1), (cx+radius-1, GROUND_Y, cz+radius-1), "water")
    w.set((cx, GROUND_Y, cz), "polished_andesite")
    _box(w, (cx, Y, cz), (cx, Y+2, cz), "polished_andesite")
    w.set((cx, Y+3, cz), "sea_lantern")


def _mini_fountains(w: c.World, cx: int, cz: int, offset: int = 4) -> None:
    for dx, dz in ((-offset,-offset),(-offset,offset),(offset,-offset),(offset,offset)):
        _fountain(w, cx+dx, cz+dz, 1)


def _garden(w: c.World, cx: int, cz: int, r: int, variant: int) -> None:
    _box(w, (cx-r, GROUND_Y, cz-r), (cx+r, GROUND_Y, cz+r), "stone_bricks")
    _box(w, (cx-r+1, GROUND_Y, cz-r+1), (cx+r-1, GROUND_Y, cz+r-1), "grass_block" if variant%2 else "podzol")
    flowers = ("poppy", "dandelion", "azure_bluet", "allium", "red_tulip", "orange_tulip")
    for i in range(1, r):
        w.set((cx+i, Y, cz), flowers[(variant+i)%len(flowers)])
        w.set((cx-i, Y, cz), flowers[(variant+i+2)%len(flowers)])
    tall = ("rose_bush", "lilac", "peony")[variant%3]
    for x in (cx-1, cx+1):
        w.set((x, Y, cz+1), f"{tall}[half=lower]")
        w.set((x, Y+1, cz+1), f"{tall}[half=upper]")
    hedge = "azalea_leaves[persistent=true]" if variant%2 else LEAVES
    _box(w, (cx-r+1, Y, cz-r+1), (cx+r-1, Y+1, cz-r+1), hedge)


def _gazebo(w: c.World, cx: int, cz: int) -> None:
    for dx in (-3,3):
        for dz in (-3,3): _box(w,(cx+dx,Y,cz+dz),(cx+dx,Y+3,cz+dz),"stripped_oak_log")
    _box(w,(cx-3,Y+4,cz-3),(cx+3,Y+4,cz+3),"spruce_slab")
    _box(w,(cx-2,Y+4,cz-2),(cx+2,Y+4,cz+2),"oak_slab")
    _bench_at(w,cx,cz+1,"spruce_slab")


def _bench_at(w: c.World, x: int, z: int, block: str) -> None:
    for dx in (-1,1):
        w.set((x+dx,Y,z), "spruce_slab")
    w.set((x,Y,z), block)


def _picnic(w: c.World, cx: int, cz: int) -> None:
    _box(w,(cx-1,Y,cz),(cx+1,Y,cz),"oak_slab")
    for dx in (-2,2): _bench_at(w,cx+dx,cz,"spruce_slab")


def _paths(w: c.World, cx: int, cz: int, sx: int, sz: int) -> None:
    for i in range(1,5):
        _box(w,(cx+sx*(3+i),GROUND_Y,cz+sz*(3+i)),(cx+sx*(5+i),GROUND_Y,cz+sz*(5+i)),PATH)


def _pond_details(w: c.World, px: int, pz: int, pw: int, pd: int) -> None:
    for x,z in ((px,pz-pd//2-1),(px,pz+pd//2+1)):
        w.set((x, Y, z), "oak_planks")
    w.set((px-2,GROUND_Y,pz), "lily_pad"); w.set((px+2,GROUND_Y,pz), "lily_pad")
    for x,z in ((px-pw//2-1,pz),(px+pw//2+1,pz)):
        w.set((x,Y,z), "mossy_cobblestone")


def _amenities(w: c.World, cx: int, cz: int, x0: int, x1: int, z0: int, z1: int, seed: int) -> None:
    for dx,dz in ((-8,0),(8,0),(0,-8),(0,8)):
        x,z=cx+dx,cz+dz
        if x0+2<x<x1-2 and z0+2<z<z1-2:
            w.set((x,Y,z),"cauldron")
            w.set((x+1,Y,z),"stone_brick_wall"); w.set((x+1,Y+1,z),"lantern")
            w.set((x,Y,z+1),"iron_bars")


def _tree_at(w: c.World, p: tuple[int,int,int], wood: str, leaves: str) -> None:
    x,_,z=p
    _box(w,(x,Y,z),(x,Y+4,z),wood)
    _box(w,(x-1,Y+3,z-1),(x+1,Y+4,z+1),leaves)
    w.set((x,Y+5,z),leaves)


def _statue(w: c.World, cx: int, cz: int) -> None:
    _box(w,(cx-1,Y,cz-1),(cx+1,Y,cz+1),"polished_diorite")
    _box(w,(cx,Y+1,cz),(cx,Y+3,cz),"quartz_pillar")
    w.set((cx,Y+4,cz),"chiseled_quartz_block")
