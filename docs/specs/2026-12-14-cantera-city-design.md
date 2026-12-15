# cantera-city: diseño

Fecha: 2026-12-14. Estado: borrador para revisión de Ian.

Una ciudad moderna de 3072×3072 bloques para Minecraft Java, generada por código con
[`cantera`](../../../cantera) (Python, `import cantera`) a partir de piezas modulares que
comparten una sola rejilla de proporciones, para que se puedan permutar en cada edificio.

Este proyecto vive aparte del repo oficial de `cantera`. Lo usa como dependencia y no lo modifica.

## 1. Objetivo y criterios de éxito

**Lo que pidió Ian**

- Una ciudad de al menos 3000×3000 bloques, con interiores, calles y todo.
- Todo hecho en proporciones, para permutar las partes en cada edificio.
- Poder verla mientras se construye (MCP de `cantera` y `cantera-gui`).
- Un plan de cómo hacerlo.

**Decisiones tomadas en el brainstorming**

| Tema | Decisión |
|---|---|
| Uso final | Mundo jugable: carpeta de mundo Java 1.18+, explorable en survival o creative |
| Estilo | Moderna realista: terreno casi plano, avenidas, aceras, parques |
| Interiores | Todos los pisos amueblados, con puertas funcionales y luz |
| Enfoque | A: kit de módulos sobre una rejilla + gramática de edificios con semilla |
| Ubicación | Carpeta aparte `cantera-city/`, con su propio git; el repo oficial no se toca |

**Criterios de éxito (medibles)**

1. Existe una carpeta de mundo con 36 distritos (6×6 de 512×512) que Minecraft abre sin errores.
2. `check()` sale limpio en cada módulo, en cada edificio de prueba y en cada distrito
   (`gameplay=True`; el chequeo `floating` se hace por edificio, no por distrito).
3. Cada piso de cada edificio es transitable de la entrada a las habitaciones: puertas con
   acceso libre, escalera o ascensor-escalera hasta arriba, sin cuartos sellados.
4. Ningún interior tiene un punto a oscuras (luz suficiente para que no aparezcan monstruos).
5. La misma semilla da el mismo mundo (`fingerprint()` idéntico).
6. Cualquier módulo compatible puede sustituir a otro del mismo tamaño sin romper nada
   (prueba automática de permutación).

**Fuera de alcance** (se puede añadir después)

Ascensores con redstone, vehículos, NPC o aldeanos, terreno con relieve o ríos, metro,
otras versiones de Minecraft distintas de Java 1.20+, Bedrock.

## 2. Estructura del proyecto

```
cantera-city/
├── README.md  pyproject.toml  .gitignore  .mcp.json
├── docs/specs/  docs/plans/
├── src/city/
│   ├── grid.py          única fuente de medidas
│   ├── kit/
│   │   ├── facade.py    muro, ventana, balcón, entrada, esquinas, remate
│   │   ├── core.py      escaleras, ascensor, pasillos
│   │   ├── roof.py      azoteas, equipos, antenas, coronas
│   │   ├── ground.py    plantas bajas, tiendas, lobbies
│   │   └── interior/    apartamento, oficina, hotel, tienda
│   ├── palette.py       paletas de materiales por rol
│   ├── qa.py            recorrido (reachable) y luz (dark_cells) para pruebas y control de calidad
│   ├── grammar.py       semilla -> BuildingSpec
│   ├── assemble.py      BuildingSpec -> plantillas pegadas
│   ├── urban/           plan maestro, zonas, lotes, calles, props, parques
│   └── export.py        distrito -> save_world()
├── tests/
├── scripts/             build_building.py, build_district.py, build_city.py
└── out/                 renders y mundos (ignorado por git)
```

Reglas:

- Solo `grid.py` define números; el resto los importa.
- Cada módulo del kit es `build(palette, **params) -> Template` con ancla estándar, y se
  puede probar y ver aislado.
- Dependencias en una sola dirección: `grid` → `palette` → `kit` → `grammar` → `assemble`
  → `urban` → `export`. Ninguna capa importa de otra que esté por encima.
- `cantera` se instala en un venv propio desde la ruta local con `maturin develop`. El
  commit exacto del que depende se anota en `README.md`. Lo único que se escribe en el repo
  oficial son artefactos en `target/`, que ya están ignorados.
- `.mcp.json` apunta a `python -m cantera.mcp` de ese venv.

## 3. Rejilla modular

| Constante | Valor | Qué es |
|---|---|---|
| `BAY` | 5 | Ancho de una crujía; impar para tener columna central (x=2) |
| `FLOOR` | 5 | Alto de un piso: 1 de losa + 4 libres |
| `PIER` | 1 | Pilar a cada lado de la crujía; la ventana mide 3 y queda centrada |
| `GROUND_Y` | 64 | Altura de la acera y del piso de planta baja; pisos en `64 + 5k` |
| `MAX_FLOORS` | 40 | Torre más alta: unos 200 bloques, dentro del techo y=319 |
| `STREET` | 18 | Calle: acera 4 + calzada 10 + acera 4 |
| `BLOCK` | 128 | Paso de manzana; 110 útiles = 22 crujías |
| `DISTRICT` | 512 | 4×4 manzanas; coincide con un archivo de región `r.x.z.mca` |
| `CITY` | 6×6 distritos | 3072×3072 bloques |

**Convenciones de encaje**

1. Todo módulo ocupa un número entero de crujías por un número entero de pisos.
2. Toda fachada se construye mirando al sur (+Z) y se gira con `paste(rotate=)`; los
   estados de bloque (escaleras, puertas) giran con ella.
3. Ancla estándar: centro de la base de la caja, sobre la cara exterior de la pared.
4. Cada módulo es dueño de su pared cercana (la de menor x y menor z); la pared opuesta la
   pone el vecino o una tapa final. Nunca hay dos paredes pegadas.
5. Las puertas interiores van siempre en x=2 de la crujía; un pasillo mide exactamente 1
   crujía (5 bloques).
6. Los salientes (balcón, cornisa) sobresalen como máximo 2 bloques, solo en la capa de
   ornamento, y nunca invaden la caja de otro módulo.

**Catálogo y tamaños**

- Fachadas (1 crujía × 1 piso): muro, ventana, balcón, entrada, esquina exterior, esquina
  interior, remate.
- Núcleo vertical (2×2 crujías): escalera de dos tramos (3 y 2 escalones, por el piso de 5)
  más hueco de ascensor decorativo.
- Interiores por piso: apartamento 2×2, oficina abierta 3×3, tienda 3×2, suite 2×1, lobby.
- Techos: azotea plana con parapeto, azotea con equipos, antena, corona.
- Urbano: tramo de calle, esquina, cruce, paso peatonal, farola, semáforo, árbol, banca.

**Planta tipo:** rectángulo de W×D crujías con un núcleo, pasillos de 1 crujía alrededor y
módulos de interior en el resto.

**Pruebas de encaje (en `tests/`):** tamaño exacto en múltiplos de `BAY` y `FLOOR`; ancla en
su sitio; rotar 0/90/180/270 da la misma huella; `check()` limpio en cada módulo y en cada
par de vecinos; misma semilla, misma `fingerprint()`.

## 4. Gramática de edificios

Un edificio es un dato (`BuildingSpec`), no código.

| Campo | Qué decide |
|---|---|
| `footprint` | Ancho × fondo en crujías y forma: rectángulo, L, U o patio |
| `floors` | Número de pisos |
| `tiers` | Retranqueos: a qué piso se angosta y cuánto |
| `base` | Planta baja: lobby, tiendas, zaguán de casa o cochera |
| `facade` | Proporción de ventana, balcones, pilastras, bandas |
| `palette` | Conjunto de materiales por rol |
| `program` | Tipo de interior de cada piso |
| `crown` | Remate de la azotea |
| `seed` | Derivada de distrito, manzana y lote |

**Tipologías iniciales**

| Tipo | Pisos | Planta baja | Pisos superiores |
|---|---|---|---|
| Casa | 1–3 | Sala y cocina | Dormitorios |
| Casa adosada | 2–4 | Sala | Dormitorios, en hilera |
| Apartamentos | 4–12 | Lobby | Apartamentos |
| Uso mixto | 5–14 | Tiendas | Apartamentos u oficinas |
| Torre de oficinas | 13–40 | Lobby grande | Planta abierta con retranqueos |
| Hotel | 8–25 | Recepción y restaurante | Suites |

**Paletas.** Un conjunto de bloques por rol (muro, pilar, adorno, vidrio, losa, techo, suelo
interior). Unas 8 al inicio. Las paletas son parámetros de los módulos y cada combinación
`(módulo, paleta, parámetros)` se construye una vez y se guarda en caché, así que la
variedad no cuesta memoria.

**Interiores.** Muebles con `mix` y semilla. Cada habitación lleva luces para que ningún
punto quede a oscuras; una prueba propia mide la cobertura de luz de cada módulo. Puertas
reales que se abren. El ascensor es decorativo: la subida se hace por la escalera.

**Ensamblado.** Cimientos y planta baja; bucle sobre pisos (núcleo, pasillos, interiores,
fachadas); retranqueos; azotea y remate; `connect()`. Todo agrupado por plantilla con
`paste_many`; ningún bucle sobre bloques sueltos.

## 5. Urbanismo

**Plan maestro.** La ciudad es una cuadrícula de 24×24 manzanas de 128×128 (6×6 distritos).
Un mapa de zonas, hecho con un gradiente radial desde el centro más ruido (`noise.fbm`),
asigna a cada manzana una zona: centro, comercial, residencial alto, residencial bajo o
parque. La zona da pesos a las tipologías y limita la altura, que baja con la distancia al
centro.

**Manzanas y lotes.** En cada manzana, la calle ocupa las columnas `0..17` (oeste y norte);
el suelo útil son las `110×110` restantes (22×22 crujías). Se divide en lotes con una
partición binaria con semilla, siempre en múltiplos de `BAY`. Lote mínimo 4 crujías; la
torre pide al menos 8×8. Los lotes de esquina reciben tratamiento de esquina. Cada edificio
se gira para que su fachada mire a la calle más cercana. En el borde este y sur de la ciudad
no hay calle de cierre; esas manzanas se rematan con un cinturón verde y un muro bajo.

**Calles.** Calzada de concreto oscuro con líneas blancas y amarillas, aceras de piedra con
bordillo, pasos peatonales en cada cruce, árboles cada 10 bloques, farolas cada 20,
semáforos en cruces, hidrantes, bancas y paradas de autobús. Las avenidas (cada 4.ª calle)
llevan mediana. Todo son plantillas pegadas con `paste_many` sobre puntos de `layout.grid`.

**Parques y plazas.** Lotes completos con caminos, árboles `scatter`, bancas, estanques
(con agua contenida, para pasar `loose_fluid`) y juegos. Una plaza grande con fuente en el
centro de la ciudad.

**Terreno.** Plano en `GROUND_Y` con una capa de césped y tierra, y piedra hasta el fondo.
El alcance de lo que se rellena bajo la calle se decide en la fase 0 (ver riesgos).

## 6. Salida a mundo y pipeline

**Por distrito** (`build_district(dx, dz)`), independiente de los demás:

1. Terreno y calles.
2. Lotes y tipologías.
3. Edificios (gramática + ensamblado).
4. Mobiliario urbano y parques.
5. `connect()` y `check(gameplay=True, floating=False)`.
6. Render cenital y de cortes a `out/`.
7. `save_world(folder, y_offset=...)`.

Como un distrito de 512×512 coincide con un archivo de región, los distritos no se pisan al
escribir, y `save_world` conserva los chunks que no toca. Los distritos se construyen en
paralelo, un proceso por distrito. Un `manifest.json` guarda la `fingerprint()` de cada
distrito para reconstruir solo lo que cambió.

**Verificación**

- Unitarias: medidas, anclas, rotaciones, `check()`, luz.
- Edificios: N semillas por tipología, todas con `check()` limpio y recorrido de pisos.
- Distrito: huellas de referencia (golden `fingerprint()`), renders revisados a ojo.
- Ciudad: manifiesto completo, 36 regiones, y lectura de vuelta de un muestreo de chunks.
- Entorno: se abre en `cantera-gui` y se revisa a ojo con el MCP; Minecraft real lo prueba Ian.

**Rendimiento.** Se mide en la fase 0 (un edificio, una manzana, un distrito) y se fija el
presupuesto de tiempo y memoria por distrito con esos números.

## 7. Riesgos

| Riesgo | Mitigación |
|---|---|
| Semántica de `y` en `save_world` (`y_offset`, mínimo del mundo en -64) | Medido en fase 0: `y_offset=-64`, `GROUND_Y=64`, `version="1.20.1"` (ver `phase0-findings.md`) |
| Tamaño en disco y tiempo de escribir 36 regiones sólidas hasta el fondo | Medido: ~4.5 MB y ~1 s por región; se rellena hasta el fondo |
| Bordes: la ciudad plana queda junto al terreno que Minecraft genere fuera de ella | Cinturón verde y muro; opcionalmente generar un anillo exterior |
| Tiempo por distrito demasiado alto | Paralelismo por proceso; caché de plantillas; presupuesto fijado en `phase0-findings.md` |
| Memoria de 9 millones de columnas con edificios macizos | Distritos independientes; `compact()` entre distritos |
| Interiores muy repetidos | Variantes de muebles con semilla; 3–5 variantes por módulo |
| Luces insuficientes en interiores | Prueba de cobertura de luz por módulo |
| Cambios en `cantera` rompen el proyecto | Dependencia fijada a un commit, anotada en `README.md` |

## 8. Fases

| Fase | Resultado |
|---|---|
| 0 | Entorno, `.mcp.json`, y los experimentos de y, disco, tiempo y memoria |
| 1 | `grid.py`, paletas y el arnés de pruebas de encaje |
| 2 | Kit de fachadas |
| 3 | Núcleos y techos |
| 4 | Interiores amueblados con luz |
| 5 | Plantas bajas y bases |
| 6 | Gramática y ensamblado: un edificio por tipología |
| 7 | Urbanismo: calles, lotes, mobiliario, parques |
| 8 | Un distrito completo |
| 9 | La ciudad entera y su control de calidad |
| 10 | Documentación y entrega |
