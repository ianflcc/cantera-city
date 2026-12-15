# cantera-city

Ciudad moderna de 3072×3072 bloques para Minecraft Java 1.20+, generada con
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
