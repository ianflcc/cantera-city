"""Núcleo vertical (escalera + ascensor decorativo) y pasillos. Sin paredes; luz embebida en el piso."""
import cantera as c

from city.grid import BAY, FLOOR
from city.kit.base import ModuleSpec, finish, start
from city.palette import Palette

STAIR = "smooth_quartz_stairs"
CORE = ModuleSpec("core", 2, 2 * BAY, 1)


def stairs_core(p: Palette, *, ground: bool, top: bool = False) -> c.Template:
    """Tramo A (3 escalones, z=2) + descanso + tramo B (2 escalones, z=3).

    El quinto escalón vive en y=0 del módulo de arriba (`ground=False`), que además abre la losa.
    Con `top=True` (último piso) no hay tramos propios: la escalera termina en ese piso.
    """
    w = start()
    w.box((0, 0, 0), (2 * BAY - 1, 0, 2 * BAY - 1), p.floor)
    for x, z in ((2, 5), (8, 4), (2, 8), (5, 7)):
        w.set((x, 0, z), p.light)
    if not ground:
        w.box((4, 0, 2), (6, 0, 3), "air")  # por aquí llega la escalera de abajo
        w.set((4, 0, 3), f"{STAIR}[facing=west]")
    if not top:
        for i in range(3):  # tramo A
            w.set((3 + i, 1 + i, 2), f"{STAIR}[facing=east]")
        w.set((4, 1, 2), p.trim)
        w.box((5, 1, 2), (5, 2, 2), p.trim)
        w.box((6, 1 if ground else 3, 2), (6, 3, 3), p.trim)  # descanso; sin pie si está sobre el hueco
        w.set((5, 4, 3), f"{STAIR}[facing=west]")  # tramo B
    # ascensor decorativo
    w.box((7, 1, 6), (9, 4, 9), p.trim)
    w.box((8, 1, 7), (8, 3, 8), "air")
    w.set((8, 0, 7), p.light)
    w.set((8, 1, 6), "iron_door[facing=north,half=lower]")
    w.set((8, 2, 6), "iron_door[facing=north,half=upper]")
    w.connect()
    return finish(w, CORE)


def corridor(p: Palette, length_bays: int) -> c.Template:
    spec = ModuleSpec("corridor", 1, length_bays * BAY, 1)
    w = start()
    w.box((0, 0, 0), (BAY - 1, 0, spec.depth - 1), p.floor)
    w.box((2, 0, 0), (2, 0, spec.depth - 1), p.trim)
    for k in range(length_bays):
        w.set((2, 0, 2 + BAY * k), p.light)
    return finish(w, spec)


__all__ = ["stairs_core", "corridor", "FLOOR"]
