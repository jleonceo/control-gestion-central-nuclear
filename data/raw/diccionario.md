# Diccionario de datos de la Central Nuclear Meridiana

Tipos: `texto`; `entero`; `decimal2` (importes en euros, dos decimales, punto decimal); `decimal3` (MWh con tres decimales, el kWh); `decimal4` (factores, cuatro decimales); `fecha` (aaaa-mm-dd).

Los 24 ficheros `extracto_AAAAMM.csv` tienen las mismas columnas; se describen una vez.

## `jerarquia_centros`

El árbol de centros de coste: la raíz, dos nodos y tres centros.

Clave primaria: `nodo`. Filas: 6.

| Columna | Tipo | Qué es | Relación |
|---|---|---|---|
| `nodo` | texto | código del nodo o del centro |  |
| `nodo_padre` | texto | nodo del que cuelga; vacío en la raíz | jerarquia_centros.nodo |
| `nombre` | texto | nombre |  |
| `tipo` | texto | raiz, nodo o centro; solo los centros reciben apuntes |  |

## `centros_coste`

Los tres centros de coste, las hojas del árbol.

Clave primaria: `centro_coste`. Filas: 3.

| Columna | Tipo | Qué es | Relación |
|---|---|---|---|
| `centro_coste` | texto | código del centro |  |
| `nombre` | texto | nombre |  |
| `nodo_padre` | texto | nodo del árbol del que cuelga | jerarquia_centros.nodo |
| `responsable` | texto | cargo del responsable |  |
| `valido_desde` | fecha | inicio de validez |  |
| `valido_hasta` | fecha | fin de validez |  |
| `centro_beneficio` | texto | centro de beneficio |  |

## `clases_coste`

Las clases de coste, con su grupo y su inductor.

Clave primaria: `clase_coste`. Filas: 17.

| Columna | Tipo | Qué es | Relación |
|---|---|---|---|
| `clase_coste` | texto | código de la clase |  |
| `nombre` | texto | nombre |  |
| `grupo` | texto | variable, escalonado, fijo, proyecto o balance |  |
| `tributo` | texto | si es un tributo o una prestación pública: si o no |  |
| `inductor` | texto | lo que mueve el coste |  |

## `proyectos`

Los proyectos de recarga y de inversión.

Clave primaria: `proyecto`. Filas: 5.

| Columna | Tipo | Qué es | Relación |
|---|---|---|---|
| `proyecto` | texto | código del proyecto |  |
| `nombre` | texto | nombre |  |
| `tipo` | texto | recarga o inversion |  |
| `estado` | texto | cerrado o creado, al 31/12/2025 |  |
| `fecha_liberacion` | fecha | desde cuándo admite apuntes |  |
| `fecha_fin` | fecha | hasta cuándo admite apuntes |  |
| `presupuesto` | decimal2 | presupuesto del proyecto en euros |  |

## `elementos_pep`

Los elementos PEP de cada proyecto y a quién se liquidan.

Clave primaria: `elemento_pep`. Filas: 7.

| Columna | Tipo | Qué es | Relación |
|---|---|---|---|
| `elemento_pep` | texto | código del elemento PEP |  |
| `proyecto` | texto | proyecto | proyectos.proyecto |
| `nombre` | texto | nombre |  |
| `receptor` | texto | a quién se liquida: el centro MANT o activo en curso |  |
| `porcentaje` | entero | parte del coste del proyecto que recibe |  |

## `activos_fijos`

La instalación, las inversiones y las revisiones de cada recarga.

Clave primaria: `activo`. Filas: 7.

| Columna | Tipo | Qué es | Relación |
|---|---|---|---|
| `activo` | texto | código del activo |  |
| `nombre` | texto | nombre |  |
| `clase` | texto | instalacion, inversion o revision |  |
| `fecha_alta` | fecha | fecha de alta |  |
| `coste` | decimal2 | coste de adquisición en euros |  |
| `pendiente_1_1_2024` | decimal2 | valor contable pendiente de amortizar al 1/1/2024; vacío si el alta es posterior |  |
| `fecha_fin_amortizacion` | fecha | fin del plan de amortización; las revisiones se dan de baja antes, en la recarga siguiente |  |
| `fiscal_acumulada_1_1_2024` | decimal2 | amortización fiscal acumulada al 1/1/2024; vacío si el alta es posterior |  |

## `operacion_mensual`

La operación de la central, un mes por fila.

Clave primaria: `mes`. Filas: 24.

| Columna | Tipo | Qué es | Relación |
|---|---|---|---|
| `mes` | fecha | primer día del mes |  |
| `dias_parada` | entero | días de parada por recarga en el mes |  |
| `horas_disponibles` | entero | horas del mes (días × 24) menos 24 por día de parada |  |
| `factor_carga` | decimal4 | producción sobre la potencia en las horas disponibles |  |
| `mwh_brutos` | decimal3 | MWh brutos = 1.000 × horas disponibles × factor, a la baja al kWh |  |
| `precio_eur_mwh` | decimal2 | precio medio de la energía en el mes, €/MWh |  |
| `valor_energia` | decimal2 | MWh brutos × precio, al céntimo |  |

## `extracto_AAAAMM`

Extracto de SAP de un mes: un apunte por fila. Los 24 ficheros van de enero de 2024 a diciembre de 2025.

Clave primaria: `id_apunte`. Filas: 911 en los 24 ficheros, entre 30 y 49 por mes.

| Columna | Tipo | Qué es | Relación |
|---|---|---|---|
| `id_apunte` | entero | número del apunte, secuencial en los 24 ficheros |  |
| `sociedad` | texto | sociedad de SAP (MER1) |  |
| `area_costes` | texto | área de contabilidad de costes (MER0) |  |
| `ejercicio` | entero | año contable |  |
| `periodo` | entero | mes contable, de 1 a 12 |  |
| `documento` | texto | número del documento de SAP |  |
| `posicion` | entero | posición dentro del documento |  |
| `fecha_contabilizacion` | fecha | fecha de contabilización |  |
| `clase_coste` | texto | clase de coste | clases_coste.clase_coste |
| `centro_coste` | texto | centro de coste que recibe el apunte; vacío si va a un elemento PEP o a balance | centros_coste.centro_coste |
| `elemento_pep` | texto | elemento PEP que recibe el apunte; vacío si va a un centro o a balance | elementos_pep.elemento_pep |
| `proyecto` | texto | proyecto del elemento PEP | proyectos.proyecto |
| `activo` | texto | activo fijo al que se refiere el apunte (amortización, baja o activación) | activos_fijos.activo |
| `texto` | texto | texto del apunte |  |
| `importe` | decimal2 | importe en euros, positivo al debe y negativo al haber |  |
| `moneda` | texto | moneda (EUR) |  |
| `origen` | texto | devengo, factura, liquidacion, amortizacion, baja o activacion |  |

## `amortizacion_fiscal`

La amortización contable y la fiscal de cada activo y año, con su ajuste.

Clave primaria: `activo, ejercicio`. Filas: 11.

| Columna | Tipo | Qué es | Relación |
|---|---|---|---|
| `activo` | texto | activo | activos_fijos.activo |
| `ejercicio` | entero | año |  |
| `contable` | decimal2 | amortización contable del año |  |
| `fiscal_maxima` | decimal2 | 3 % del coste |  |
| `fiscal` | decimal2 | la menor de la contable y la máxima, sin pasar de la contable acumulada |  |
| `ajuste` | decimal2 | contable − fiscal |  |

## `presupuesto_gasto_2025`

El presupuesto de gasto de 2025 por clase y centro, con un mes por columna, en la forma de la plantilla.

Clave primaria: `escenario, clase_coste, centro_coste`. Filas: 13.

| Columna | Tipo | Qué es | Relación |
|---|---|---|---|
| `escenario` | texto | base |  |
| `clase_coste` | texto | clase de coste | clases_coste.clase_coste |
| `centro_coste` | texto | centro de coste | centros_coste.centro_coste |
| `ene` | decimal2 | importe de enero |  |
| `feb` | decimal2 | importe de febrero |  |
| `mar` | decimal2 | importe de marzo |  |
| `abr` | decimal2 | importe de abril |  |
| `may` | decimal2 | importe de mayo |  |
| `jun` | decimal2 | importe de junio |  |
| `jul` | decimal2 | importe de julio |  |
| `ago` | decimal2 | importe de agosto |  |
| `sep` | decimal2 | importe de septiembre |  |
| `oct` | decimal2 | importe de octubre |  |
| `nov` | decimal2 | importe de noviembre |  |
| `dic` | decimal2 | importe de diciembre |  |

## `presupuesto_gasto_2026`

El presupuesto de gasto de 2026 por clase y centro, con un mes por columna, en la forma de la plantilla.

Clave primaria: `escenario, clase_coste, centro_coste`. Filas: 39.

| Columna | Tipo | Qué es | Relación |
|---|---|---|---|
| `escenario` | texto | base, prorroga o prorroga_sin_ivpee |  |
| `clase_coste` | texto | clase de coste | clases_coste.clase_coste |
| `centro_coste` | texto | centro de coste | centros_coste.centro_coste |
| `ene` | decimal2 | importe de enero |  |
| `feb` | decimal2 | importe de febrero |  |
| `mar` | decimal2 | importe de marzo |  |
| `abr` | decimal2 | importe de abril |  |
| `may` | decimal2 | importe de mayo |  |
| `jun` | decimal2 | importe de junio |  |
| `jul` | decimal2 | importe de julio |  |
| `ago` | decimal2 | importe de agosto |  |
| `sep` | decimal2 | importe de septiembre |  |
| `oct` | decimal2 | importe de octubre |  |
| `nov` | decimal2 | importe de noviembre |  |
| `dic` | decimal2 | importe de diciembre |  |

## `presupuesto_proyectos`

El presupuesto de los proyectos de 2025 y 2026 por elemento PEP, con un mes por columna, del año del proyecto.

Clave primaria: `proyecto, elemento_pep`. Filas: 4.

| Columna | Tipo | Qué es | Relación |
|---|---|---|---|
| `proyecto` | texto | proyecto | proyectos.proyecto |
| `elemento_pep` | texto | elemento PEP | elementos_pep.elemento_pep |
| `ene` | decimal2 | importe de enero |  |
| `feb` | decimal2 | importe de febrero |  |
| `mar` | decimal2 | importe de marzo |  |
| `abr` | decimal2 | importe de abril |  |
| `may` | decimal2 | importe de mayo |  |
| `jun` | decimal2 | importe de junio |  |
| `jul` | decimal2 | importe de julio |  |
| `ago` | decimal2 | importe de agosto |  |
| `sep` | decimal2 | importe de septiembre |  |
| `oct` | decimal2 | importe de octubre |  |
| `nov` | decimal2 | importe de noviembre |  |
| `dic` | decimal2 | importe de diciembre |  |
