"""Gramática: (zona, lote, semilla) -> BuildingSpec. Un edificio es un dato, no código."""
from dataclasses import dataclass

import numpy as np

from city.grid import MAX_FLOORS
from city.kit.facade import FacadeStyle
from city.kit.ground import core_bays
from city.palette import PALETTES


@dataclass(frozen=True)
class TypologyRule:
    min_lot: tuple[int, int]  # lote mínimo en crujías
    floors: tuple[int, int]
    zones: tuple[str, ...]
    max_footprint: tuple[int, int] = (99, 99)


TYPOLOGIES: dict[str, TypologyRule] = {
    "casa": TypologyRule((4, 4), (1, 3), ("res_low",), (6, 6)),
    "adosada": TypologyRule((4, 4), (2, 4), ("res_low", "res_high"), (8, 6)),
    "apartamentos": TypologyRule((5, 5), (4, 12), ("res_high", "commercial", "core")),
    "mixto": TypologyRule((5, 5), (5, 14), ("commercial", "core", "res_high")),
    "torre": TypologyRule((8, 8), (13, MAX_FLOORS), ("core",)),
    "hotel": TypologyRule((7, 7), (8, 25), ("core", "commercial")),
}
_BASE = {"casa": "house", "adosada": "house", "apartamentos": "lobby", "mixto": "retail",
         "torre": "lobby", "hotel": "lobby"}


def strips(n: int, m: int) -> list[tuple[str, int]]:
    """Franjas (band, profundidad) y pasillos (corr, 1) alejándose del núcleo, hasta cubrir n filas."""
    out: list[tuple[str, int]] = []
    r = n
    while r > 0:
        d = min(m, r)
        r -= d
        if r == 1 and d < 3:
            d += 1
            r = 0
        out.append(("band", d))
        if r > 0:
            out.append(("corr", 1))
            r -= 1
    return out


def shape_fits(shape: str, w_bays: int, d_bays: int) -> bool:
    """¿Cabe la forma en una huella de w×d crujías con cualquier programa (franjas de 1, 2 o 3)?

    L: recorta la esquina noreste (franjas exteriores del norte). U: abre el lado este en las franjas
    contiguas al núcleo. Patio: vacía el centro de la franja norte contigua al núcleo. Siempre quedan
    el pasillo del núcleo y, tras el recorte, una franja de pasillo que cierra el vano.
    """
    if shape == "rect":
        return True
    bx, bz = core_bays(w_bays, d_bays)
    right = w_bays - bx - 2
    north, south = bz, d_bays - bz - 2
    ok = lambda n, k: all(len(strips(n, m)) >= k for m in (1, 2, 3))  # noqa: E731
    if shape == "L":
        return right >= 4 and ok(north, 3)
    if shape == "U":
        return right >= 2 and ok(north, 3) and ok(south, 3)
    if shape == "court":
        return right >= 4 and ok(north, 2)
    return False


def max_inset(w_bays: int, d_bays: int) -> int:
    """Retranqueo acumulado máximo (crujías por lado) que deja al menos 2 crujías de cada lado del núcleo."""
    bx, bz = core_bays(w_bays, d_bays)
    return max(0, min(bx, bz, w_bays - bx - 2, d_bays - bz - 2) - 2)


@dataclass(frozen=True)
class BuildingSpec:
    typology: str
    w_bays: int
    d_bays: int
    shape: str
    floors: int
    tiers: tuple[tuple[int, int], ...]
    base: str
    facade: FacadeStyle
    palette: str
    program: tuple[str, ...]
    crown: str
    seed: int


def pick_typology(zone: str, lot: tuple[int, int], rng) -> str:
    if zone == "park":
        return "park"
    fits = [n for n, r in TYPOLOGIES.items()
            if zone in r.zones and lot[0] >= r.min_lot[0] and lot[1] >= r.min_lot[1]]
    if fits:
        return fits[int(rng.integers(len(fits)))]
    return "casa" if lot[0] >= 4 and lot[1] >= 4 else "park"


def make_spec(zone: str, lot: tuple[int, int], seed: int) -> BuildingSpec:
    rng = np.random.default_rng(seed)
    return spec_for(pick_typology(zone, lot, rng), lot, seed)


def spec_for(typology: str, lot: tuple[int, int], seed: int) -> BuildingSpec:
    rng = np.random.default_rng(seed + 1_000_003)
    style = FacadeStyle(window=("narrow", "wide")[int(rng.integers(2))], balconies=bool(rng.integers(2)),
                        pilasters=bool(rng.integers(2)), bands=bool(rng.integers(2)))
    palette = sorted(PALETTES)[int(rng.integers(len(PALETTES)))]
    if typology == "park":
        return BuildingSpec("park", lot[0], lot[1], "rect", 0, (), "none", style, palette, (), "flat", seed)
    rule = TYPOLOGIES[typology]
    w_bays = min(lot[0] - 1, rule.max_footprint[0])
    d_bays = min(lot[1] - 1, rule.max_footprint[1])
    floors = int(rng.integers(rule.floors[0], rule.floors[1] + 1))
    base = _BASE[typology]
    if typology in ("apartamentos", "mixto") and rng.random() < 0.15:
        base = "garage"
    upper = {"casa": "apartment", "adosada": "apartment", "apartamentos": "apartment",
             "torre": "office", "hotel": "suite",
             "mixto": ("apartment", "office")[int(rng.integers(2))]}[typology]
    program = (base,) + (upper,) * (floors - 1)
    crown = ("crown", "antenna")[int(rng.integers(2))] if typology == "torre" else ("flat", "equipment")[int(rng.integers(2))]
    extra = np.random.default_rng(seed + 3_000_003)  # flujo propio: gimnasio, restaurante y jardín no alteran el resto
    roll_prog, roll_roof = extra.random(), extra.random()
    if typology in ("hotel", "mixto", "torre") and floors >= 6 and roll_prog < 0.3:
        program = program[:2] + (("gym", "restaurant")[roll_prog < 0.15],) + program[3:]
    if floors <= 14 and roll_roof < 0.2:
        crown = "garden"
    shape, tiers = _shape_and_tiers(typology, w_bays, d_bays, floors, seed)
    return BuildingSpec(typology, w_bays, d_bays, shape, floors, tiers, base, style, palette, program, crown, seed)


def _shape_and_tiers(typology: str, w: int, d: int, floors: int, seed: int) -> tuple[str, tuple[tuple[int, int], ...]]:
    """Forma y retranqueos de la huella (w×d crujías); flujo aleatorio propio para no alterar el resto."""
    rng = np.random.default_rng(seed + 2_000_003)
    roll = rng.random()
    if floors < 2 or typology in ("casa", "adosada"):
        return "rect", ()
    if typology in ("torre", "hotel") and floors >= 14 and roll < 0.5:
        n = min(max_inset(w, d), 1 + (floors >= 28))
        return "rect", tuple((floors * (i + 1) // (n + 1), 1) for i in range(n))
    fits = [s for s in ("L", "U", "court") if shape_fits(s, w, d)]
    if fits and roll < 0.85:
        return fits[int(rng.integers(len(fits)))], ()
    return "rect", ()
