# cantera-city Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Generar una ciudad moderna de 3072×3072 bloques como carpeta de mundo Java jugable, con interiores amueblados, a partir de un kit de módulos permutables sobre una sola rejilla.

**Architecture:** Un paquete Python `city` que usa `cantera` como dependencia. `grid.py` fija las medidas; `kit/` construye módulos (`Template`) sobre esa rejilla; `grammar.py` genera la descripción de cada edificio con semilla y `assemble.py` la pega; `urban/` traza zonas, lotes, calles y parques; `export.py` escribe un distrito de 512×512 por archivo de región.

**Tech Stack:** Python 3.12, `cantera-mc` (instalado desde `../cantera` con maturin), numpy, pytest, nbtlib (solo QA).

**Spec:** `docs/specs/2026-12-14-cantera-city-design.md`

## Global Constraints

- Medidas (de `grid.py`, nada más define números): `BAY=5`, `FLOOR=5` (1 losa + 4 libres), `PIER=1`, `GROUND_Y=64` (provisional hasta la tarea 2), `MAX_FLOORS=40`, `STREET=18` (acera 4 + calzada 10 + acera 4), `BLOCK=128`, suelo útil por manzana 110 = 22 crujías, `DISTRICT=512`, ciudad 6×6 distritos = 3072×3072.
- Todo módulo ocupa un número entero de crujías por un número entero de pisos; fachadas construidas mirando al sur (+Z); ancla en el centro de la base, sobre la cara exterior de la pared; cada módulo es dueño de su pared cercana (menor x y menor z); puertas interiores en x=2 de la crujía; pasillo = 1 crujía; salientes ≤ 2 bloques.
- Minecraft Java 1.20 o superior; sin bucles sobre bloques sueltos (bucles sobre edificios, pisos y lotes sí); todo determinista por semilla (`fingerprint()` igual).
- Dependencias en una sola dirección: `grid` → `palette` → `kit` → `grammar` → `assemble` → `urban` → `export`.
- No se modifica `../cantera` (repo oficial). Commits locales en `main` de `cantera-city`, uno por tarea, terminados con `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`. Nunca `git push`.
- Se detiene la ejecución para revisión de Ian cada 3 tareas (marcado como **PUNTO DE REVISIÓN**).
- Comandos de prueba (PowerShell, desde `cantera-city/`): `.venv\Scripts\python -m pytest <ruta> -v`.

## Review Focus

1. Lote más chico que el mínimo de cualquier tipología (p. ej. 4×4 crujías en zona centro): `make_spec` cae a casa pequeña o parque, no lanza error. Prueba en tarea 12.
2. Torre más alta (40 pisos + corona): la cota máxima queda ≤ y=319. Prueba en tarea 14.
3. Reconstruir un distrito sobre un mundo ya escrito: mismo resultado, sin acumular carpetas `region.backup-*`. Prueba en tarea 18.
4. Bloque de una paleta que no existe en la versión objetivo (`too_new`): ninguna paleta lo usa. Prueba en tarea 4.
5. Lote de esquina con dos calles, o no cuadrado: la orientación de la fachada es determinista y siempre da a una calle. Prueba en tarea 15.

---

## File Structure

| Archivo | Responsabilidad |
|---|---|
| `src/city/grid.py` | Medidas y conversiones de coordenadas |
| `src/city/palette.py` | `Palette` y las 8 `PALETTES` |
| `src/city/qa.py` | `reachable()` y `dark_cells()`: comprobaciones de juego usadas por pruebas y por el control de calidad |
| `src/city/kit/base.py` | `ModuleSpec`, `start()`, `finish()` |
| `src/city/kit/facade.py` | `FacadeStyle` y las 7 fachadas |
| `src/city/kit/core.py`, `roof.py`, `ground.py` | Núcleos y pasillos; techos y coronas; plantas bajas |
| `src/city/kit/interior/` | `apartment`, `office`, `shop`, `suite` |
| `src/city/grammar.py` | `BuildingSpec`, tipologías, `make_spec()` |
| `src/city/assemble.py` | `assemble()` y `build_one()` |
| `src/city/urban/plan.py`, `streets.py`, `props.py`, `parks.py` | Zonas, lotes, calles, mobiliario, parques |
| `src/city/export.py` | `build_district()`, manifiesto, escritura a mundo |
| `scripts/` | `build_building.py`, `build_district.py`, `build_city.py` |
| `tests/` | Un archivo de pruebas por módulo, más `harness.py` |

---

### Task 1: Entorno y andamiaje

**Files:**
- Create: `pyproject.toml`, `.gitignore`, `.mcp.json`, `README.md`, `src/city/__init__.py`, `tests/test_env.py`

**Interfaces:**
- Produces: paquete importable `city`; venv `.venv` con `cantera` importable; `.mcp.json` que lanza `python -m cantera.mcp` del venv.

- [ ] **Step 1: Escribir `tests/test_env.py`** con `test_cantera_importable` (`import cantera as c; assert len(c.guide()) > 1000`) y `test_city_importable` (`import city`).
- [ ] **Step 2: Crear el venv e instalar.** Ejecutar `python -m venv .venv`, `.venv\Scripts\pip install maturin pytest numpy nbtlib`, luego `.venv\Scripts\maturin develop -m ..\cantera\crates\cantera-py\Cargo.toml` y `.venv\Scripts\pip install -e .`.
- [ ] **Step 3: Escribir `pyproject.toml`** (paquete `city` en `src/`, `pytest` con `testpaths=["tests"]`), `.gitignore` (`.venv/`, `out/`, `__pycache__/`, `.pytest_cache/`), `.mcp.json` y `README.md` con el commit de `cantera` del que depende (`bbc78999f04461ef46040a4bb02fa0acb78b3c2d`) y las instrucciones de instalación.
- [ ] **Step 4: Ejecutar** `.venv\Scripts\python -m pytest tests/test_env.py -v`. Esperado: 2 PASS.
- [ ] **Step 5: Verificar el MCP.** Con `cantera-gui` abierto, llamar `live_status` y `build` con un `box` de prueba; esperado: `GUI: synced`. Anotar el resultado en `README.md`.
- [ ] **Step 6: Commit** `chore: scaffold project, venv and MCP config`.

### Task 2: Fase 0, experimentos de mundo

**Files:**
- Create: `scripts/spike_world.py`, `docs/specs/phase0-findings.md`

**Interfaces:**
- Produces: números medidos que fijan `GROUND_Y`, `y_offset`, `MC_VERSION` (cadena válida para `c.World(version=...)`) y los presupuestos de tiempo, memoria y disco por distrito.

- [ ] **Step 1: Escribir `scripts/spike_world.py`** que mide, en este orden, y lo imprime como tabla: (a) con un bloque de oro en `y=0` y otro en `y=64` y `save_world(out/spike, y_offset=k)` para varios `k`, en qué `y` real de Minecraft quedan (leer el chunk de vuelta con `nbtlib`); (b) una versión válida de `c.World(version=...)` para Java 1.20.x y la más nueva; (c) un distrito de 512×512 con terreno plano a y=64 y piedra hasta el fondo, midiendo segundos, MB de memoria (`w.stats()`) y tamaño de la carpeta `region/`; (d) lo mismo rellenando hasta y=0 en vez de hasta el fondo; (e) cuánto tarda y pesa `save_world` en un mundo ya existente con `backup=False`; (f) que `level.dat` generado abre como mundo (revisar campos con `nbtlib`).
- [ ] **Step 2: Ejecutar** `.venv\Scripts\python scripts\spike_world.py` y pegar la tabla en `docs/specs/phase0-findings.md` con una sección "Decisiones": valor de `GROUND_Y`, de `y_offset`, de `MC_VERSION`, profundidad de relleno elegida, y presupuesto por distrito. Esperado: el documento no contiene ninguna celda vacía.
- [ ] **Step 3: Revisar los riesgos del spec** (sección 7) y actualizar la fila de cada riesgo con el número medido o la decisión tomada.
- [ ] **Step 4: Commit** `docs: record phase 0 measurements and decisions`.

### Task 3: `grid.py`

**Files:**
- Create: `src/city/grid.py`, `tests/test_grid.py`

**Interfaces:**
- Produces: constantes `BAY, FLOOR, PIER, GROUND_Y, MAX_FLOORS, STREET, SIDEWALK, ROAD, BLOCK, BUILDABLE, DISTRICT, DISTRICTS, CITY, MC_VERSION`; `bays(n: int) -> int`; `floor_y(k: int) -> int`; `district_box(dx: int, dz: int) -> tuple[tuple[int,int], tuple[int,int]]` (esquinas incluidas); `block_origin(bx: int, bz: int) -> tuple[int,int]` (esquina del suelo útil: `BLOCK*bx + STREET`).

- [ ] **Step 1: Escribir las pruebas** en `tests/test_grid.py`: `test_relations` afirma `BUILDABLE == 22*BAY == BLOCK - STREET`, `STREET == 2*SIDEWALK + ROAD`, `DISTRICT == 4*BLOCK`, `CITY == DISTRICTS*DISTRICT == 3072`; `test_floor_y` afirma `floor_y(0) == GROUND_Y` y `floor_y(MAX_FLOORS) < 320`; `test_district_box` afirma `district_box(5,5)[1] == (3071, 3071)` y `district_box(1,0)[0] == (512, 0)`; `test_block_origin` afirma `block_origin(0,0) == (18, 18)`.
- [ ] **Step 2: Ejecutar; esperado FAIL** (módulo no existe).
- [ ] **Step 3: Implementar `grid.py`** con los valores de Global Constraints y los de `phase0-findings.md` para `GROUND_Y` y `MC_VERSION`.
- [ ] **Step 4: Ejecutar; esperado PASS.**
- [ ] **Step 5: Commit** `feat: add modular grid constants`.

**PUNTO DE REVISIÓN 1** (tareas 1–3): Ian revisa entorno, hallazgos de la fase 0 y la rejilla.

### Task 4: `palette.py`

**Files:**
- Create: `src/city/palette.py`, `tests/test_palette.py`

**Interfaces:**
- Consumes: `grid.MC_VERSION`.
- Produces: `ROLES = ("wall","pier","trim","glass","slab","roof","floor","light","door")`; `@dataclass(frozen=True) Palette(name: str, **roles)` con un bloque (cadena) por rol; `PALETTES: dict[str, Palette]` con 8 entradas (concreto blanco, gris, arena, ladrillo, cuarzo-vidrio azul, terracota, piedra oscura, madera clara).

- [ ] **Step 1: Escribir pruebas:** `test_eight_palettes`; `test_all_roles_filled`; `test_blocks_exist_in_target_version` que, para cada bloque de cada paleta, hace `w = c.World(version=MC_VERSION); w.set((0,0,0), block)` sin excepción y `w.check()` sin `too_new` (cubre el Review Focus 4).
- [ ] **Step 2: Ejecutar; esperado FAIL.**
- [ ] **Step 3: Implementar** `Palette` y `PALETTES`; usar `c.find_blocks` para confirmar nombres de puertas y vidrios.
- [ ] **Step 4: Ejecutar; esperado PASS.**
- [ ] **Step 5: Commit** `feat: add material palettes`.

### Task 5: Base del kit y arnés de pruebas de encaje

**Files:**
- Create: `src/city/kit/__init__.py`, `src/city/kit/base.py`, `tests/harness.py`, `tests/test_harness.py`

**Interfaces:**
- Consumes: `grid.BAY, FLOOR`; `Palette`.
- Produces: `@dataclass(frozen=True) ModuleSpec(name: str, w_bays: int, depth: int, floors: int)` (`depth` en bloques); `start() -> c.World` (mundo con `MC_VERSION`); `finish(w: c.World, spec: ModuleSpec) -> c.Template` (copia la caja `(0,0,0)`–`(w_bays*BAY-1, floors*FLOOR-1, depth-1)` con ancla `(w_bays*BAY//2, 0, 0)`); en `tests/harness.py`: `assert_module(build: Callable[[Palette], c.Template], spec: ModuleSpec)` y `assert_pair(a, b, spec_a, spec_b)`.
- Convención: la losa de un piso está en `y=0` del módulo y el espacio libre en `y=1..4`; el cielo raso lo pone el piso de arriba o el techo.

- [ ] **Step 1: Escribir `tests/harness.py`**: `assert_module` comprueba, para las 8 paletas, que `template.size == (w_bays*BAY, floors*FLOOR, depth)`, que el ancla es la de `finish`, que al pegarlo con `rotate` 0/90/180/270 sobre un zócalo de piedra la huella gira (ancho y fondo se intercambian en 90 y 270) y que `w.check(gameplay=True, floating=False).ok`. `assert_pair` pega dos módulos lado a lado por `BAY` y exige `check()` limpio.
- [ ] **Step 2: Escribir `tests/test_harness.py`** con un módulo de juguete (muro liso) que debe pasar `assert_module`, y otro mal dimensionado que debe hacer fallar `assert_module` (`pytest.raises(AssertionError)`).
- [ ] **Step 3: Ejecutar; esperado FAIL.**
- [ ] **Step 4: Implementar** `base.py` y completar el arnés.
- [ ] **Step 5: Ejecutar; esperado PASS.**
- [ ] **Step 6: Commit** `feat: add kit base and fit-test harness`.

### Task 6: `qa.py`, recorrido y luz

**Files:**
- Create: `src/city/qa.py`, `tests/test_qa.py`
- Modify: `docs/specs/2026-12-14-cantera-city-design.md` (añadir `qa.py` al árbol de la sección 2)

**Interfaces:**
- Produces: `reachable(w: c.World, start: tuple[int,int,int], goal: tuple[int,int,int], region) -> bool` (BFS sobre `w.to_array(region)`: una celda es de pie si tiene suelo sólido debajo y 2 de aire libre encima; puertas y vallas de paso cuentan como pasables; se sube un bloque con escalera o losa); `dark_cells(w: c.World, region, min_level: int = 4) -> list[tuple[int,int,int]]` (celdas de pie con nivel de luz de bloque menor que `min_level`; fuentes: `lantern`, `sea_lantern`, `glowstone`, `torch` con 15, 15, 15 y 14; cae 1 por bloque a través de no opacos).

- [ ] **Step 1: Escribir pruebas:** `test_reachable_flat` (cuarto con puerta: se llega), `test_reachable_blocked` (muro completo: no se llega), `test_reachable_stairs` (dos pisos unidos por escalera: se llega), `test_dark_cells_unlit` (cuarto sin luz: devuelve celdas), `test_dark_cells_lit` (cuarto con una linterna al centro de 7×7: vacío).
- [ ] **Step 2: Ejecutar; esperado FAIL.**
- [ ] **Step 3: Implementar** con numpy sobre IDs de `c.block_id`; sin bucles sobre bloques en la propagación de luz (propagar por capas con desplazamientos de array).
- [ ] **Step 4: Ejecutar; esperado PASS.**
- [ ] **Step 5: Commit** `feat: add walkability and lighting QA helpers`.

**PUNTO DE REVISIÓN 2** (tareas 4–6): Ian revisa paletas, arnés y herramientas de QA.

### Task 7: Fachadas

**Files:**
- Create: `src/city/kit/facade.py`, `tests/test_facade.py`

**Interfaces:**
- Consumes: `ModuleSpec`, `start`, `finish`, `Palette`.
- Produces: `@dataclass(frozen=True) FacadeStyle(window: Literal["narrow","wide"] = "narrow", balconies: bool = False, pilasters: bool = False, bands: bool = False)`; y, cada una `(p: Palette, style: FacadeStyle) -> c.Template` de caja `5 × 5 × 3` (`w_bays=1`, `floors=1`, `depth=3`, pared en `z=0`, salientes en `z=1..2`): `wall`, `window`, `balcony`, `entrance`, `corner_out`, `corner_in`, `parapet`.

- [ ] **Step 1: Escribir pruebas** que recorren las 7 fachadas × 2 estilos con `assert_module` y afirman `assert_pair` entre cada par de fachadas distintas; y `test_window_centered` que verifica con `slice_text` que la ventana ocupa `x=1..3`.
- [ ] **Step 2: Ejecutar; esperado FAIL.**
- [ ] **Step 3: Implementar** las 7 con llamadas de forma completa (`box`, `fill`) y `connect()` al final para vidrio y barandas.
- [ ] **Step 4: Ejecutar; esperado PASS.**
- [ ] **Step 5: Revisión visual:** `render` de una fila de 5 crujías mezcladas, a `out/facade.png`; Ian y yo comprobamos a ojo que los módulos se ven como una fachada continua.
- [ ] **Step 6: Commit** `feat: add facade kit`.

### Task 8: Núcleos y techos

**Files:**
- Create: `src/city/kit/core.py`, `src/city/kit/roof.py`, `tests/test_core.py`, `tests/test_roof.py`

**Interfaces:**
- Produces: `core.stairs_core(p: Palette, *, ground: bool) -> c.Template` (2×2 crujías, 1 piso, `depth=10`; escalera de dos tramos de 3 y 2 escalones, hueco de ascensor decorativo; con `ground=False` la losa `y=0` tiene la abertura por donde llega la escalera de abajo); `core.corridor(p: Palette, length_bays: int) -> c.Template` (1 crujía de ancho); `roof.build(p: Palette, kind: Literal["flat","equipment","antenna","crown"], w_bays: int, d_bays: int) -> c.Template` (parapeto de 1 bloque; la antena sube hasta 12 bloques; la corona sube hasta 10).

- [ ] **Step 1: Escribir pruebas:** `assert_module` en todos; `test_core_climbs`: apilar `stairs_core(ground=True)` y encima `stairs_core(ground=False)` y afirmar con `qa.reachable` que se llega del suelo del piso 0 al suelo del piso 1; `test_roof_heights` (alturas máximas de cada `kind`).
- [ ] **Step 2: Ejecutar; esperado FAIL.**
- [ ] **Step 3: Implementar** con `w.set` de escaleras `facing` correctos y `box` para el resto.
- [ ] **Step 4: Ejecutar; esperado PASS.**
- [ ] **Step 5: Revisión visual:** `render` de núcleo de dos pisos y de los cuatro techos; juzgar a ojo.
- [ ] **Step 6: Commit** `feat: add vertical cores and roofs`.

### Task 9: Marco de interiores y apartamento

**Files:**
- Create: `src/city/kit/interior/__init__.py`, `src/city/kit/interior/apartment.py`, `tests/test_apartment.py`

**Interfaces:**
- Produces: `apartment.build(p: Palette, variant: int) -> c.Template` (`w_bays=2`, `depth=10`, `floors=1`; losa en `y=0`; puerta de entrada en `x=2` de la cara hacia el pasillo; sala, cocina, baño y dormitorio; luces suficientes); `variant` en `0..3`, con muebles distintos por variante y `mix` con semilla.

- [ ] **Step 1: Escribir pruebas:** `assert_module`; `test_apartment_variants_differ` (4 `fingerprint()` distintos al pegarlas en mundos separados); `test_apartment_walkable` (`qa.reachable` desde la puerta hasta la cama y hasta el baño); `test_apartment_lit` (`qa.dark_cells(...) == []`); `test_apartment_check_gameplay`.
- [ ] **Step 2: Ejecutar; esperado FAIL.**
- [ ] **Step 3: Implementar** habitaciones con `box` y muebles con bloques (cama con ambas mitades, mesa de crafteo, horno, caldero, alfombras, linternas con soporte).
- [ ] **Step 4: Ejecutar; esperado PASS.**
- [ ] **Step 5: Revisión visual:** `render(view="slice", y=...)` y `slice_text` de cada variante.
- [ ] **Step 6: Commit** `feat: add apartment interior module`.

**PUNTO DE REVISIÓN 3** (tareas 7–9): Ian revisa fachadas, núcleos, techos y el primer interior.

### Task 10: Oficina, tienda y suite

**Files:**
- Create: `src/city/kit/interior/office.py`, `shop.py`, `suite.py`, `tests/test_interiors.py`

**Interfaces:**
- Produces: `office.build(p, variant) -> c.Template` (3×3 crujías, `depth=15`), `shop.build(p, variant)` (3×2 crujías, `depth=10`), `suite.build(p, variant)` (2×1 crujía, `depth=5`); cada uno con 3 variantes (`variant` en `0..2`), puerta en `x=2` hacia el pasillo, losa en `y=0`.

- [ ] **Step 1: Escribir pruebas** parametrizadas por módulo y variante: `assert_module`, recorrido hasta el fondo, `dark_cells == []`, variantes distintas.
- [ ] **Step 2: Ejecutar; esperado FAIL.**
- [ ] **Step 3: Implementar** los tres (escritorios, estantes, mostradores, camas de hotel).
- [ ] **Step 4: Ejecutar; esperado PASS.**
- [ ] **Step 5: Commit** `feat: add office, shop and suite interiors`.

### Task 11: Plantas bajas

**Files:**
- Create: `src/city/kit/ground.py`, `tests/test_ground.py`

**Interfaces:**
- Produces: `ground.base(p: Palette, kind: Literal["lobby","retail","house","garage"], w_bays: int, d_bays: int) -> c.Template` (`floors=1`, `depth=d_bays*BAY`; la cara sur lleva entrada en `x=2` de la crujía central; `lobby` incluye `stairs_core(ground=True)` y mostrador; `retail` tiendas con escaparate; `house` zaguán con sala y cocina; `garage` rampa y plazas).

- [ ] **Step 1: Escribir pruebas:** `assert_module` para cada `kind` en tamaños 4×4, 8×6 y 12×12; `qa.reachable` desde la acera (fuera de la entrada) hasta el núcleo (lobby) y hasta el fondo (retail, house); `dark_cells == []`; `check(gameplay=True)` sin `blocked_access`.
- [ ] **Step 2: Ejecutar; esperado FAIL.**
- [ ] **Step 3: Implementar** reutilizando `facade.entrance` y `interior.shop`.
- [ ] **Step 4: Ejecutar; esperado PASS.**
- [ ] **Step 5: Commit** `feat: add ground floor bases`.

### Task 12: Gramática

**Files:**
- Create: `src/city/grammar.py`, `tests/test_grammar.py`

**Interfaces:**
- Consumes: `FacadeStyle`, `PALETTES`.
- Produces: `TYPOLOGIES: dict[str, TypologyRule]` con `TypologyRule(min_lot: tuple[int,int], floors: tuple[int,int], zones: tuple[str,...])` para las 6 tipologías de la sección 4 del spec; `@dataclass(frozen=True) BuildingSpec(typology, w_bays, d_bays, shape, floors, tiers, base, facade: FacadeStyle, palette: str, program: tuple[str,...], crown: str, seed: int)`; `pick_typology(zone: str, lot: tuple[int,int], rng) -> str`; `make_spec(zone: str, lot: tuple[int,int], seed: int) -> BuildingSpec` (`lot` en crujías).

- [ ] **Step 1: Escribir pruebas:** `test_make_spec_deterministic`; `test_floors_in_range` (para las 6 tipologías, 50 semillas, el número de pisos cae en el rango de la tabla del spec y `floors <= MAX_FLOORS`); `test_footprint_fits_lot`; `test_tiny_lot_falls_back` (lote `(4,4)` en zona `core`: devuelve una casa pequeña o `typology="park"` sin lanzar; cubre el Review Focus 1); `test_program_length_matches_floors`.
- [ ] **Step 2: Ejecutar; esperado FAIL.**
- [ ] **Step 3: Implementar** usando `numpy.random.default_rng(seed)`; el `program` se arma por tipología (planta baja, pisos tipo, último piso).
- [ ] **Step 4: Ejecutar; esperado PASS.**
- [ ] **Step 5: Commit** `feat: add building grammar`.

**PUNTO DE REVISIÓN 4** (tareas 10–12): Ian revisa interiores, plantas bajas y la gramática.

### Task 13: Ensamblado de edificios rectangulares

**Files:**
- Create: `src/city/assemble.py`, `scripts/build_building.py`, `tests/test_assemble.py`

**Interfaces:**
- Consumes: todo el kit y `BuildingSpec`.
- Produces: `assemble(w: c.World, spec: BuildingSpec, origin: tuple[int,int], facing: Literal["north","east","south","west"]) -> c.Box` (devuelve la caja que ocupó); `build_one(spec: BuildingSpec, facing: str = "south") -> c.World`; caché de plantillas por `(módulo, paleta, parámetros)`; `scripts/build_building.py <tipología> <semilla>` guarda render y `.litematic` en `out/`.

- [ ] **Step 1: Escribir pruebas** parametrizadas por las 6 tipologías × 5 semillas, solo con forma rectangular: `check(gameplay=True)` limpio; `qa.reachable` de la acera al último piso; `qa.dark_cells == []`; caja igual a `w_bays*BAY × (floors*FLOOR + crown) × d_bays*BAY`; las cuatro orientaciones dan huellas coherentes; `fingerprint()` igual en dos corridas.
- [ ] **Step 2: Ejecutar; esperado FAIL.**
- [ ] **Step 3: Implementar** en el orden del spec: planta baja, bucle de pisos (núcleo, pasillos, interiores, fachadas por `paste_many`), azotea, `connect()`. Los interiores de cada piso se eligen por `program` y se colocan alrededor del núcleo con pasillos de 1 crujía.
- [ ] **Step 4: Ejecutar; esperado PASS.**
- [ ] **Step 5: Revisión visual:** correr `scripts/build_building.py` para cada tipología, abrir los renders y un corte por piso, y juzgar a ojo.
- [ ] **Step 6: Commit** `feat: assemble rectangular buildings`.

### Task 14: Formas, retranqueos y permutación

**Files:**
- Modify: `src/city/assemble.py`, `src/city/grammar.py`
- Create: `tests/test_permutation.py`

**Interfaces:**
- Consumes: `BuildingSpec.shape ∈ {"rect","L","U","court"}` y `tiers: tuple[tuple[int,int], ...]` (piso desde el que se angosta, crujías de retranqueo).

- [ ] **Step 1: Escribir pruebas:** `test_shapes_clean` (L, U y patio de 4 tipologías, `check` limpio, recorrido y luz); `test_tiers_clean` (torre con 2 retranqueos); `test_max_height_in_world_limit` (torre de 40 pisos con corona `crown`: cota más alta ≤ 319; cubre el Review Focus 2); `test_permutation`: para cada par de módulos de la misma caja (dos fachadas, dos apartamentos), intercambiar uno por otro dentro de un edificio y afirmar `check` limpio.
- [ ] **Step 2: Ejecutar; esperado FAIL.**
- [ ] **Step 3: Implementar** las formas como unión de rectángulos de crujías (sin esquinas interiores mal cerradas: usar `corner_in`) y los retranqueos como cambio de huella a partir de cierto piso.
- [ ] **Step 4: Ejecutar; esperado PASS.**
- [ ] **Step 5: Commit** `feat: add building shapes, tiers and permutation tests`.

### Task 15: Plan urbano, zonas y lotes

**Files:**
- Create: `src/city/urban/__init__.py`, `src/city/urban/plan.py`, `tests/test_plan.py`

**Interfaces:**
- Produces: `zone_map(seed: int) -> numpy.ndarray` (forma `(24, 24)`, códigos de zona: `core`, `commercial`, `res_high`, `res_low`, `park`); `@dataclass(frozen=True) LotPlan(x0: int, z0: int, w_bays: int, d_bays: int, facing: str, zone: str, block: tuple[int,int])`; `split_block(bx: int, bz: int, zone: str, seed: int) -> list[LotPlan]` (partición binaria del suelo útil de 22×22 crujías, lados en múltiplos de `BAY`, mínimo 4 crujías); `plan_district(dx: int, dz: int, seed: int) -> list[LotPlan]`.

- [ ] **Step 1: Escribir pruebas:** `test_lots_tile_buildable` (sin solapes y cubriendo las 22×22 crujías); `test_lot_min_size`; `test_every_lot_faces_a_street` y `test_corner_tie_is_deterministic` (lotes de esquina y no cuadrados: `facing` da siempre a una calle y es igual en dos corridas; cubre el Review Focus 5); `test_zone_core_is_center` (la zona `core` incluye el centro `(12,12)`); `test_plan_deterministic`; `test_districts_independent` (planear solo el distrito `(2,3)` da lo mismo que dentro del plan completo).
- [ ] **Step 2: Ejecutar; esperado FAIL.**
- [ ] **Step 3: Implementar** `zone_map` con gradiente radial más `c.noise.fbm` y umbrales; lotes con `numpy.random.default_rng` sembrado por `(seed, bx, bz)`. (`c.layout.lots` solo hace una cuadrícula uniforme y no sirve para esto.)
- [ ] **Step 4: Ejecutar; esperado PASS.**
- [ ] **Step 5: Revisión visual:** construir un mundo de una capa con un bloque de color por zona y por borde de lote, y guardar `render(view="top")` en `out/plan.png`, sin añadir dependencias; juzgar a ojo.
- [ ] **Step 6: Commit** `feat: add zone map and lot planning`.

**PUNTO DE REVISIÓN 5** (tareas 13–15): Ian revisa los edificios completos y el plan urbano.

### Task 16: Calles

**Files:**
- Create: `src/city/urban/streets.py`, `tests/test_streets.py`

**Interfaces:**
- Produces: `paint_ground(w: c.World, dx: int, dz: int) -> None` (terreno plano, calzada, aceras con bordillo, rayas, pasos peatonales en cada cruce, avenidas con mediana cada 4.ª calle; el borde este y sur lleva cinturón verde y muro bajo).

- [ ] **Step 1: Escribir pruebas** sobre un distrito pequeño de 1 manzana (parámetro `blocks=1` para pruebas): anchos exactos `4/10/4`, línea central, 4 pasos peatonales en un cruce, `check(gameplay=True)` limpio, y el distrito de borde `(5,5)` tiene muro.
- [ ] **Step 2: Ejecutar; esperado FAIL.**
- [ ] **Step 3: Implementar** con `w.terrain(...)` y `box` de franjas (un `box` por franja, no por bloque), usando `grid.block_origin`.
- [ ] **Step 4: Ejecutar; esperado PASS.**
- [ ] **Step 5: Revisión visual:** `render(view="top", grid=True)` de un cruce.
- [ ] **Step 6: Commit** `feat: paint streets, sidewalks and crossings`.

### Task 17: Mobiliario urbano y parques

**Files:**
- Create: `src/city/urban/props.py`, `src/city/urban/parks.py`, `tests/test_props.py`

**Interfaces:**
- Produces: `props.place(w: c.World, lots: list[LotPlan], dx: int, dz: int, seed: int) -> None` (farolas cada 20 bloques, árboles cada 10, semáforos, hidrantes, bancas, paradas de autobús, con `paste_many`); `parks.build(w: c.World, lot: LotPlan, seed: int) -> None` (caminos, árboles con `scatter`, bancas, estanque contenido, juegos); `parks.plaza(w: c.World, center: tuple[int,int]) -> None` (plaza con fuente).

- [ ] **Step 1: Escribir pruebas:** `check` limpio (incluido `loose_fluid` en estanque y fuente); recorrido de la acera al centro del parque; luces en parques (`dark_cells == []` en el área peatonal cubierta de farolas).
- [ ] **Step 2: Ejecutar; esperado FAIL.**
- [ ] **Step 3: Implementar** cada elemento una vez como plantilla y pegarlo con `paste_many` sobre `layout.grid`.
- [ ] **Step 4: Ejecutar; esperado PASS.**
- [ ] **Step 5: Commit** `feat: add street furniture and parks`.

### Task 18: Exportación y distrito completo

**Files:**
- Create: `src/city/export.py`, `scripts/build_district.py`, `tests/test_export.py`

**Interfaces:**
- Consumes: todo lo anterior.
- Produces: `@dataclass DistrictResult(dx, dz, fingerprint: str, blocks: int, seconds: float, issues: int)`; `build_district(dx: int, dz: int, seed: int, out: pathlib.Path, blocks: int = 4) -> DistrictResult` (`blocks` solo se reduce en pruebas); escribe `out/manifest.json` actualizado; `scripts/build_district.py <dx> <dz>`.

- [ ] **Step 1: Escribir pruebas:** con `blocks=1`: `test_district_writes_region` (existe el `.mca` esperado y `level.dat`); `test_manifest_has_fingerprint`; `test_rebuild_idempotent` (dos corridas sobre el mismo `out` dan la misma `fingerprint` y no queda ninguna carpeta `region.backup-*`; usar `backup=False`; cubre el Review Focus 3); `test_district_check_clean`.
- [ ] **Step 2: Ejecutar; esperado FAIL.**
- [ ] **Step 3: Implementar** el pipeline de la sección 6 del spec: terreno y calles, edificios por lote con `assemble`, parques, mobiliario, `connect()`, `check(gameplay=True, floating=False)`, render cenital, `save_world(out, y_offset=..., backup=False)`, `compact()`.
- [ ] **Step 4: Ejecutar; esperado PASS.**
- [ ] **Step 5: Distrito real:** `.venv\Scripts\python scripts\build_district.py 2 2` (centro). Anotar segundos, memoria y tamaño; compararlos con el presupuesto de `phase0-findings.md`; abrir `out/` en `cantera-gui` y revisar renders.
- [ ] **Step 6: Commit** `feat: build and export one district`.

**PUNTO DE REVISIÓN 6** (tareas 16–18): Ian revisa calles, parques y el primer distrito completo.

### Task 19: La ciudad entera y su control de calidad

**Files:**
- Create: `scripts/build_city.py`, `scripts/qa_city.py`, `tests/test_city_manifest.py`

**Interfaces:**
- Produces: `scripts/build_city.py --jobs N [--only dx,dz ...]` (un proceso por distrito con `concurrent.futures.ProcessPoolExecutor`; reconstruye solo los distritos cuya `fingerprint` cambió); `scripts/qa_city.py` (cuenta 36 archivos de región, relee con `nbtlib` un muestreo de chunks por distrito, suma `issues`, y escribe `out/qa-report.md`).

- [ ] **Step 1: Escribir `tests/test_city_manifest.py`** con un manifiesto de 36 entradas simulado: `test_incremental_skips_unchanged` y `test_qa_flags_missing_region`.
- [ ] **Step 2: Ejecutar; esperado FAIL.**
- [ ] **Step 3: Implementar** ambos scripts.
- [ ] **Step 4: Ejecutar; esperado PASS.**
- [ ] **Step 5: Construir la ciudad:** `.venv\Scripts\python scripts\build_city.py --jobs 4`, luego `scripts\qa_city.py`. Esperado: `qa-report.md` con 36 regiones, 0 problemas, cada distrito con su `fingerprint`.
- [ ] **Step 6: Commit** `feat: build the whole city with QA report`.

### Task 20: Documentación y entrega

**Files:**
- Modify: `README.md`
- Create: `docs/GUIA.md`

- [ ] **Step 1: Escribir `docs/GUIA.md`:** cómo regenerar un edificio, un distrito o la ciudad; cómo añadir una paleta, una fachada o un interior (con el checklist de `assert_module`); cómo abrir el mundo en Minecraft (copiar `out/` a `saves/` y elegir versión 1.20+).
- [ ] **Step 2: Actualizar `README.md`** con capturas de `out/`, tiempos medidos, versión de `cantera` y límites conocidos.
- [ ] **Step 3: Ejecutar la suite completa:** `.venv\Scripts\python -m pytest -v`. Esperado: todo PASS.
- [ ] **Step 4: Commit y etiqueta:** `docs: add guide and finish README`, luego `git tag v1.0.0`.

**PUNTO DE REVISIÓN 7** (tarea 19–20): entrega final y revisión de Ian.
