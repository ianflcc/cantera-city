# cantera-city

Ciudad moderna de 4096×4096 bloques para Minecraft Java 1.20+, generada con
[`cantera`](../cantera) a partir de un kit de módulos sobre una sola rejilla.

- Spec: `docs/specs/2026-12-14-cantera-city-design.md`
- Plan: `docs/plans/2026-12-14-cantera-city.md`

## Dependencia

`cantera` commit `bbc78999f04461ef46040a4bb02fa0acb78b3c2d` (repo local `../cantera`, no se modifica).

## Instalación (PowerShell, desde `cantera-city/`)

```powershell
py -3.12 -m venv .venv
.venv\Scripts\pip install maturin pytest numpy nbtlib
.venv\Scripts\maturin develop --release -m ..\cantera\crates\cantera-py\Cargo.toml
.venv\Scripts\pip install -e .
.venv\Scripts\python -m pytest -v
```

`maturin` necesita el venv activo (`$env:VIRTUAL_ENV`) o `.venv\Scripts` en el `PATH`.

## Nota de instalación

`maturin develop` falla en Windows si otro proceso (p. ej. `cantera-gui`) tiene abierto el `.pyd` del repo de `cantera`; además escribe dentro de ese repo. Se usa `maturin build --release -m ..\cantera\crates\cantera-py\Cargo.toml -o out\wheels` y `pip install out\wheels\*.whl`, que solo toca `target/` de `cantera`.

## MCP

`.mcp.json` lanza `python -m cantera.mcp` del venv. Verificado el 2026-12-14 con `cantera-gui` abierto:
`live_status` responde `GUI connected: builds appear in the window` y un `build` con un `box` termina con `GUI: synced`.
Nota: el mundo del MCP usa la versión por defecto (26.2); los scripts de la ciudad fijan `MC_VERSION="1.20.1"`.

## Uso

Guía completa en [`docs/GUIA.md`](docs/GUIA.md). Lo esencial:

```powershell
.venv\Scripts\python scripts\build_district.py 4 4      # un distrito -> out\world
.venv\Scripts\python scripts\build_city.py --jobs 4     # la ciudad entera -> out\city
.venv\Scripts\python scripts\qa_city.py                 # out\city\qa-report.md
```

Para jugarla: copiar `out\city` (con `level.dat` y `region\`) a `saves\` de Minecraft Java 1.20+.
El spawn queda en la plaza central.

## Resultado medido (2026-12-14, `--jobs 4`)

| Medida | Valor |
|---|---|
| Ciudad | 4096×4096 bloques, 8×8 distritos, 64 archivos de región |
| Construcción completa | 118 s (4 procesos) |
| Un distrito | 3–21 s, ~18–21 millones de bloques |
| Disco | 281 MB en total (~4.4 MB por región) |
| Calidad | `qa-report.md`: 64 de 64 regiones, 0 problemas; `check(gameplay=True, floating=False)` sin issues en los 64 distritos |
| Presupuesto de la fase 0 | ≤ 60 s y ≤ 50 MB por distrito: cumplido con holgura |

Versión de `cantera`: commit `bbc78999f04461ef46040a4bb02fa0acb78b3c2d`. Mundo en 1.20.1 (DataVersion 3465).

## Capturas

| | |
|---|---|
| Distrito central (4,4) con la plaza | ![distrito](docs/img/distrito-centro.png) |
| Plano de zonas y lotes de la ciudad | ![plan](docs/img/plan-zonas.png) |
| Parque | ![parque](docs/img/parque.png) |
| Edificio mixto | ![mixto](docs/img/edificio-mixto.png) |
| Torre | ![torre](docs/img/torre.png) |

## Límites conocidos

- Las formas L, U y patio solo aparecen en lotes grandes; los lotes chicos son rectángulos o casas.
- Los balcones son «julietas» (sin puerta) y las azoteas no tienen acceso.
- No se probó dentro de Minecraft real (solo `cantera-gui`, renders y lectura de chunks); eso lo prueba Ian.
- Cualquier cambio en `src/city` cambia la huella de entradas y `build_city.py` rehace todos los distritos.

## Interiores (v1.2.0)

Apartamentos con 8 variantes, oficinas 6, tiendas 5, suites 6 y rellenos 4; programas nuevos de
gimnasio y restaurante (hotel, mixto y torre), cocheras con autos, mostrador en el lobby y azoteas
con jardín. Muebles compartidos en `src/city/kit/interior/decor.py`.
