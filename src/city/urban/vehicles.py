"""Plantillas compactas para el tráfico de las calles."""
import cantera as c

from city.grid import MC_VERSION


def _template(draw, size):
    w = c.World(version=MC_VERSION)
    draw(w)
    return w.copy(((0, 0, 0), (size[0] - 1, size[1] - 1, size[2] - 1)), anchor=(0, 0, 0))


def _car(color, roof=None, taxi=False, police=False):
    def draw(w):
        w.box((0, 0, 0), (1, 0, 3), "black_concrete")
        w.box((0, 1, 0), (1, 1, 3), color)
        w.box((0, 2, 1), (1, 2, 2), "light_blue_stained_glass")
        w.box((0, 2, 0), (1, 2, 0), roof or color)
        w.box((0, 2, 3), (1, 2, 3), roof or color)
        w.set((0, 1, 0), "redstone_lamp")
        w.set((1, 1, 0), "redstone_lamp")
        w.set((0, 1, 3), "sea_lantern")
        w.set((1, 1, 3), "sea_lantern")
        if taxi:
            w.set((0, 2, 1), "yellow_concrete")
        if police:
            w.set((0, 3, 1), "redstone_lamp")
            w.set((1, 3, 1), "blue_concrete")
    return draw


def _long(color, length, bus=False):
    def draw(w):
        w.box((0, 0, 0), (1, 0, length - 1), "black_concrete")
        w.box((0, 1, 0), (1, 1, length - 1), color)
        w.box((0, 2, 1), (1, 2, length - 2), "light_blue_stained_glass")
        w.box((0, 2, 0), (1, 2, 0), color)
        w.box((0, 2, length - 1), (1, 2, length - 1), color)
        w.set((0, 1, length - 1), "sea_lantern")
        w.set((1, 1, length - 1), "sea_lantern")
        if bus:
            w.box((0, 3, 0), (1, 3, length - 1), "yellow_concrete")
    return draw


TEMPLATES = {
    "sedan": (_car("blue_concrete"), (2, 3, 4)),
    "hatchback": (_car("green_concrete"), (2, 3, 4)),
    "taxi": (_car("yellow_concrete", taxi=True), (2, 3, 4)),
    "pickup": (_long("red_concrete", 6), (2, 3, 6)),
    "police": (_car("white_concrete", "black_concrete", police=True), (2, 4, 4)),
    "bus": (_long("blue_concrete", 9, bus=True), (2, 4, 9)),
}


def build_templates() -> dict[str, c.Template]:
    return {name: _template(*args) for name, args in TEMPLATES.items()}
