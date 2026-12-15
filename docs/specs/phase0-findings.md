# Fase 0: mediciones y decisiones

Medido con `scripts/spike_world.py` (cantera `bbc78999`, Windows 11, release). Un distrito
es 512×512; "denso" son 16 manzanas de 110×110×60 con muros mixtos y losas cada 5 bloques.

| Prueba | Medida | Valor |
|---|---|---|
| a | y_offset=0: oro en y=0,64 -> y real | [0, 64] |
| a | y_offset=-64: oro en y=0,64 -> y real | [-64, 0] |
| a | y_offset=64: oro en y=0,64 -> y real | [64, 128] |
| b | versiones disponibles | 1.20, 1.20.1, 1.20.2, 1.20.3, 1.20.4, 1.20.5, 1.20.6, 1.21, 1.21.1, 1.21.2, 1.21.3, 1.21.4, 1.21.5, 1.21.6, 1.21.7, 1.21.8, 1.21.9, 1.21.10, 1.21.11, 26.2 |
| b | World(version='1.20.1') | ok |
| b | World(version='1.20.6') | ok |
| b | World(version='1.21.11') | ok |
| b | World(version='26.2') | ok |
| c | construir (s) | 0.02 |
| c | stats | Stats(blocks=17039360, kinds=3, sections=5120, memory_bytes=2104416, bounds=Box((0, 0, 0), (511, 64, 511))) |
| c | save_world (s) | 0.71 |
| c | region/ (MB) | 4.2 |
| e | re-save backup=False (s) | 0.72 |
| e | region/ (MB) tras re-save | 4.2 |
| e | carpetas region.backup-* | 0 |
| e | backup=True crea carpetas | 1 |
| f | level.dat Data.Version | Compound({'Id': Int(3465), 'Name': String('1.20.1'), 'Series': String('main'), 'Snapshot': |
| f | level.dat Data.DataVersion | Int(3465) |
| f | level.dat Data.LevelName | spike |
| f | level.dat Data.version | Int(19133) |
| f | level.dat Data.SpawnX | Int(255) |
| f | level.dat Data.SpawnY | Int(1) |
| f | level.dat Data.SpawnZ | Int(255) |
| f | level.dat Data.WorldGenSettings | Compound({'bonus_chest': Byte(0), 'generate_features': Byte(0), 'seed': Long(0), 'dimensio |
| f | level.dat claves | DataVersion, version, Version, LevelName, GameType, Difficulty, DifficultyLocked, hardcore, allowCommands, initialized, LastPlayed, Time, DayTime, clearWeatherTime, rainTime, thunderTime, raining, thundering, SpawnX, SpawnY, SpawnZ, SpawnAngle, WorldGenSettings, DataPacks, GameRules |
| g | construir denso (s) | 0.05 |
| g | stats denso | Stats(blocks=19884032, kinds=6, sections=7472, memory_bytes=7301344, bounds=Box((0, 0, 0), (511, 124, 511))) |
| g | save_world denso (s) | 1.14 |
| g | region/ denso (MB) | 4.2 |
| g | level.dat con version=1.20.1: Version | 1.20.1 |
| g | level.dat SpawnY | Int(61) |
| d | construir (s) | 0.02 |
| d | stats | Stats(blocks=6553600, kinds=3, sections=3072, memory_bytes=2416224, bounds=Box((0, 40, 0), (511, 64, 511))) |
| d | save_world (s) | 1.03 |
| d | region/ (MB) | 4.2 |

Notas de lectura: (a) `y_offset=k` suma `k` a la `y` de la ciudad. (b) `World(version=...)` acepta
las versiones de `c.versions()`. (c)/(d) 512×512 de terreno plano; "d" rellena solo de y=40 a 64.
(e) re-guardar sobre un mundo existente con `backup=False` no crea carpetas; con `backup=True`
crea `region.backup-*`. (f)/(g) con `version="1.20.1"`, `level.dat` dice 1.20.1 (DataVersion 3465);
sin `version=` dice 26.2. Medida extra: un bloque sólido de 100×135×100 sobre el terreno da
4.5 MB de región y 3 MB de memoria.

## Decisiones

| Decisión | Valor | Por qué |
|---|---|---|
| `GROUND_Y` | 64 | Coordenada de ciudad; el suelo real queda en y=0 con `y_offset=-64` |
| `y_offset` | -64 | y=0 de la ciudad cae en el fondo del mundo (y real -64); la acera queda en y real 0 y el relleno cubre los 64 bloques hasta el fondo |
| Techo | torre 40 pisos: 64+200+10 = 274 ciudad = 210 real | Cabe de sobra bajo 319; la prueba de la tarea 14 usa ≤ 319 en coordenadas de ciudad |
| `MC_VERSION` | `"1.20.1"` | La más baja del rango pedido (Java 1.20+): `too_new` impide bloques de versiones nuevas y el mundo abre en 1.20+; hay que pasar `version=MC_VERSION` también a `save_world` |
| Profundidad de relleno | hasta y=0 (el fondo) | Cuesta lo mismo (0.7 s y 4.2 MB por distrito); rellenar poco (y=40) no ahorra nada medible |
| Presupuesto por distrito | ≤ 60 s de escritura de región, ≤ 1 GB de RAM, ≤ 50 MB en disco (36 distritos ≤ 1.8 GB) | Lo medido es 1 s, 3–7 MB de RAM y 4.5 MB para terreno y bloques sólidos; el margen cubre interiores amueblados, que se medirán en la tarea 18 |
| Spawn | Hay que fijarlo a la plaza central | `save_world` pone `SpawnY` en la cima de lo construido (61 real en el caso denso, un techo); se corrige en la tarea 18/19 editando `level.dat` con `nbtlib` |

## Riesgos del spec (sección 7): estado

| Riesgo | Resultado |
|---|---|
| Semántica de `y` en `save_world` | Medido: `y_offset=k` suma k; se usa -64 |
| Tamaño y tiempo de 36 regiones sólidas | 4.2–4.5 MB y ~1 s por región; no hace falta rellenar menos |
| Bordes | Sin cambio: cinturón verde y muro |
| Tiempo por distrito | La escritura no es el cuello de botella; se medirá el ensamblado en la tarea 18 |
| Memoria de 9 M columnas | 3–7 MB por distrito de terreno; se remide con edificios reales |
| Interiores repetidos / luces / cambios de `cantera` | Sin cambio |
