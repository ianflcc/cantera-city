"""Fachadas de 1 crujía × 1 piso (5×5×3): pared en z=0, el exterior (salientes) hacia +z.

Pilares de PIER en x=0 y x=4; el vano ocupa x=1..3. La fila y=0 es la losa del piso.
"""
from dataclasses import dataclass
from typing import Literal

import cantera as c

from city.grid import BAY, FLOOR
from city.kit.base import ModuleSpec, finish, start
from city.palette import Palette

SPEC = ModuleSpec("facade", 1, 3, 1)
LAST = BAY - 1


@dataclass(frozen=True)
class FacadeStyle:
    window: Literal["narrow", "wide"] = "narrow"
    balconies: bool = False
    pilasters: bool = False
    bands: bool = False


def door(p: Palette, half: str) -> str:
    return f"{p.door}[facing=south,half={half}]"


def _shell(p: Palette, s: FacadeStyle) -> c.World:
    """Muro liso con losa en y=0, pilares, bandas y pilastras según el estilo."""
    w = start()
    w.box((0, 1, 0), (LAST, FLOOR - 1, 0), p.wall)
    w.box((0, 0, 0), (LAST, 0, 0), p.slab)
    for x in (0, LAST):
        w.box((x, 1, 0), (x, FLOOR - 1, 0), p.pier)
        if s.pilasters:
            w.box((x, 0, 1), (x, FLOOR - 1, 1), p.pier)
    if s.bands:
        w.box((0, FLOOR - 1, 0), (LAST, FLOOR - 1, 0), p.trim)
    return w


def _done(w: c.World) -> c.Template:
    w.connect()
    return finish(w, SPEC)


def wall(p: Palette, s: FacadeStyle) -> c.Template:
    return _done(_shell(p, s))


def window(p: Palette, s: FacadeStyle) -> c.Template:
    w = _shell(p, s)
    lo = 1 if s.window == "wide" else 2
    w.box((1, lo, 0), (3, 3, 0), p.glass)
    if s.balconies:  # alféizar que sobresale 1 bloque
        w.box((1, 1, 1), (3, 1, 1), p.trim)
    return _done(w)


def balcony(p: Palette, s: FacadeStyle) -> c.Template:
    w = _shell(p, s)
    w.box((1, 1, 0), (3, 3, 0), p.glass)
    w.set((2, 1, 0), door(p, "lower"))
    w.set((2, 2, 0), door(p, "upper"))
    w.box((0, 0, 1), (LAST, 0, 2), p.slab)
    w.box((0, 1, 2), (LAST, 1, 2), "iron_bars")
    for x in (0, LAST):
        w.box((x, 1, 1), (x, 1, 1), "iron_bars")
    return _done(w)


def entrance(p: Palette, s: FacadeStyle) -> c.Template:
    w = _shell(p, s)
    w.box((1, 1, 0), (3, 3, 0), p.glass)
    w.set((2, 1, 0), door(p, "lower"))
    w.set((2, 2, 0), door(p, "upper"))
    w.box((0, FLOOR - 1, 1), (LAST, FLOOR - 1, 2), p.trim)  # marquesina
    return _done(w)


def corner_out(p: Palette, s: FacadeStyle) -> c.Template:
    w = _shell(p, s)
    w.box((LAST, 0, 1), (LAST, FLOOR - 1, 1), p.pier)
    w.set((LAST, FLOOR - 1, 1), p.trim)
    return _done(w)


def corner_in(p: Palette, s: FacadeStyle) -> c.Template:
    w = _shell(p, s)
    w.box((LAST, 0, 0), (LAST, FLOOR - 1, 2), p.pier)
    return _done(w)


def parapet(p: Palette, s: FacadeStyle) -> c.Template:
    w = _shell(p, s)
    w.box((1, 3, 0), (3, 3, 0), p.trim)
    w.box((0, FLOOR - 1, 0), (LAST, FLOOR - 1, 1), p.trim)  # cornisa
    return _done(w)
