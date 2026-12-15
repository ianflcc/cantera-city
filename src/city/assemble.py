"""BuildingSpec -> bloques. Todo se agrupa por plantilla y se pega con paste_many.

Marco local de la cuadrícula de módulos: x en [0, 5W), z en [0, 5D); el frente (sur, +z) tiene su plano
de fachada en z=5D y los salientes hasta z=5D+2. Las caras N y O tienen su plano fuera de la cuadrícula
(z=-1, x=-1) y sus salientes (solo ventanas y pilastras, 1 bloque) hacia fuera. El lote mide (W+1)×(D+1) crujías y la cuadrícula arranca en
su coordenada (2, 2).

Huella por piso: máscara de crujías (W×D) que sale de `_plan`. La forma (L, U, patio) recorta franjas
de cuartos y los retranqueos (`tiers`) quitan crujías de todo el contorno a partir de cierto piso. Las
fachadas se ponen en cada borde de la máscara (su plano queda siempre en la crujía vecina, fuera de la
huella); las esquinas convexas llevan un pilar 2×2 y las cóncavas la pieza `corner_in`.
"""
from dataclasses import replace
from functools import lru_cache
from typing import Literal

import cantera as c
import numpy as np

from city.grammar import BuildingSpec, strips
from city.grid import BAY, FLOOR, GROUND_Y, MC_VERSION, floor_y
from city.kit import core, facade, ground, roof
from city.kit.interior import apartment, filler, gym, office, restaurant, shop, suite
from city.palette import PALETTES, Palette

MARGIN = 8
ROT = {"south": 0, "west": 90, "north": 180, "east": 270}
BAND_DEPTH = {"apartment": 2, "office": 3, "suite": 1, "gym": 3, "restaurant": 2}
# (programa, profundidad de franja) -> (módulo, ancho en crujías, variantes)
MODULES = {
    ("apartment", 1): ("suite", 2, 6), ("apartment", 2): ("apartment", 2, 8), ("apartment", 3): ("office", 3, 6),
    ("office", 1): ("suite", 2, 6), ("office", 2): ("shop", 3, 5), ("office", 3): ("office", 3, 6),
    ("suite", 1): ("suite", 2, 6), ("suite", 2): ("apartment", 2, 8), ("suite", 3): ("office", 3, 6),
    ("gym", 3): ("gym", 3, 3), ("gym", 2): ("shop", 3, 5), ("gym", 1): ("suite", 2, 6),
    ("restaurant", 2): ("restaurant", 3, 3), ("restaurant", 3): ("office", 3, 6), ("restaurant", 1): ("suite", 2, 6),
}
_INTERIOR = {"apartment": apartment, "office": office, "shop": shop, "suite": suite, "gym": gym, "restaurant": restaurant}


def lot_size(spec: BuildingSpec, facing: str) -> tuple[int, int]:
    lx, lz = (spec.w_bays + 1) * BAY, (spec.d_bays + 1) * BAY
    return (lx, lz) if facing in ("south", "north") else (lz, lx)


def frame(spec: BuildingSpec, origin: tuple[int, int], facing: str):
    """(gx, gz) de la cuadrícula de módulos -> (x, z) del mundo."""
    mx, mz = origin
    lx, lz = (spec.w_bays + 1) * BAY, (spec.d_bays + 1) * BAY
    r = ROT[facing]

    def f(gx: int, gz: int) -> tuple[int, int]:
        px, pz = gx + 2, gz + 2
        if r == 0:
            return mx + px, mz + pz
        if r == 90:
            return mx + lz - 1 - pz, mz + px
        if r == 180:
            return mx + lx - 1 - px, mz + lz - 1 - pz
        return mx + pz, mz + lx - 1 - px

    return f


def ground_world(spec: BuildingSpec, facing: str = "south") -> c.World:
    w = c.World(version=MC_VERSION)
    sx, sz = lot_size(spec, facing)
    w.box((0, GROUND_Y - 3, 0), (sx + 2 * MARGIN - 1, GROUND_Y, sz + 2 * MARGIN - 1), "stone")
    return w


def build_one(spec: BuildingSpec, facing: str = "south") -> c.World:
    w = ground_world(spec, facing)
    assemble(w, spec, (MARGIN, MARGIN), facing)
    return w


# --- plantillas con caché -------------------------------------------------------------------------

@lru_cache(maxsize=None)
def _facade(name: str, p: Palette, style: facade.FacadeStyle) -> c.Template:
    return getattr(facade, name)(p, style)


@lru_cache(maxsize=None)
def _room(kind: str, p: Palette, variant: int, wb: int, db: int) -> c.Template:
    if kind == "filler":
        return filler.build(p, wb, db, variant)
    return _INTERIOR[kind].build(p, variant)


@lru_cache(maxsize=None)
def _core(p: Palette, ground_floor: bool, top: bool) -> c.Template:
    return core.stairs_core(p, ground=ground_floor, top=top)


@lru_cache(maxsize=None)
def _corridor(p: Palette) -> c.Template:
    return core.corridor(p, 1)


@lru_cache(maxsize=None)
def _base(p: Palette, kind: str, wb: int, db: int, top: bool) -> c.Template:
    return ground.base(p, kind, wb, db, top=top, walled=False)


@lru_cache(maxsize=None)
def _roof(p: Palette, kind: str, wb: int, db: int) -> c.Template:
    return roof.build(p, kind, wb, db)


# --- ensamblado -----------------------------------------------------------------------------------

class _Groups:
    """Puntos de pegado agrupados por (plantilla, giro, espejo): un paste_many por grupo."""

    def __init__(self, mode: str):
        self.mode = mode
        self.items: dict[tuple, tuple[c.Template, list]] = {}

    def add(self, key: tuple, tpl: c.Template, point: tuple[int, int, int], rot: int = 0, mirror=None) -> None:
        self.items.setdefault(key + (rot, mirror), (tpl, []))[1].append(point)

    def paste(self, w: c.World) -> None:
        for key, (tpl, pts) in self.items.items():
            w.paste_many(tpl, np.array(pts, dtype=np.int64), rotate=key[-2], mirror=key[-1], mode=self.mode)


def _inset(spec: BuildingSpec, k: int) -> int:
    """Crujías retiradas de cada lado del contorno en el piso k (acumulado)."""
    return sum(s for f, s in spec.tiers if f <= k)


def _plan(spec: BuildingSpec, k: int):
    """Plano del piso k: filas (tipo, fila, fondo, norte, tramos) y máscara de huella.

    Tipo: "band" (cuartos), "corr" (pasillo con muros) o "core" (pasillo ancho a la altura del núcleo).
    Cada tramo es (x0, x1, izq) en crujías; izq indica que el pasillo/núcleo queda a su derecha.
    El pasillo de columna del núcleo (spine) recorre todas las filas y nunca se recorta.
    """
    W, D, N = spec.w_bays, spec.d_bays, spec.floors
    bx, bz = ground.core_bays(W, D)
    s = _inset(spec, k)
    prog = spec.program[max(k, 1)] if N > 1 else "apartment"
    m = BAND_DEPTH[prog]
    cl, cr = bx - s, W - bx - 2 - s
    north, south = strips(bz - s, m), strips(D - bz - 2 - s, m)
    shape = spec.shape if N > 1 else "rect"
    if not ((shape == "L" and cr >= 4 and len(north) >= 3) or
            (shape == "U" and cr >= 2 and len(north) >= 3 and len(south) >= 3) or
            (shape == "court" and cr >= 4 and len(north) >= 2)):
        shape = "rect"

    def spans(right: int, court: bool = False):
        out = [(bx - cl, bx, True)] if cl > 0 else []
        if court:  # cuartos junto al pasillo, patio al centro y cuartos exteriores
            outer = max(1, (cr - 1) // 3)
            out += [(bx + 2, bx + 3, False), (bx + 2 + cr - outer, bx + 2 + cr, False)]
        elif right > 0:
            out.append((bx + 2, bx + 2 + right, False))
        return out

    def right_of(idx: int, part_north: bool) -> tuple[int, bool]:
        """(crujías a la derecha del núcleo, patio) de la franja idx (0 = contigua al núcleo)."""
        if shape == "L" and part_north and idx >= 2:
            return cr // 2, False
        if shape == "U" and idx == 0:
            return 0, False
        return cr, shape == "court" and part_north and idx == 0

    rows = []
    r = bz
    for idx, (typ, d) in enumerate(north):
        d = d if typ == "band" else 1
        r -= d
        rows.append((typ, r, d, True, spans(*right_of(idx, True))))
    rows.append(("core", bz, 2, False, spans(0 if shape == "U" else cr)))
    r = bz + 2
    for idx, (typ, d) in enumerate(south):
        d = d if typ == "band" else 1
        rows.append((typ, r, d, False, spans(*right_of(idx, False))))
        r += d
    mask = np.zeros((W, D), dtype=bool)
    mask[bx:bx + 2, s:D - s] = True
    for _, row0, d, _, sp in rows:
        for lo, hi, _ in sp:
            mask[lo:hi, row0:row0 + d] = True
    return rows, mask


def footprint(spec: BuildingSpec, k: int) -> np.ndarray:
    """Máscara de crujías (W×D) ocupada en el piso k (vacía sobre el último piso)."""
    if k >= spec.floors:
        return np.zeros((spec.w_bays, spec.d_bays), dtype=bool)
    return _plan(spec, k)[1]


def _rects(mask: np.ndarray) -> list[tuple[int, int, int, int]]:
    """Descompone una máscara en rectángulos (i0, j0, ancho, fondo) uniendo tramos de fila repetidos."""
    out, open_ = [], {}
    for j in range(mask.shape[1] + 1):
        runs, i = set(), 0
        while j < mask.shape[1] and i < mask.shape[0]:
            if mask[i, j]:
                e = i
                while e < mask.shape[0] and mask[e, j]:
                    e += 1
                runs.add((i, e))
                i = e
            else:
                i += 1
        for key in [k for k in open_ if k not in runs]:
            j0 = open_.pop(key)
            out.append((key[0], j0, key[1] - key[0], j - j0))
        for run in runs:
            open_.setdefault(run, j)
    return out


# Por dirección de borde: normal exterior, eje +x local de la pieza (en crujías del mundo) y giro.
_NORM = {"S": (0, 1), "W": (-1, 0), "N": (0, -1), "E": (1, 0)}
_AXIS = {"S": (1, 0), "W": (0, 1), "N": (-1, 0), "E": (0, -1)}
_ROT = {"S": 0, "W": 90, "N": 180, "E": 270}
_RANK = {"S": 0, "E": 1, "N": 2, "W": 3}
# En una esquina interior, el borde perpendicular según el extremo (+1: extremo +x local, -1: extremo -x).
_PERP = {1: {"S": "W", "W": "N", "N": "E", "E": "S"}, -1: {"S": "E", "W": "S", "N": "W", "E": "N"}}


def _edges(mask: np.ndarray) -> dict[str, np.ndarray]:
    """Bordes de fachada por dirección: celdas ocupadas cuyo vecino en esa dirección no lo está."""
    P = np.pad(mask, 1)
    return {"S": mask & ~P[1:-1, 2:], "N": mask & ~P[1:-1, :-2], "E": mask & ~P[2:, 1:-1], "W": mask & ~P[:-2, 1:-1]}


def _vertices(mask: np.ndarray):
    """(crujías ocupadas alrededor de cada vértice, máscara con 1 de margen)."""
    P = np.pad(mask, 1).astype(np.int8)
    return P[:-1, :-1] + P[1:, :-1] + P[:-1, 1:] + P[1:, 1:], P


def _room_at(x0: int, z0: int, wb: int, db: int, mx: bool, mz: bool) -> tuple[int, int]:
    """Punto (x, z) de pegado de un módulo cuya esquina mínima es (x0, z0) en bloques."""
    Wb, Db = wb * BAY, db * BAY
    ax = Wb // 2
    return x0 + ((Wb - 1 - ax) if mx else ax), z0 + ((Db - 1) if mz else 0)


def _build_local(b: c.World, spec: BuildingSpec) -> int:
    p = PALETTES[spec.palette]
    rng = np.random.default_rng(spec.seed + 7)
    W, D, N = spec.w_bays, spec.d_bays, spec.floors
    bx, bz = ground.core_bays(W, D)
    plans = [_plan(spec, k) for k in range(N)]
    masks = [m for _, m in plans] + [np.zeros((W, D), dtype=bool)]
    mods, edges, corners, roofs = _Groups("replace"), _Groups("ignore_air"), _Groups("ignore_air"), _Groups("ignore_air")
    walls: list[tuple[tuple[int, int, int], tuple[int, int, int]]] = []

    mods.add(("base", p.name, spec.base, W, D, N == 1), _base(p, spec.base, W, D, N == 1), (W * BAY // 2, GROUND_Y, 0))
    for k in range(1, N):
        y = floor_y(k)
        prog = spec.program[k]
        rows, mask = plans[k]
        occ = np.zeros((W, D), dtype=bool)
        occ[bx:bx + 2, bz:bz + 2] = True
        mods.add(("core", p.name, False, k == N - 1), _core(p, False, k == N - 1), (bx * BAY + BAY, y, bz * BAY))

        def band(row0: int, depth: int, north: bool, spans) -> None:
            kind, mw, nvar = MODULES[(prog, depth)]
            if _INTERIOR[kind].SPEC.depth != depth * BAY:
                kind = "filler"
            for lo, hi, left in spans:
                cur = hi if left else lo
                while True:
                    rem = (cur - lo) if left else (hi - cur)
                    if rem <= 0:
                        break
                    wb = mw if rem >= mw else rem
                    mk = kind if wb == mw else "filler"
                    var = int(rng.integers(nvar if mk != "filler" else 4))
                    gx0 = cur - wb if left else cur
                    px, pz = _room_at(gx0 * BAY, row0 * BAY, wb, depth, left, north)
                    mirror = ("x" if left else "") + ("z" if north else "") or None
                    mods.add((mk, p.name, var, wb, depth, mirror), _room(mk, p, var, wb, depth), (px, y, pz), 0, mirror)
                    occ[gx0:gx0 + wb, row0:row0 + depth] = True
                    cur = gx0 if left else gx0 + wb

        for typ, row0, d, north, spans in rows:
            if typ == "band":
                band(row0, d, north, spans)
            elif typ == "corr":  # muro que cierra la franja de cuartos al otro lado del pasillo
                z = (row0 + 1) * BAY - 1 if north else row0 * BAY
                walls += [((lo * BAY, y + 1, z), (hi * BAY - 1, y + FLOOR - 1, z)) for lo, hi, _ in spans]
        for gx, gz in zip(*np.nonzero(mask & ~occ)):
            mods.add(("corr", p.name), _corridor(p), (int(gx) * BAY + 2, y, int(gz) * BAY))
    mods.paste(b)
    for lo, hi in walls:  # muros extra de los pasillos que no son de núcleo
        b.box(lo, hi, p.wall)
    for i0, j0, wb, db in _rects(~masks[0]):  # huecos de la forma: sin planta baja
        b.box((i0 * BAY, GROUND_Y + 1, j0 * BAY), ((i0 + wb) * BAY - 1, GROUND_Y + FLOOR - 1, (j0 + db) * BAY - 1), "air")
    # techos: azotea y terrazas de los retranqueos (antes de las fachadas, que se pegan encima)
    for k in range(1, N + 1):
        for i0, j0, wb, db in _rects(masks[k - 1] & ~masks[k]):
            kind = spec.crown if k == N and i0 <= bx < i0 + wb and j0 <= bz < j0 + db else "flat"
            roofs.add(("roof", p.name, kind, wb, db), _roof(p, kind, wb, db),
                      (i0 * BAY + wb * BAY // 2, floor_y(k), j0 * BAY))
    roofs.paste(b)
    # fachadas en cada borde de la huella de cada piso
    st_ground = replace(spec.facade, window="wide") if spec.base == "retail" else spec.facade
    E = [_edges(m) for m in masks]
    for k in range(N):
        y = floor_y(k)
        style = st_ground if k == 0 else spec.facade
        pm = np.pad(masks[k], 2)
        for d in "SWNE":
            (ni, nj), (ui, uj), rot = _NORM[d], _AXIS[d], _ROT[d]
            pe = np.pad(E[k][d], 1)
            for i, j in np.argwhere(E[k][d]):
                i, j = int(i), int(j)
                end = {sg: not pe[i + sg * ui + 1, j + sg * uj + 1] for sg in (1, -1)}
                concave = {sg: bool(pm[i + sg * ui + 2, j + sg * uj + 2] and pm[i + sg * ui + ni + 2, j + sg * uj + nj + 2])
                           for sg in (1, -1)}
                if k == 0 and d == "S" and i == W // 2 and j == D - 1:
                    name = "entrance"
                elif k == 0:
                    name = "wall" if spec.base == "garage" or end[1] or end[-1] else "window"
                else:
                    idx = i if d in "SN" else j
                    name = ("wall" if end[1] or end[-1] else
                            "balcony" if style.balconies and idx % 3 == 1 and d in "SE" else "window")
                pt = {"S": (i * BAY + 2, y, (j + 1) * BAY), "N": (i * BAY + 2, y, j * BAY - 1),
                      "E": ((i + 1) * BAY, y, j * BAY + 2), "W": (i * BAY - 1, y, j * BAY + 2)}[d]
                for sg in (1, -1):  # esquina interior: pilar `corner_in` en la pieza de mayor rango
                    if end[sg] and concave[sg] and _RANK[d] < _RANK[_PERP[sg][d]]:
                        corners.add(("corner_in", p.name, style, sg), _facade("corner_in", p, style), pt, rot,
                                    None if sg == 1 else "x")
                        break
                else:
                    edges.add((name, p.name, style), _facade(name, p, style), pt, rot)
    edges.paste(b)
    corners.paste(b)
    for k in range(1, N + 1):  # remate sobre los bordes que dejan de subir
        y = floor_y(k)
        for d in "SWNE":
            for i, j in np.argwhere(E[k - 1][d] & ~E[k][d]):
                i, j = int(i), int(j)
                a, z = {"S": ((i * BAY, y, (j + 1) * BAY), (i * BAY + BAY - 1, y, (j + 1) * BAY)),
                        "N": ((i * BAY, y, j * BAY - 1), (i * BAY + BAY - 1, y, j * BAY - 1)),
                        "E": (((i + 1) * BAY, y, j * BAY), ((i + 1) * BAY, y, j * BAY + BAY - 1)),
                        "W": ((i * BAY - 1, y, j * BAY), (i * BAY - 1, y, j * BAY + BAY - 1))}[d]
                b.box(a, z, p.trim)
    # pilares de esquina 2×2 en los vértices convexos de cada piso
    conv = [_vertices(m) for m in masks]
    for k in range(N):
        cnt, P = conv[k]
        yt = floor_y(k) + FLOOR - 1
        for vx, vz in np.argwhere(cnt == 1):
            vx, vz = int(vx), int(vz)
            x0 = vx * BAY if (P[vx, vz] or P[vx, vz + 1]) else vx * BAY - 2
            z0 = vz * BAY if (P[vx, vz] or P[vx + 1, vz]) else vz * BAY - 2
            b.box((x0, floor_y(k), z0), (x0 + 1, yt, z0 + 1), p.pier)
            if conv[k + 1][0][vx, vz] != 1:
                b.box((x0, yt, z0), (x0 + 1, yt, z0 + 1), p.trim)
    b.connect()
    return floor_y(N) + roof.TOP[spec.crown]


def assemble(w: c.World, spec: BuildingSpec, origin: tuple[int, int],
             facing: Literal["north", "east", "south", "west"] = "south") -> c.Box:
    """Construye el edificio y lo pega con su lote (esquina mínima `origin`, mirando a `facing`)."""
    b = c.World(version=MC_VERSION)
    top = _build_local(b, spec)
    W, D = spec.w_bays * BAY, spec.d_bays * BAY
    tpl = b.copy(((-2, GROUND_Y, -2), (W + 2, top, D + 2)), anchor=(-2, GROUND_Y, -2))
    lx, lz = W + BAY, D + BAY
    mx, mz = origin
    r = ROT[facing]
    pt = {0: (mx, mz), 90: (mx + lz - 1, mz), 180: (mx + lx - 1, mz + lz - 1), 270: (mx, mz + lx - 1)}[r]
    return w.paste(tpl, (pt[0], GROUND_Y, pt[1]), rotate=r, mode="ignore_air")
