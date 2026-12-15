"""Pipeline de un distrito: terreno, calles, edificios, parques, mobiliario y escritura a mundo."""
import functools
import hashlib
import json
import pathlib
import time
from dataclasses import asdict, dataclass

import cantera as c

from city.assemble import assemble
from city.grammar import make_spec
from city.grid import MC_VERSION, Y_OFFSET
from city.urban import parks, props, streets
from city.urban.plan import CENTER, ZONES, LotPlan, plan_district, split_block, zone_map

PLAZA_BLOCK = (CENTER, CENTER)  # manzana del centro de la ciudad
PLAZA_MIN_BAYS = 7  # la plaza mide 31 bloques
LEVEL_NAME = "Cantera City"
SOURCE = pathlib.Path(__file__).parent


@dataclass
class DistrictResult:
    dx: int
    dz: int
    fingerprint: str
    blocks: int
    seconds: float
    issues: int
    key: str = ""  # entradas del plan: cambia si cambia la semilla, el plan o el código


def lot_seed(seed: int, lot: LotPlan) -> int:
    return (seed * 73856093 ^ lot.x0 * 19349663 ^ lot.z0 * 83492791) & 0x7FFFFFFF


def district_lots(dx: int, dz: int, seed: int, blocks: int = 4) -> list[LotPlan]:
    """Lotes del distrito; con `blocks` < 4 solo las primeras manzanas (pruebas)."""
    return [lot for lot in plan_district(dx, dz, seed)
            if lot.block[0] < dx * 4 + blocks and lot.block[1] < dz * 4 + blocks]


def plaza_lot(seed: int) -> LotPlan | None:
    """El lote más grande de la manzana central, que se convierte en plaza (primero en orden, si empatan)."""
    bx, bz = PLAZA_BLOCK
    lots = [lot for lot in split_block(bx, bz, ZONES[zone_map(seed)[bz, bx]], seed)
            if min(lot.w_bays, lot.d_bays) >= PLAZA_MIN_BAYS]
    return max(lots, key=lambda lot: lot.w_bays * lot.d_bays, default=None)


def plaza_center(seed: int) -> tuple[int, int] | None:
    lot = plaza_lot(seed)
    return None if lot is None else parks.park_center(lot)


def _build_lot(w: c.World, lot: LotPlan, seed: int, plaza: LotPlan | None) -> None:
    if lot == plaza:
        parks.plaza(w, parks.park_center(lot))
        return
    s = lot_seed(seed, lot)
    dims = (lot.w_bays, lot.d_bays) if lot.facing in ("south", "north") else (lot.d_bays, lot.w_bays)
    spec = make_spec(lot.zone, dims, s)
    if spec.typology == "park":
        parks.build(w, lot, s)
    else:
        assemble(w, spec, (lot.x0, lot.z0), lot.facing)


def build_key(dx: int, dz: int, seed: int, blocks: int = 4) -> str:
    """Huella barata de lo que determina el distrito: semilla, lotes y código fuente del paquete."""
    plan = repr((dx, dz, seed, blocks, district_lots(dx, dz, seed, blocks)))
    return hashlib.sha256((plan + _source_hash()).encode()).hexdigest()[:16]


@functools.cache
def _source_hash() -> str:
    h = hashlib.sha256()
    for f in sorted(SOURCE.rglob("*.py")):
        h.update(f.read_bytes())
    return h.hexdigest()


def build_world(dx: int, dz: int, seed: int, blocks: int = 4) -> tuple[c.World, list[LotPlan]]:
    w = c.World(version=MC_VERSION)
    streets.paint_ground(w, dx, dz, blocks)
    lots = district_lots(dx, dz, seed, blocks)
    plaza = plaza_lot(seed)
    for lot in lots:
        _build_lot(w, lot, seed, plaza)
    props.place(w, lots, dx, dz, seed)
    w.connect()
    return w, lots


def build_district(dx: int, dz: int, seed: int, out: pathlib.Path, blocks: int = 4,
                   manifest: bool = True) -> DistrictResult:
    t0 = time.perf_counter()
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    w, _ = build_world(dx, dz, seed, blocks)
    report = w.check(gameplay=True, floating=False)
    issues = sum(report.totals.values())
    fingerprint = w.fingerprint()
    stats = w.stats()
    w.render(str(out / f"district-{dx}-{dz}.png"), view="top", size=(1024, 1024))
    w.save_world(str(out), version=MC_VERSION, y_offset=Y_OFFSET, backup=False, level_name=LEVEL_NAME)
    w.compact()
    result = DistrictResult(dx, dz, fingerprint, stats.blocks, round(time.perf_counter() - t0, 2), issues,
                            build_key(dx, dz, seed, blocks))
    if manifest:
        update_manifest(out, result)
    return result


def update_manifest(out: pathlib.Path, result: DistrictResult) -> None:
    path = out / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    manifest[f"{result.dx},{result.dz}"] = asdict(result)
    path.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
