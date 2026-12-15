"""Plan maestro: mapa de zonas por manzana y partición de cada manzana en lotes."""
from dataclasses import dataclass

import cantera as c
import numpy as np

from city.grid import BAY, BUILDABLE, DISTRICTS, block_origin

BLOCKS = DISTRICTS * 4  # manzanas por lado de la ciudad
PER_DISTRICT = 4
USEFUL = BUILDABLE // BAY  # 22 crujías de suelo útil por manzana
MIN_BAYS = 4
ZONES = ("core", "commercial", "res_high", "res_low", "park")
MAX_SIDE = {"core": 12, "commercial": 11, "res_high": 8, "res_low": 6, "park": USEFUL}
SPLIT_CHANCE = 0.25
# Orden de desempate cuando dos calles dan la misma longitud de frente.
FACING_ORDER = ("south", "east", "north", "west")
CENTER = BLOCKS // 2


@dataclass(frozen=True)
class LotPlan:
    x0: int
    z0: int
    w_bays: int
    d_bays: int
    facing: str
    zone: str
    block: tuple[int, int]


def zone_map(seed: int) -> np.ndarray:
    """Códigos de zona (índice en `ZONES`) por manzana, forma (24, 24) indexada [bz, bx]."""
    ax = (np.arange(BLOCKS) + 0.5) / BLOCKS * 2 - 1
    dist = np.hypot(ax[None, :], ax[:, None]) / np.sqrt(2)  # 0 centro, 1 esquina
    noise = np.asarray(c.noise.fbm((BLOCKS, BLOCKS), scale=8.0, seed=seed, octaves=3), dtype=float)
    noise = (noise - noise.mean()) / (noise.std() + 1e-9)
    v = dist + 0.12 * noise
    codes = np.select([v < 0.14, v < 0.32, v < 0.6], [0, 1, 2], default=3)
    codes = np.where((noise > 1.1) & (dist > 0.2), 4, codes)
    codes[CENTER - 1:CENTER + 1, CENTER - 1:CENTER + 1] = 0  # el centro siempre es `core`
    return codes.astype(np.uint8)


def _street_sides(bx: int, bz: int) -> frozenset[str]:
    """Lados de la manzana con calle: oeste y norte siempre; este y sur salvo en el borde de la ciudad."""
    sides = {"west", "north"}
    if bx < BLOCKS - 1:
        sides.add("east")
    if bz < BLOCKS - 1:
        sides.add("south")
    return frozenset(sides)


def _touching(x: int, z: int, w: int, d: int, streets: frozenset[str]) -> dict[str, int]:
    """Lados con calle que toca el rectángulo (en crujías de la manzana) y la longitud de frente."""
    touch = {"west": (x == 0, d), "north": (z == 0, w),
             "east": (x + w == USEFUL, d), "south": (z + d == USEFUL, w)}
    return {s: n for s, (hit, n) in touch.items() if hit and s in streets}


def _cuts(x: int, z: int, w: int, d: int, streets: frozenset[str]):
    """Cortes posibles: ambos hijos conservan acceso a una calle y miden al menos `MIN_BAYS`."""
    for i in range(MIN_BAYS, w - MIN_BAYS + 1):
        if _touching(x, z, i, d, streets) and _touching(x + i, z, w - i, d, streets):
            yield "x", i
    for i in range(MIN_BAYS, d - MIN_BAYS + 1):
        if _touching(x, z, w, i, streets) and _touching(x, z + i, w, d - i, streets):
            yield "z", i


def _facing(touch: dict[str, int]) -> str:
    """Calle con más frente; el empate se resuelve con `FACING_ORDER`, sin azar."""
    return max(FACING_ORDER, key=lambda s: (touch.get(s, -1), -FACING_ORDER.index(s)))


def split_block(bx: int, bz: int, zone: str, seed: int) -> list[LotPlan]:
    """Partición binaria con semilla del suelo útil de la manzana; lotes en coordenadas del mundo."""
    rng = np.random.default_rng([seed, bx, bz])
    streets = _street_sides(bx, bz)
    ox, oz = block_origin(bx, bz)
    out: list[LotPlan] = []
    stack = [(0, 0, USEFUL, USEFUL)]
    while stack:
        x, z, w, d = stack.pop()
        cuts = [] if zone == "park" else list(_cuts(x, z, w, d, streets))
        must = max(w, d) > MAX_SIDE[zone]
        if cuts and (must or rng.random() < SPLIT_CHANCE):
            if must:  # corta el lado largo si se puede
                long = [k for k in cuts if (k[0] == "x") == (w >= d)]
                cuts = long or cuts
            axis, i = cuts[int(rng.integers(len(cuts)))]
            if axis == "x":
                stack += [(x + i, z, w - i, d), (x, z, i, d)]
            else:
                stack += [(x, z + i, w, d - i), (x, z, w, i)]
            continue
        facing = _facing(_touching(x, z, w, d, streets))
        out.append(LotPlan(ox + x * BAY, oz + z * BAY, w, d, facing, zone, (bx, bz)))
    return out


def plan_district(dx: int, dz: int, seed: int) -> list[LotPlan]:
    zones = zone_map(seed)
    lots: list[LotPlan] = []
    for bz in range(dz * PER_DISTRICT, (dz + 1) * PER_DISTRICT):
        for bx in range(dx * PER_DISTRICT, (dx + 1) * PER_DISTRICT):
            lots += split_block(bx, bz, ZONES[zones[bz, bx]], seed)
    return lots
