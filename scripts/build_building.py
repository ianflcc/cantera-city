"""Uso: python scripts/build_building.py <tipologia> <semilla> [lado] -> out/<tipologia>-<semilla>.png/.litematic"""
import pathlib
import sys

from city import assemble, grammar
from city.grid import BAY, GROUND_Y

LOTS = {"casa": (5, 5), "adosada": (6, 5), "apartamentos": (7, 7), "mixto": (7, 6), "torre": (9, 9), "hotel": (8, 8)}

typology, seed = sys.argv[1], int(sys.argv[2])
facing = sys.argv[3] if len(sys.argv) > 3 else "south"
spec = grammar.spec_for(typology, LOTS[typology], seed)
w = assemble.build_one(spec, facing)
out = pathlib.Path("out")
out.mkdir(exist_ok=True)
name = f"{typology}-{seed}"
w.render(str(out / f"{name}.png"), view="iso", angle=0)
w.render(str(out / f"{name}-corte.png"), view="slice", y=GROUND_Y + BAY + 1)
w.save(str(out / f"{name}.litematic"))
print(spec)
print(w.check(gameplay=True))
