import json
import struct
import zlib
from io import BytesIO

import nbtlib
from nbtlib import Compound, Int

from city import cityops

N = len(cityops.ALL_DISTRICTS)


def _fake_region(path, data_version=cityops.DATA_VERSION):
    """Región mínima: los cinco chunks de muestra, con compresión zlib."""
    chunks = bytearray(8192)
    body = bytearray()
    sectors = 2
    for cx, cz in cityops.SAMPLE:
        buf = BytesIO()
        nbtlib.File(Compound({"DataVersion": Int(data_version)})).write(buf)
        raw = zlib.compress(buf.getvalue())
        rec = struct.pack(">IB", len(raw) + 1, 2) + raw
        rec += bytes(-len(rec) % 4096)
        struct.pack_into(">I", chunks, 4 * (cx + cz * 32), (sectors << 8) | (len(rec) // 4096))
        sectors += len(rec) // 4096
        body += rec
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(bytes(chunks) + bytes(body))


def _city(tmp_path, keys, skip=()):
    manifest = {}
    for d in cityops.ALL_DISTRICTS:
        manifest[f"{d[0]},{d[1]}"] = {"dx": d[0], "dz": d[1], "fingerprint": f"fp{d}", "blocks": 1,
                                      "seconds": 1.0, "issues": 0, "key": keys[d]}
        if d not in skip:
            _fake_region(cityops.region_path(tmp_path, *d))
    (tmp_path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return manifest


def test_incremental_skips_unchanged(tmp_path):
    keys = {d: f"k{d}" for d in cityops.ALL_DISTRICTS}
    manifest = _city(tmp_path, keys)
    assert len(manifest) == len(cityops.ALL_DISTRICTS)
    assert cityops.pending(manifest, keys, tmp_path) == []
    keys[(2, 3)] = "otra"  # cambia la entrada de un distrito
    assert cityops.pending(manifest, keys, tmp_path) == [(2, 3)]
    assert cityops.pending(manifest, keys, tmp_path, only=[(0, 0)]) == []
    cityops.region_path(tmp_path, 0, 0).unlink()  # una región perdida también se rehace
    assert cityops.pending(manifest, keys, tmp_path) == [(0, 0), (2, 3)]


def test_qa_flags_missing_region(tmp_path):
    keys = {d: f"k{d}" for d in cityops.ALL_DISTRICTS}
    _city(tmp_path, keys, skip=[(5, 5)])
    report, problems = cityops.qa_report(tmp_path)
    assert f"{N - 1} de {N}" in report and problems >= 1
    assert "| 5,5 |" in report and "falta el archivo de región" in report


def test_qa_clean_city(tmp_path):
    keys = {d: f"k{d}" for d in cityops.ALL_DISTRICTS}
    _city(tmp_path, keys)
    report, problems = cityops.qa_report(tmp_path)
    assert problems == 0 and f"{N} de {N}" in report


def test_qa_flags_wrong_data_version(tmp_path):
    keys = {d: f"k{d}" for d in cityops.ALL_DISTRICTS}
    _city(tmp_path, keys)
    _fake_region(cityops.region_path(tmp_path, 1, 1), data_version=4000)
    assert "DataVersion 4000" in cityops.qa_report(tmp_path)[0]
