"""Mobiliario urbano: cada pieza se construye una vez como plantilla y se pega con `paste_many`."""
import cantera as c
import numpy as np
from city.urban import vehicles

from city.grid import BLOCK, GROUND_Y, MC_VERSION, SIDEWALK, STREET
from city.urban.plan import LotPlan

POST = "stone_brick_wall"
LEAVES = "oak_leaves[persistent=true]"
TREE_EVERY = 8
LAMP_EVERY = 20
TREE_FIRST = STREET + 5  # los árboles caen a 5 bloques del cruce; las farolas, a medio camino entre dos
LAMP_FIRST = STREET + 10
HYDRANT_AT, BENCH_AT, STOP_AT = STREET + 20, STREET + 50, STREET + 70
# columnas dentro de la franja de calle (0..17): árbol y farola en cada acera, junto al bordillo
SIDES = {"low": {"tree": 1, "lamp": 2, "item": 1}, "high": {"tree": 16, "lamp": 15, "item": 16}}


def _template(draw, size: tuple[int, int, int], base: tuple[int, int, int]) -> c.Template:
    """`draw(w)` dibuja con el ancla en el origen y y=0 sobre el suelo; se copia la caja `size`."""
    w = c.World(version=MC_VERSION)
    draw(w)
    lo = (-base[0], 0, -base[2])
    return w.copy((lo, (lo[0] + size[0] - 1, size[1] - 1, lo[2] + size[2] - 1)), anchor=(0, 0, 0))


def _lamp(w: c.World) -> None:
    w.box((0, 0, 0), (0, 2, 0), POST)
    w.set((0, 3, 0), "lantern")


def _tree(w: c.World) -> None:
    w.box((-1, 3, -1), (1, 4, 1), LEAVES)
    w.box((0, 5, 0), (0, 5, 0), LEAVES)
    w.box((0, 0, 0), (0, 4, 0), "oak_log")


def _birch_tree(w):
    w.box((-1, 3, -1), (1, 4, 1), "birch_leaves[persistent=true]")
    w.set((0, 5, 0), "birch_leaves[persistent=true]")
    w.box((0, 0, 0), (0, 4, 0), "birch_log")


def _cherry_tree(w):
    w.box((-1, 3, -1), (1, 4, 1), "cherry_leaves[persistent=true]")
    w.set((0, 5, 0), "cherry_leaves[persistent=true]")
    w.box((0, 0, 0), (0, 4, 0), "cherry_log")


def _light(w: c.World) -> None:
    w.box((0, 0, 0), (0, 3, 0), POST)
    w.set((0, 4, 0), "green_concrete")
    w.set((0, 5, 0), "yellow_concrete")
    w.set((0, 6, 0), "red_concrete")


def _hydrant(w: c.World) -> None:
    w.box((0, 0, 0), (0, 1, 0), "red_concrete")


def _bench(w: c.World) -> None:  # a lo largo de z
    w.box((0, 0, 0), (0, 0, 2), "spruce_slab")


def _stop(w: c.World) -> None:  # parada de autobús de 5 bloques a lo largo de z con techo y banca
    for z in (0, 4):
        w.box((0, 0, z), (0, 2, z), POST)
    w.box((0, 3, 0), (0, 3, 4), "smooth_stone_slab")
    w.box((0, 0, 1), (0, 0, 3), "spruce_slab")


def _mailbox(w): w.box((0, 0, 0), (0, 1, 0), "blue_concrete")
def _bin(w): w.set((0, 0, 0), "cauldron")
def _planter(w):
    w.box((-1, 0, -1), (1, 0, 1), "flower_pot")
    w.box((0, 1, 0), (0, 2, 0), "oak_leaves")
def _bike_rack(w):
    w.box((0, 0, 0), (0, 1, 0), "iron_bars")
    w.box((0, 0, 2), (0, 1, 2), "iron_bars")
    w.box((0, 1, 0), (0, 1, 2), "iron_bars")
def _sign(w):
    w.box((0, 0, 0), (0, 2, 0), POST)
    w.set((0, 3, 0), "red_concrete")
def _cone(w):
    w.set((0, 0, 0), "orange_concrete")
    w.set((0, 1, 0), "orange_concrete")
def _bollard(w): w.set((0, 0, 0), "yellow_concrete")
def _cabinet(w):
    w.box((0, 0, 0), (0, 1, 0), "light_gray_concrete")
    w.set((0, 2, 0), "glass_pane")
def _taco(w):
    w.box((0, 0, 0), (2, 0, 2), "spruce_planks")
    w.box((0, 1, 0), (2, 1, 2), "yellow_wool")
    w.set((1, 1, 1), "red_wool")


TEMPLATES = {
    "lamp": (_lamp, (1, 4, 1), (0, 0, 0)),
    "tree": (_tree, (3, 6, 3), (1, 0, 1)),
    "birch_tree": (_birch_tree, (3, 6, 3), (1, 0, 1)),
    "cherry_tree": (_cherry_tree, (3, 6, 3), (1, 0, 1)),
    "light": (_light, (1, 7, 1), (0, 0, 0)),
    "hydrant": (_hydrant, (1, 2, 1), (0, 0, 0)),
    "bench": (_bench, (1, 1, 3), (0, 0, 0)),
    "stop": (_stop, (1, 4, 5), (0, 0, 0)),
    "mailbox": (_mailbox, (1, 2, 1), (0, 0, 0)),
    "bin": (_bin, (1, 1, 1), (0, 0, 0)),
    "planter": (_planter, (3, 3, 3), (1, 0, 1)),
    "bike_rack": (_bike_rack, (1, 2, 3), (0, 0, 0)),
    "sign": (_sign, (1, 4, 1), (0, 0, 0)),
    "cone": (_cone, (1, 2, 1), (0, 0, 0)),
    "bollard": (_bollard, (1, 1, 1), (0, 0, 0)),
    "cabinet": (_cabinet, (1, 3, 1), (0, 0, 0)),
    "taco": (_taco, (3, 2, 3), (1, 0, 1)),
}


def build_templates() -> dict[str, c.Template]:
    return {name: _template(*args) for name, args in TEMPLATES.items()}


def _street_points(axis: str, pos: int, cross: int) -> dict[str, list[tuple[int, int, int]]]:
    """Puntos del tramo de calle `axis` en `pos` entre el cruce `cross` y el siguiente.

    Los puntos se calculan para una calle a lo largo de z y se giran para la de x.
    """
    pts: dict[str, list[tuple[int, int, int]]] = {n: [] for n in ("tree", "birch_tree", "cherry_tree", "lamp", "hydrant", "bench", "stop")}

    def add(name: str, col: int, off: int) -> None:
        a, b = (pos + col, cross + off) if axis == "x" else (cross + off, pos + col)
        pts[name].append((a, GROUND_Y + 1, b))

    for side in SIDES.values():
        for i, off in enumerate(range(TREE_FIRST, BLOCK, TREE_EVERY)):
            add(("tree", "birch_tree", "cherry_tree")[i % 3], side["tree"], off)
        for off in range(LAMP_FIRST, BLOCK, LAMP_EVERY):
            add("lamp", side["lamp"], off)
    add("hydrant", SIDES["high"]["item"], HYDRANT_AT)
    add("bench", SIDES["low"]["item"], BENCH_AT)
    add("stop", SIDES["high"]["item"], STOP_AT)
    return pts


def place(w: c.World, lots: list[LotPlan], dx: int, dz: int, seed: int) -> None:
    """Pone árboles, farolas, semáforos, hidrantes, bancas y paradas en las calles de las manzanas de `lots`."""
    tpl = build_templates()
    car_tpl = vehicles.build_templates()
    rng = np.random.default_rng([seed, dx, dz])
    blocks = sorted({lot.block for lot in lots})
    groups: dict[tuple[str, int], list] = {}
    car_groups: dict[tuple[str, int], list] = {}
    for bx, bz in blocks:
        X, Z = bx * BLOCK, bz * BLOCK
        runs = (("x", X, Z, 0), ("z", Z, X, 90))  # calle a lo largo de z (oeste) y a lo largo de x (norte)
        for axis, pos, cross, rot in runs:
            for name, pts in _street_points(axis, pos, cross).items():
                if name in ("hydrant", "bench", "stop") and rng.random() < 0.4:
                    continue  # no todas las manzanas llevan todo
                groups.setdefault((name, rot), []).extend(pts)
            # Un coche por carril cada ~20 bloques; las posiciones evitan cruces y mobiliario.
            for lane, model in ((5, "sedan"), (11, "hatchback")):
                for off in range(STREET + 12, BLOCK - 8, 22):
                    jitter = int(rng.integers(-2, 3))
                    at = cross + off + jitter
                    if at < cross + STREET + 5 or at > cross + BLOCK - 5:
                        continue
                    car_groups.setdefault((model, rot), []).append((pos + lane, GROUND_Y + 1, at) if axis == "x" else (at, GROUND_Y + 1, pos + lane))
            for lane, model in ((4, "taxi"), (12, "pickup")):
                for off in (STREET + 24, STREET + 82):
                    at = cross + off
                    car_groups.setdefault((model, rot), []).append((pos + lane, GROUND_Y + 1, at) if axis == "x" else (at, GROUND_Y + 1, pos + lane))
            if (bx if axis == "x" else bz) % 4 == 0:
                lane = 5
                car_groups.setdefault(("bus", rot), []).append((pos + lane, GROUND_Y + 1, cross + STREET + 48) if axis == "x" else (cross + STREET + 48, GROUND_Y + 1, pos + lane))
            if (bx + bz) % 3 == 0:
                car_groups.setdefault(("police", rot), []).append((pos + 11, GROUND_Y + 1, cross + STREET + 101) if axis == "x" else (cross + STREET + 101, GROUND_Y + 1, pos + 11))
            # Accesorios pequeños en el borde exterior; quedan dos columnas libres de acera.
            for name, off, col in (("mailbox", 31, 0), ("bin", 43, 17), ("bike_rack", 61, 0), ("planter", 92, 17), ("sign", 106, 0), ("cabinet", 116, 17), ("taco", 75, 0), ("cone", 39, 0), ("bollard", 85, 17), ("hydrant", 99, 0), ("bench", 112, 0)):
                a, b = (pos + col, cross + off) if axis == "x" else (cross + off, pos + col)
                groups.setdefault((name, rot), []).append((a, GROUND_Y + 1, b))
            if (bx if axis == "x" else bz) % 4 == 0:
                for side_col in (3, 14):
                    a, b = (pos + side_col, cross + STREET + 42) if axis == "x" else (cross + STREET + 42, pos + side_col)
                    groups.setdefault(("lamp", rot), []).append((a, GROUND_Y + 1, b))
        corner = SIDEWALK - 1
        groups.setdefault(("light", 0), []).extend(
            (X + a, GROUND_Y + 1, Z + b) for a in (corner - 2, STREET - corner + 1) for b in (corner - 2, STREET - corner + 1))
    for (name, rot), pts in groups.items():
        w.paste_many(tpl[name], np.array(pts), rotate=rot, mode="only_air")
    for (name, rot), pts in car_groups.items():
        w.paste_many(car_tpl[name], np.array(pts), rotate=rot, mode="only_air")
