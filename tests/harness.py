"""Arnés de pruebas de encaje: todo módulo del kit debe pasar assert_module."""
from typing import Callable

import cantera as c

from city.grid import BAY, FLOOR, MC_VERSION
from city.kit.base import ModuleSpec
from city.palette import PALETTES, Palette

Build = Callable[[Palette], c.Template]


def _plinth(w: c.World, size: int = 80) -> None:
    w.box((-size, -1, -size), (size, -1, size), "stone")


def expected_size(spec: ModuleSpec) -> tuple[int, int, int]:
    return (spec.w_bays * BAY, spec.floors * FLOOR, spec.depth)


def assert_module(build: Build, spec: ModuleSpec) -> None:
    exp = expected_size(spec)
    for p in PALETTES.values():
        t = build(p)
        assert tuple(t.size) == exp, f"{spec.name}/{p.name}: tamaño {tuple(t.size)} != {exp}"
        assert tuple(t.anchor) == (spec.w_bays * BAY // 2, 0, 0), f"{spec.name}: ancla {tuple(t.anchor)}"
        for rot in (0, 90, 180, 270):
            w = c.World(version=MC_VERSION)
            _plinth(w)
            box = w.paste(t, (0, 0, 0), rotate=rot)
            sx, sy, sz = box.size
            want = (exp[0], exp[1], exp[2]) if rot in (0, 180) else (exp[2], exp[1], exp[0])
            assert (sx, sy, sz) == want, f"{spec.name}/{p.name} rot {rot}: huella {(sx, sy, sz)} != {want}"
            if rot == 0:
                report = w.check(gameplay=True, floating=False)
                assert report.ok, f"{spec.name}/{p.name}:\n{report}"


def assert_pair(a: Build, b: Build, spec_a: ModuleSpec, spec_b: ModuleSpec) -> None:
    for p in PALETTES.values():
        w = c.World(version=MC_VERSION)
        _plinth(w)
        wa = spec_a.w_bays * BAY
        w.paste(a(p), (wa // 2, 0, 0))
        w.paste(b(p), (wa + spec_b.w_bays * BAY // 2, 0, 0))
        report = w.check(gameplay=True, floating=False)
        assert report.ok, f"{spec_a.name}+{spec_b.name}/{p.name}:\n{report}"


def dark_in_footprint(spec, w: c.World, box) -> list[tuple[int, int, int]]:
    """Celdas oscuras dentro de la huella de cada piso (el aire exterior y los salientes no cuentan)."""
    import numpy as np

    from city import assemble, qa
    from city.grid import GROUND_Y

    f = assemble.frame(spec, (assemble.MARGIN, assemble.MARGIN), "south")
    (x0, z0), (x1, z1) = f(0, 0), f(spec.w_bays * BAY - 1, spec.d_bays * BAY - 1)
    region = ((min(x0, x1), GROUND_Y, min(z0, z1)), (max(x0, x1), box.max[1], max(z0, z1)))
    masks, bad = {}, []
    for x, y, z in qa.dark_cells(w, region):
        k = (y - GROUND_Y) // FLOOR
        if k not in masks:
            masks[k] = assemble.footprint(spec, k) if k < spec.floors else np.zeros((spec.w_bays, spec.d_bays), bool)
        if masks[k][(x - min(x0, x1)) // BAY, (z - min(z0, z1)) // BAY]:
            bad.append((x, y, z))
    return bad
