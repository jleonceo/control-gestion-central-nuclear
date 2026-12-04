# Modelado de datos · comprobación del diseño

Generado por `scripts/03_modelado_datos.py` el 2026-12-04T12:49:44 a partir de `informes/modelado-datos.json`. Fecha de los datos: 2025-12-31. El diseño está en `docs/modelo/modelo-datos.md`.

## Resumen

- **Estado:** OK; riesgo bajo.
- Diseño aprobado y sus 27 afirmaciones se cumplen. Quedan 0 decisiones pendientes.
- **Aprobación del diseño:** sí, la dirección económico-financiera el 2026-12-01.
- **Siguiente:** reglas de transformación; construir el Calendario en data/processed/calendario.parquet

## Tablas y grano

| Tabla de origen | En el modelo | Tipo | Grano | Clave del grano | Filas | ¿Única? |
|---|---|---|---|---|---:|---|
| jerarquia_centros | dim_centro_coste (se aplana dentro) | dimension | una fila es un nodo del árbol de centros: la raíz, un nodo que agrupa o un centro | nodo | 6 | sí |
| centros_coste | dim_centro_coste | dimension | una fila es un centro de coste, una hoja del árbol | centro_coste | 3 | sí |
| clases_coste | dim_clase_coste | dimension | una fila es una clase de coste | clase_coste | 17 | sí |
| proyectos | dim_elemento_pep (se aplana dentro) | dimension | una fila es un proyecto: una recarga o la inversión de un año | proyecto | 5 | sí |
| elementos_pep | dim_elemento_pep | dimension | una fila es un elemento de proyecto | elemento_pep | 7 | sí |
| activos_fijos | dim_activo | dimension | una fila es un activo: la instalación, una inversión o la revisión de una recarga | activo | 7 | sí |
| amortizacion_fiscal | hechos_amortizacion_fiscal | hechos | una fila es un activo en un año | activo, ejercicio | 11 | sí |
| operacion_mensual | hechos_operacion | hechos | una fila es un mes de operación de la planta | mes | 24 | sí |
| presupuesto_gasto_2025 | hechos_presupuesto_gasto (con 2026) | hechos | una fila es un escenario, una clase y un centro, con los doce meses de 2025 en columnas | escenario, clase_coste, centro_coste | 13 | sí |
| presupuesto_gasto_2026 | hechos_presupuesto_gasto (con 2025) | hechos | una fila es un escenario, una clase y un centro, con los doce meses de 2026 en columnas | escenario, clase_coste, centro_coste | 39 | sí |
| presupuesto_proyectos | hechos_presupuesto_proyectos | hechos | una fila es un elemento de proyecto, con los doce meses del año del proyecto en columnas | proyecto, elemento_pep | 4 | sí |
| extracto | hechos_extracto | hechos | una fila es un apunte del extracto de SAP | id_apunte | 911 | sí |

En el extracto, la pareja documento y posición tiene 0 filas repetidas.

## Relaciones

| Id | Desde | Hacia | Claves | Cardinalidad | Activa | ¿Mismo tipo? |
|---|---|---|---|---|---|---|
| R01 | hechos_extracto | dim_clase_coste | clase_coste → clase_coste | N:1 | sí | sí |
| R02 | hechos_extracto | dim_centro_coste | centro_coste → centro_coste | N:1 | sí | sí |
| R03 | hechos_extracto | dim_elemento_pep | elemento_pep → elemento_pep | N:1 | sí | sí |
| R04 | hechos_extracto | dim_activo | activo → activo | N:1 | sí | sí |
| R05 | hechos_extracto | Calendario | fecha_contabilizacion → fecha | N:1 | sí | sí |
| R07 | hechos_operacion | Calendario | mes → fecha | N:1 | sí | sí |
| R08 | hechos_presupuesto_gasto | dim_clase_coste | clase_coste → clase_coste | N:1 | sí | sí |
| R09 | hechos_presupuesto_gasto | dim_centro_coste | centro_coste → centro_coste | N:1 | sí | sí |
| R10 | hechos_presupuesto_gasto | Calendario | fecha_mes → fecha | N:1 | sí | se forma en Power Query |
| R11 | hechos_presupuesto_proyectos | dim_elemento_pep | elemento_pep → elemento_pep | N:1 | sí | sí |
| R12 | hechos_presupuesto_proyectos | Calendario | fecha_mes → fecha | N:1 | sí | se forma en Power Query |
| R13 | hechos_amortizacion_fiscal | dim_activo | activo → activo | N:1 | sí | sí |
| R14 | hechos_amortizacion_fiscal | Calendario | fecha_ejercicio → fecha | N:1 | sí | sí |

## Calendario

- Por días, del 2024-01-01 al 2026-12-31: 1.096 días y 36 meses, de ellos 24 cerrados (2024-01 a 2025-12).
- El real ocupa 24 meses, sin ninguno que falte; primer mes completo: sí; último: sí.
- Fechas de los hechos dentro del calendario: sí. No se construye hasta que se apruebe el diseño.

| Tabla | Columna | Mínimo | Máximo | Fuera | Con el calendario |
|---|---|---|---|---:|---|
| extracto | fecha_contabilizacion | 2024-01-02 | 2025-12-31 | 0 | sí |
| operacion_mensual | mes que sale de la tabla | 2024-01-01 | 2025-12-01 | 0 | sí |
| presupuesto_gasto_2025 | mes que sale de la tabla | 2025-01-01 | 2025-12-01 | 0 | sí |
| presupuesto_gasto_2026 | mes que sale de la tabla | 2026-01-01 | 2026-12-01 | 0 | sí |
| presupuesto_proyectos | mes que sale de la tabla | 2025-01-01 | 2026-12-01 | 0 | sí |
| amortizacion_fiscal | mes que sale de la tabla | 2024-12-31 | 2025-12-31 | 0 | sí |
| centros_coste | valido_desde | 1988-01-01 | 1988-01-01 | 3 | no: es un atributo |
| centros_coste | valido_hasta | 9999-12-31 | 9999-12-31 | 3 | no: es un atributo |
| proyectos | fecha_liberacion | 2024-01-01 | 2026-01-01 | 0 | no: es un atributo |
| proyectos | fecha_fin | 2024-04-30 | 2026-12-31 | 0 | no: es un atributo |
| activos_fijos | fecha_alta | 1988-01-01 | 2025-12-31 | 3 | no: es un atributo |
| activos_fijos | fecha_fin_amortizacion | 2024-04-30 | 2029-12-31 | 5 | no: es un atributo |

## Registro de exclusiones

| Id | Qué sale | De qué cálculo | Registros | Importe (€) | ¿Recuperable? |
|---|---|---|---:|---:|---|
| EX-01 | los meses posteriores a la fecha de referencia, que no tienen real, con sus filas del presupuesto de gasto | ejecución y desviaciones (preguntas 3 y 6) | 468 filas del presupuesto de gasto pasado a filas, de los meses sin real | 1.288.406.676,42 | sí, cuando llegue el real de esos meses |
| EX-02 | los apuntes a centros de 2024 | desviaciones de gasto (pregunta 3) | 386 apuntes a centros | 440.462.949,68 | no: no hay presupuesto de gasto de 2024 |
| EX-03 | los meses sin MWh | coste por MWh del mes (pregunta 5) | 29 apuntes a centros del mes | 29.589.598,39 | no: el mes no produjo |
| EX-04 | los apuntes que no van a un centro: cargos y liquidaciones de proyectos y activaciones | gasto del mes, desviaciones y coste por MWh (preguntas 3, 5 y 6) | 110 apuntes | 82.505.000,00 | no hace falta: se cuentan en su pregunta |
| EX-05 | los pares de activo y mes cerrado sin apunte de amortización | amortización de cada activo (preguntas 2 y 6) | 88 pares de activo y mes | sin dato | no hace falta: ese mes no le toca amortizar (R9) |
| EX-06 | los proyectos sin apuntes | liquidación y desviación de proyectos (preguntas 2 y 4) | 1 proyectos | 30.000.000,00 | sí, cuando se libere y reciba apuntes |

## Las dos claves propias del caso

- Códigos que son a la vez proyecto y activo: INV2024, INV2025. Como activo, 36 apuntes por 66.000.000,00 €; como proyecto, por su elemento, 48 apuntes por 0,00 €. Apuntes con elemento y activo a la vez: 0.
- Mantenimiento en parada: 4 apuntes por 22.505.000,00 €; 4 encuentran su liquidación en su documento.
  - apunte 114 (2024-03): 8.680.000,00 €, liquidado desde REC2024-MANT, proyecto REC2024.
  - apunte 159 (2024-04): 1.960.000,00 €, liquidado desde REC2024-MANT, proyecto REC2024.
  - apunte 780 (2025-09): 4.520.000,00 €, liquidado desde REC2025-MANT, proyecto REC2025.
  - apunte 829 (2025-10): 7.345.000,00 €, liquidado desde REC2025-MANT, proyecto REC2025.

## Power Query: el paso a filas

| Presupuesto | Claves | Filas antes | Filas después | Suma (€) | ¿Cuadra? | ¿Las dos formas iguales? |
|---|---|---:|---:|---:|---|---|
| presupuesto_gasto_2025 | escenario, clase_coste, centro_coste | 13 | 156 | 455.456.018,10 | sí | sí |
| presupuesto_gasto_2026 | escenario, clase_coste, centro_coste | 39 | 468 | 1.288.406.676,42 | sí | sí |
| presupuesto_proyectos | proyecto, elemento_pep | 4 | 48 | 79.250.000,00 | sí | sí |

Celdas vacías que Power Query tiene que volver a contar: 2.578 en total; iguales que en el diagnóstico de calidad: sí.

## Plan de cruces

| Orden | Fase | Pregunta | Partida | Se une | Claves | Cardinalidad | Agregar antes |
|---:|---|---|---|---|---|---|---|
| 1 | transformacion | todas | centros_coste | jerarquia_centros | nodo_padre → nodo | N:1 | no |
| 2 | transformacion | todas | resultado del cruce 1 | jerarquia_centros | nodo_padre del nodo → nodo | N:1 | no |
| 3 | transformacion | 2 y 4 | elementos_pep | proyectos | proyecto → proyecto | N:1 | no |
| 4 | transformacion | 4 | presupuesto_proyectos pasado a filas | proyectos | proyecto → proyecto | N:1 | no |
| 5 | transformacion | 3 y 4 | extracto | liquidaciones de los documentos con mantenimiento en parada | documento → documento | N:1 | de los apuntes de liquidación (CL20), solo los de documentos que tienen un apunte CL11, con su documento y su elemento_pep; la columna nueva se rellena solo en los apuntes CL11 |
| 6 | analisis | 3 | presupuesto de gasto de 2025 pasado a filas | real de 2025 a centros, agregado | clase_coste, centro_coste, mes → clase_coste, centro_coste, mes | 1:1 | extracto, apuntes con centro de 2025: suma de importe por clase, centro y mes |
| 7 | analisis | 3 | presupuesto de gasto de 2025 pasado a filas | operacion_mensual | mes → mes | N:1 | no |
| 8 | analisis | 1 y 5 | real a centros agregado por clase y mes | operacion_mensual | mes → mes | N:1 | extracto, apuntes con centro: suma de importe por clase y mes |
| 9 | analisis | 2 | amortizacion_fiscal | amortización del extracto agregada | activo, ejercicio → activo, ejercicio | 1:1 | extracto, apuntes CL12 y CL13: suma de importe por activo y ejercicio |
| 10 | analisis | 4 | presupuesto_proyectos pasado a filas | cargos del extracto a elementos, agregados | elemento_pep, mes → elemento_pep, mes | 1:1 | extracto, apuntes a elementos sin las liquidaciones (CL10 y CL15): suma por elemento y mes |

## Comprobaciones

- cumple: clave del grano única en jerarquia_centros (nodo)
- cumple: clave del grano única en centros_coste (centro_coste)
- cumple: clave del grano única en clases_coste (clase_coste)
- cumple: clave del grano única en proyectos (proyecto)
- cumple: clave del grano única en elementos_pep (elemento_pep)
- cumple: clave del grano única en activos_fijos (activo)
- cumple: clave del grano única en amortizacion_fiscal (activo, ejercicio)
- cumple: clave del grano única en operacion_mensual (mes)
- cumple: clave del grano única en presupuesto_gasto_2025 (escenario, clase_coste, centro_coste)
- cumple: clave del grano única en presupuesto_gasto_2026 (escenario, clase_coste, centro_coste)
- cumple: clave del grano única en presupuesto_proyectos (proyecto, elemento_pep)
- cumple: clave del grano única en extracto (id_apunte)
- cumple: documento y posición únicos en el extracto
- cumple: mismo tipo y sin espacios en las claves de cada relación
- cumple: cada fecha de los hechos dentro del calendario
- cumple: cada apunte en el mes de su fichero
- cumple: ningún mes del real falta
- cumple: los presupuestos suman lo mismo al pasarlos a filas, de las dos formas
- cumple: ninguna celda de mes vacía, que Power Query perdería al pasar a filas
- cumple: el árbol de centros tiene tres niveles y los nodos no reciben apuntes
- cumple: el proyecto de cada apunte es el de su elemento
- cumple: cada proyecto presupuestado empieza y acaba en el mismo año
- cumple: ningún apunte lleva elemento de proyecto y activo a la vez
- cumple: cada apunte de mantenimiento en parada tiene una sola liquidación en su documento, por el importe contrario
- cumple: las huellas de data/raw/ son iguales antes y después
- cumple: las huellas de data/raw/ son las de entradas en calidad-datos.json
- cumple: las celdas vacías por columna son las de calidad-datos.json

## Decisiones pendientes

- Ninguna.

## Datos personales

No existe docs/fuentes/proteccion-datos.json: los datos no pasaron por la protección porque no hay datos personales (reglas de negocio §9). Los responsables de los centros van por su cargo. Este diseño no usa ni deja ninguna columna de datos personales.

## Teoría aplicada

- granularidad y cardinalidad: la cardinalidad de cada relación sale del negocio y del diccionario, no de los datos; los hechos de grano distinto se llevan al grano común.
- cambiar el nivel: flujos que se suman (importes, MWh, días) frente a niveles que no (factor de carga, precio, coste y pendiente de un activo).
- regularizar una serie: un mes sin real en 2026 no es un cero; marzo de 2024 sí es un cero real de MWh.
- apilar registros: los 24 extractos y los presupuestos de 2025 y 2026 se apilan, con las mismas columnas.

## Límites

- el script comprueba el grano y los tipos de las claves; si las claves casan entre tablas lo mide integracion-datos (y ya lo contó el diagnóstico de calidad en sus cruces)
- en pandas, a diferencia de SQL, las claves vacías se emparejan entre sí al cruzar: el plan dice qué se hace con ellas antes de cruzar
- un maestro que cambia con el tiempo se modela con la versión que hay, no con la vigente en la fecha de cada hecho
- lo que hace Power Query no se ejecuta aquí: las cifras del paso a filas y de los vacíos son las que Power Query tiene que repetir
