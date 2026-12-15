"""Terreno plano, calzadas, aceras, cruces y remate del borde de la ciudad."""
import cantera as c

from city.grid import BLOCK, CITY, DISTRICT, GROUND_Y, ROAD, SIDEWALK, STREET

BLOCKS = CITY // BLOCK
AVENUE_EVERY = 4
SIDEWALK_BLOCK = "polished_andesite"
CURB = "stone_bricks"
ROAD_BLOCK = "gray_concrete"
CENTER_LINE = "yellow_concrete"
CROSSWALK = "white_concrete"
MEDIAN = "grass_block"
WALL = "stone_brick_wall"
WALL_HEIGHT = 2
ROAD_LO, ROAD_HI = SIDEWALK, SIDEWALK + ROAD - 1  # calzada dentro de la calle: columnas 4..13
CENTER = (ROAD_LO + ROAD_HI) // 2  # 8 y 9: la línea central ocupa dos columnas
ZEBRA = 3  # largo de un paso peatonal


def _flat(w: c.World, a: tuple[int, int], b: tuple[int, int], block: str) -> None:
    w.box((a[0], GROUND_Y, a[1]), (b[0], GROUND_Y, b[1]), block)


def _band(axis: str, pos: int, lo: int, hi: int, span: tuple[int, int]) -> tuple[tuple[int, int], tuple[int, int]]:
    """Franja de `lo..hi` columnas desde `pos` en el eje `axis`, a lo largo de `span` en el otro."""
    if axis == "x":
        return (pos + lo, span[0]), (pos + hi, span[1])
    return (span[0], pos + lo), (span[1], pos + hi)


def paint_ground(w: c.World, dx: int, dz: int, blocks: int = 4) -> None:
    """Pinta el distrito (dx, dz) en coordenadas de ciudad; `blocks` solo se reduce en pruebas."""
    x0, z0 = dx * DISTRICT, dz * DISTRICT
    n = blocks * BLOCK
    x1, z1 = x0 + n - 1, z0 + n - 1
    w.box((x0, 0, z0), (x1, GROUND_Y - 3, z1), "stone")
    w.box((x0, GROUND_Y - 2, z0), (x1, GROUND_Y - 1, z1), "dirt")
    _flat(w, (x0, z0), (x1, z1), "grass_block")

    firsts = [(bx, x0 + i * BLOCK) for i, bx in enumerate(range(dx * 4, dx * 4 + blocks))]
    seconds = [(bz, z0 + i * BLOCK) for i, bz in enumerate(range(dz * 4, dz * 4 + blocks))]
    streets = [("x", pos, (z0, z1)) for _, pos in firsts] + [("z", pos, (x0, x1)) for _, pos in seconds]

    for axis, pos, span in streets:  # aceras, bordillos y calzada; la calzada va al final y manda en los cruces
        _flat(w, *_band(axis, pos, 0, STREET - 1, span), SIDEWALK_BLOCK)
    for axis, pos, span in streets:
        for col in (SIDEWALK - 1, STREET - SIDEWALK):
            _flat(w, *_band(axis, pos, col, col, span), CURB)
    for axis, pos, span in streets:
        _flat(w, *_band(axis, pos, ROAD_LO, ROAD_HI, span), ROAD_BLOCK)

    for bx, X in firsts:
        for bz, Z in seconds:
            _segments(w, "x", bx, X, Z, (z0, z1))
            _segments(w, "z", bz, Z, X, (x0, x1))
            _crosswalks(w, X, Z)
    _closing_wall(w, (x0, z0), (x1, z1))


def _segments(w: c.World, axis: str, index: int, pos: int, cross: int, span: tuple[int, int]) -> None:
    """Línea central (o mediana en avenidas) del tramo entre este cruce y el siguiente."""
    a, b = max(cross + STREET, span[0]), min(cross + BLOCK - 1, span[1])
    block, hi = (MEDIAN, CENTER + 1) if index % AVENUE_EVERY == 0 else (CENTER_LINE, CENTER + 1)
    _flat(w, *_band(axis, pos, CENTER, hi, (a, b)), block)


def _crosswalks(w: c.World, X: int, Z: int) -> None:
    """Un paso de cebra en cada uno de los cuatro brazos del cruce, dentro del cuadrado del cruce."""
    last = STREET - 1
    for k in range(ROAD_LO, ROAD_HI + 1, 2):
        for dz in (0, last - ZEBRA + 1):  # brazos norte y sur
            _flat(w, (X + k, Z + dz), (X + k, Z + dz + ZEBRA - 1), CROSSWALK)
        for dx in (0, last - ZEBRA + 1):  # brazos oeste y este
            _flat(w, (X + dx, Z + k), (X + dx + ZEBRA - 1, Z + k), CROSSWALK)


def _closing_wall(w: c.World, lo: tuple[int, int], hi: tuple[int, int]) -> None:
    """El borde este y sur de la ciudad no tiene calle de cierre: cinturón verde y muro bajo."""
    if hi[0] == CITY - 1:
        w.box((CITY - 1, GROUND_Y + 1, lo[1]), (CITY - 1, GROUND_Y + WALL_HEIGHT, hi[1]), WALL)
    if hi[1] == CITY - 1:
        w.box((lo[0], GROUND_Y + 1, CITY - 1), (hi[0], GROUND_Y + WALL_HEIGHT, CITY - 1), WALL)
