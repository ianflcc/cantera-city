"""Única fuente de medidas de la ciudad (ver docs/specs/phase0-findings.md)."""

BAY = 5
FLOOR = 5  # 1 de losa + 4 libres
PIER = 1
GROUND_Y = 64
MAX_FLOORS = 40
SIDEWALK = 4
ROAD = 10
STREET = 2 * SIDEWALK + ROAD
BLOCK = 128
BUILDABLE = BLOCK - STREET
DISTRICT = 4 * BLOCK
DISTRICTS = 6
CITY = DISTRICTS * DISTRICT
MC_VERSION = "1.20.1"
Y_OFFSET = -64


def bays(n: int) -> int:
    return n * BAY


def floor_y(k: int) -> int:
    return GROUND_Y + k * FLOOR


def district_box(dx: int, dz: int) -> tuple[tuple[int, int], tuple[int, int]]:
    x0, z0 = dx * DISTRICT, dz * DISTRICT
    return (x0, z0), (x0 + DISTRICT - 1, z0 + DISTRICT - 1)


def block_origin(bx: int, bz: int) -> tuple[int, int]:
    return BLOCK * bx + STREET, BLOCK * bz + STREET
