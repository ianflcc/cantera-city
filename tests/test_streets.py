import cantera as c
import pytest

from city.grid import BLOCK, CITY, DISTRICTS, GROUND_Y, MC_VERSION
from city.urban import streets

N = BLOCK  # distrito de una manzana


def _name(w, x, z, y=GROUND_Y):
    return w.get((x, y, z)).name.removeprefix("minecraft:")


@pytest.fixture(scope="module")
def world():
    w = c.World(version=MC_VERSION)
    streets.paint_ground(w, 0, 0, blocks=1)
    return w


def _kinds(w, line):
    """Corre (nombre, largo) de una línea de bloques de la superficie."""
    runs = []
    for name in line:
        if runs and runs[-1][0] == name:
            runs[-1][1] += 1
        else:
            runs.append([name, 1])
    return runs


def test_street_widths(world):
    z = 60  # tramo de la calle que corre a lo largo de z: de x=0 a x=17
    row = [_name(world, x, z) for x in range(18)]
    sidewalk = {streets.SIDEWALK_BLOCK, streets.CURB}
    assert all(n in sidewalk for n in row[:4]) and row[3] == streets.CURB
    assert all(n not in sidewalk for n in row[4:14])  # 10 de calzada; la avenida tiene mediana en 8 y 9
    assert [n for i, n in enumerate(row[4:14], 4) if i not in (8, 9)] == [streets.ROAD_BLOCK] * 8
    assert all(n in sidewalk for n in row[14:18]) and row[14] == streets.CURB
    assert _name(world, 18, z) == "grass_block"


def test_street_along_x_has_same_widths(world):
    x = 60
    col = [_name(world, x, z) for z in range(18)]
    assert col[3] == col[14] == streets.CURB
    assert all(n == streets.ROAD_BLOCK or n == streets.CENTER_LINE or n == streets.MEDIAN for n in col[4:14])


def test_center_line(world):
    # la calle 0 es avenida (índice múltiplo de 4): mediana de césped en las dos columnas centrales
    assert [_name(world, x, 60) for x in (8, 9)] == [streets.MEDIAN] * 2
    # una calle que no es avenida lleva línea central amarilla
    w3 = c.World(version=MC_VERSION)
    streets.paint_ground(w3, 0, 0, blocks=2)
    assert [_name(w3, BLOCK + x, 60) for x in (8, 9)] == [streets.CENTER_LINE] * 2


def test_four_crosswalks_at_a_crossing(world):
    white = streets.CROSSWALK
    assert _name(world, 4, 1) == white and _name(world, 4, 16) == white  # brazos norte y sur
    assert _name(world, 1, 4) == white and _name(world, 16, 4) == white  # brazos oeste y este
    assert _name(world, 5, 1) == streets.ROAD_BLOCK  # franjas alternas
    assert _name(world, 8, 8) == streets.ROAD_BLOCK  # el centro del cruce es calzada limpia


def test_surface_flat_and_check_clean(world):
    assert _name(world, 60, 60, GROUND_Y + 1) == "air"
    report = world.check(gameplay=True)
    assert report.ok, report


def test_edge_district_has_wall():
    w = c.World(version=MC_VERSION)
    streets.paint_ground(w, DISTRICTS - 1, DISTRICTS - 1)
    assert _name(w, CITY - 1, CITY - 100, GROUND_Y + 1) == streets.WALL
    assert _name(w, CITY - 100, CITY - 1, GROUND_Y + 2) == streets.WALL
    assert _name(w, CITY - 20, CITY - 100, GROUND_Y + 1) == "air"
    inner = c.World(version=MC_VERSION)
    streets.paint_ground(inner, 0, 0, blocks=1)
    assert _name(inner, N - 1, 60, GROUND_Y + 1) == "air"
