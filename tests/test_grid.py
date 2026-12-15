from city import grid


def test_relations():
    assert grid.BUILDABLE == 22 * grid.BAY == grid.BLOCK - grid.STREET
    assert grid.STREET == 2 * grid.SIDEWALK + grid.ROAD
    assert grid.DISTRICT == 4 * grid.BLOCK
    assert grid.CITY == grid.DISTRICTS * grid.DISTRICT == 4096


def test_floor_y():
    assert grid.floor_y(0) == grid.GROUND_Y
    assert grid.floor_y(grid.MAX_FLOORS) < 320


def test_district_box():
    assert grid.district_box(5, 5)[1] == (3071, 3071)
    assert grid.district_box(1, 0)[0] == (512, 0)


def test_block_origin():
    assert grid.block_origin(0, 0) == (18, 18)


def test_bays():
    assert grid.bays(3) == 15
