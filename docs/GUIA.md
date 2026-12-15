# Guía de cantera-city

Todos los comandos son de PowerShell, desde `cantera-city/`. Las pruebas viven en `tests/`.

## Regenerar

**Un edificio** (tipología, semilla y, opcional, hacia dónde mira):

```powershell
.venv\Scripts\python scripts\build_building.py torre 3 south
```

Escribe `out/<tipologia>-<semilla>.png`, el corte `-corte.png` y un `.litematic`.
Tipologías: `casa`, `adosada`, `apartamentos`, `mixto`, `torre`, `hotel`.

**Un distrito** (`dx`, `dz` de 0 a 7; semilla y carpeta opcionales):

```powershell
.venv\Scripts\python scripts\build_district.py 4 4 7 out\world
```

Escribe `out/world/region/r.3.3.mca`, `level.dat`, `manifest.json` y un render cenital.
Con `blocks=1` en `city.export.build_district` se construye solo una manzana (pruebas).

**La ciudad entera** (un proceso por distrito, incremental):

```powershell
.venv\Scripts\python scripts\build_city.py --jobs 4
.venv\Scripts\python scripts\build_city.py --only 2,2 3,3     # solo esos distritos
.venv\Scripts\python scripts\qa_city.py                       # escribe out/city/qa-report.md
```

`build_city.py` guarda en `manifest.json` una huella de las entradas de cada distrito (semilla,
lotes y código fuente); solo reconstruye los que cambiaron o a los que les falta la región.
Cualquier cambio en `src/city` cambia esa huella y rehace toda la ciudad. El resultado va a
`out/city/` y el spawn queda en la plaza central.

**Un plano rápido de zonas y lotes:** `scripts\plan_preview.py [semilla]` escribe `out/plan.png`.

## Cómo está armado

`grid` → `palette` → `kit` → `grammar` → `assemble` → `urban` → `export`. Nada se mide fuera de
`grid.py`: `BAY=5`, `FLOOR=5`, `STREET=18`, `BLOCK=128`, `DISTRICT=512`, `GROUND_Y=64`.
La ciudad son 32×32 manzanas (8×8 distritos); cada distrito es un archivo de región, así que
los distritos no se pisan. Todo es determinista por semilla (`World.fingerprint()`).

## Añadir una paleta

1. Agregar una línea `_p(nombre, wall, pier, trim, glass, slab, roof, floor, door)` en
   `src/city/palette.py`. Los bloques deben existir en `MC_VERSION` (1.20.1): `tests/test_palette.py`
   falla si alguno es `too_new`.
2. `.venv\Scripts\python -m pytest tests\test_palette.py tests\test_facade.py -v`.

## Añadir una fachada o un interior

Un módulo es una función `Palette -> c.Template` con tamaño entero de crujías por pisos, ancla en
el centro de la base sobre la cara exterior de la pared, y es dueño de su pared cercana (menor
x y menor z). Checklist de `assert_module(build, spec)` (en `tests/harness.py`); pasa por todas
las paletas:

- [ ] el tamaño del `Template` es `(w_bays*BAY, floors*FLOOR, depth)`;
- [ ] el ancla es `(w_bays*BAY//2, 0, 0)`;
- [ ] pegado con rotación 0/90/180/270 conserva la huella;
- [ ] `check(gameplay=True, floating=False)` sin problemas (puertas libres, escaleras con 2 de altura);
- [ ] puertas interiores en x=2 de la crujía, pasillo de 1 crujía, salientes ≤ 2 bloques;
- [ ] luz: `qa.dark_cells` vacío en las celdas de pie (los interiores llevan `sea_lantern` en la losa).

Para un interior se agrega además un caso a `tests/test_interiors.py` (recorrido de la puerta a los
rincones con `qa.reachable`) y, si es un programa nuevo, se declara en `grammar.TYPOLOGIES`.
Para que el ensamblado los use por intercambio, `tests/test_permutation.py` cubre que dos módulos
de la misma caja se pueden cambiar entre sí.

### Añadir un programa nuevo (como `gym` o `restaurant`)

1. Escribir el módulo en `src/city/kit/interior/<programa>.py` (usar `decor.py` para muebles; las
   sillas son escaleras con el respaldo opuesto a la mesa).
2. En `assemble.py`: importarlo, añadirlo a `_INTERIOR`, a `BAND_DEPTH` y una fila en `MODULES`
   por cada profundidad de franja `(programa, profundidad) -> (módulo, crujías, variantes)`.
3. En `grammar.spec_for`, emitirlo en el piso deseado con un flujo aleatorio propio (para no
   alterar el resto de las semillas).
4. Probar con `tests/test_programs.py` (todas las parejas programa/profundidad existen y los
   edificios con el programa pasan `check`).

## Abrir el mundo en Minecraft

1. Construir la ciudad (o un distrito) y copiar la carpeta completa (`level.dat` + `region/`)
   a `%APPDATA%\.minecraft\saves\CanteraCity`.
2. En Minecraft Java **1.20 o superior** elegir el mundo en *Singleplayer*. Se generó con
   `version="1.20.1"` (DataVersion 3465), sin bloques de versiones nuevas.
3. El spawn está en la plaza central; la ciudad mide 4096×4096 desde (0,0) hasta (4095,4095) y
   el suelo está en y=0 (la `y` de ciudad 64 con `y_offset=-64`). Fuera de la ciudad Minecraft
   genera su terreno normal (con `generate_features` apagado en `level.dat`: casi plano).
4. Los distritos no construidos quedan vacíos hasta que Minecraft genere ese chunk.

## Límites conocidos

- La región de un distrito no incluye entidades ni iluminación precalculada; Minecraft la calcula
  al cargar (por eso la primera carga de una zona nueva tarda un momento).
- Las formas L, U y patio solo aparecen en lotes grandes (≈13×13 crujías); los lotes chicos son
  rectángulos o casas. La gramática nunca combina retranqueos con una forma.
- Los balcones de fachada son «julietas» (sin puerta); las azoteas no tienen acceso.
- El pipeline corre `check(gameplay=True, floating=False)`: el chequeo de estructuras flotantes se apaga a nivel de distrito (sí corre en las pruebas de cada módulo).
