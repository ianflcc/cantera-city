"""Plantas bajas (1 piso). La fachada sur (con la entrada en entrance_x) la pone assemble en z=d*BAY."""
from typing import Literal

import cantera as c

from city.grid import BAY
from city.kit import core
from city.kit.base import ModuleSpec, finish
from city.kit.interior import shell
from city.palette import Palette

Kind = Literal["lobby", "retail", "house", "garage"]


def entrance_x(w_bays: int) -> int:
    """x de la puerta (centro de la crujía central)."""
    return (w_bays // 2) * BAY + 2


def core_bays(w_bays: int, d_bays: int) -> tuple[int, int]:
    """Crujía (x, z) de la esquina del núcleo de 2×2, centrado; igual en todos los pisos."""
    return (w_bays - 2) // 2, (d_bays - 2) // 2


def far_cell(w_bays: int, d_bays: int) -> tuple[int, int, int]:
    return w_bays * BAY - 3, 1, 2


def _zones(w_bays: int, d_bays: int) -> dict[str, tuple[int, int, int, int]]:
    """Rectángulos libres (x0, z0, x1, z1) alrededor del núcleo y del pasillo de entrada."""
    W, D = w_bays * BAY, d_bays * BAY
    bx, bz = core_bays(w_bays, d_bays)
    ex = entrance_x(w_bays)
    zs0 = bz * BAY + 2 * BAY + 1
    z = {"north": (1, 1, W - 2, max(bz * BAY - 2, 1))}
    if D - 2 - zs0 >= 3:
        if ex - 3 >= 5:
            z["south_left"] = (1, zs0, ex - 3, D - 2)
        if W - 2 - (ex + 3) >= 3:
            z["south_right"] = (ex + 3, zs0, W - 2, D - 2)
    return z


def base(p: Palette, kind: Kind, w_bays: int, d_bays: int, *, top: bool = False, walled: bool = True) -> c.Template:
    W, D = w_bays * BAY, d_bays * BAY
    spec = ModuleSpec(kind, w_bays, D, 1)
    w = shell(p, spec, [(x, z) for x in range(2, W, BAY) for z in range(2, D, BAY)], walls=walled)
    bx, bz = core_bays(w_bays, d_bays)
    w.paste(core.stairs_core(p, ground=True, top=top), (bx * BAY + BAY, 0, bz * BAY))
    zones = _zones(w_bays, d_bays)
    place = {"lobby": _lobby, "retail": _retail, "house": _house, "garage": _garage}[kind]
    place(w, p, zones)
    w.connect()
    return finish(w, spec)


def _lobby(w: c.World, p: Palette, zones) -> None:
    if "south_right" in zones:
        x0, z0, x1, z1 = zones["south_right"]
        desk_end = min(x0 + 3, x1)
        w.box((x0, 1, z1 - 1), (desk_end, 1, z1 - 1), "quartz_slab[type=bottom]")  # mostrador
        w.set((x0, 1, z1 - 2), "barrel[facing=up]")
        w.set((x0 + 2, 1, z1 - 2), "potted_fern")
    if "south_left" in zones:
        x0, z0, x1, z1 = zones["south_left"]
        for x in range(x0 + 1, min(x0 + 6, x1)):
            w.set((x, 1, z1), "quartz_stairs[facing=north]")  # banca
    x0, z0, x1, z1 = zones["north"]
    w.box((x0, 1, z0), (x1, 1, z0), "gray_carpet")
    w.box((x0 + 2, 1, z0 + 2), (x1 - 2, 2, z0 + 2), "bookshelf")
    w.set((x1 - 2, 1, z0 + 1), "flower_pot")


def _retail(w: c.World, p: Palette, zones) -> None:
    x0, z0, x1, z1 = zones["north"]
    w.box((x0, 1, z0), (x1, 2, z0), "bookshelf")
    for name in ("south_left", "south_right"):
        if name not in zones:
            continue
        x0, z0, x1, z1 = zones[name]
        for z in range(z0 + 1, z1, 4):
            w.box((x0 + 1, 1, z), (x1 - 1, 1, z), "quartz_slab[type=bottom]")
            for x in range(x0 + 2, x1 - 1, 3):
                w.set((x, 1, z + 1), "barrel[facing=up]")


def _house(w: c.World, p: Palette, zones) -> None:
    if "south_left" in zones:
        x0, z0, x1, z1 = zones["south_left"]
        w.box((x0 + 1, 1, z0), (min(x0 + 5, x1), 1, z0 + 2), "red_carpet")
        w.box((x0 + 1, 1, z1), (min(x0 + 5, x1), 1, z1), "quartz_stairs[facing=north]")
    if "south_right" in zones:
        x0, z0, x1, z1 = zones["south_right"]
        for i, blk in enumerate(("furnace[facing=north]", "crafting_table", "cauldron", "barrel[facing=up]")):
            if x0 + i <= x1:
                w.set((x0 + i, 1, z1), blk)
    x0, z0, x1, z1 = zones["north"]
    w.box((x0, 1, z0), (x0 + 3, 2, z0), "bookshelf")


def _garage(w: c.World, p: Palette, zones) -> None:
    for name in ("south_left", "south_right"):
        if name not in zones:
            continue
        x0, z0, x1, z1 = zones[name]
        for x in range(x0, x1 + 1, 3):  # líneas de plaza
            w.box((x, 0, z0), (x, 0, z1), "white_concrete")
        for x in range(x0 + 1, x1 + 1, 3):  # topes
            w.set((x, 1, z1), "stone_slab[type=bottom]")
        # Cada coche ocupa 4×2; el pasillo central queda libre.
        for x in (x0 + 1, x0 + 6):
            if x + 3 > x1 or z1 - z0 < 1:
                continue
            z = z0 + 1
            w.box((x, 1, z), (x + 3, 1, z + 1), "red_concrete" if x == x0 + 1 else "blue_concrete")
            w.box((x + 1, 2, z), (x + 2, 2, z + 1), "light_blue_stained_glass")
            for wx, wz in ((x, z), (x + 3, z), (x, z + 1), (x + 3, z + 1)):
                w.set((wx, 1, wz), "black_concrete")
    x0, z0, x1, z1 = zones["north"]
    if x1 - x0 >= 6 and z1 - z0 >= 2:  # rampa de 1 escalón a una plataforma
        w.box((x0, 1, z0), (x0 + 5, 1, z0 + 1), "stone")
        w.box((x0, 1, z0 + 2), (x0 + 5, 1, z0 + 2), "stone_stairs[facing=north]")
        w.set((x0 + 2, 1, z0), p.light)
        w.set((x0 + 4, 1, z0 + 1), p.light)
