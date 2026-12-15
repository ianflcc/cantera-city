import json

import pytest

from city.export import build_district, build_world, plaza_center, plaza_lot
from city.grid import GROUND_Y
from city.urban.plan import CENTER


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("world")
    return out, build_district(0, 0, 7, out, blocks=1)


def test_district_writes_region(built):
    out, _ = built
    assert (out / "region" / "r.0.0.mca").exists()
    assert (out / "level.dat").exists()


def test_manifest_has_fingerprint(built):
    out, result = built
    entry = json.loads((out / "manifest.json").read_text(encoding="utf-8"))["0,0"]
    assert entry["fingerprint"] == result.fingerprint and len(result.fingerprint) > 8
    assert entry["blocks"] == result.blocks > 0


def test_rebuild_idempotent(built, tmp_path):
    out, first = built
    again = build_district(0, 0, 7, out, blocks=1)
    assert again.fingerprint == first.fingerprint
    assert not list(out.glob("region.backup-*"))


def test_district_check_clean(built):
    assert built[1].issues == 0


def test_seed_changes_district():
    a, _ = build_world(0, 0, 1, blocks=1)
    b, _ = build_world(0, 0, 2, blocks=1)
    assert a.fingerprint() != b.fingerprint()


def test_plaza_in_central_block():
    lot = plaza_lot(7)
    assert lot is not None and lot.block == (CENTER, CENTER) and min(lot.w_bays, lot.d_bays) >= 7
    w, _ = build_world(CENTER // 4, CENTER // 4, 7, blocks=1)
    cx, cz = plaza_center(7)
    assert w.get((cx, GROUND_Y + 4, cz)).name == "minecraft:sea_lantern"


def test_core_district_check_clean(tmp_path):
    result = build_district(CENTER // 4, CENTER // 4, 7, tmp_path, blocks=1)  # manzana central: torres y plaza
    assert result.issues == 0
