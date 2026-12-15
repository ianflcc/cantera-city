"""Comprobaciones de juego: recorrido (reachable) y luz de bloque (dark_cells)."""
import cantera as c
import numpy as np

_PASS_EXACT = {
    "air", "cave_air", "void_air", "torch", "wall_torch", "soul_torch", "soul_wall_torch", "lantern",
    "soul_lantern", "lever", "snow", "tripwire", "vine", "short_grass", "grass", "tall_grass", "fern",
    "large_fern", "poppy", "dandelion", "azure_bluet", "cornflower", "allium", "lily_of_the_valley",
    "oxeye_daisy", "candle", "rail", "powered_rail", "detector_rail", "activator_rail", "end_rod",
}
_PASS_SUFFIX = (
    "_door", "_carpet", "_sign", "_button", "_pressure_plate", "_fence_gate", "_banner", "_candle",
    "_tulip", "_head", "_skull", "_sapling", "_hanging_sign",
)
_TRANSPARENT_SUFFIX = (
    "glass", "_pane", "_fence", "_wall", "_leaves", "_trapdoor", "_stairs", "_slab", "_bars",
)
_TRANSPARENT_EXACT = {"ladder", "water", "iron_bars", "cake"}
_EMITTERS = {
    "lantern": 15, "sea_lantern": 15, "glowstone": 15, "torch": 14, "wall_torch": 14,
    "jack_o_lantern": 15, "shroomlight": 15, "end_rod": 14, "ochre_froglight": 15,
    "verdant_froglight": 15, "pearlescent_froglight": 15, "campfire": 15, "soul_lantern": 10,
    "soul_torch": 10, "redstone_lamp": 15, "candle": 3, "beacon": 15, "magma_block": 3,
}
_cache: dict[int, str] = {}


def _name(i: int) -> str:
    n = _cache.get(i)
    if n is None:
        n = str(c.block_name(i).name).split("[")[0].removeprefix("minecraft:")
        _cache[i] = n
    return n


def _table(arr: np.ndarray, fn) -> np.ndarray:
    ids = np.unique(arr)
    table = np.zeros(int(ids.max()) + 1, dtype=np.int16)
    for i in ids:
        table[i] = fn(_name(int(i)))
    return table[arr]


def _passable_name(n: str) -> bool:
    return n in _PASS_EXACT or n.endswith(_PASS_SUFFIX)


def _transparent_name(n: str) -> bool:
    return (_passable_name(n) or n in _TRANSPARENT_EXACT or n.endswith(_TRANSPARENT_SUFFIX)) and n != "tinted_glass"


def _shift(a: np.ndarray, dx: int, dy: int, dz: int) -> np.ndarray:
    """out[x+dx, y+dy, z+dz] = a[x, y, z]; lo que sale de la caja se pierde."""
    out = np.zeros_like(a)
    sl_in, sl_out = [], []
    for d, n in ((dx, a.shape[0]), (dy, a.shape[1]), (dz, a.shape[2])):
        sl_in.append(slice(max(0, -d), n - max(0, d)))
        sl_out.append(slice(max(0, d), n - max(0, -d)))
    out[tuple(sl_out)] = a[tuple(sl_in)]
    return out


def _up(a: np.ndarray, k: int) -> np.ndarray:
    """out[:, y] = a[:, y+k]  (False fuera de la caja)."""
    return _shift(a, 0, -k, 0)


def _load(region):
    """Array de la región más 1 bloque de margen (suelo, techo y vecinos) y su origen."""
    box = c.Box(*region) if isinstance(region, (tuple, list)) else region
    big = c.Box(tuple(np.array(tuple(box.min)) - (1, 1, 1)), tuple(np.array(tuple(box.max)) + (1, 2, 1)))
    return big, box


def reachable(w: c.World, start: tuple[int, int, int], goal: tuple[int, int, int], region) -> bool:
    """¿Puede caminar un jugador de `start` a `goal` (celdas donde van los pies)?"""
    box, _ = _load(region)
    arr = w.to_array(box)
    o = tuple(box.min)
    s = tuple(int(start[i]) - o[i] for i in range(3))
    g = tuple(int(goal[i]) - o[i] for i in range(3))
    P = _table(arr, lambda n: _passable_name(n)).astype(bool)
    below_solid = _shift(~P, 0, 1, 0)  # out[y] = ~P[y-1]
    S = P & _up(P, 1) & below_solid
    stairlike = _table(arr, lambda n: n.endswith("_stairs") or n.endswith("_slab")).astype(bool)
    stair_below = _shift(stairlike, 0, 1, 0)
    for name, cell in (("start", s), ("goal", g)):
        if not S[cell]:
            raise ValueError(f"{name} {cell} no es una celda de pie en la región")
    head2 = _up(P, 2)
    cols = {d: np.logical_and.reduce([_up(P, k) if k else P for k in range(d + 2)]) for d in (1, 2, 3)}
    V = np.zeros_like(S)
    V[s] = True
    F = V.copy()
    dirs = ((1, 0), (-1, 0), (0, 1), (0, -1))
    while F.any() and not V[g]:
        new = np.zeros_like(S)
        for dx, dz in dirs:
            new |= _shift(F, dx, 0, dz) & S
            new |= _shift(F & head2, dx, 1, dz) & S & stair_below
            for d in (1, 2, 3):
                new |= _shift(F, dx, -d, dz) & S & cols[d]
        F = new & ~V
        V |= F
    return bool(V[g])


def _light(arr: np.ndarray) -> np.ndarray:
    def emit(n: str) -> int:
        return _EMITTERS.get(n, 0)

    L = _table(arr, emit).astype(np.int16)
    T = _table(arr, _transparent_name).astype(bool)
    for _ in range(15):
        spread = np.zeros_like(L)
        for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            spread = np.maximum(spread, _shift(L, *d) - 1)
        nxt = np.maximum(L, np.where(T, spread, 0))
        if (nxt == L).all():
            break
        L = nxt
    return L


def dark_cells(w: c.World, region, min_level: int = 4) -> list[tuple[int, int, int]]:
    """Celdas de pie con luz de bloque menor que `min_level`."""
    box, inner = _load(region)
    arr = w.to_array(box)
    o = np.array(tuple(box.min))
    P = _table(arr, _passable_name).astype(bool)
    S = P & _up(P, 1) & _shift(~P, 0, 1, 0)
    dark = S & (_light(arr) < min_level)
    cells = (tuple(int(v) for v in (p + o)) for p in np.argwhere(dark))
    return [q for q in cells if q in inner]
