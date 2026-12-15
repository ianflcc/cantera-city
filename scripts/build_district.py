"""Uso: python scripts/build_district.py <dx> <dz> [semilla] [carpeta] -> escribe el distrito en el mundo."""
import pathlib
import sys

from city.export import build_district

dx, dz = int(sys.argv[1]), int(sys.argv[2])
seed = int(sys.argv[3]) if len(sys.argv) > 3 else 7
out = pathlib.Path(sys.argv[4]) if len(sys.argv) > 4 else pathlib.Path("out/world")
print(build_district(dx, dz, seed, out))
