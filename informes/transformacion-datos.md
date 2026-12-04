# Informe de transformación de datos

**Estado: OK** (riesgo bajo). Las diez tablas del modelo quedan en data/processed/ con 28 validaciones en verde y los cinco cruces sin filas de más.

## Fuente

- Entrada: los 35 ficheros CSV de data/raw/, leídos como texto en UTF-8, sin la carpeta excel/. Sus huellas son las de informes/calidad-datos.json: sí.
- Salida: 10 tablas en Parquet en data/processed/.
- Contexto: reglas de transformación 1.0, diseño del modelo aprobado (informes/modelado-datos.json), reglas de negocio 1.4 y diagnóstico de calidad.
- Ejecución: 2026-12-04T12:49:45, Python 3.13.15 y pandas 3.0.6.
- Fecha de los datos: 2025-12-31.

## Objetivo

Rehacer en Python las tablas del modelo de Power BI con las mismas columnas y los mismos pasos que Power Query, para que cada tabla de Power BI se cuadre con la suya en filas y en importe, al céntimo. No se calcula ninguna desviación, presupuesto flexible, coste por MWh ni cuadre.

## Transformaciones aplicadas

- **T-01 · Las cuatro dimensiones del modelo** (reglas de transformación §1; diseño D1, D2 y §7.1, paso 7; cruces 1 a 3; ficha R-001). 4 dimensiones; cruces 1 a 3 sin filas de más; 4 clases sin componente.
- **T-02 · El extracto de los 24 meses en una tabla** (reglas de transformación §2; diseño D4, D5 y §7.1, pasos 1 a 4; cruce 5; ficha R-002). 911 apuntes de 24 ficheros; elemento_pep_liquidado en 4.
- **T-03 · Los presupuestos, de un mes por columna a un mes por fila** (reglas de transformación §3; diseño D3, D7, D10 y §7.1, paso 5; cruce 4; ficha R-003). presupuesto_gasto_2025 13 → 156 filas; presupuesto_gasto_2026 39 → 468 filas; presupuesto_proyectos 4 → 48 filas.
- **T-04 · La operación, la tabla fiscal y el Calendario** (reglas de transformación §4 y §5; diseño D6, §6 y §7.1, pasos 6 y 8; ficha R-004). 24 meses de operación, 11 filas fiscales y 1.096 días de Calendario.

## Variables generadas

Ninguna usa información de la variable objetivo ni es suma o resta de otras. La única que depende de algo posterior a la fila es mes_cerrado, que sale de la fecha de referencia.

| Tabla | Columna | Fórmula | Sale de |
|---|---|---|---|
| dim_clase_coste | componente_mwh | diccionario de clase a componente del script (reglas de negocio §6) | clase_coste |
| dim_centro_coste | nombre_nodo | nombre del nodo padre del centro (cruce 1) | nodo |
| dim_centro_coste | raiz | padre del nodo del centro (cruce 2) | nodo |
| dim_centro_coste | nombre_raiz | nombre de la raíz (cruce 2) | nodo |
| dim_elemento_pep | nombre_proyecto, tipo_proyecto, estado, fecha_liberacion, fecha_fin | datos del proyecto del elemento (cruce 3) | proyecto |
| dim_elemento_pep | presupuesto_vida_proyecto | presupuesto del proyecto entero; no se suma por elementos (D2) | proyecto |
| hechos_extracto | fichero | nombre del fichero del que sale el apunte | fichero de origen |
| hechos_extracto | elemento_pep_liquidado | en un CL11, elemento de la CL20 de su documento (cruce 5); vacío en el resto | clase_coste, documento, elemento_pep |
| hechos_presupuesto_gasto | fecha_mes | primer día del mes, con el año del fichero | mes, fichero |
| hechos_presupuesto_gasto | importe | celda del mes | ene … dic |
| hechos_presupuesto_proyectos | fecha_mes | primer día del mes, con el año de la liberación del proyecto (cruce 4) | mes, proyecto |
| hechos_presupuesto_proyectos | importe | celda del mes | ene … dic |
| hechos_amortizacion_fiscal | fecha_ejercicio | 31 de diciembre del ejercicio (D6) | ejercicio |
| calendario | fecha, anio, mes, primer_dia_mes | un día por fila y sus partes | desde y hasta del diseño |
| calendario | mes_cerrado | el mes acaba en la fecha de referencia o antes | primer_dia_mes |

## Transformaciones pendientes

- Ninguna: cada columna se llenó con las reglas de transformación.

## Cambios estructurales

Los presupuestos pasan de un mes por columna a un mes por fila:

| Presupuesto | Filas antes | Filas después | Suma antes | Suma después | Igual |
|---|---:|---:|---:|---:|---|
| presupuesto_gasto_2025 | 13 | 156 | 455.456.018,10 € | 455.456.018,10 € | sí |
| presupuesto_gasto_2026 | 39 | 468 | 1.288.406.676,42 € | 1.288.406.676,42 € | sí |
| presupuesto_proyectos | 4 | 48 | 79.250.000,00 € | 79.250.000,00 € | sí |

Los cinco cruces del plan, todos por la izquierda y de muchos a uno:

| Cruce | Partida | Se une | Filas antes → después | Con pareja | Sin pareja en la partida | Hecho |
|---|---|---|---|---:|---:|---|
| 1 | centros_coste | jerarquia_centros | 3 → 3 | 3 | 0 | sí |
| 2 | resultado del cruce 1 | jerarquia_centros | 3 → 3 | 3 | 0 | sí |
| 3 | elementos_pep | proyectos | 7 → 7 | 7 | 0 | sí |
| 4 | presupuesto_proyectos pasado a filas | proyectos | 48 → 48 | 48 | 0 | sí |
| 5 | extracto | liquidaciones de los documentos con mantenimiento en parada | 911 → 911 | 8 | 903 | sí |

En el cruce 5 lo normal es no tener pareja: solo los documentos con mantenimiento en parada tienen liquidación que buscar. La columna proyecto del extracto sale de la tabla, como dice el diseño.

## Registro de exclusiones

Ninguna exclusión quita filas de estas tablas; cada pregunta las aparta en su cálculo. Las cifras salen del código y se comparan con las de informes/modelado-datos.json.

| Clase | Qué sale | Registros | Importe | En el diseño | ¿Igual? | ¿Se puede recuperar? |
|---|---|---:|---:|---|---|---|
| EX-01 | los meses posteriores a la fecha de referencia, que no tienen real, con sus filas del presupuesto de gasto | 468 | 1.288.406.676,42 € | 468 y 1.288.406.676,42 € | sí | sí, cuando llegue el real de esos meses |
| EX-02 | los apuntes a centros de 2024 | 386 | 440.462.949,68 € | 386 y 440.462.949,68 € | sí | no: no hay presupuesto de gasto de 2024 |
| EX-03 | los meses sin MWh | 29 | 29.589.598,39 € | 29 y 29.589.598,39 € | sí | no: el mes no produjo |
| EX-04 | los apuntes que no van a un centro: cargos y liquidaciones de proyectos y activaciones | 110 | 82.505.000,00 € | 110 y 82.505.000,00 € | sí | no hace falta: se cuentan en su pregunta |
| EX-05 | los pares de activo y mes cerrado sin apunte de amortización | 88 | sin importe | 88 y sin importe | sí | no hace falta: ese mes no le toca amortizar (R9) |
| EX-06 | los proyectos sin apuntes | 1 | 30.000.000,00 € | 1 y 30.000.000,00 € | sí | sí, cuando se libere y reciba apuntes |

## Cifras de control

- Extracto: 24 ficheros, 911 apuntes y 980.311.169,17 €.
- Apuntes a centros: 801 y 897.806.169,17 €.
- Componente amortizacion: 82 apuntes y 193.097.222,26 €.
- Componente combustible: 23 apuntes y 85.988.508,48 €.
- Componente operacion_mantenimiento: 579 apuntes y 243.114.997,62 €.
- Componente tributos: 117 apuntes y 375.605.440,81 €.
- Presupuesto de gasto de 2025: 156 filas y 455.456.018,10 €.
- Presupuesto de gasto de 2026: 468 filas y 1.288.406.676,42 €.
- Escenario base de 2025: 455.456.018,10 €.
- Escenario base de 2026: 476.860.296,70 €.
- Escenario prorroga de 2026: 421.304.741,14 €.
- Escenario prorroga_sin_ivpee de 2026: 390.241.638,58 €.
- Presupuesto de proyectos: 48 filas y 79.250.000,00 €.
- Operación: 14.096.476,800 MWh, 802.908.041,23 € de valor de la energía y 80 días de parada.
- Tabla fiscal: 190.845.555,54 € de contable, 160.183.100,00 € de fiscal y 30.662.455,54 € de ajuste.
- Calendario: 1.096 días, 36 meses y 731 días de meses cerrados, del 2024-01-01 al 2026-12-31.

## Validación

- dim_clase_coste tiene las filas de clases_coste (17 y 17): pasa.
- dim_centro_coste tiene las filas de centros_coste (3 y 3): pasa.
- dim_elemento_pep tiene las filas de elementos_pep (7 y 7): pasa.
- dim_activo tiene las filas de activos_fijos (7 y 7): pasa.
- clave de dim_clase_coste (clase_coste) sin repetidas (0 filas repetidas): pasa.
- clave de dim_centro_coste (centro_coste) sin repetidas (0 filas repetidas): pasa.
- clave de dim_elemento_pep (elemento_pep) sin repetidas (0 filas repetidas): pasa.
- clave de dim_activo (activo) sin repetidas (0 filas repetidas): pasa.
- clave de hechos_extracto (id_apunte) sin repetidas (0 filas repetidas): pasa.
- clave de hechos_presupuesto_gasto (escenario, clase_coste, centro_coste, fecha_mes) sin repetidas (0 filas repetidas): pasa.
- clave de hechos_presupuesto_proyectos (proyecto, elemento_pep, fecha_mes) sin repetidas (0 filas repetidas): pasa.
- clave de hechos_operacion (mes) sin repetidas (0 filas repetidas): pasa.
- clave de hechos_amortizacion_fiscal (activo, ejercicio) sin repetidas (0 filas repetidas): pasa.
- clave de calendario (fecha) sin repetidas (0 filas repetidas): pasa.
- el árbol de cada centro tiene un nodo de tipo nodo y una raíz de tipo raíz: pasa.
- ningún apunte a un centro cae en una clase sin componente (0 apuntes): pasa.
- el extracto tiene las filas de sus 24 ficheros (911 y 911): pasa.
- ningún importe ni magnitud cambia al ponerle su tipo: pasa.
- las celdas vacías quedan vacías: cada columna tiene tantos nulos como celdas vacías traía: pasa.
- presupuesto_gasto_2025 pasado a filas: 13 × 12 = 156 filas y la suma de 455.456.018,10 € sin cambiar: pasa.
- presupuesto_gasto_2026 pasado a filas: 39 × 12 = 468 filas y la suma de 1.288.406.676,42 € sin cambiar: pasa.
- presupuesto_proyectos pasado a filas: 4 × 12 = 48 filas y la suma de 79.250.000,00 € sin cambiar: pasa.
- ninguna fecha_mes vacía ({'hechos_presupuesto_gasto': 0, 'hechos_presupuesto_proyectos': 0}): pasa.
- fecha_ejercicio es el 31 de diciembre de su ejercicio: pasa.
- el Calendario no tiene huecos ni días repetidos: pasa.
- cada fecha de los hechos está en el Calendario (0 fuera): pasa.
- las huellas de data/raw/ son iguales antes y después: pasa.
- los tipos del script son los del diccionario del origen: pasa.

## Dataset generado

- data/processed/dim_clase_coste.parquet: 17 filas y 6 columnas; una fila es una clase de coste.
- data/processed/dim_centro_coste.parquet: 3 filas y 10 columnas; una fila es un centro de coste, con su nodo y su raíz del árbol.
- data/processed/dim_elemento_pep.parquet: 7 filas y 11 columnas; una fila es un elemento de proyecto, con los datos de su proyecto.
- data/processed/dim_activo.parquet: 7 filas y 8 columnas; una fila es un activo.
- data/processed/hechos_extracto.parquet: 911 filas y 18 columnas; una fila es un apunte del extracto de SAP.
- data/processed/hechos_presupuesto_gasto.parquet: 624 filas y 5 columnas; una fila es un escenario, una clase de coste y un centro en un mes.
- data/processed/hechos_presupuesto_proyectos.parquet: 48 filas y 4 columnas; una fila es un elemento de proyecto en un mes.
- data/processed/hechos_operacion.parquet: 24 filas y 7 columnas; una fila es un mes de operación de la planta.
- data/processed/hechos_amortizacion_fiscal.parquet: 11 filas y 7 columnas; una fila es un activo en un ejercicio fiscal.
- data/processed/calendario.parquet: 1.096 filas y 5 columnas; una fila es un día.

## Datos personales

No existe docs/fuentes/proteccion-datos.json: los datos no pasaron por la protección, porque no hay datos personales (reglas de negocio §9). Los responsables de los centros van por su cargo, en la columna responsable de dim_centro_coste. Esta transformación no usa ni deja ninguna columna con datos de personas.

## Teoría aplicada

- de ancho a largo: melt: pasar los presupuestos a filas con id_vars igual a las claves, sin value_vars: todo lo que no es clave pasa a filas, como «Anular dinamización de otras columnas» (D10).
- cambiar el nivel y reglas comunes: cuadrar filas y sumas antes y después del paso a filas y de cada cruce; los niveles (factor de carga, precio, saldos de activo) se guardan sin sumarlos entre fechas.
- granularidad, auditoría y controles del cruce: declarar clave y cardinalidad del plan; auditar repetidas, nulos, formato y huérfanas; cruzar con validate e indicator.
- crear y cargar fechas: leer las fechas con su formato ISO (%Y-%m-%d) y formar el primer día del mes con el año y el número del mes.
- escalas de medida y tipos de variable: componente_mwh es una categórica sin orden; mes_cerrado, una marca de verdadero o falso; los importes, magnitudes en euros con dos decimales.

## Límites

- el cruce compara claves exactas; una clave que existe pero apunta a otra entidad no se detecta
- los maestros se usan en la versión que hay, no en la vigente en la fecha de cada hecho
- las sumas de control cubren las magnitudes declaradas: importe, porcentaje y las de cada tabla
- Power Query no se ejecuta aquí: estas tablas son las cifras que Power BI tiene que repetir
- los importes se guardan en euros como número decimal; sus sumas se hacen en céntimos enteros
