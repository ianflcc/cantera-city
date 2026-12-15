"""Gramática: (zona, lote, semilla) -> BuildingSpec. Un edificio es un dato, no código."""
from dataclasses import dataclass

import numpy as np

from city.grid import MAX_FLOORS
from city.kit.facade import FacadeStyle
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
    return BuildingSpec(typology, w_bays, d_bays, "rect", floors, (), base, style, palette, program, crown, seed)
