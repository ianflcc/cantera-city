def test_cantera_importable():
    import cantera as c

    assert len(c.guide()) > 1000


def test_city_importable():
    import city  # noqa: F401
