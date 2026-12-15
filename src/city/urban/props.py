"""Mobiliario urbano: cada pieza se construye una vez como plantilla y se pega con `paste_many`."""
import cantera as c
import numpy as np

from city.grid import BLOCK, GROUND_Y, MC_VERSION, SIDEWALK, STREET
from city.urban.plan import LotPlan

POST = "stone_brick_wall"
LEAVES = "oak_leaves[persistent=true]"
TREE_EVERY = 10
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


TEMPLATES = {
    "lamp": (_lamp, (1, 4, 1), (0, 0, 0)),
    "tree": (_tree, (3, 6, 3), (1, 0, 1)),
    "light": (_light, (1, 7, 1), (0, 0, 0)),
    "hydrant": (_hydrant, (1, 2, 1), (0, 0, 0)),
    "bench": (_bench, (1, 1, 3), (0, 0, 0)),
    "stop": (_stop, (1, 4, 5), (0, 0, 0)),
}


def build_templates() -> dict[str, c.Template]:
    return {name: _template(*args) for name, args in TEMPLATES.items()}


def _street_points(axis: str, pos: int, cross: int) -> dict[str, list[tuple[int, int, int]]]:
    """Puntos del tramo de calle `axis` en `pos` entre el cruce `cross` y el siguiente.

    Los puntos se calculan para una calle a lo largo de z y se giran para la de x.
    """
    pts: dict[str, list[tuple[int, int, int]]] = {n: [] for n in ("tree", "lamp", "hydrant", "bench", "stop")}

    def add(name: str, col: int, off: int) -> None:
        a, b = (pos + col, cross + off) if axis == "x" else (cross + off, pos + col)
        pts[name].append((a, GROUND_Y + 1, b))

    for side in SIDES.values():
        for off in range(TREE_FIRST, BLOCK, TREE_EVERY):
            add("tree", side["tree"], off)
        for off in range(LAMP_FIRST, BLOCK, LAMP_EVERY):
            add("lamp", side["lamp"], off)
    add("hydrant", SIDES["high"]["item"], HYDRANT_AT)
    add("bench", SIDES["low"]["item"], BENCH_AT)
    add("stop", SIDES["high"]["item"], STOP_AT)
    return pts


def place(w: c.World, lots: list[LotPlan], dx: int, dz: int, seed: int) -> None:
    """Pone árboles, farolas, semáforos, hidrantes, bancas y paradas en las calles de las manzanas de `lots`."""
    tpl = build_templates()
    rng = np.random.default_rng([seed, dx, dz])
    blocks = sorted({lot.block for lot in lots})
    groups: dict[tuple[str, int], list] = {}
    for bx, bz in blocks:
        X, Z = bx * BLOCK, bz * BLOCK
        runs = (("x", X, Z, 0), ("z", Z, X, 90))  # calle a lo largo de z (oeste) y a lo largo de x (norte)
        for axis, pos, cross, rot in runs:
            for name, pts in _street_points(axis, pos, cross).items():
                if name in ("hydrant", "bench", "stop") and rng.random() < 0.4:
                    continue  # no todas las manzanas llevan todo
                groups.setdefault((name, rot), []).extend(pts)
        corner = SIDEWALK - 1
        groups.setdefault(("light", 0), []).extend(
            (X + a, GROUND_Y + 1, Z + b) for a in (corner - 2, STREET - corner + 1) for b in (corner - 2, STREET - corner + 1))
    for (name, rot), pts in groups.items():
        w.paste_many(tpl[name], np.array(pts), rotate=rot, mode="only_air")
