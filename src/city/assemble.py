"""BuildingSpec -> bloques. Todo se agrupa por plantilla y se pega con paste_many.

Marco local de la cuadrícula de módulos: x en [0, 5W), z en [0, 5D); el frente (sur, +z) tiene su plano
de fachada en z=5D y los salientes hasta z=5D+2. Las caras N y O tienen su plano fuera de la cuadrícula
(z=-1, x=-1) y sus salientes (solo ventanas y pilastras, 1 bloque) hacia fuera. El lote mide (W+1)×(D+1) crujías y la cuadrícula arranca en
su coordenada (2, 2).
"""
from dataclasses import replace
from functools import lru_cache
from typing import Literal

import cantera as c
import numpy as np

from city.grammar import BuildingSpec
from city.grid import BAY, FLOOR, GROUND_Y, MC_VERSION, floor_y
from city.kit import core, facade, ground, roof
from city.kit.interior import apartment, filler, office, shop, suite
from city.palette import PALETTES, Palette

MARGIN = 8
ROT = {"south": 0, "west": 90, "north": 180, "east": 270}
BAND_DEPTH = {"apartment": 2, "office": 3, "suite": 1}
# (programa, profundidad de franja) -> (módulo, ancho en crujías, variantes)
MODULES = {
    ("apartment", 1): ("suite", 2, 3), ("apartment", 2): ("apartment", 2, 4), ("apartment", 3): ("office", 3, 3),
    ("office", 1): ("suite", 2, 3), ("office", 2): ("shop", 3, 3), ("office", 3): ("office", 3, 3),
    ("suite", 1): ("suite", 2, 3), ("suite", 2): ("apartment", 2, 4), ("suite", 3): ("office", 3, 3),
}
_INTERIOR = {"apartment": apartment, "office": office, "shop": shop, "suite": suite}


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


def _strips(n: int, m: int) -> list[tuple[str, int]]:
    """Franjas (band, profundidad) y pasillos (corr, 1) alejándose del núcleo, hasta cubrir n filas."""
    out: list[tuple[str, int]] = []
    r = n
    while r > 0:
        d = min(m, r)
        r -= d
        if r == 1 and d < 3:
            d += 1
            r = 0
        out.append(("band", d))
        if r > 0:
            out.append(("corr", 1))
            r -= 1
    return out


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
    mods, edges = _Groups("replace"), _Groups("ignore_air")
    walls: list[tuple[tuple[int, int, int], tuple[int, int, int]]] = []

    mods.add(("base", p.name, spec.base, W, D, N == 1), _base(p, spec.base, W, D, N == 1), (W * BAY // 2, GROUND_Y, 0))
    for k in range(1, N):
        y = floor_y(k)
        prog = spec.program[k]
        occ = np.zeros((W, D), dtype=bool)
        occ[bx:bx + 2, bz:bz + 2] = True
        mods.add(("core", p.name, False, k == N - 1), _core(p, False, k == N - 1), (bx * BAY + BAY, y, bz * BAY))

        def band(row0: int, depth: int, north: bool) -> None:
            kind, mw, nvar = MODULES[(prog, depth)]
            if _INTERIOR[kind].SPEC.depth != depth * BAY:
                kind = "filler"
            for left in (True, False):
                lo, hi = (0, bx) if left else (bx + 2, W)
                cur = hi if left else lo
                while True:
                    rem = (cur - lo) if left else (hi - cur)
                    if rem <= 0:
                        break
                    wb = mw if rem >= mw else rem
                    mk = kind if wb == mw else "filler"
                    var = int(rng.integers(nvar if mk != "filler" else 2))
                    gx0 = cur - wb if left else cur
                    px, pz = _room_at(gx0 * BAY, row0 * BAY, wb, depth, left, north)
                    mirror = ("x" if left else "") + ("z" if north else "") or None
                    mods.add((mk, p.name, var, wb, depth, mirror), _room(mk, p, var, wb, depth), (px, y, pz), 0, mirror)
                    occ[gx0:gx0 + wb, row0:row0 + depth] = True
                    cur = gx0 if left else gx0 + wb

        r = bz  # parte norte: filas [0, bz)
        for typ, d in _strips(bz, BAND_DEPTH[prog]):
            if typ == "band":
                band(r - d, d, True)
                r -= d
            else:
                r -= 1
                walls.append(((0, y + 1, (r + 1) * BAY - 1), (W * BAY - 1, y + FLOOR - 1, (r + 1) * BAY - 1)))
        r = bz + 2  # parte sur: filas [bz+2, D)
        for typ, d in _strips(D - bz - 2, BAND_DEPTH[prog]):
            if typ == "band":
                band(r, d, False)
                r += d
            else:
                walls.append(((0, y + 1, r * BAY), (W * BAY - 1, y + FLOOR - 1, r * BAY)))
                r += 1
        for gx, gz in zip(*np.nonzero(~occ)):
            mods.add(("corr", p.name), _corridor(p), (int(gx) * BAY + 2, y, int(gz) * BAY))
    mods.paste(b)
    # muros extra de los pasillos que no son de núcleo (dejan libre la columna del núcleo)
    for (a, z0, c0), (bb, z1, c1) in walls:
        for xa, xb in ((a, bx * BAY - 1), ((bx + 2) * BAY, bb)):
            if xb >= xa:
                b.box((xa, z0, c0), (xb, z1, c1), p.wall)
    # fachadas
    st_ground = replace(spec.facade, window="wide") if spec.base == "retail" else spec.facade
    for k in range(N):
        y = floor_y(k)
        for edge in "SNEW":
            n = W if edge in "SN" else D
            for i in range(n):
                if k == 0:
                    style = st_ground
                    name = ("entrance" if edge == "S" and i == W // 2 else
                            "wall" if spec.base == "garage" or i in (0, n - 1) else "window")
                else:
                    style = spec.facade
                    name = ("wall" if i in (0, n - 1) else
                            "balcony" if style.balconies and i % 3 == 1 and edge in "SE" else "window")
                if edge == "S":
                    pt, rot = (i * BAY + 2, y, D * BAY), 0
                elif edge == "N":
                    pt, rot = (i * BAY + 2, y, -1), 180
                elif edge == "E":
                    pt, rot = (W * BAY, y, i * BAY + 2), 270
                else:
                    pt, rot = (-1, y, i * BAY + 2), 90
                edges.add((name, p.name, style), _facade(name, p, style), pt, rot)
    edges.paste(b)
    top = floor_y(N - 1) + FLOOR - 1
    for x0, z0 in ((W * BAY, D * BAY), (W * BAY, -2), (-2, D * BAY), (-2, -2)):  # pilares de esquina 2×2
        b.box((x0, GROUND_Y, z0), (x0 + 1, top, z0 + 1), p.pier)
        b.box((x0, top, z0), (x0 + 1, top, z0 + 1), p.trim)
    # azotea
    yr = floor_y(N)
    b.paste(_roof(p, spec.crown, W, D), (W * BAY // 2, yr, 0), mode="replace")
    for a, z in (((-1, yr, D * BAY), (W * BAY, yr, D * BAY)), ((-1, yr, -1), (W * BAY, yr, -1)),
                 ((W * BAY, yr, -1), (W * BAY, yr, D * BAY)), ((-1, yr, -1), (-1, yr, D * BAY))):
        b.box(a, z, p.trim)  # remate sobre los cuatro planos de fachada
    b.connect()
    return yr + roof.TOP[spec.crown]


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
