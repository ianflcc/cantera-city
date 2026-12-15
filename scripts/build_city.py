"""Uso: python scripts/build_city.py [--jobs N] [--only dx,dz ...] [--seed S] [--out carpeta]

Un proceso por distrito; cada uno escribe su propio mundo temporal y el proceso principal
mueve el archivo de región a `out/region` y actualiza `manifest.json` (sin carreras).
Solo reconstruye los distritos cuya huella de entradas cambió o a los que les falta la región.
"""
import argparse
import pathlib
import shutil
import time
from concurrent.futures import ProcessPoolExecutor

import nbtlib

from city import cityops
from city.export import build_district, build_key, plaza_center, update_manifest
from city.grid import GROUND_Y, Y_OFFSET


def _worker(dx: int, dz: int, seed: int, tmp: pathlib.Path):
    return build_district(dx, dz, seed, tmp / f"d{dx}_{dz}", manifest=False)


def _set_spawn(out: pathlib.Path, seed: int) -> None:
    """`save_world` deja el spawn sobre lo más alto construido; se mueve a la plaza central."""
    center = plaza_center(seed)
    if center is None:
        return
    level = nbtlib.load(out / "level.dat")
    data = level["Data"]
    data["SpawnX"], data["SpawnY"], data["SpawnZ"] = (nbtlib.Int(center[0]), nbtlib.Int(GROUND_Y + 1 + Y_OFFSET),
                                                      nbtlib.Int(center[1]))
    level.save()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--only", nargs="*", default=None, help="distritos dx,dz")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", type=pathlib.Path, default=pathlib.Path("out/city"))
    args = ap.parse_args()
    out, tmp = args.out, args.out / "_parts"
    only = None if args.only is None else [tuple(map(int, s.split(","))) for s in args.only]
    keys = {d: build_key(*d, args.seed) for d in cityops.ALL_DISTRICTS}
    todo = cityops.pending(cityops.load_manifest(out), keys, out, only)
    print(f"{len(todo)} distritos por construir de {len(only) if only is not None else len(cityops.ALL_DISTRICTS)}")
    (out / "region").mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for result in pool.map(_worker, *zip(*[(*d, args.seed, tmp) for d in todo])) if todo else []:
            part = tmp / f"d{result.dx}_{result.dz}"
            shutil.move(part / "region" / f"r.{result.dx}.{result.dz}.mca", cityops.region_path(out, result.dx, result.dz))
            shutil.move(part / f"district-{result.dx}-{result.dz}.png", out / f"district-{result.dx}-{result.dz}.png")
            if not (out / "level.dat").exists():
                shutil.copy(part / "level.dat", out / "level.dat")
            update_manifest(out, result)
            print(result, flush=True)
    shutil.rmtree(tmp, ignore_errors=True)
    if (out / "level.dat").exists():
        _set_spawn(out, args.seed)
    print(f"listo en {time.perf_counter() - t0:.0f} s")


if __name__ == "__main__":
    main()
