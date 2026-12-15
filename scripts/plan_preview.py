"""Uso: python scripts/plan_preview.py [semilla] -> out/plan.png (ciudad entera, una capa: zona y borde de lote)."""
import pathlib
import sys

import cantera as c

from city.grid import BLOCK, CITY, GROUND_Y, MC_VERSION
from city.urban.plan import BAY, BLOCKS, ZONES, plan_district, zone_map

COLORS = {"core": "red_concrete", "commercial": "orange_concrete", "res_high": "yellow_concrete",
          "res_low": "lime_concrete", "park": "green_concrete"}

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 7
w = c.World(version=MC_VERSION)
w.box((0, GROUND_Y, 0), (CITY - 1, GROUND_Y, CITY - 1), "gray_concrete")  # calles
zones = zone_map(seed)
for bz in range(BLOCKS):
    for bx in range(BLOCKS):
        w.box((bx * BLOCK + 18, GROUND_Y, bz * BLOCK + 18), ((bx + 1) * BLOCK - 1, GROUND_Y, (bz + 1) * BLOCK - 1),
              COLORS[ZONES[zones[bz, bx]]])
for dz in range(BLOCKS // 4):
    for dx in range(BLOCKS // 4):
        for lot in plan_district(dx, dz, seed):
            x1, z1 = lot.x0 + lot.w_bays * BAY - 1, lot.z0 + lot.d_bays * BAY - 1
            w.box((lot.x0, GROUND_Y, lot.z0), (x1, GROUND_Y, lot.z0), "white_concrete")
            w.box((lot.x0, GROUND_Y, lot.z0), (lot.x0, GROUND_Y, z1), "white_concrete")
out = pathlib.Path("out")
out.mkdir(exist_ok=True)
w.render(str(out / "plan.png"), view="top", size=(1536, 1536))
