# Mejora de interiores Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans (Ian pidió no usar subagentes; lo ejecuta el agente principal). Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Que los interiores de todos los edificios de cantera-city tengan más variedad, más detalle y más programas (gimnasio, restaurante, azotea con jardín, garajes con coches), sin romper el encaje de módulos ni el recorrido y la luz.

**Architecture:** Los interiores son módulos `Palette -> c.Template` en `src/city/kit/interior/`; `assemble.py` los elige por `(programa, profundidad de franja)` en la tabla `MODULES`. Se agrega una librería de decoración compartida (`decor.py`), se rehacen los módulos existentes con más variantes y se agregan módulos nuevos que se enchufan en `MODULES`, `BAND_DEPTH` y la gramática. Un solo cambio en un módulo cambia todos los edificios que lo usan; al final se reconstruye la ciudad.

**Tech Stack:** Python 3.12, `cantera` (commit `bbc78999`), numpy, pytest.

**Spec:** `docs/specs/2026-12-14-cantera-city-design.md` (sección 4, kit e interiores; sección 6, verificación) y `docs/plans/2026-12-14-cantera-city.md` (tareas 8 a 13, de donde salen las convenciones de módulos).

## Global Constraints

- Medidas solo de `grid.py`: `BAY=5`, `FLOOR=5` (1 losa + 4 libres, `CEIL=4` último `y` libre), `GROUND_Y=64`; versión `MC_VERSION="1.20.1"` (ningún bloque `too_new`; `chain` no existe, usar `iron_bars`).
- Todo módulo ocupa un número entero de crujías por un número entero de pisos, losa en `y=0`, ancla en el centro de la base sobre la pared (`finish`), dueño de sus paredes en x=0 y z=0, puerta en x=2 hacia el pasillo, pasillo de 1 crujía.
- Sin bucles sobre bloques sueltos para formas (sí para listas cortas de muebles); determinista por semilla (`fingerprint()` igual); sin entidades (solo bloques).
- Cada módulo pasa `assert_module` (todas las paletas, 4 rotaciones, `check(gameplay=True, floating=False)`), recorrido hasta el fondo (`qa.reachable`) y `qa.dark_cells == []`.
- No se modifica `../cantera`. Commits locales en `main`, uno por tarea, terminados con `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` y `Claude-Session: https://claude.ai/code/session_01BqHub3PAKXvWmJdTDpGD4X`. Nunca `git push`.
- Comandos de prueba (PowerShell, desde `cantera-city/`): `.venv\Scripts\python -m pytest <ruta> -v`.
- Presupuesto por distrito de la fase 0: ≤ 60 s de construcción (hoy 4 a 21 s). Revisión visual con el MCP de cantera (`render`, `slice_text`), sin revisión externa.

## Review Focus

1. Un mueble nuevo bloquea la puerta o el paso hacia el fondo en alguna variante o paleta: `blocked_access` o `qa.reachable` falso.
2. Un cuarto espejado por `assemble` (`mirror="x"`, `"z"`, `"xz"`) deja camas, escaleras, hornos o carteles mirando al revés o sin soporte: probar cada módulo pegado con cada espejo y rotación.
3. Una decoración queda sin soporte o a oscuras (lámparas, plantas, cuadros) con pisos de distinta paleta: `unsupported` o `dark_cells`.
4. Un programa nuevo cae en una profundidad de franja que `MODULES` no cubre (`KeyError`) o en un edificio de una crujía de ancho.
5. Cualquier cambio de interior cambia `build_key` y rehace la ciudad; el tiempo por distrito no debe pasar de 60 s y la `fingerprint` debe ser igual en dos corridas.

---

## File Structure

- Create `src/city/kit/interior/decor.py`: piezas de decoración reutilizables (una función por pieza, todas `(w, x, z, ...) -> None` sobre `y=1`).
- Modify `src/city/kit/interior/{apartment,office,shop,suite,filler}.py`: más variantes y decoración.
- Create `src/city/kit/interior/{gym,restaurant}.py`: programas nuevos.
- Modify `src/city/kit/{ground,roof}.py`: coches en garajes, mostrador en lobby, jardín de azotea.
- Modify `src/city/assemble.py` (`MODULES`, `BAND_DEPTH`, `_INTERIOR`) y `src/city/grammar.py` (programas por piso).
- Tests: `tests/test_decor.py`, ampliar `tests/test_apartment.py` y `tests/test_interiors.py`, crear `tests/test_programs.py`, ampliar `tests/test_ground.py` y `tests/test_roof.py`.

### Task 1: Librería de decoración

**Files:**
- Create: `src/city/kit/interior/decor.py`, `tests/test_decor.py`

**Interfaces:**
- Produces (todas escriben en `w: c.World`, con `x, z` como celda base en `y=1`):
  `rug(w, x0, z0, x1, z1, color: str, seed: int)` (alfombra con `c.mix` de dos tonos); `floor_lamp(w, x, z)` (valla + `lantern[hanging=false]`, 2 de alto); `plant(w, x, z, kind: int)` (maceta o planta sobre soporte, `kind` 0..2); `shelf_wall(w, x0, z0, x1, z1)` (librero de 2 de alto contra una pared); `sofa(w, x, z, length: int, facing: str)` (escaleras de cuarzo con brazos); `table(w, x, z, w_: int, d: int, top: str)` (losas sobre vallas); `bed(w, x, z, facing: str, color: str)` (ambas mitades); `curtains(w, x, z, axis: str, color: str)` (banner o alfombra de color junto a un vidrio no, solo sobre pared sólida); `kitchen_row(w, x0, z, items: tuple[str, ...])`.

- [ ] **Step 1: Escribir pruebas** en `tests/test_decor.py`, parametrizadas por pieza: pegar la pieza en un mundo con piso de piedra, `check(gameplay=True, floating=False).ok`; `test_bed_has_both_halves` (`part=foot` y `part=head` en celdas contiguas según `facing`); `test_floor_lamp_lights` (`qa.dark_cells` vacío alrededor de la lámpara en un cuarto de 5×5 sin otra luz); `test_rug_deterministic` (misma `seed`, misma `fingerprint`; otra `seed`, otra).
- [ ] **Step 2: Ejecutar; esperado FAIL.**
- [ ] **Step 3: Implementar** las funciones con `box`/`set` por pieza, con estados orientados (`facing=`); cada una documenta su huella en una línea.
- [ ] **Step 4: Ejecutar; esperado PASS.**
- [ ] **Step 5: Commit** `feat: add interior decor library`.

### Task 2: Apartamentos (8 variantes)

**Files:**
- Modify: `src/city/kit/interior/apartment.py`, `tests/test_apartment.py`

**Interfaces:**
- Consumes: `decor.*` (Task 1).
- Produces: `apartment.build(p: Palette, variant: int) -> c.Template` con `variant` en `0..7` (`variant % 8`); misma huella (`SPEC = ModuleSpec("apartment", 2, 10, 1)`) y mismas constantes `NEAR_BED`, `NEAR_BATH` (celdas de pie alcanzables).

- [ ] **Step 1: Escribir pruebas:** `test_apartment_variants_differ` con 8 `fingerprint()` distintas; `test_apartment_walkable` para las 8 (puerta → `NEAR_BED` y `NEAR_BATH`); `test_apartment_lit`; `test_apartment_mirrored_clean` (pegado con `mirror` `"x"`, `"z"`, `"xz"` y `rotate` 0/90/180/270, `check` limpio; cubre el Review Focus 2); `test_apartment_fits` para 8 variantes.
- [ ] **Step 2: Ejecutar; esperado FAIL** (variantes 4 a 7 repiten).
- [ ] **Step 3: Implementar** las variantes 4 a 7 (estudio abierto, dos dormitorios, sala con comedor, loft con librero), y agregar a las 0..3 sofá/alfombra/plantas/lámpara de piso con `decor`; cocina y baño distintos por variante.
- [ ] **Step 4: Ejecutar; esperado PASS.**
- [ ] **Step 5: Revisión visual:** `slice_text` y `render(view="slice", y=65)` de las 8 variantes en el MCP.
- [ ] **Step 6: Commit** `feat: add apartment variants and decor`.

### Task 3: Oficinas, tiendas, suites y rellenos (más variantes y detalle)

**Files:**
- Modify: `src/city/kit/interior/{office,shop,suite,filler}.py`, `tests/test_interiors.py`

**Interfaces:**
- Produces: `office.build(p, variant)` con `variant % 6` (6 variantes: filas, islas, sala de juntas más 3 nuevas: coworking con sofás, oficinas con divisiones de vidrio, recepción con mostrador); `shop.build` con `variant % 5`; `suite.build` con `variant % 6`; `filler.build(p, w_bays, d_bays, variant)` con `variant % 4`. Huellas y constantes `FAR` sin cambio.

- [ ] **Step 1: Escribir pruebas:** en `tests/test_interiors.py` cambiar `CASES` a `(nombre, variante)` con los nuevos rangos (`NVARIANTS = {"office": 6, "shop": 5, "suite": 6}`) y que `test_variants_differ` pida `NVARIANTS[name]` huellas distintas; agregar `test_mirrored_clean` por módulo y variante (cubre el Review Focus 2); `tests/test_filler.py::test_filler_variants_differ` con 4.
- [ ] **Step 2: Ejecutar; esperado FAIL.**
- [ ] **Step 3: Implementar** las variantes nuevas con `decor` (alfombras, plantas, lámparas, libreros, sofás); mantener el hueco de paso de 1 bloque junto a la puerta.
- [ ] **Step 4: Ejecutar; esperado PASS.**
- [ ] **Step 5: Revisión visual** con el MCP de una variante por módulo.
- [ ] **Step 6: Commit** `feat: add office, shop, suite and filler variants`.

### Task 4: Enchufar las variantes nuevas en el ensamblado

**Files:**
- Modify: `src/city/assemble.py` (tabla `MODULES`, que lleva `(módulo, ancho, variantes)`), `tests/test_assemble.py`

**Interfaces:**
- Consumes: los nuevos `variant % N` de las tareas 2 y 3.
- Produces: `MODULES` con los conteos nuevos (`apartment` 8, `office` 6, `shop` 5, `suite` 6; `filler` 4 en el `rng.integers(...)` de `band`).

- [ ] **Step 1: Escribir prueba** `test_module_variant_counts_match` que, para cada fila de `MODULES`, compruebe que `nvar` es igual al número de variantes distintas del módulo (misma lista que `NVARIANTS` de la Task 3 y 8 para apartamentos), y `test_buildings_use_new_variants` que construya 30 semillas de `apartamentos` y `mixto` y cuente al menos 5 variantes de apartamento distintas en total (cubre el Review Focus 5: `fingerprint()` igual en dos corridas).
- [ ] **Step 2: Ejecutar; esperado FAIL.**
- [ ] **Step 3: Actualizar** `MODULES` y el conteo del relleno.
- [ ] **Step 4: Ejecutar `tests/test_assemble.py`, `tests/test_permutation.py` y `tests/test_grammar.py`; esperado PASS.**
- [ ] **Step 5: Commit** `feat: use new interior variants in assembly`.

### Task 5: Gimnasio y restaurante

**Files:**
- Create: `src/city/kit/interior/gym.py`, `src/city/kit/interior/restaurant.py`, `tests/test_programs.py`
- Modify: `src/city/assemble.py` (`MODULES`, `BAND_DEPTH`, `_INTERIOR`), `src/city/grammar.py`

**Interfaces:**
- Produces: `gym.build(p, variant)` (`ModuleSpec("gym", 3, 15, 1)`, 3 variantes: pesas, cardio, yoga; constante `FAR`); `restaurant.build(p, variant)` (`ModuleSpec("restaurant", 3, 10, 1)`, 3 variantes: mesas de cuatro, barra, comedor largo; cocina detrás; constante `FAR`).
- Produces: programas `"gym"` y `"restaurant"` como valores de `BuildingSpec.program[k]` para `k >= 2`; `BAND_DEPTH["gym"] = 3`, `BAND_DEPTH["restaurant"] = 2`; filas en `MODULES`: `("gym",3) -> ("gym",3,3)`, `("gym",2) -> ("shop",3,5)`, `("gym",1) -> ("suite",2,6)`, `("restaurant",2) -> ("restaurant",3,3)`, `("restaurant",3) -> ("office",3,6)`, `("restaurant",1) -> ("suite",2,6)` (cubre el Review Focus 4).
- Produces: en `grammar.spec_for`, para tipologías `hotel`, `mixto` y `torre` con `floors >= 6`, el piso `k = 2` puede ser `gym` o `restaurant` (decidido con `rng`, sin alterar el resto de flujos aleatorios existentes).

- [ ] **Step 1: Escribir pruebas** en `tests/test_programs.py`: para `gym` y `restaurant` por variante, `assert_module`, `qa.reachable` hasta `FAR`, `dark_cells == []`, `test_mirrored_clean`; `test_all_program_depth_pairs_exist` (cada programa en `BAND_DEPTH` con profundidades 1, 2 y 3 existe en `MODULES`); `test_grammar_emits_new_programs` (entre 200 semillas de `hotel`/`mixto`/`torre`, aparecen ambos programas y ninguna `spec.program[0]` ni `[1]` es nueva); `test_building_with_new_programs_clean` (`build_one` de 6 edificios con esos programas: `check` limpio, `reachable` entre pisos).
- [ ] **Step 2: Ejecutar; esperado FAIL.**
- [ ] **Step 3: Implementar** los módulos con `decor`, enchufarlos en `MODULES`/`BAND_DEPTH`/`_INTERIOR` y la regla de la gramática.
- [ ] **Step 4: Ejecutar `tests/test_programs.py`, `tests/test_grammar.py`, `tests/test_assemble.py` y `tests/test_permutation.py`; esperado PASS.**
- [ ] **Step 5: Revisión visual:** `build_building.py hotel 3` y `torre 5` en el MCP (`slice_text` de los pisos 2).
- [ ] **Step 6: Commit** `feat: add gym and restaurant programs`.

### Task 6: Garajes con coches, lobby y azotea con jardín

**Files:**
- Modify: `src/city/kit/ground.py` (`_garage`, `_lobby`), `src/city/kit/roof.py`, `tests/test_ground.py`, `tests/test_roof.py`

**Interfaces:**
- Produces: `_garage` pone entre 2 y 6 coches (cuerpo de bloques de color de 4×2, ventanas de vidrio, ruedas de `black_concrete`, sin entidades) en las plazas, dejando 1 carril libre desde la puerta; `_lobby` agrega mostrador de recepción con libreros y plantas; `roof.build(p, kind, ...)` acepta `kind="garden"` (jardín: pasto, árboles bajos, caminos, bancas) además de `flat`, `equipment`, `crown`, `antenna`, con la misma huella y altura `TOP["garden"]` ≤ `TOP["flat"]` + 2.

- [ ] **Step 1: Escribir pruebas:** `test_garage_cars_walkable` (recorrido desde la entrada hasta la escalera con coches); `test_garage_cars_present` (conteo de bloques de coche > 0 y ≤ 6 coches); `test_lobby_desk_clear` (`reachable` de la puerta al núcleo); `test_garden_roof_clean_and_lit` (`check` limpio, `dark_cells == []`, `TOP["garden"] <= TOP["flat"] + 2`); `test_garden_roof_height_in_limit` (la torre de 40 pisos con azotea jardín sigue ≤ 319, cubre el límite global de altura).
- [ ] **Step 2: Ejecutar; esperado FAIL.**
- [ ] **Step 3: Implementar**; en `grammar` y `assemble`, `crown="garden"` solo para tipologías de 14 pisos o menos con 20 % de probabilidad.
- [ ] **Step 4: Ejecutar `tests/test_ground.py`, `tests/test_roof.py`, `tests/test_assemble.py`; esperado PASS.**
- [ ] **Step 5: Commit** `feat: add garage cars, lobby desk and roof gardens`.

### Task 7: Reconstruir la ciudad y revisar

**Files:**
- Modify: `README.md`, `docs/GUIA.md`

- [ ] **Step 1: Suite completa:** `.venv\Scripts\python -m pytest -v`; esperado todo PASS.
- [ ] **Step 2: Distrito de prueba:** `.venv\Scripts\python scripts\build_district.py 4 4`; esperado `issues=0` y menos de 60 s (Review Focus 5).
- [ ] **Step 3: Ciudad:** `.venv\Scripts\python scripts\build_city.py --jobs 4`, luego `scripts\qa_city.py`; esperado 64 de 64 regiones y 0 problemas; correr `build_city.py` otra vez y comprobar que no reconstruye nada.
- [ ] **Step 4: Revisión visual con el MCP:** `build_world(4, 4, 7, blocks=1)` en el MCP, `render` de cortes (`view="slice"`) de un apartamento, una oficina, el gimnasio, el restaurante, un garaje y una azotea jardín; arreglar lo que se vea mal.
- [ ] **Step 4b: Copiar el mundo nuevo a `%APPDATA%\.minecraft\saves\CanteraCity`** solo si Ian lo confirma (sobrescribe la copia actual).
- [ ] **Step 5: Actualizar** README (capturas nuevas en `docs/img/`, tiempos) y GUIA (cómo agregar un programa nuevo: `MODULES`, `BAND_DEPTH`, grammar).
- [ ] **Step 6: Commit y etiqueta** `docs: update for new interiors`, luego `git tag v1.2.0`.
