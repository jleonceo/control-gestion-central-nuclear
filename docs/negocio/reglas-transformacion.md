---
codigo: CN-10
titulo: "Reglas de transformación del caso: las tablas del modelo de Power BI rehechas en Python, con sus columnas nuevas, para cuadrar Power BI al céntimo"
version: "1.1"
fecha: 2026-12-04
estado: vigente (v1.1, con la fecha de referencia del último extracto, aprobada por la persona responsable el 04/12/2026); aprobado por la persona responsable el 01/12/2026
elabora: equipo de análisis de datos
revisa: control de gestión
aprueba: dirección económico-financiera
fuentes: "`../modelo/modelo-datos.md` (aprobado el 01/12/2026); `reglas-negocio.md` (versión 1.4), apartados 3 a 7; `01_ficha_del_caso.md`; `../../informes/modelado-datos.json` y `../../informes/calidad-datos.json`"
---

# Reglas de transformación del proyecto

> Este fichero lo lee el script de transformación (`scripts/04_transformacion_datos.py`). Dice qué tablas necesita el análisis y de dónde sale cada
> columna. Los criterios no se definen aquí: vienen de `reglas-negocio.md` y del diseño del modelo, que se citan por
> apartado. Este fichero no trae ningún criterio nuevo.

## Proyecto de control de gestión de la Central Nuclear Meridiana

### De qué se parte

De las doce tablas de `data/raw/`, tal como llegan, con el diseño aprobado en `docs/modelo/modelo-datos.md`.
No hay datos corregidos ni integración previa: el diagnóstico de calidad dejó tres problemas que no cambian ninguna
respuesta, así que la corrección no hizo falta (`informes/calidad-datos.json`, estado AVISO).

En este caso Power BI no lee lo que deja Python. Power Query recoloca `data/raw/` dentro de Power BI, que es lo que el
caso documenta. Python hace el mismo recorrido por su cuenta y deja sus tablas en `data/processed/`, con el nombre que
llevan en el modelo. Son la segunda vía de R12: las cifras contra las que se cuadra Power BI (reglas de negocio §7). Por eso cada
tabla de este fichero es una tabla del diseño §3, con las mismas columnas y los mismos pasos del diseño §7.1.

`data/raw/` no se modifica. La fecha de referencia es el último día del mes del último extracto de `data/raw/`,
contrastada con el corte del manifiesto; con los datos de hoy, el 31/12/2025 (reglas de negocio §5, «Fechas»).

**Qué cruces hace esta fase.** Los cruces 1 a 5 del plan (diseño §8), que dejan columnas de las dimensiones y del
extracto. Los cruces 6 a 10 calculan respuestas: los hace el análisis de cada pregunta, como dice el diseño.

### 1. Las cuatro dimensiones (una fila por entidad)

Nuevas tablas, una por dimensión del diseño §3.2.

- **`dim_clase_coste.parquet`**, de `clases_coste`, 17 filas.
  - `componente_mwh`: el componente del coste por MWh al que va cada clase (reglas de negocio §6, «Coste por MWh»).
    `combustible`, la CL04. `tributos`, las cinco de tributos: CL01, CL02, CL03, CL05 y CL06. `operacion_mantenimiento`,
    CL07, CL08, CL09 y CL11. `amortizacion`, CL12, CL13 y CL14. Queda vacío en las cuatro clases que no llegan a un
    centro: CL10, CL15, CL20 y CL30, que son de proyecto o de balance (reglas de negocio §4).
- **`dim_centro_coste.parquet`**, de `centros_coste` con dos combinaciones con `jerarquia_centros` (cruces 1 y 2), 3
  filas. `nodo_padre` pasa a llamarse `nodo`; se añaden `nombre_nodo`, `raiz` y `nombre_raiz` (diseño D1).
- **`dim_elemento_pep.parquet`**, de `elementos_pep` combinada con `proyectos` (cruce 3), 7 filas. `nombre` pasa a
  `nombre_elemento`. Del proyecto entran `nombre_proyecto`, `tipo_proyecto`, `estado`, `fecha_liberacion`, `fecha_fin`
  y `presupuesto_vida_proyecto`. Este último es del proyecto entero: se repite en cada elemento y nunca se suma por
  elementos (diseño D2).
- **`dim_activo.parquet`**, de `activos_fijos`, 7 filas, sin columnas nuevas. Sus importes son saldos: se suman entre
  activos, nunca entre fechas (diseño §3.2).

Comprobación: cada dimensión tiene las filas de su tabla y su clave no se repite. Medido por el equipo de análisis con el intérprete
del caso el 01/12/2026:

- `componente_mwh`, sobre los 801 apuntes a centros: amortización, 82 apuntes y 193.097.222,26 €; combustible, 23 y
  85.988.508,48 €;
- operación y mantenimiento, 579 apuntes y 243.114.997,62 €; tributos, 117 y 371.185.282,34 €;
- ningún apunte a un centro queda sin componente; los cuatro suman 893.386.010,70 €. Rehecho el 05/12/2026 con los datos de la versión 1.1: solo cambian los tributos, por el impuesto del 7 % de 2024.

### 2. El extracto (una fila por apunte)

Nueva tabla, `hechos_extracto.parquet`. Granularidad: se mantiene. Junta los 24 ficheros `extracto_AAAAMM.csv` de
`data/raw/`, sin la carpeta `excel/` (diseño §7.1, paso 1).

- `fichero`: el nombre del fichero del que sale cada apunte.
- Los tipos del diccionario: `fecha_contabilizacion` como fecha; `importe` como número con dos decimales; `documento`
  y los demás códigos, como texto (diseño §7.1, paso 2).
- Las celdas vacías quedan vacías, sin rellenar (reglas de negocio §5, «Datos vacíos»).
- `proyecto` no entra: el proyecto llega por el elemento (diseño D4).
- `elemento_pep_liquidado`: en cada apunte de mantenimiento en parada (CL11), el elemento de la liquidación (CL20) de su
  mismo documento (cruce 5, diseño D5; reglas de negocio §5, regla 5). Vacío en todos los demás apuntes.

Comprobación: 24 ficheros, 911 apuntes y 975.891.010,70 €, sin ninguna fila de más ni de menos tras el cruce 5. Medido
por el equipo de análisis el 01/12/2026:

- vacíos: `centro_coste` 110, `elemento_pep` 829, `activo` 801; `proyecto` llegaba con 829 antes de quitarlo;
- `elemento_pep_liquidado` lleno en 4 apuntes: los documentos 4900000101 y 4900000141 con REC2024-MANT; los
  4900000699 y 4900000739 con REC2025-MANT;
- 801 apuntes a centros, que suman 893.386.010,70 € con los datos de la versión 1.1 (897.806.169,17 € con los de la 1.0).

### 3. Los presupuestos pasan a un mes por fila

Dos tablas nuevas. Las doce columnas de mes, de `ene` a `dic`, pasan a dos: el mes y su importe. Todo lo que no es
clave pasa a filas, como hace en Power Query «Anular dinamización de otras columnas» (diseño D10). Si llega una columna
que no es un mes, el script para, porque no puede formar su fecha.

- **`hechos_presupuesto_gasto.parquet`**: los presupuestos de 2025 y 2026 juntos (diseño D3), con las claves
  `escenario`, `clase_coste` y `centro_coste`. Una fila por escenario, clase, centro y mes.
  - `fecha_mes`: el primer día del mes, con el año de su tabla, 2025 o 2026 (diseño §6).
  - `importe`: el de la celda del mes.
  - El escenario no se suma entre escenarios: en 2026 hay tres (diseño D3).
- **`hechos_presupuesto_proyectos.parquet`**: con las claves `proyecto` y `elemento_pep`. Una fila por elemento y mes.
  - `fecha_mes`: el primer día del mes, con el año de la fecha de liberación de su proyecto (cruce 4, diseño D7).
  - `importe`: el de la celda del mes.

Comprobación: las filas y la suma de cada presupuesto no cambian al pasarlo a filas; ninguna fecha queda vacía. Medido
por el equipo de análisis el 01/12/2026:

| Presupuesto | Filas antes | Filas después | Suma |
|---|---:|---:|---:|
| de gasto de 2025 | 13 | 156 | 455.456.018,10 € |
| de gasto de 2026 | 39 | 468 | 1.288.406.676,42 € |
| de proyectos | 4 | 48 | 79.250.000,00 € |

`hechos_presupuesto_gasto` tiene 624 filas. Los tres escenarios de 2026 suman:

- base, 476.860.296,70 €;
- prórroga, 421.304.741,14 €;
- prórroga sin el impuesto del 7 %, 390.241.638,58 €.

### 4. La operación y la amortización fiscal

Granularidad: se mantiene. Solo cambian los tipos.

- **`hechos_operacion.parquet`**, de `operacion_mensual`, 24 filas; `mes` como fecha, su primer día. `factor_carga` y
  `precio_eur_mwh` son niveles: no se suman entre meses (diseño §3.2).
- **`hechos_amortizacion_fiscal.parquet`**, de `amortizacion_fiscal`, 11 filas, con `fecha_ejercicio`, el 31 de
  diciembre de su ejercicio (diseño D6).

Comprobación, medida por el equipo de análisis el 01/12/2026: la operación suma 14.096.476,8 MWh, 802.908.041,23 € de valor de la
energía y 80 días de parada. La tabla fiscal suma 190.845.555,54 € de amortización contable, 160.183.100,00 € de
fiscal y 30.662.455,54 € de ajuste.

### 5. El Calendario (una fila por día)

Nueva tabla, `calendario.parquet`, del 01/01/2024 al 31/12/2026: 1.096 días y 36 meses (diseño §6). Columnas `fecha`,
`anio`, `mes`, `primer_dia_mes` y `mes_cerrado`. `mes_cerrado` es verdadero en los meses de la fecha de referencia o anteriores
(reglas de negocio §5, «Fechas»). Con los datos de hoy, de enero de 2024 a diciembre de 2025: 24 meses y 731 días.

### 6. Registro de exclusiones

No crea ninguna tabla. Deja en el informe de la transformación una fila por cada clase que sale de algún cálculo
(reglas de negocio §7, «Población del análisis»), con sus registros e importe sacados del código. Son las seis del registro del
diseño (§2.1), con las cifras de `informes/modelado-datos.json`:

- los meses posteriores a la fecha de referencia, que no tienen real (EX-01); hoy, los de 2026;
- los apuntes a centros de 2024, sin presupuesto de gasto (EX-02);
- los meses sin MWh, marzo de 2024 (EX-03);
- los apuntes que no van a un centro (EX-04);
- los pares de activo y mes cerrado sin amortización (EX-05);
- los proyectos sin apuntes, la inversión de 2026 (EX-06).

Ninguna quita filas de las tablas de este fichero: cada pregunta las aparta en su cálculo. Al lado de cada una, si se
puede recuperar, como lo dice el diseño.

### Lo que los pasos siguientes necesitan

- **Power BI:** las mismas tablas, construidas con Power Query desde `data/raw/`. Cada una se cuadra con la
  de este fichero en filas y en importe, al céntimo. El Calendario se carga desde su Parquet.
- **Análisis:** estas tablas, con los cruces 6 a 10 hechos en cada pregunta.

### Lo que no se hace en esta fase

- No se calcula el real frente al presupuesto, el presupuesto flexible ni ninguna desviación: es la pregunta 3.
- No se calcula la desviación de la recarga ni la energía que no se produjo: es la pregunta 4.
- No se calcula el coste por MWh: es la pregunta 5.
- No se comprueba el cierre del mes ni se cuadra la amortización con la tabla fiscal: son las preguntas 1 y 2.
- No se construye el presupuesto de 2026 del caso: es la pregunta 6.
- No se quita ninguna fila ni se imputa ningún vacío. Los vacíos nuevos son los de `componente_mwh` en las clases que
  no llegan a un centro y los de `elemento_pep_liquidado` fuera de los cuatro apuntes.

## Historial de cambios

| Versión | Fecha | Cambio | Quién |
|---|---|---|---|
| 0.1 | 01/12/2026 | primera versión, desde el diseño del modelo aprobado y las reglas 1.4 | equipo de análisis de datos, para aprobar |
| 1.0 | 01/12/2026 | aprobado entero | persona responsable |
| 1.1 | 04/12/2026 | la fecha de referencia sale del último extracto y `mes_cerrado` la sigue (reglas 1.10, §5); EX-01 son los meses posteriores a esa fecha | persona responsable |
