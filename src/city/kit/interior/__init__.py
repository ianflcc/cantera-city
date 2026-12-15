"""Interiores: cuartos que son dueños de sus paredes en x=0 y z=0 (el resto lo pone el vecino)."""
import cantera as c

from city.grid import FLOOR
from city.kit.base import ModuleSpec, start
from city.palette import Palette

CEIL = FLOOR - 1  # último y libre


def shell(p: Palette, spec: ModuleSpec, lights: list[tuple[int, int]], walls: bool = True) -> c.World:
    """Piso en y=0 con luces embebidas y paredes en x=0 y z=0."""
    W = spec.w_bays * 5
    w = start()
    w.box((0, 0, 0), (W - 1, 0, spec.depth - 1), p.floor)
    if walls:
        w.box((0, 1, 0), (W - 1, CEIL, 0), p.wall)
        w.box((0, 1, 0), (0, CEIL, spec.depth - 1), p.wall)
    for x, z in lights:
        w.set((x, 0, z), p.light)
    return w


def put_door(w: c.World, block: str, x: int, z: int, facing: str) -> None:
    w.set((x, 1, z), f"{block}[facing={facing},half=lower]")
    w.set((x, 2, z), f"{block}[facing={facing},half=upper]")
