---
titulo: Cómo está hecho el repositorio
fecha_documento: 2026-12-04
---

# Cómo está hecho el repositorio

Este documento explica lo que hay en el repositorio y cómo funciona por dentro: los informes, cómo se ejecuta, los
datos, los dos árboles de objetos de coste, las herramientas, el modelo de Power BI, el cierre de cada mes y las
pruebas. Las respuestas a las seis preguntas están en
[las seis preguntas y sus respuestas](03_las_preguntas_y_sus_respuestas.md).

## Los informes

- **Informe final** ([abrir](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html),
  [`informes/informe_final.html`](../informes/informe_final.html)): once páginas y seis anexos, de la A a la F, para la
  dirección económico-financiera, con ocho límites y cuatro decisiones. Las cifras de sus gráficos están en
  [`informes/informe_final_graficos.csv`](../informes/informe_final_graficos.csv).
- **Informe ejecutivo** ([abrir](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_ejecutivo.html),
  [`informes/informe_ejecutivo.html`](../informes/informe_ejecutivo.html), [PDF](../informes/informe_ejecutivo.pdf)):
  lo que se pide aprobar al equipo directivo, en tres páginas.
- **Cuadro de mando** ([abrir](https://jleonceo.github.io/control-gestion-central-nuclear/informes/cuadro_de_mando.html),
  [`informes/cuadro_de_mando.html`](../informes/cuadro_de_mando.html)): las cuatro páginas del cuadro de mando de Power
  BI en HTML, para verlas sin Power BI. Las desviaciones que pasan el umbral están en
  [`informes/cuadro_de_mando_desviaciones.csv`](../informes/cuadro_de_mando_desviaciones.csv).
- **Presupuesto de 2026** ([`informes/presupuesto_2026.xlsx`](../informes/presupuesto_2026.xlsx)): un libro de Excel
  con una hoja por escenario y fórmulas vivas, por partida, centro y mes.
- **Los informes de cada paso**, en [`informes/`](../informes/): calidad de los datos, comprobación del modelo,
  transformación, análisis exploratorio e indicadores. Cada uno deja un JSON con todas sus cifras y un Markdown o un
  HTML generado de ese mismo JSON.

## Cómo se ejecuta

Hace falta conda. Con una consola bash (en Windows, Git Bash):

```bash
git clone https://github.com/jleonceo/control-gestion-central-nuclear.git && cd control-gestion-central-nuclear
conda env create -f environment_congelado.yml && conda activate control_gestion_central_nuclear
(for s in 01_diccionario_datos 02_calidad_datos 03_modelado_datos 04_transformacion_datos 06_indicadores 11_cuadro_de_mando_html; do PYTHONUTF8=1 python -W error "scripts/$s.py" || exit; done)
```

El último comando es el cierre de un mes: rehace, desde los datos de entrada de [`data/raw/`](../data/raw/), las tablas
de [`data/processed/`](../data/processed/), los informes de cada paso, los indicadores y el cuadro de mando en HTML. Si
un script falla, el comando para ahí y devuelve un código de error distinto de cero.

[`environment_congelado.yml`](../environment_congelado.yml) fija la versión exacta de cada paquete, la que reproduce
las cifras publicadas. [`environment.yml`](../environment.yml) pide solo versiones mínimas. Con otras versiones de
Python o de pandas, los scripts `09`, `10` y `11` avisan de que las cifras pueden no ser exactamente las publicadas y
siguen.

Los demás scripts rehacen las salidas del año y se ejecutan igual:

- `05_analisis_exploratorio.py`, el exploratorio del real y el presupuesto de 2025;
- `07_presupuesto_excel.py`, el libro de Excel de 2026, que necesita LibreOffice para recalcular las fórmulas;
- `08_informe_ejecutivo.py`, que imprime el PDF con Microsoft Edge;
- `09_informe_final.py` y `10_cuadro_de_mando.py`, el informe final y las páginas de Power BI;
- `12_diccionario_medidas.py`, el diccionario de las medidas de Power BI, que lee el modelo sin abrir Power BI.

## Los datos

Los datos son sintéticos: describen una central ficticia, la Central Nuclear Meridiana, con un reactor de 1.000 MW.
Simulan la información que llega cada mes de tres sistemas: el extracto de costes de SAP, la plantilla del presupuesto
y el sistema de la planta, con la producción y los días de parada. Las tarifas y los impuestos siguen la norma
española, citada en [`docs/fuentes/00_fuentes_leidas.md`](fuentes/00_fuentes_leidas.md).

- [`data/raw/`](../data/raw/): doce tablas en CSV de enero de 2024 a diciembre de 2025, tal como llegan. El extracto de
  SAP va en un fichero por mes, 24 en total, con 911 apuntes en los dos años. Traen su diccionario
  ([`diccionario.md`](../data/raw/diccionario.md)), las filas y la huella SHA-256 de cada fichero
  ([`manifest.json`](../data/raw/manifest.json)) y una copia de cada tabla en `.xlsx` para consultarla. Cómo se cargan
  está en su [`README.md`](../data/raw/README.md). No se modifican. Los extractos de enero a junio de 2024 son los de
  la entrega corregida de la versión 1.1, con el impuesto del 7 % calculado como fijaba la norma de ese semestre.
- [`data/parametros/`](../data/parametros/): lo que el cierre necesita y SAP no trae, la parada presupuestada de cada
  año y las tarifas por MWh. Lo leen Python y Power BI ([`README.md`](../data/parametros/README.md)).
- [`data/processed/`](../data/processed/): las diez tablas en Parquet que deja el script `04`: cinco de hechos, cuatro
  dimensiones y el calendario. Son las mismas que construye Power BI.

## Los dos árboles de objetos de coste

En SAP, cada gasto se apunta a un **objeto de coste**, que es quien lo recibe. La central tiene dos clases de objeto y
cada una cuelga de su propio árbol. Los dos árboles no se mezclan.

**El árbol de centros de coste.**

```text
Central Nuclear Meridiana              (raíz)
├── Explotación                        (nodo)
│   ├── Operación                      (centro) ◄ apuntes
│   └── Mantenimiento                  (centro) ◄ apuntes
└── Estructura                         (nodo)
    └── Estructura y servicios         (centro) ◄ apuntes
```

- **Los nodos solo agrupan.** La central, Explotación y Estructura no reciben ningún apunte: suman lo de los centros
  que cuelgan de ellos.
- **Los apuntes van a los centros**, las hojas del árbol. Cada centro tiene un responsable, nombrado por su cargo. A
  él se le pide la explicación de sus desviaciones.

**El árbol de proyectos.**

```text
Recarga de 2024                        (proyecto)
├── Mantenimiento en parada            (elemento) → centro Mantenimiento
└── Inspección y revisión              (elemento) → activo en curso

Recarga de 2025                        (proyecto)
├── Mantenimiento en parada            (elemento) → centro Mantenimiento
└── Inspección y revisión              (elemento) → activo en curso

Inversión de 2024                      (proyecto)
└── Modificaciones e inversión         (elemento) → activo en curso

Inversión de 2025                      (proyecto)
└── Modificaciones e inversión         (elemento) → activo en curso

Inversión de 2026                      (proyecto)
└── Modificaciones e inversión         (elemento) → activo en curso
```

- **Un proyecto** es una recarga o la inversión de un año. Se divide en **elementos PEP**, que en SAP son las partes de
  un proyecto, cada una con su presupuesto y su receptor.
- **Al cerrar el proyecto, la liquidación pasa su coste al receptor**, el que marca la flecha. El mantenimiento en
  parada va al centro Mantenimiento como gasto del año. La inspección y la inversión van a activo en curso, que se
  amortiza después.
- **Cada apunte va a un solo objeto**: un centro o un elemento de proyecto.

El gasto se agrupa además en 17 partidas, las clases de coste de SAP. Trece son de gasto y cuatro son técnicas: los
trabajos de la recarga y la inversión, que se cargan a un proyecto; la liquidación, que lo vacía; y la activación, que
pasa su coste al inmovilizado. Una de las partidas más grandes es la prestación a **Enresa**, la empresa pública que
gestiona los residuos radiactivos y el desmantelamiento de las centrales: cada central le paga una tarifa por cada kWh
que produce.

## Las herramientas

**Python** hace la cadena entera, en scripts numerados en el orden del proceso. La cabecera de cada uno dice qué lee,
qué deja, de qué paso anterior depende y cuándo para.

| Script | Qué hace |
|---|---|
| [`01_diccionario_datos.py`](../scripts/01_diccionario_datos.py) | perfila cada columna de las doce tablas y la compara con el diccionario de la organización |
| [`02_calidad_datos.py`](../scripts/02_calidad_datos.py) | diagnostica la calidad de los datos sin corregir nada |
| [`03_modelado_datos.py`](../scripts/03_modelado_datos.py) | comprueba lo que afirma el diseño del modelo de datos |
| [`04_transformacion_datos.py`](../scripts/04_transformacion_datos.py) | construye las dimensiones, las tablas de hechos y el calendario, las mismas que Power BI |
| [`05_analisis_exploratorio.py`](../scripts/05_analisis_exploratorio.py) | describe el real frente al presupuesto de 2025 |
| [`06_indicadores.py`](../scripts/06_indicadores.py) | contesta las seis preguntas y la cifra que mide valor, cada cifra por dos caminos |
| [`07_presupuesto_excel.py`](../scripts/07_presupuesto_excel.py) | escribe el presupuesto de 2026 en Excel con fórmulas y lo cuadra con los indicadores |
| [`08_informe_ejecutivo.py`](../scripts/08_informe_ejecutivo.py) | monta el informe ejecutivo en HTML y lo imprime a PDF |
| [`09_informe_final.py`](../scripts/09_informe_final.py) | monta el informe final en HTML y el CSV de sus gráficos |
| [`10_cuadro_de_mando.py`](../scripts/10_cuadro_de_mando.py) | escribe las cuatro páginas del cuadro de mando de Power BI |
| [`11_cuadro_de_mando_html.py`](../scripts/11_cuadro_de_mando_html.py) | rehace el cuadro de mando en HTML con las cifras de Python |
| [`12_diccionario_medidas.py`](../scripts/12_diccionario_medidas.py) | escribe el diccionario de las medidas de Power BI leyendo la definición del modelo |

Dos módulos sirven a varios scripts. [`fecha_cierre.py`](../scripts/fecha_cierre.py) saca la fecha de cierre del
último extracto que ha llegado, para los scripts 01 a 04 y 06. [`entorno_del_caso.py`](../scripts/entorno_del_caso.py)
avisa si Python o pandas no tienen las versiones del entorno congelado, para los scripts 09 a 11. Las piezas comunes
de los informes (gráficos en SVG, montaje de páginas, hoja de estilos y el banco que comprueba un HTML contra las
reglas de forma) están en [`assets/`](../assets/), con las [reglas de salida](../assets/reglas_de_salida.md) y los
patrones de cada informe.

**Power Query y Power BI.** El modelo de
[`powerbi/control_gestion_central_nuclear.pbip`](../powerbi/control_gestion_central_nuclear.pbip) lee con Power Query
los ficheros de `data/raw/` tal como llegan y los prepara él mismo. Lee de `data/parametros/` la parada presupuestada
y las tarifas, los mismos ficheros que usa Python. Las tablas de Python solo las lee para comprobar que Power BI da lo
mismo. Tiene 25 tablas, 13 relaciones y 101 medidas DAX. Cada cifra de las seis preguntas tiene su medida, que cuadra
con `informes/indicadores.json` en la tabla `comprobaciones_indicadores`. Cada medida está explicada, con su fórmula y
la cifra de Python con la que cuadra, en el [diccionario de las medidas](modelo/diccionario-medidas.md). El cuadro de
mando tiene cuatro páginas, con el cierre de diciembre de 2025:

| Página | Qué responde |
|---|---|
| [1. El gasto](../powerbi/capturas/01_el_gasto.png) | el gasto de cada mes y de cada partida frente a su presupuesto, con el puente del presupuesto al real |
| [2. Las desviaciones](../powerbi/capturas/02_las_desviaciones.png) | las desviaciones frente al presupuesto flexible y a quién se pide cada una (pregunta 3) |
| [3. Producción y coste por MWh](../powerbi/capturas/03_produccion_y_coste_por_mwh.png) | los MWh de cada mes y el coste por MWh acumulado del año (pregunta 5) |
| [4. La recarga](../powerbi/capturas/04_la_recarga.png) | el coste de la recarga frente a su presupuesto, por elemento y por mes (pregunta 4) |

Las cuatro páginas exportadas están en [`powerbi/cuadro_de_mando.pdf`](../powerbi/cuadro_de_mando.pdf).

Para abrir el modelo:

1. Abrir `powerbi/control_gestion_central_nuclear.pbip` con Power BI Desktop.
2. En **Transformar datos**, **Editar parámetros**, poner en `CarpetaDatos` la ruta completa de la carpeta del
   repositorio en el equipo, terminada en barra invertida. El valor que trae, `<carpeta del repositorio>\`, es solo un
   ejemplo. Las rutas de `data/raw/`, `data/processed/`, `data/parametros/` e `informes/` salen de él.
3. **Aplicar cambios** y **Actualizar**. El modelo se publica sin la caché de datos, así que la primera carga lee todas
   las tablas.

**Excel.** El presupuesto de 2026 se entrega en un libro con fórmulas vivas, una hoja por escenario. El script `07` lo
escribe, LibreOffice lo recalcula sin abrir ninguna ventana y el script comprueba que sus 1.404 celdas de importe
cuadran al céntimo con los indicadores.

## El modelo de Power BI

El diseño completo, con el porqué de cada decisión, está en el [modelo de datos](modelo/modelo-datos.md); su apartado
11 describe el modelo tal como quedó construido.

### Las tablas

| Tabla | Tipo | De dónde sale | Para qué sirve |
|---|---|---|---|
| `hechos_extracto` | hechos | los 24 extractos de SAP, juntados por Power Query | el gasto real: un apunte por fila (911) |
| `hechos_operacion` | hechos | `operacion_mensual.csv` | los MWh, los días de parada y el precio de la energía de cada mes (24) |
| `hechos_presupuesto_gasto` | hechos | los presupuestos de gasto de 2025 y 2026, pasados a un mes por fila | el presupuesto por escenario, partida, centro y mes (624) |
| `hechos_presupuesto_proyectos` | hechos | `presupuesto_proyectos.csv`, pasado a un mes por fila | el presupuesto de cada elemento de proyecto por mes (48) |
| `hechos_amortizacion_fiscal` | hechos | `amortizacion_fiscal.csv` | la amortización contable y la fiscal de cada activo y año (11) |
| `dim_clase_coste` | dimensión | `clases_coste.csv` | las 17 partidas, con su grupo y su componente del coste por MWh |
| `dim_centro_coste` | dimensión | `centros_coste.csv` con el árbol de centros dentro | los tres centros, con su nodo y su raíz |
| `dim_elemento_pep` | dimensión | `elementos_pep.csv` con su proyecto dentro | los siete elementos de proyecto |
| `dim_activo` | dimensión | `activos_fijos.csv` | los siete activos |
| `Calendario` | dimensión | el Parquet del calendario de Python | un día por fila de 2024 a 2026, con la marca de mes cerrado |
| `parametros_paradas` | parámetros | `data/parametros/paradas_presupuestadas.csv` | la parada presupuestada de cada año, con su primer y su último día |
| `parametros_tarifas` | parámetros | `data/parametros/tarifas.csv` | la tarifa por MWh de cada partida que sigue a la producción, con la fecha desde la que vale |
| `desviaciones_ultimo_anio` | calculada | DAX sobre las tablas de hechos | real, presupuesto, flexible y tipos de desviación por partida, centro y mes del último año cerrado (pregunta 3 y cifra que mide valor) |
| `coste_mwh_por_anio` | calculada | DAX | el gasto y los MWh de cada año, por componente (pregunta 5) |
| `ajuste_fiscal_prorrateo` | calculada | DAX | la amortización fiscal repartida por meses en servicio (pregunta 2) |
| `presupuesto_siguiente_anio` | calculada | DAX | el presupuesto del año siguiente por escenario, partida, centro y mes, frente a la plantilla (pregunta 6) |
| `pasos_puente` | calculada | DAX | los cuatro pasos del puente del presupuesto al real de la página 1, en su orden |
| `control_python`, `control_python_grupos` | control | los Parquet de `data/processed/` | las filas y las sumas de Python, por tabla y por grupo |
| `control_indicadores`, `control_presupuesto` | control | `informes/indicadores.json` | las cifras de Python y las celdas del presupuesto de 2026 |
| `comprobaciones` | control | DAX | cada tabla de Power BI frente a la de Python y las claves sin pareja o repetidas (42 filas) |
| `comprobaciones_indicadores` | control | DAX | cada medida frente a su cifra de Python, con su tolerancia (70 filas) |
| `comprobaciones_cuadro` | control | DAX | cada cifra del cuadro de mando frente a una medida ya cuadrada (22 filas) |
| `_Medidas` | medidas | DAX | guarda las 101 medidas |

### Las relaciones

Las 13 relaciones van de muchos a uno, de la tabla de hechos a la dimensión, con el filtro en un solo sentido, de la
dimensión a los hechos. Todas están activas. Las tablas de parámetros, las calculadas y las de control no tienen
relaciones: las medidas las leen enteras.

| Desde (muchos) | Hacia (uno) | Columnas |
|---|---|---|
| `hechos_extracto` | `dim_clase_coste` | `clase_coste` → `clase_coste` |
| `hechos_extracto` | `dim_centro_coste` | `centro_coste` → `centro_coste` |
| `hechos_extracto` | `dim_elemento_pep` | `elemento_pep` → `elemento_pep` |
| `hechos_extracto` | `dim_activo` | `activo` → `activo` |
| `hechos_extracto` | `Calendario` | `fecha_contabilizacion` → `fecha` |
| `hechos_operacion` | `Calendario` | `mes` → `fecha` |
| `hechos_presupuesto_gasto` | `dim_clase_coste` | `clase_coste` → `clase_coste` |
| `hechos_presupuesto_gasto` | `dim_centro_coste` | `centro_coste` → `centro_coste` |
| `hechos_presupuesto_gasto` | `Calendario` | `fecha_mes` → `fecha` |
| `hechos_presupuesto_proyectos` | `dim_elemento_pep` | `elemento_pep` → `elemento_pep` |
| `hechos_presupuesto_proyectos` | `Calendario` | `fecha_mes` → `fecha` |
| `hechos_amortizacion_fiscal` | `dim_activo` | `activo` → `activo` |
| `hechos_amortizacion_fiscal` | `Calendario` | `fecha_ejercicio` → `fecha` |

Cada apunte va a un solo objeto, un centro o un elemento de proyecto. Por eso 110 apuntes llegan sin centro, 829 sin
elemento y 801 sin activo. Power BI los une con la fila en blanco que añade a la dimensión; la medida del gasto solo
suma los apuntes con centro.

```mermaid
erDiagram
    dim_clase_coste ||--o{ hechos_extracto : "clase_coste"
    dim_centro_coste |o--o{ hechos_extracto : "centro_coste"
    dim_elemento_pep |o--o{ hechos_extracto : "elemento_pep"
    dim_activo |o--o{ hechos_extracto : "activo"
    Calendario ||--o{ hechos_extracto : "fecha_contabilizacion"
    Calendario ||--o{ hechos_operacion : "mes"
    dim_clase_coste ||--o{ hechos_presupuesto_gasto : "clase_coste"
    dim_centro_coste ||--o{ hechos_presupuesto_gasto : "centro_coste"
    Calendario ||--o{ hechos_presupuesto_gasto : "fecha_mes"
    dim_elemento_pep ||--o{ hechos_presupuesto_proyectos : "elemento_pep"
    Calendario ||--o{ hechos_presupuesto_proyectos : "fecha_mes"
    dim_activo ||--o{ hechos_amortizacion_fiscal : "activo"
    Calendario ||--o{ hechos_amortizacion_fiscal : "fecha_ejercicio"
```

### Lo que hace Power Query antes de cargar

Power Query lee los ficheros y los prepara; cada paso queda guardado y se repite igual en cada actualización.

1. **Junta los 24 extractos** de la carpeta `data/raw/`, sin sus subcarpetas. Guarda el nombre de cada fichero. El
   mes que llegue después entra con los mismos pasos.
2. **Pone el tipo de cada columna** con la configuración regional Inglés (Estados Unidos), porque los ficheros usan el
   punto decimal. Los importes van como número decimal fijo, que suma al céntimo.
3. **Deja como nulo cada celda vacía**: 2.578 en total, las mismas que cuenta el diagnóstico de calidad.
4. **En el extracto**, quita la columna del proyecto, que llega por el elemento. Añade a cada apunte de mantenimiento
   en parada el elemento de la recarga al que se liquida.
5. **Pasa los presupuestos de un mes por columna a un mes por fila.** Esto se llama **anular la dinamización**: las
   doce columnas de mes se convierten en dos, una con el mes y otra con el importe. Sin este paso el presupuesto no se
   puede comparar con el real mes a mes. Se usa «Anular dinamización de otras columnas» con las columnas de clave
   seleccionadas, para que un mes nuevo de la plantilla pase también a filas. Si la plantilla trae una columna que no
   es un mes, la actualización falla con el mensaje «Columna que no es un mes» en lugar de duplicar el presupuesto.

   | Presupuesto | Columnas de clave | Filas antes | Filas después | Suma, que no cambia |
   |---|---|---:|---:|---:|
   | presupuesto de gasto de 2025 | escenario, partida, centro | 13 | 156 | 455.456.018,10 € |
   | presupuesto de gasto de 2026 | escenario, partida, centro | 39 | 468 | 1.288.406.676,42 € |
   | presupuesto de proyectos | proyecto, elemento | 4 | 48 | 79.250.000,00 € |

   Después forma la fecha del mes y junta los presupuestos de 2025 y 2026 en una tabla de 624 filas.
6. **Forma las dimensiones**: mete el árbol de centros dentro de cada centro y el proyecto dentro de cada elemento.
7. **Lee el calendario** del Parquet de Python, sin ningún paso.
8. **Lee los dos ficheros de parámetros** de `data/parametros/`, con sus fechas y sus tarifas.

## El cierre de cada mes

El cierre de un mes no toca el código, tampoco el primero de un año nuevo. Llegan a `data/raw/` el extracto del mes,
la fila del mes de la operación y el manifiesto con su fecha de corte. Se ejecutan los seis scripts del cierre en
orden (01, 02, 03, 04, 06 y 11) y se comprueba que todos dan la misma fecha de cierre. Los scripts 01 a 04 y 06 la
sacan del último extracto que ha llegado; si el manifiesto declara otra, paran sin escribir ninguna cifra. El año sale
de esa fecha. Después se actualiza el modelo de Power BI y se mira que la tabla `comprobaciones` salga entera en
«cuadra».

Lo que mira un año entero espera a diciembre o compara los mismos meses de los dos años. Dos cierres se ensayaron en
una copia del proyecto:

- **noviembre de 2025** ([`tests/probar_cierre_simulado.py`](../tests/probar_cierre_simulado.py)): 23 meses cerrados
  y todas las validaciones de los indicadores en verde;
- **enero de 2026** ([`tests/probar_cierre_enero_2026.py`](../tests/probar_cierre_enero_2026.py)), el cambio de año,
  con una entrega de prueba: 25 meses cerrados, las desviaciones de enero frente al presupuesto de 2026 y lo que solo
  se calcula en diciembre, sin calcular y con su motivo.

Los pasos y lo que se comprueba están en la [guía del cierre](metodo/guia_del_cierre.md).

## Estructura del repositorio

```text
control-gestion-central-nuclear/
├── data/
│   ├── raw/             las doce tablas de entrada (24 ficheros de extracto), su diccionario, su manifiesto y su copia en .xlsx
│   ├── parametros/      la parada presupuestada de cada año y las tarifas por MWh
│   └── processed/       las diez tablas en Parquet que deja el script 04
├── scripts/             la cadena del 01 al 12 y sus dos módulos comunes
├── tests/               una prueba por script, los ensayos del cierre de noviembre y de enero y las cifras de referencia
├── informes/            los informes, el cuadro de mando en HTML, el Excel de 2026 y los informes de cada paso
│   ├── reconocimiento/  el cuaderno del primer reconocimiento de los datos
│   └── capturas_cuadro_mando/  las capturas del cuadro de mando en HTML
├── powerbi/             el modelo de Power BI en formato de proyecto (.pbip), sus capturas y su PDF
├── assets/              las piezas comunes de los informes y sus reglas de forma
├── docs/                la documentación del proyecto: negocio, empresa, fuentes, modelo y método
├── environment.yml      los paquetes del entorno de conda, con su versión mínima
└── environment_congelado.yml  el mismo entorno, con la versión exacta de cada paquete
```

La documentación se lee en el orden de su [índice](00_indice.md).

## Las pruebas

Cada script tiene su prueba en [`tests/`](../tests/), con casos pequeños escritos a mano que tienen que salir en rojo
y, con `--datos`, la comprobación de las salidas reales por otro camino. Se lanzan con `-W error`, que convierte
cualquier aviso en un fallo:

```bash
PYTHONUTF8=1 python -W error tests/probar_06_indicadores.py --datos
```

La integración continua ([`.github/workflows/ci.yml`](../.github/workflows/ci.yml)) rehace en cada cambio la cadena
del cierre, los dos informes y el diccionario de las medidas. Compara sus salidas con las del repositorio: los JSON,
campo a campo, sin la fecha ni la duración de la ejecución. Pasa además las pruebas de los scripts 01 a 06, 08, 09, 10
y 12, la del entorno, la de la fecha de cierre y los ensayos del cierre de noviembre y de enero. Se pasan en local:

- el script `07` y su prueba, que necesitan LibreOffice;
- la prueba del `11`, que hace capturas con Chrome o Edge sin ventana;
- el modelo de Power BI, que se comprueba al actualizarlo con sus tablas `comprobaciones`, `comprobaciones_indicadores`
  y `comprobaciones_cuadro`.
