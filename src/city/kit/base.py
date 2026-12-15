"""Base del kit: tamaño de módulo, mundo de trabajo y plantilla con ancla estándar.

Convención: la losa de un piso está en y=0 del módulo y el espacio libre en y=1..4;
el cielo raso lo pone el piso de arriba o el techo.
"""
from dataclasses import dataclass

import cantera as c

from city.grid import BAY, FLOOR, MC_VERSION


@dataclass(frozen=True)
class ModuleSpec:
    name: str
    w_bays: int
    depth: int  # en bloques
    floors: int


def start() -> c.World:
    return c.World(version=MC_VERSION)


def finish(w: c.World, spec: ModuleSpec) -> c.Template:
    """Copia la caja del módulo con el ancla en el centro de la base, sobre la pared (z=0)."""
    size = (spec.w_bays * BAY, spec.floors * FLOOR, spec.depth)
    box = ((0, 0, 0), (size[0] - 1, size[1] - 1, size[2] - 1))
    return w.copy(box, anchor=(spec.w_bays * BAY // 2, 0, 0))
