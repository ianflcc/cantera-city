"""Operaciones sobre la ciudad entera: qué distritos reconstruir y control de calidad de la salida."""
import json
import pathlib
import struct
import zlib
from io import BytesIO

import nbtlib

from city.grid import DISTRICTS

ALL_DISTRICTS = [(dx, dz) for dz in range(DISTRICTS) for dx in range(DISTRICTS)]
CHUNKS_PER_DISTRICT = 32  # chunks por lado de un distrito de 512
SAMPLE = ((0, 0), (31, 0), (0, 31), (31, 31), (16, 16))  # chunks que se releen por distrito
DATA_VERSION = 3465  # 1.20.1


def region_path(out: pathlib.Path, dx: int, dz: int) -> pathlib.Path:
    return pathlib.Path(out) / "region" / f"r.{dx}.{dz}.mca"


def load_manifest(out: pathlib.Path) -> dict:
    path = pathlib.Path(out) / "manifest.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def pending(manifest: dict, keys: dict[tuple[int, int], str], out: pathlib.Path,
            only: list[tuple[int, int]] | None = None) -> list[tuple[int, int]]:
    """Distritos que hay que (re)construir: sin entrada, sin región o con otra huella de entradas."""
    todo = []
    for d in only if only is not None else ALL_DISTRICTS:
        entry = manifest.get(f"{d[0]},{d[1]}")
        if entry is None or entry.get("key") != keys[d] or not region_path(out, *d).exists():
            todo.append(d)
    return todo


def read_chunk(path: pathlib.Path, cx: int, cz: int) -> nbtlib.Compound | None:
    """Lee el chunk local (cx, cz) de un archivo `.mca`; `None` si no está escrito."""
    with open(path, "rb") as f:
        f.seek(4 * (cx + cz * 32))
        entry = struct.unpack(">I", f.read(4))[0]
        offset, count = entry >> 8, entry & 0xFF
        if offset == 0 or count == 0:
            return None
        f.seek(offset * 4096)
        length, compression = struct.unpack(">IB", f.read(5))
        data = f.read(length - 1)
    raw = zlib.decompress(data) if compression == 2 else data
    return nbtlib.File.parse(BytesIO(raw))


def check_district(out: pathlib.Path, dx: int, dz: int) -> list[str]:
    """Problemas de un distrito: región ausente o chunks de muestra ilegibles o de otra versión."""
    path = region_path(out, dx, dz)
    if not path.exists():
        return ["falta el archivo de región"]
    problems = []
    for cx, cz in SAMPLE:
        try:
            chunk = read_chunk(path, cx, cz)
        except Exception as e:  # archivo truncado o NBT corrupto
            problems.append(f"chunk ({cx},{cz}) ilegible: {e}")
            continue
        if chunk is None:
            problems.append(f"chunk ({cx},{cz}) sin escribir")
        elif int(chunk.get("DataVersion", 0)) != DATA_VERSION:
            problems.append(f"chunk ({cx},{cz}) con DataVersion {int(chunk.get('DataVersion', 0))}")
    return problems


def qa_report(out: pathlib.Path) -> tuple[str, int]:
    """Texto Markdown del informe y cantidad total de problemas (regiones, chunks y `issues`)."""
    out = pathlib.Path(out)
    manifest = load_manifest(out)
    rows, total = [], 0
    regions = sum(region_path(out, *d).exists() for d in ALL_DISTRICTS)
    if regions != len(ALL_DISTRICTS):
        total += len(ALL_DISTRICTS) - regions
    for dx, dz in ALL_DISTRICTS:
        entry = manifest.get(f"{dx},{dz}")
        problems = check_district(out, dx, dz)
        issues = entry["issues"] if entry else 0
        total += len(problems) + issues + (0 if entry else 1)
        rows.append(f"| {dx},{dz} | {entry['fingerprint'] if entry else '-'} | "
                    f"{entry['issues'] if entry else '-'} | {'; '.join(problems) or 'ok'} |")
    head = [f"# Informe de calidad", "", f"- Archivos de región: {regions} de {len(ALL_DISTRICTS)}",
            f"- Problemas en total: {total}", "", "| Distrito | fingerprint | issues | Lectura de chunks |", "|---|---|---|---|"]
    return "\n".join(head + rows) + "\n", total
