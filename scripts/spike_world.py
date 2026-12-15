"""Fase 0: mide la semántica de y, versión, tiempo, memoria y disco de save_world."""
import gzip
import pathlib
import shutil
import struct
import time
import zlib

import cantera as c
import nbtlib
import numpy as np

OUT = pathlib.Path("out/spike")
MCV = "1.20.1"
rows: list[tuple[str, str, str]] = []


def row(test: str, key: str, value) -> None:
    rows.append((test, key, str(value)))
    print(f"{test:4} {key:38} {value}", flush=True)


def reset() -> None:
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)


def dir_mb(p: pathlib.Path) -> float:
    return round(sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) / 1e6, 1)


def read_chunk(mca: pathlib.Path, cx: int, cz: int):
    data = mca.read_bytes()
    off = 4 * ((cx & 31) + (cz & 31) * 32)
    entry = struct.unpack(">I", data[off:off + 4])[0]
    if entry == 0:
        return None
    sector, = (entry >> 8,)
    start = sector * 4096
    length, ctype = struct.unpack(">IB", data[start:start + 5])
    raw = data[start + 5:start + 4 + length]
    raw = zlib.decompress(raw) if ctype == 2 else gzip.decompress(raw)
    import io
    return nbtlib.File.parse(io.BytesIO(raw))


def block_ys(world: pathlib.Path, block: str, cx=0, cz=0) -> list[int]:
    chunk = read_chunk(world / "region" / "r.0.0.mca", cx, cz)
    ys = []
    for sec in chunk["sections"]:
        pal = [str(p["Name"]) for p in sec["block_states"]["palette"]]
        if f"minecraft:{block}" not in pal:
            continue
        idx = pal.index(f"minecraft:{block}")
        arr = sec["block_states"].get("data")
        sy = int(sec["Y"])
        if arr is None:  # sección uniforme
            ys.append(sy * 16)
            continue
        bits = max(4, (len(pal) - 1).bit_length())
        per = 64 // bits
        longs = [int(v) & 0xFFFFFFFFFFFFFFFF for v in arr]
        for n in range(4096):
            v = (longs[n // per] >> ((n % per) * bits)) & ((1 << bits) - 1)
            if v == idx:
                ys.append(sy * 16 + (n >> 8))
    return ys


# (a) y_offset
for k in (0, -64, 64):
    reset()
    w = c.World()
    w.set((0, 0, 0), "gold_block")
    w.set((0, 64, 0), "gold_block")
    w.save_world(str(OUT), y_offset=k, backup=False)
    row("a", f"y_offset={k}: oro en y=0,64 -> y real", sorted(block_ys(OUT, "gold_block")))

# (b) versiones
vs = c.versions()
row("b", "versiones disponibles", ", ".join(vs))
for v in ("1.20.1", "1.20.6", "1.21.11", vs[-1]):
    try:
        wv = c.World(version=v)
        wv.set((0, 0, 0), "stone")
        row("b", f"World(version={v!r})", "ok")
    except Exception as e:  # noqa: BLE001
        row("b", f"World(version={v!r})", f"ERROR {e}")


# (c) y (d) distrito de 512x512
def district(bottom: int, label: str, top_y: int = 64, offset: int = -64) -> pathlib.Path:
    reset()
    t0 = time.time()
    w = c.World(version=MCV)
    h = np.full((512, 512), top_y, dtype=np.int32)
    w.terrain(h, top="grass_block", fill="dirt", deep="stone", depth=3, bottom=bottom)
    t_build = time.time() - t0
    st = w.stats()
    t1 = time.time()
    w.save_world(str(OUT), y_offset=offset, backup=False, version=MCV)
    t_save = time.time() - t1
    row(label, "construir (s)", round(t_build, 2))
    row(label, "stats", st)
    row(label, "save_world (s)", round(t_save, 2))
    row(label, "region/ (MB)", dir_mb(OUT / "region"))
    return OUT


district(0, "c")
w0 = OUT
# (e) reescritura sobre mundo existente
w = c.World()
w.terrain(np.full((512, 512), 64, dtype=np.int32), top="grass_block", fill="dirt", deep="stone", depth=3, bottom=0)
w.box((10, 65, 10), (30, 90, 30), "stone_bricks")
t = time.time()
w.save_world(str(OUT), y_offset=-64, backup=False, version=MCV)
row("e", "re-save backup=False (s)", round(time.time() - t, 2))
row("e", "region/ (MB) tras re-save", dir_mb(OUT / "region"))
row("e", "carpetas region.backup-*", len(list(OUT.glob("region.backup-*"))))
# backup=True deja carpeta
w.save_world(str(OUT), y_offset=-64, backup=True, version=MCV)
row("e", "backup=True crea carpetas", len(list(OUT.glob("region.backup-*"))))

# (f) level.dat
lv = nbtlib.load(str(OUT / "level.dat"))
d = lv["Data"]
for key in ("Version", "DataVersion", "LevelName", "version", "SpawnX", "SpawnY", "SpawnZ", "WorldGenSettings", "generatorName"):
    if key in d:
        v = d[key]
        row("f", f"level.dat Data.{key}", str(v)[:90])
row("f", "level.dat claves", ", ".join(d.keys()))

# (g) distrito denso: 16 manzanas de 110x110 con 60 m de edificio hueco con pisos
reset()
w = c.World(version=MCV)
w.terrain(np.full((512, 512), 64, dtype=np.int32), top="grass_block", fill="dirt", deep="stone", depth=3, bottom=0)
mixp = c.mix({"white_concrete": 5, "glass": 3, "gray_concrete": 2}, seed=1)
t = time.time()
for bx in range(4):
    for bz in range(4):
        x0, z0 = bx * 128 + 18, bz * 128 + 18
        w.box((x0, 65, z0), (x0 + 109, 124, z0 + 109), mixp, hollow=True)
        for fl in range(65, 125, 5):
            w.box((x0, fl, z0), (x0 + 109, fl, z0 + 109), "stone")
row("g", "construir denso (s)", round(time.time() - t, 2))
row("g", "stats denso", w.stats())
t = time.time()
w.save_world(str(OUT), y_offset=-64, backup=False, version=MCV)
row("g", "save_world denso (s)", round(time.time() - t, 2))
row("g", "region/ denso (MB)", dir_mb(OUT / "region"))
lv = nbtlib.load(str(OUT / "level.dat"))["Data"]
row("g", "level.dat con version=1.20.1: Version", lv["Version"]["Name"])
row("g", "level.dat SpawnY", lv["SpawnY"])

# (d) relleno poco profundo
district(40, "d")

out = pathlib.Path("out/spike_table.md")
out.write_text("| Prueba | Medida | Valor |\n|---|---|---|\n" + "\n".join(f"| {a} | {b} | {c_} |" for a, b, c_ in rows), encoding="utf-8")
