English version: [README.en.md](README.en.md)

# Control de gestión de una central nuclear (Central Nuclear Meridiana, 2024-2025)

**Caso de práctica con datos ficticios.** La Central Nuclear Meridiana no existe y ningún dato es de una persona. Las
tarifas y los impuestos siguen la norma española.

El proyecto lleva el control de gestión de una central nuclear de principio a fin. Cada mes cierra el gasto real que
llega de SAP, lo compara con el presupuesto y pide la explicación de cada desviación al responsable de su centro. Al
cerrar el año prepara el presupuesto del siguiente. Lo hacen Python, Power BI y Excel. Las cifras de Python y de
Power BI coinciden al céntimo.

**El resultado principal.** En 2025 la parada para recargar el combustible duró 42 días frente a los 35 presupuestados.
Costó 4,48 millones de euros más de lo previsto. De ellos, 3,85 millones vienen de los días de más y 0,63 millones de lo
que costó cada día. La mitad del coste de la recarga es gasto del año; la otra mitad es una revisión que se activa y se
amortiza hasta la recarga siguiente.

[![CI](https://github.com/jleonceo/control-gestion-central-nuclear/actions/workflows/ci.yml/badge.svg)](https://github.com/jleonceo/control-gestion-central-nuclear/actions/workflows/ci.yml)

Informes: [informe final](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html) ·
[informe ejecutivo](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_ejecutivo.html)
([PDF](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_ejecutivo.pdf)) ·
[cuadro de mando](https://jleonceo.github.io/control-gestion-central-nuclear/informes/cuadro_de_mando.html)

![La página «El gasto» del cuadro de mando de Power BI: el gasto de 2025 frente al presupuesto, por mes y por partida](powerbi/capturas/01_el_gasto.png)

*El cuadro de mando de Power BI, página «El gasto»: el gasto de 2025 frente a su presupuesto, por mes y por partida.*

## Cómo está montado

```text
Extracto de costes de SAP ─┐
Plantilla del presupuesto ─┼─► Python cierra el mes, contesta las seis
Datos de la planta        ─┘   preguntas y prepara el presupuesto de 2026
                                 │
                                 ├─► Informe final e informe ejecutivo
                                 ├─► Cuadro de mando en Power BI y en HTML
                                 └─► Presupuesto de 2026 en Excel

Power BI lee los mismos ficheros con Power Query y cuadra cada cifra con Python.
```

## Contenido

| Qué buscas | Dónde está |
|---|---|
| Las respuestas | [Las seis preguntas y su respuesta](#las-seis-preguntas-y-su-respuesta) · [Los informes](#los-informes) |
| Cómo se hizo el proyecto | [Memoria del proyecto](docs/01_memoria_del_proyecto.md): el problema, las decisiones y lo que se aprendió |
| Los términos de control de gestión | [Glosario](docs/02_glosario_de_control_de_gestion.md), con un ejemplo de la central en cada término |
| Ejecutarlo | [Cómo se ejecuta](#cómo-se-ejecuta) · [El cierre de cada mes](#el-cierre-de-cada-mes) |
| Los datos y la empresa | [Los datos](#los-datos) · [El árbol de centros de coste](#el-árbol-de-centros-de-coste) |
| Las herramientas | [Python, Power BI y Excel](#las-herramientas) · [El modelo de Power BI](#el-modelo-de-power-bi) |
| Revisar el código | [Para revisar el código](#para-revisar-el-código) · [Las pruebas](#las-pruebas) |
| Todo el repositorio | [Estructura del repositorio](#estructura-del-repositorio) · [Índice de la documentación](docs/00_indice.md) |

## Las seis preguntas y su respuesta

La dirección económico-financiera de la central pidió contestar seis preguntas con el cierre de diciembre de 2025.
Cada respuesta enlaza con la página del informe final que la explica. Las seis respuestas juntas están en el anexo A
del [informe final](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p12).

| Pregunta | Respuesta |
|---|---|
| 1. ¿Cuadra el real de cada mes con el fichero de SAP y están todos sus gastos? | [Los 24 meses de 2024 y 2025 quedan cerrados](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p8): 911 apuntes con 980.311.169,17 €, lo mismo que los ficheros de SAP |
| 2. ¿Están liquidados los proyectos y es correcta la amortización? | [Ningún proyecto queda con saldo y la amortización cuadra con la tabla fiscal](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p9) en los 11 pares de activo y año. Con la amortización fiscal repartida por los meses en servicio, el ajuste del impuesto sube 699.387,50 € |
| 3. ¿Qué desviaciones de 2025 pasan del umbral? ¿Cuántos euros vienen de producir distinto y cuántos de pagar o consumir distinto? | [16 de 156 combinaciones de partida, centro y mes](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p4); 13 se piden a los responsables de los centros y 3 se explican en el proyecto de la recarga |
| 4. ¿Cuántos euros se desvió la recarga de 2025? ¿Qué parte viene de los días de más y qué parte del coste por día? | [4.480.000 € por encima del presupuesto](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p2): 3.850.000 € por durar 42 días en lugar de 35 y 630.000 € por el coste de cada día |
| 5. ¿Cuántos euros cuesta el MWh cada mes y qué parte es combustible, tributos, operación y mantenimiento y amortización? | [61,98 € en 2024 y 65,43 € en 2025](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p6): de los 3,45 € de subida, 1,04 € vienen de producir menos y 2,41 € de gastar más |
| 6. ¿Cuántos euros hay que presupuestar en 2026 por partida y mes, en cada escenario? | [480.226.508,44 € en el escenario base](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p7), 3.366.211,74 € más que la plantilla que llegó |
| La cifra que mide valor: de cada 100 € de desviación de 2025, ¿cuántos dependen de la gestión de la central? | [68,18 €](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p5) |

Algunos términos de la tabla:

- **Un proyecto liquidado** es el que ya ha pasado todo su coste a quien lo recibe, un centro de coste o el
  inmovilizado, y queda con saldo cero. Esa operación se llama **liquidación**.
- **La recarga** es la parada programada en la que se cambia parte del combustible del reactor y se hacen la
  inspección y la revisión periódicas. La de 2025 se presupuestó en 35 días.
- **Una revisión activada** es la parte de la recarga que no es gasto del año: se suma al inmovilizado y se amortiza
  en los 18 meses que faltan hasta la recarga siguiente.
- **El presupuesto flexible** es el presupuesto con el gasto variable ajustado a los MWh que de verdad se produjeron.
  Frente a él, una desviación ya no mezcla lo que se gastó con lo que se produjo.
- **Los tres escenarios del presupuesto de 2026** cambian las entradas y no las fórmulas: el base, con el cierre de la
  central en 2029; la prórroga, con el cierre en 2034; y la prórroga sin el impuesto del 7 % sobre el valor de la
  producción.
- **Depender de la gestión** quiere decir que la central puede cambiarlo: los gastos fijos, lo que consume por MWh y
  lo que dura la recarga. No dependen de ella las tarifas que fija la norma ni lo que se produjo de menos por causas
  que no controla.

## Los informes

- **Informe final** ([abrir](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html),
  [`informes/informe_final.html`](informes/informe_final.html)): once páginas y un anexo para la dirección
  económico-financiera, con seis límites y cuatro decisiones. Las cifras de sus gráficos están en
  [`informes/informe_final_graficos.csv`](informes/informe_final_graficos.csv).
- **Informe ejecutivo** ([abrir](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_ejecutivo.html),
  [`informes/informe_ejecutivo.html`](informes/informe_ejecutivo.html), [PDF](informes/informe_ejecutivo.pdf)): lo
  que se pide aprobar al equipo directivo.
- **Cuadro de mando** ([abrir](https://jleonceo.github.io/control-gestion-central-nuclear/informes/cuadro_de_mando.html),
  [`informes/cuadro_de_mando.html`](informes/cuadro_de_mando.html)): las cuatro páginas del cuadro de mando de Power
  BI en HTML, para verlas sin Power BI. Las desviaciones que pasan el umbral están en
  [`informes/cuadro_de_mando_desviaciones.csv`](informes/cuadro_de_mando_desviaciones.csv).
- **Presupuesto de 2026** ([`informes/presupuesto_2026.xlsx`](informes/presupuesto_2026.xlsx)): un libro de Excel con
  una hoja por escenario y fórmulas vivas, por partida, centro y mes.
- **Los informes de cada paso**, en [`informes/`](informes/): calidad de los datos, comprobación del modelo,
  transformación, análisis exploratorio e indicadores. Cada uno deja un JSON con todas sus cifras y un Markdown o un
  HTML generado de ese mismo JSON.

## Cómo se ejecuta

Hace falta conda. Con una consola bash (en Windows, Git Bash):

```bash
git clone https://github.com/jleonceo/control-gestion-central-nuclear.git && cd control-gestion-central-nuclear
conda env create -f environment_congelado.yml && conda activate control_gestion_central_nuclear
for s in 01_diccionario_datos 02_calidad_datos 03_modelado_datos 04_transformacion_datos 06_indicadores 11_cuadro_de_mando_html; do PYTHONUTF8=1 python -W error "scripts/$s.py" || break; done
```

El último comando es el cierre de un mes: rehace, desde los datos de entrada de [`data/raw/`](data/raw/), las tablas
de [`data/processed/`](data/processed/), los informes de cada paso, los indicadores y el cuadro de mando en HTML.
[`environment_congelado.yml`](environment_congelado.yml) fija la versión exacta de cada paquete. Los scripts `09`,
`10` y `11` paran si Python o pandas no tienen las versiones con que se comprobó.

Los demás scripts rehacen las salidas del año y se ejecutan igual:

- `05_analisis_exploratorio.py`, el exploratorio del real y el presupuesto de 2025;
- `07_presupuesto_excel.py`, el libro de Excel de 2026, que necesita LibreOffice para recalcular las fórmulas;
- `08_informe_ejecutivo.py`, que imprime el PDF con Microsoft Edge;
- `09_informe_final.py` y `10_cuadro_de_mando.py`, el informe final y las páginas de Power BI.

## Los datos

Los datos son sintéticos: describen una central ficticia, la Central Nuclear Meridiana, con un reactor de 1.000 MW.
No hay datos de personas: cada responsable va por su cargo. Simulan la información que llega cada mes de tres
sistemas: el extracto de costes de SAP, la plantilla del presupuesto y el sistema de la planta, con la producción y
los días de parada. Las tarifas y los impuestos siguen la norma española, citada en
[`docs/fuentes/00_fuentes_leidas.md`](docs/fuentes/00_fuentes_leidas.md).

- [`data/raw/`](data/raw/): doce tablas en CSV de enero de 2024 a diciembre de 2025, tal como llegan. El extracto de
  SAP va en un fichero por mes, 24 en total. Traen su diccionario ([`diccionario.md`](data/raw/diccionario.md)), las
  filas y la huella SHA-256 de cada fichero ([`manifest.json`](data/raw/manifest.json)) y una copia de cada tabla en
  `.xlsx` para consultarla. Cómo se cargan está en su [`README.md`](data/raw/README.md). No se modifican.
- [`data/processed/`](data/processed/): las diez tablas en Parquet que deja el script `04`: cinco de hechos, cuatro
  dimensiones y el calendario. Son las mismas que construye Power BI.

Los datos son pequeños: el extracto de SAP tiene 911 apuntes en los dos años.

## El árbol de centros de coste

En SAP, cada gasto se apunta a un **objeto de coste**, que es quien lo recibe. La central tiene dos clases de objeto y
cada una cuelga de su propio árbol.

```
Árbol de centros de coste                      Árbol de proyectos

Central Nuclear Meridiana   (raíz)             Recarga de 2024              (proyecto)
├── Explotación             (nodo)             ├── Mantenimiento en parada  (elemento) → se liquida al centro Mantenimiento
│   ├── Operación           (centro) ◄ apuntes └── Inspección y revisión    (elemento) → se liquida a activo en curso
│   └── Mantenimiento       (centro) ◄ apuntes Recarga de 2025              (proyecto)
└── Estructura              (nodo)             ├── Mantenimiento en parada  (elemento) → centro Mantenimiento
    └── Estructura y        (centro) ◄ apuntes └── Inspección y revisión    (elemento) → activo en curso
        servicios                              Inversión de 2024, de 2025 y de 2026  (un proyecto cada año)
                                               └── Modificaciones e inversión  (elemento) → activo en curso
```

- **Los nodos solo agrupan.** La central, Explotación y Estructura no reciben ningún apunte: suman lo de los centros
  que cuelgan de ellos.
- **Los apuntes van a los centros**, las hojas del árbol. Cada centro tiene un responsable, nombrado por su cargo, y a
  él se le pide la explicación de sus desviaciones.
- **Los proyectos tienen su propio árbol.** Un proyecto es una recarga o la inversión de un año. Se divide en
  **elementos PEP**, que en SAP son las partes de un proyecto, cada una con su presupuesto y su receptor. Al cerrar el
  proyecto, la liquidación pasa su coste al receptor: el mantenimiento en parada va al centro Mantenimiento como
  gasto del año; la inspección y la inversión van a activo en curso, que se amortiza después.
- **Cada apunte va a un solo objeto**: un centro o un elemento de proyecto.

El gasto se agrupa además en 17 partidas, las clases de coste de SAP. Una de las más grandes es la prestación a
**Enresa**, la empresa pública que gestiona los residuos radiactivos y el desmantelamiento de las centrales: cada
central le paga una tarifa por cada kWh que produce.

## Las herramientas

**Python** hace la cadena entera, en scripts numerados en el orden del proceso. La cabecera de cada uno dice qué lee,
qué deja, de qué paso anterior depende y cuándo para.

| Script | Qué hace |
|---|---|
| [`01_diccionario_datos.py`](scripts/01_diccionario_datos.py) | perfila cada columna de las doce tablas y la compara con el diccionario de la organización |
| [`02_calidad_datos.py`](scripts/02_calidad_datos.py) | diagnostica la calidad de los datos sin corregir nada |
| [`03_modelado_datos.py`](scripts/03_modelado_datos.py) | comprueba lo que afirma el diseño del modelo de datos |
| [`04_transformacion_datos.py`](scripts/04_transformacion_datos.py) | construye las dimensiones, las tablas de hechos y el calendario, las mismas que Power BI |
| [`05_analisis_exploratorio.py`](scripts/05_analisis_exploratorio.py) | describe el real frente al presupuesto de 2025 |
| [`06_indicadores.py`](scripts/06_indicadores.py) | contesta las seis preguntas y la cifra que mide valor, cada cifra por dos caminos |
| [`07_presupuesto_excel.py`](scripts/07_presupuesto_excel.py) | escribe el presupuesto de 2026 en Excel con fórmulas y lo cuadra con los indicadores |
| [`08_informe_ejecutivo.py`](scripts/08_informe_ejecutivo.py) | monta el informe ejecutivo en HTML y lo imprime a PDF |
| [`09_informe_final.py`](scripts/09_informe_final.py) | monta el informe final en HTML y el CSV de sus gráficos |
| [`10_cuadro_de_mando.py`](scripts/10_cuadro_de_mando.py) | escribe las cuatro páginas del cuadro de mando de Power BI |
| [`11_cuadro_de_mando_html.py`](scripts/11_cuadro_de_mando_html.py) | rehace el cuadro de mando en HTML con las cifras de Python |

Dos módulos sirven a varios scripts: [`fecha_cierre.py`](scripts/fecha_cierre.py) saca la fecha de cierre del último
extracto que ha llegado, para los scripts 01 a 04 y 06, y [`entorno_del_caso.py`](scripts/entorno_del_caso.py)
comprueba las versiones de Python y pandas, para los scripts 09 a 11. Las piezas comunes de los informes (gráficos
en SVG, montaje de páginas, hoja de estilos y el banco que comprueba un HTML contra las reglas de forma) están en
[`assets/`](assets/), con las [reglas de salida](assets/reglas_de_salida.md) y los patrones de cada informe.

**Power Query y Power BI.** El modelo de [`powerbi/control_gestion_central_nuclear.pbip`](powerbi/control_gestion_central_nuclear.pbip)
lee con Power Query los ficheros de `data/raw/` tal como llegan y los prepara él mismo. Las tablas de Python solo las
lee para comprobar que Power BI da lo mismo. Tiene 22 tablas, 13 relaciones y 98 medidas DAX. Cada cifra de las seis
preguntas tiene su medida, que cuadra con `informes/indicadores.json` en la tabla `comprobaciones_indicadores`
([`informes/medidas_power_bi.md`](informes/medidas_power_bi.md)). El cuadro de mando tiene cuatro páginas, con el
cierre de diciembre de 2025:

| Página | Qué responde |
|---|---|
| [1. El gasto](powerbi/capturas/01_el_gasto.png) | el gasto de cada mes y de cada partida frente a su presupuesto |
| [2. Las desviaciones](powerbi/capturas/02_las_desviaciones.png) | las desviaciones frente al presupuesto flexible y a quién se pide cada una (pregunta 3) |
| [3. Producción y coste por MWh](powerbi/capturas/03_produccion_y_coste_por_mwh.png) | los MWh de cada mes y el coste por MWh acumulado del año (pregunta 5) |
| [4. La recarga](powerbi/capturas/04_la_recarga.png) | el coste de la recarga frente a su presupuesto, por elemento y por mes (pregunta 4) |

Las cuatro páginas exportadas están en [`powerbi/cuadro_de_mando.pdf`](powerbi/cuadro_de_mando.pdf).

Para abrir el modelo:

1. Abrir `powerbi/control_gestion_central_nuclear.pbip` con Power BI Desktop.
2. En **Transformar datos**, **Editar parámetros**, poner en `CarpetaDatos` la ruta completa de la carpeta del
   repositorio en el equipo, terminada en barra invertida. El valor que trae, `<carpeta del repositorio>\`, es solo un
   ejemplo. Las rutas de `data/raw/`, `data/processed/` e `informes/` salen de él.
3. **Aplicar cambios** y **Actualizar**. El modelo se publica sin la caché de datos, así que la primera carga lee todas
   las tablas.

**Excel.** El presupuesto de 2026 se entrega en un libro con fórmulas vivas, una hoja por escenario. El script `07` lo
escribe, LibreOffice lo recalcula sin abrir ninguna ventana y el script comprueba que sus 1.404 celdas de importe
cuadran al céntimo con los indicadores.

## El modelo de Power BI

El diseño completo, con el porqué de cada decisión, está en el [modelo de datos](docs/modelo/modelo-datos.md); su
apartado 11 describe el modelo tal como quedó construido.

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
| `desviaciones_ultimo_anio` | calculada | DAX sobre las tablas de hechos | real, presupuesto, flexible y tipos de desviación por partida, centro y mes de 2025 (pregunta 3 y cifra que mide valor) |
| `coste_mwh_por_anio` | calculada | DAX | el gasto y los MWh de cada año, por componente (pregunta 5) |
| `ajuste_fiscal_prorrateo` | calculada | DAX | la amortización fiscal repartida por meses en servicio (pregunta 2) |
| `presupuesto_siguiente_anio` | calculada | DAX | el presupuesto de 2026 por escenario, partida, centro y mes, frente a la plantilla (pregunta 6) |
| `control_python`, `control_python_grupos` | control | los Parquet de `data/processed/` | las filas y las sumas de Python, por tabla y por grupo |
| `control_indicadores`, `control_presupuesto` | control | `informes/indicadores.json` | las cifras de Python y las celdas del presupuesto de 2026 |
| `comprobaciones` | control | DAX | cada tabla de Power BI frente a la de Python y las claves sin pareja o repetidas |
| `comprobaciones_indicadores` | control | DAX | cada medida frente a su cifra de Python, con su tolerancia |
| `comprobaciones_cuadro` | control | DAX | cada cifra del cuadro de mando frente a una medida ya cuadrada |
| `_Medidas` | medidas | DAX | guarda las 98 medidas |

### Las relaciones

Las 13 relaciones van de muchos a uno, de la tabla de hechos a la dimensión, con el filtro en un solo sentido, de la
dimensión a los hechos. Todas están activas.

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

1. **Junta los 24 extractos** de la carpeta `data/raw/`, sin sus subcarpetas, y guarda el nombre de cada fichero. El
   mes que llegue después entra con los mismos pasos.
2. **Pone el tipo de cada columna** con la configuración regional Inglés (Estados Unidos), porque los ficheros usan el
   punto decimal. Los importes van como número decimal fijo, que suma al céntimo.
3. **Deja como nulo cada celda vacía**: 2.578 en total, las mismas que cuenta el diagnóstico de calidad.
4. **En el extracto**, quita la columna del proyecto, que llega por el elemento, y añade a cada apunte de mantenimiento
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

## El cierre de cada mes

El cierre de un mes no toca el código. Llegan a `data/raw/` el extracto del mes, la fila del mes de la operación y el
manifiesto con su fecha de corte. Se ejecutan los seis scripts del cierre en orden (01, 02, 03, 04, 06 y 11) y se
comprueba que todos dan la misma fecha de cierre. Los scripts 01 a 04 y 06 la sacan del último extracto que ha
llegado; si el manifiesto declara otra, paran sin escribir ninguna cifra. Después se actualiza el modelo de Power BI
y se mira que la tabla `comprobaciones` salga entera en «cuadra».

Lo que mira un año entero espera a diciembre o compara los mismos meses de los dos años. El cierre de noviembre de
2025 se ensayó en una copia del proyecto ([`tests/probar_cierre_simulado.py`](tests/probar_cierre_simulado.py)): 23
meses cerrados y todas las validaciones de los indicadores en verde. Los pasos y lo que se comprueba están en la
[guía del cierre](docs/metodo/guia_del_cierre.md).

## Estructura del repositorio

```
control-gestion-central-nuclear/
├── data/
│   ├── raw/             las doce tablas de entrada (24 ficheros de extracto), su diccionario, su manifiesto y su copia en .xlsx
│   └── processed/       las diez tablas en Parquet que deja el script 04
├── scripts/             la cadena del 01 al 11 y sus dos módulos comunes
├── tests/               una prueba por script, el ensayo del cierre de noviembre y las cifras de referencia
├── informes/            los informes, el cuadro de mando en HTML, el Excel de 2026 y los informes de cada paso
│   ├── reconocimiento/  el cuaderno del primer reconocimiento de los datos
│   └── capturas_cuadro_mando/  las capturas del cuadro de mando en HTML
├── powerbi/             el modelo de Power BI en formato de proyecto (.pbip), sus capturas y su PDF
├── assets/              las piezas comunes de los informes y sus reglas de forma
├── docs/                la documentación del proyecto: negocio, empresa, fuentes, modelo y método
├── environment.yml      los paquetes del entorno de conda
└── environment_congelado.yml  el mismo entorno, con la versión exacta de cada paquete
```

La documentación se lee en el orden de su índice, [`docs/00_indice.md`](docs/00_indice.md): primero cómo se hizo el
proyecto y qué pide la dirección, después cómo funciona la central, luego las reglas y los datos. Lo principal:

- [Briefing](docs/negocio/00_briefing.md) y [ficha del caso](docs/negocio/01_ficha_del_caso.md): el problema, las seis
  preguntas, los indicadores y la cifra que mide valor.
- [Reglas de negocio](docs/negocio/reglas-negocio.md): qué significa cada término y cómo se cierra, se controla y se
  presupuesta.
- [Cuestiones pendientes](docs/negocio/cuestiones-pendientes.md): cada criterio que faltaba, qué se decidió y dónde
  quedó.
- [Modelo de datos](docs/modelo/modelo-datos.md) y [registro de transformaciones](docs/modelo/registro-transformaciones.md):
  qué es una fila en cada tabla, cómo se cruzan y qué se cambió en los datos.
- [Planteamientos](docs/metodo/04_planteamientos.md): qué se calcula en cada pregunta y qué caso tiene que fallar.

## Para revisar el código

Cada respuesta se sigue de la pregunta a la página del informe, de ahí al indicador de
[`informes/indicadores.json`](informes/indicadores.json), que lleva su número (P1 a P6, y VALOR para la cifra que mide
valor), y de ahí a la función de [`scripts/06_indicadores.py`](scripts/06_indicadores.py) que lo calcula.

| Pregunta | Página del informe final | Indicador (`preguntas`, `cifras`) | Función |
|---|---|---|---|
| 1. El cierre de cada mes | 8 | P1 · `meses_cerrados`, `total_extracto`, `apuntes_extracto` | [`pregunta_1`](scripts/06_indicadores.py#L374) |
| 2. Proyectos y amortización | 9 | P2 · `elementos_mes_con_saldo`, `pares_contable_distinta`, `subida_ajuste_prorrateo` | [`pregunta_2`](scripts/06_indicadores.py#L544) |
| 3. Desviaciones de 2025 | 4 | P3 · `combinaciones`, `pasan_umbral`, `con_la_recarga`, `al_centro` | [`pregunta_3`](scripts/06_indicadores.py#L752) |
| 4. La recarga de 2025 | 2 | P4 · `desviacion_recarga`, `eficiencia`, `coste_por_dia` | [`pregunta_4`](scripts/06_indicadores.py#L877) |
| 5. El coste del MWh | 6 | P5 · `coste_mwh_2024`, `coste_mwh_2025`, `subida_por_producir`, `subida_por_gastar` | [`pregunta_5`](scripts/06_indicadores.py#L985) |
| 6. El presupuesto de 2026 | 7 | P6 · `total_base`, `plantilla_base`, `diferencia_base` | [`pregunta_6`](scripts/06_indicadores.py#L1177) |
| La cifra que mide valor | 5 | VALOR · `pct_gestion`, `depende`, `total_sin_signo` | [`cifra_que_mide_valor`](scripts/06_indicadores.py#L1366) |

Las cifras de la tabla de las seis preguntas se recalcularon además con pandas para este README, desde las tablas de
`data/processed/` y sin usar el script de indicadores. Coinciden todas al céntimo salvo una: lo que depende de la
gestión suma 12.782.375,99 € por esa vía y 12.782.375,96 € en los indicadores, por el redondeo al céntimo de cada
fila. El porcentaje, 68,18 €, es el mismo. El reparto de las 16 desviaciones entre los centros (13) y la recarga (3)
no se recalculó por separado. El total del presupuesto de 2026 se comprobó también en el libro de Excel recalculado.

## Las pruebas

Cada script tiene su prueba en [`tests/`](tests/), con casos pequeños escritos a mano que tienen que salir en rojo y,
con `--datos`, la comprobación de las salidas reales por otro camino. Se lanzan con `-W error`, que convierte cualquier
aviso en un fallo:

```bash
PYTHONUTF8=1 python -W error tests/probar_06_indicadores.py --datos
```

La integración continua ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) rehace en cada cambio la cadena del
cierre, comprueba que sus salidas son las del repositorio y pasa las pruebas de los scripts 01 a 06, 08, 09 y 10, la
del entorno, la de la fecha de cierre y el ensayo del cierre de noviembre. Se pasan en local:

- la prueba del `07`, que necesita LibreOffice;
- la del `11`, que hace capturas con Chrome o Edge sin ventana;
- el modelo de Power BI, que se comprueba al actualizarlo con sus tablas `comprobaciones`, `comprobaciones_indicadores`
  y `comprobaciones_cuadro`.

## Repositorios relacionados

- [control-presupuestario-gestion](https://github.com/jleonceo/control-presupuestario-gestion): el control
  presupuestario y de gestión de un grupo industrial ficticio con una planta de cobre y una división solar, con la
  misma cadena de scripts, pruebas, informes y modelo de Power BI.

## Licencia

[MIT](LICENSE).
