"""Piezas de decoración compartidas por los interiores. Todas escriben sobre y=1 (la mesa y el librero suben más)."""
import cantera as c

_STEP = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
_BACK = {"north": "south", "south": "north", "east": "west", "west": "east"}  # el respaldo de la escalera queda opuesto a donde mira el asiento
_PLANTS = ("flower_pot", "potted_fern", "potted_azalea_bush")


def rug(w: c.World, x0: int, z0: int, x1: int, z1: int, color: str, seed: int) -> None:
    """Alfombra de (x0,z0) a (x1,z1), mezcla de `color` y blanco."""
    w.box((x0, 1, z0), (x1, 1, z1), c.mix({f"{color}_carpet": 5, "white_carpet": 2}, seed=seed))


def floor_lamp(w: c.World, x: int, z: int) -> None:
    """1×1, 2 de alto: valla con linterna encima."""
    w.set((x, 1, z), "oak_fence")
    w.set((x, 2, z), "lantern[hanging=false]")


def plant(w: c.World, x: int, z: int, kind: int) -> None:
    """1×1: maceta (kind 0..2)."""
    w.set((x, 1, z), _PLANTS[kind % 3])


def shelf_wall(w: c.World, x0: int, z0: int, x1: int, z1: int) -> None:
    """Librero de 2 de alto sobre el rectángulo (x0,z0)-(x1,z1), pegado a una pared."""
    w.box((x0, 1, z0), (x1, 2, z1), "bookshelf")


def sofa(w: c.World, x: int, z: int, length: int, facing: str) -> None:
    """Sofá de `length` (>=3) de largo desde (x,z) mirando a `facing`: escaleras con brazos de losa en los extremos."""
    dx, dz = (1, 0) if facing in ("north", "south") else (0, 1)
    for i in range(length):
        end = i in (0, length - 1)
        w.set((x + dx * i, 1, z + dz * i), "quartz_slab[type=bottom]" if end else f"quartz_stairs[facing={_BACK[facing]}]")


def table(w: c.World, x: int, z: int, w_: int, d: int, top: str) -> None:
    """Mesa de w_×d: patas de valla en las esquinas y tablero `top` a y=2."""
    w.box((x, 2, z), (x + w_ - 1, 2, z + d - 1), top)
    for cx in (x, x + w_ - 1):
        for cz in (z, z + d - 1):
            w.set((cx, 1, cz), "oak_fence")


def bed(w: c.World, x: int, z: int, facing: str, color: str) -> None:
    """Cama de 1×2: pies en (x,z), cabecera un paso hacia `facing`."""
    dx, dz = _STEP[facing]
    w.set((x, 1, z), f"{color}_bed[facing={facing},part=foot]")
    w.set((x + dx, 1, z + dz), f"{color}_bed[facing={facing},part=head]")


def curtains(w: c.World, x: int, z: int, facing: str, color: str) -> None:
    """Cortina: estandarte de pared a y=3 mirando a `facing`; la pared sólida está en el lado opuesto."""
    w.set((x, 3, z), f"{color}_wall_banner[facing={facing}]")


def kitchen_row(w: c.World, x0: int, z: int, items: tuple[str, ...]) -> None:
    """Fila de cocina de len(items) bloques desde (x0,z) hacia +x."""
    for i, blk in enumerate(items):
        w.set((x0 + i, 1, z), blk)
