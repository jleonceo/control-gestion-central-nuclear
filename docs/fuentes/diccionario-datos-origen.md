# Diccionario de datos del origen · Central Nuclear Meridiana

Generado por `scripts/01_diccionario_datos.py` el 2026-12-04T21:11:58 a partir de `diccionario-datos-origen.json`, que dice lo mismo. Las cifras se recalculan en cada ejecución.

**Estado: AVISO** (riesgo bajo). 12 tablas y 111 columnas descritas; 1 contradicciones con el diccionario de la organización; 0 columnas de decisión de negocio y 2 que no se pueden saber. No existe proteccion-datos.json: los datos no pasaron por la protección.

## 1. Cabecera

- Fecha de comprobación: 2026-12-04T21:11:58; fecha de los datos: 2025-12-31.
- Fuente: 35 ficheros CSV de `data/raw/`, 1.047 filas en total.
- Python 3.13.15 y pandas 3.0.6; método diccionario-datos, versión 20/11/2026.
- Diccionario de la organización: `data/raw/diccionario.md`.
- Fuentes de contexto: `docs/negocio/reglas-negocio.md`; `docs/negocio/01_ficha_del_caso.md`; `data/raw/README.md`; `data/raw/diccionario.md`; `data/raw/manifest.json`; `data/raw/schema.ini`.

## 2. Lectura

Cada fichero se lee como texto, sin convertir los vacíos, y después cada columna pasa al tipo que declara el diccionario de la organización. Un vacío en una columna de texto se queda como texto vacío; en una columna con tipo pasa a nulo.

| Tabla | Codificación | Separador | Decimal | Avisos |
|---|---|---|---|---|
| jerarquia_centros | utf-8 | `,` | `.` | ninguno |
| centros_coste | utf-8 | `,` | `.` | ninguno |
| clases_coste | utf-8 | `,` | `.` | ninguno |
| proyectos | utf-8 | `,` | `.` | ninguno |
| elementos_pep | utf-8 | `,` | `.` | ninguno |
| activos_fijos | utf-8 | `,` | `.` | ninguno |
| amortizacion_fiscal | utf-8 | `,` | `.` | ninguno |
| operacion_mensual | utf-8 | `,` | `.` | ninguno |
| presupuesto_gasto_2025 | utf-8 | `,` | `.` | ninguno |
| presupuesto_gasto_2026 | utf-8 | `,` | `.` | ninguno |
| presupuesto_proyectos | utf-8 | `,` | `.` | ninguno |
| extracto | utf-8 | `,` | `.` | la columna fichero no viene en el origen: la añade la lectura con el nombre del fichero |

No se lee `data/raw/excel/`: copias en Excel de las mismas tablas; el caso trabaja con los CSV.

## 3. Resumen

| Tabla | Qué es una fila | Filas | Columnas | Clave | Clave única | Resueltas | No se puede saber | Decisión de negocio |
|---|---|---:|---:|---|---|---:|---:|---:|
| jerarquia_centros | El árbol de centros de coste: la raíz, dos nodos y tres centros. | 6 | 4 | nodo | sí | 4 | 0 | 0 |
| centros_coste | Los tres centros de coste, las hojas del árbol. | 3 | 7 | centro_coste | sí | 7 | 0 | 0 |
| clases_coste | Las clases de coste, con su grupo y su inductor. | 17 | 5 | clase_coste | sí | 5 | 0 | 0 |
| proyectos | Los proyectos de recarga y de inversión. | 5 | 7 | proyecto | sí | 7 | 0 | 0 |
| elementos_pep | Los elementos PEP de cada proyecto y a quién se liquidan. | 7 | 5 | elemento_pep | sí | 5 | 0 | 0 |
| activos_fijos | La instalación, las inversiones y las revisiones de cada recarga. | 7 | 8 | activo | sí | 7 | 1 | 0 |
| amortizacion_fiscal | La amortización contable y la fiscal de cada activo y año, con su ajuste. | 11 | 6 | activo, ejercicio | sí | 6 | 0 | 0 |
| operacion_mensual | La operación de la central, un mes por fila. | 24 | 7 | mes | sí | 6 | 1 | 0 |
| presupuesto_gasto_2025 | El presupuesto de gasto de 2025 por clase y centro, con un mes por columna, en la forma de la plantilla. | 13 | 15 | escenario, clase_coste, centro_coste | sí | 15 | 0 | 0 |
| presupuesto_gasto_2026 | El presupuesto de gasto de 2026 por clase y centro, con un mes por columna, en la forma de la plantilla. | 39 | 15 | escenario, clase_coste, centro_coste | sí | 15 | 0 | 0 |
| presupuesto_proyectos | El presupuesto de los proyectos de 2025 y 2026 por elemento PEP, con un mes por columna, del año del proyecto. | 4 | 14 | proyecto, elemento_pep | sí | 14 | 0 | 0 |
| extracto | Extracto de SAP de un mes: un apunte por fila. Los 24 ficheros van de enero de 2024 a diciembre de 2025. | 911 | 18 | id_apunte | sí | 18 | 0 | 0 |

En total, 1.047 filas.

## 4. Las tablas

### 4.1 jerarquia_centros

Según el diccionario de la organización (declarado): El árbol de centros de coste: la raíz, dos nodos y tres centros. Fichero: `data/raw/jerarquia_centros.csv`, con 6 filas y 4 columnas. La clave nodo (declarado) es única en los datos.

Claves hacia otras tablas, declaradas por la organización y comprobadas después en calidad-datos: `nodo_padre` → `jerarquia_centros.nodo`.

| Columna | Tipo declarado | Rol | Nulos | Vacíos | Distintos | Rango o valores | Clase | Significado (procedencia) |
|---|---|---|---:|---:|---:|---|---|---|
| `nodo` | texto | identificador | 0 | 0 | 6 | ESTR (1), ESTRN (1), EXPL (1), MANT (1), MERIDIANA (1), OPER (1) | resuelto | código del nodo o del centro (declarado) |
| `nodo_padre` | texto | clave | 0 | 1 | 3 | EXPL (2), MERIDIANA (2), ESTRN (1) | resuelto | nodo del que cuelga; vacío en la raíz (declarado) |
| `nombre` | texto | texto_libre | 0 | 0 | 6 | Central Nuclear Meridiana (1), Estructura (1), Estructura y servicios (1), Explotación (1), Mantenimiento (1), Operación (1) | resuelto | nombre (declarado) |
| `tipo` | texto | categorica | 0 | 0 | 3 | centro (3), nodo (2), raiz (1) | resuelto | raiz, nodo o centro; solo los centros reciben apuntes (declarado) |

Vacíos que explica la documentación, comprobados en los dos sentidos:

- `nodo_padre`: vacío en la raíz del árbol, que no tiene padre (declarado; reglas de negocio §3); 0 filas no lo siguen.

### 4.2 centros_coste

Según el diccionario de la organización (declarado): Los tres centros de coste, las hojas del árbol. Fichero: `data/raw/centros_coste.csv`, con 3 filas y 7 columnas. La clave centro_coste (declarado) es única en los datos.

Claves hacia otras tablas, declaradas por la organización y comprobadas después en calidad-datos: `nodo_padre` → `jerarquia_centros.nodo`.

| Columna | Tipo declarado | Rol | Nulos | Vacíos | Distintos | Rango o valores | Clase | Significado (procedencia) |
|---|---|---|---:|---:|---:|---|---|---|
| `centro_coste` | texto | identificador | 0 | 0 | 3 | ESTR (1), MANT (1), OPER (1) | resuelto | código del centro (declarado) |
| `nombre` | texto | texto_libre | 0 | 0 | 3 | Estructura y servicios (1), Mantenimiento (1), Operación (1) | resuelto | nombre (declarado) |
| `nodo_padre` | texto | clave | 0 | 0 | 2 | EXPL (2), ESTRN (1) | resuelto | nodo del árbol del que cuelga (declarado) |
| `responsable` | texto | texto_libre | 0 | 0 | 3 | Director de administración (1), Jefe de mantenimiento (1), Jefe de operación (1) | resuelto | cargo del responsable (declarado) |
| `valido_desde` | fecha | fecha | 0 | 0 | 1 | 1988-01-01 a 1988-01-01 | resuelto | inicio de validez (declarado) |
| `valido_hasta` | fecha | fecha | 0 | 0 | 1 | 9999-12-31 a 9999-12-31 | resuelto | fin de validez (declarado); 31/12/9999 es la forma de decir «sin fin» (reglas de negocio §3 y §5) |
| `centro_beneficio` | texto | categorica | 0 | 0 | 1 | MERIDIANA (3) | resuelto | centro de beneficio (declarado) |

### 4.3 clases_coste

Según el diccionario de la organización (declarado): Las clases de coste, con su grupo y su inductor. Fichero: `data/raw/clases_coste.csv`, con 17 filas y 5 columnas. La clave clase_coste (declarado) es única en los datos.

| Columna | Tipo declarado | Rol | Nulos | Vacíos | Distintos | Rango o valores | Clase | Significado (procedencia) |
|---|---|---|---:|---:|---:|---|---|---|
| `clase_coste` | texto | identificador | 0 | 0 | 17 | — | resuelto | código de la clase (declarado) |
| `nombre` | texto | texto_libre | 0 | 0 | 17 | — | resuelto | nombre (declarado) |
| `grupo` | texto | categorica | 0 | 0 | 5 | fijo (6), variable (4), escalonado (3), proyecto (3), balance (1) | resuelto | variable, escalonado, fijo, proyecto o balance (declarado) |
| `tributo` | texto | booleana | 0 | 0 | 2 | no (12), si (5) | resuelto | si es un tributo o una prestación pública: si o no (declarado) |
| `inductor` | texto | texto_libre | 0 | 0 | 16 | — | resuelto | lo que mueve el coste (declarado) |

### 4.4 proyectos

Según el diccionario de la organización (declarado): Los proyectos de recarga y de inversión. Fichero: `data/raw/proyectos.csv`, con 5 filas y 7 columnas. La clave proyecto (declarado) es única en los datos.

| Columna | Tipo declarado | Rol | Nulos | Vacíos | Distintos | Rango o valores | Clase | Significado (procedencia) |
|---|---|---|---:|---:|---:|---|---|---|
| `proyecto` | texto | identificador | 0 | 0 | 5 | INV2024 (1), INV2025 (1), INV2026 (1), REC2024 (1), REC2025 (1) | resuelto | código del proyecto (declarado) |
| `nombre` | texto | texto_libre | 0 | 0 | 5 | Inversión de 2024 (1), Inversión de 2025 (1), Inversión de 2026 (1), Recarga de 2024 (1), Recarga de 2025 (1) | resuelto | nombre (declarado) |
| `tipo` | texto | categorica | 0 | 0 | 2 | inversion (3), recarga (2) | resuelto | recarga o inversion (declarado) |
| `estado` | texto | categorica | 0 | 0 | 2 | cerrado (4), creado (1) | resuelto | cerrado o creado, al 31/12/2025 (declarado) |
| `fecha_liberacion` | fecha | fecha | 0 | 0 | 5 | 2024-01-01 a 2026-01-01 | resuelto | desde cuándo admite apuntes (declarado) |
| `fecha_fin` | fecha | fecha | 0 | 0 | 5 | 2024-04-30 a 2026-12-31 | resuelto | hasta cuándo admite apuntes (declarado); recoge la vida entera del proyecto: puede pasar de la fecha de referencia (datos necesarios §3) |
| `presupuesto` | decimal2 | magnitud | 0 | 0 | 3 | 19.250.000,00 a 30.000.000,00 | resuelto | presupuesto del proyecto en euros (declarado) |

El cero y la fila que falta de cada magnitud:

- `presupuesto` 0 (ceros por columna). Cero: no documentado (sin_confirmar); ceros fuera de lo documentado: 0. Fila que falta: la tabla no tiene periodos: una fila por entidad (declarado (clave primaria)).

### 4.5 elementos_pep

Según el diccionario de la organización (declarado): Los elementos PEP de cada proyecto y a quién se liquidan. Fichero: `data/raw/elementos_pep.csv`, con 7 filas y 5 columnas. La clave elemento_pep (declarado) es única en los datos.

Claves hacia otras tablas, declaradas por la organización y comprobadas después en calidad-datos: `proyecto` → `proyectos.proyecto`.

| Columna | Tipo declarado | Rol | Nulos | Vacíos | Distintos | Rango o valores | Clase | Significado (procedencia) |
|---|---|---|---:|---:|---:|---|---|---|
| `elemento_pep` | texto | identificador | 0 | 0 | 7 | INV2024-01 (1), INV2025-01 (1), INV2026-01 (1), REC2024-MANT (1), REC2024-REV (1), REC2025-MANT (1), REC2025-REV (1) | resuelto | código del elemento PEP (declarado) |
| `proyecto` | texto | clave | 0 | 0 | 5 | REC2024 (2), REC2025 (2), INV2024 (1), INV2025 (1), INV2026 (1) | resuelto | proyecto (declarado) |
| `nombre` | texto | texto_libre | 0 | 0 | 3 | Modificaciones e inversión (3), Inspección y revisión (2), Mantenimiento en parada (2) | resuelto | nombre (declarado) |
| `receptor` | texto | categorica | 0 | 0 | 2 | activo en curso (5), MANT (2) | resuelto | a quién se liquida: el centro MANT o activo en curso (declarado) |
| `porcentaje` | entero | magnitud | 0 | 0 | 2 | 50 a 100 | resuelto | parte del coste del proyecto que recibe (declarado) |

El cero y la fila que falta de cada magnitud:

- `porcentaje` 0 (ceros por columna). Cero: no documentado (sin_confirmar); ceros fuera de lo documentado: 0. Fila que falta: la tabla no tiene periodos: una fila por entidad (declarado (clave primaria)).

### 4.6 activos_fijos

Según el diccionario de la organización (declarado): La instalación, las inversiones y las revisiones de cada recarga. Fichero: `data/raw/activos_fijos.csv`, con 7 filas y 8 columnas. La clave activo (declarado) es única en los datos.

| Columna | Tipo declarado | Rol | Nulos | Vacíos | Distintos | Rango o valores | Clase | Significado (procedencia) |
|---|---|---|---:|---:|---:|---|---|---|
| `activo` | texto | identificador | 0 | 0 | 7 | INST (1), INV2024 (1), INV2025 (1), INVPRE (1), REV2022 (1), REV2024 (1), REV2025 (1) | resuelto | código del activo (declarado) |
| `nombre` | texto | texto_libre | 0 | 0 | 7 | Instalación de la central (1), Inversiones anteriores a 2024 (1), Inversión de 2024 (1), Inversión de 2025 (1), Revisión de la recarga de 2022 (1), Revisión de la recarga de 2024 (1), Revisión de la recarga de 2025 (1) | resuelto | nombre (declarado) |
| `clase` | texto | categorica | 0 | 0 | 3 | inversion (3), revision (3), instalacion (1) | resuelto | instalacion, inversion o revision (declarado) |
| `fecha_alta` | fecha | fecha | 0 | 0 | 7 | 1988-01-01 a 2025-12-31 | resuelto | fecha de alta (declarado); recoge la vida entera del activo: la instalación es de 1988 (datos necesarios §3) |
| `coste` | decimal2 | magnitud | 0 | 0 | 6 | 9.625.000,00 a 2.400.000.000,00 | resuelto | coste de adquisición en euros (declarado) |
| `pendiente_1_1_2024` | decimal2 | magnitud | 4 | 4 | 3 | 2.138.888,92 a 420.000.000,00 | resuelto | valor contable pendiente de amortizar al 1/1/2024; vacío si el alta es posterior (declarado) |
| `fecha_fin_amortizacion` | fecha | fecha | 0 | 0 | 4 | 2024-04-30 a 2029-12-31 | resuelto | fin del plan de amortización; las revisiones se dan de baja antes, en la recarga siguiente (declarado); recoge la vida entera del activo: puede pasar de la fecha de referencia (datos necesarios §3) |
| `fiscal_acumulada_1_1_2024` | decimal2 | magnitud | 4 | 4 | 3 | 7.486.111,08 a 1.980.000.000,00 | no se puede saber | amortización fiscal acumulada al 1/1/2024; vacío si el alta es posterior (declarado) |

El cero y la fila que falta de cada magnitud:

- `coste` 0, `pendiente_1_1_2024` 0, `fiscal_acumulada_1_1_2024` 0 (ceros por columna). Cero: no documentado (sin_confirmar); ceros fuera de lo documentado: 0. Fila que falta: la tabla no tiene periodos: una fila por entidad (declarado (clave primaria)).

Vacíos que explica la documentación, comprobados en los dos sentidos:

- `pendiente_1_1_2024`: vacío si el alta es posterior al 1/1/2024 (declarado; reglas de negocio §3); 0 filas no lo siguen.
- `fiscal_acumulada_1_1_2024`: vacío si el alta es posterior al 1/1/2024 (declarado; reglas de negocio §3); 0 filas no lo siguen.

### 4.7 amortizacion_fiscal

Según el diccionario de la organización (declarado): La amortización contable y la fiscal de cada activo y año, con su ajuste. Fichero: `data/raw/amortizacion_fiscal.csv`, con 11 filas y 6 columnas. La clave activo, ejercicio (declarado) es única en los datos.

Claves hacia otras tablas, declaradas por la organización y comprobadas después en calidad-datos: `activo` → `activos_fijos.activo`.

| Columna | Tipo declarado | Rol | Nulos | Vacíos | Distintos | Rango o valores | Clase | Significado (procedencia) |
|---|---|---|---:|---:|---:|---|---|---|
| `activo` | texto | clave | 0 | 0 | 7 | INST (2), INV2024 (2), INVPRE (2), REV2024 (2), INV2025 (1), REV2022 (1), REV2025 (1) | resuelto | activo (declarado) |
| `ejercicio` | entero | codigo | 0 | 0 | 2 | 2024 a 2025 | resuelto | año (declarado) |
| `contable` | decimal2 | magnitud | 0 | 0 | 7 | 0,00 a 70.000.000,00 | resuelto | amortización contable del año (declarado) |
| `fiscal_maxima` | decimal2 | magnitud | 0 | 0 | 6 | 288.750,00 a 72.000.000,00 | resuelto | 3 % del coste (declarado) |
| `fiscal` | decimal2 | magnitud | 0 | 0 | 7 | 0,00 a 70.000.000,00 | resuelto | la menor de la contable y la máxima, sin pasar de la contable acumulada (declarado) |
| `ajuste` | decimal2 | magnitud | 0 | 0 | 6 | 0,00 a 7.500.000,00 | resuelto | contable − fiscal (declarado) |

El cero y la fila que falta de cada magnitud:

- `contable` 2 (ceros por columna). Cero: no hubo amortización contable ese año: la inversión de un año empieza a amortizarse el año siguiente (reglas de negocio §3 y R9); ceros fuera de lo documentado: 0. Fila que falta: el activo no estaba vivo ese año: aún no se había dado de alta o ya se había dado de baja (reglas de negocio §3 y R9).
- `fiscal_maxima` 0 (ceros por columna). Cero: no documentado (sin_confirmar); ceros fuera de lo documentado: 0. Fila que falta: la del activo y año que falta, como en contable (reglas de negocio R9).
- `fiscal` 2 (ceros por columna). Cero: la contable del año es cero, así que la fiscal también: es la menor de las dos (declarado); ceros fuera de lo documentado: 0. Fila que falta: la del activo y año que falta, como en contable (reglas de negocio R9).
- `ajuste` 4 (ceros por columna). Cero: la contable y la fiscal coinciden: no hay ajuste ese año (declarado (contable − fiscal)); ceros fuera de lo documentado: 0. Fila que falta: la del activo y año que falta, como en contable (reglas de negocio R9).

Afirmaciones del diccionario de la organización comprobadas en esta tabla:

- contable − fiscal (ajuste): 0 filas la incumplen.
- la menor de la contable y la máxima (fiscal): 0 filas la incumplen.
- sin pasar de la contable acumulada (fiscal): 0 filas la incumplen.

### 4.8 operacion_mensual

Según el diccionario de la organización (declarado): La operación de la central, un mes por fila. Fichero: `data/raw/operacion_mensual.csv`, con 24 filas y 7 columnas. La clave mes (declarado) es única en los datos.

| Columna | Tipo declarado | Rol | Nulos | Vacíos | Distintos | Rango o valores | Clase | Significado (procedencia) |
|---|---|---|---:|---:|---:|---|---|---|
| `mes` | fecha | fecha | 0 | 0 | 24 | 2024-01-01 a 2025-12-01 | resuelto | primer día del mes (declarado) |
| `dias_parada` | entero | magnitud | 0 | 0 | 5 | 0 a 31 | resuelto | días de parada por recarga en el mes (declarado); una parada se fecha de su primer a su último día parado; sus días son los de esta columna (reglas de negocio §5) |
| `horas_disponibles` | entero | magnitud | 0 | 0 | 8 | 0 a 744 | resuelto | horas del mes (días × 24) menos 24 por día de parada (declarado) |
| `factor_carga` | decimal4 | magnitud | 0 | 0 | 24 | 0,8000 a 0,9278 | no se puede saber | producción sobre la potencia en las horas disponibles (declarado) |
| `mwh_brutos` | decimal3 | magnitud | 0 | 0 | 24 | 0,000 a 690.283,200 | resuelto | MWh brutos = 1.000 × horas disponibles × factor, a la baja al kWh (declarado) |
| `precio_eur_mwh` | decimal2 | magnitud | 0 | 0 | 24 | 43,20 a 65,76 | resuelto | precio medio de la energía en el mes, €/MWh (declarado) |
| `valor_energia` | decimal2 | magnitud | 0 | 0 | 24 | 0,00 a 44.127.500,06 | resuelto | MWh brutos × precio, al céntimo (declarado) |

El cero y la fila que falta de cada magnitud:

- `dias_parada` 20 (ceros por columna). Cero: mes sin parada por recarga (declarado); ceros fuera de lo documentado: 0. Fila que falta: un mes sin fila no tiene operación; 2026 no tiene real y eso no es un cero (reglas de negocio §5).
- `horas_disponibles` 1 (ceros por columna). Cero: mes entero en parada (declarado (horas del mes menos 24 por día de parada); reglas de negocio §5); ceros fuera de lo documentado: 0. Fila que falta: un mes sin fila no tiene operación; 2026 no tiene real y eso no es un cero (reglas de negocio §5).
- `factor_carga` 0 (ceros por columna). Cero: no documentado (sin_confirmar); ceros fuera de lo documentado: 0. Fila que falta: un mes sin fila no tiene operación; 2026 no tiene real y eso no es un cero (reglas de negocio §5).
- `mwh_brutos` 1 (ceros por columna). Cero: mes sin producción, entero en parada: marzo de 2024 no es un hueco del cierre (reglas de negocio §5); ceros fuera de lo documentado: 0. Fila que falta: un mes sin fila no tiene operación; 2026 no tiene real y eso no es un cero (reglas de negocio §5).
- `precio_eur_mwh` 0 (ceros por columna). Cero: no documentado (sin_confirmar); ceros fuera de lo documentado: 0. Fila que falta: el precio de 2026 no llega en la operación: solo lo trae, implícito, la plantilla de 2026 (datos necesarios §7; reglas de negocio R10).
- `valor_energia` 1 (ceros por columna). Cero: MWh brutos cero por el precio del mes (declarado (MWh brutos × precio)); ceros fuera de lo documentado: 0. Fila que falta: un mes sin fila no tiene operación; 2026 no tiene real y eso no es un cero (reglas de negocio §5).

Afirmaciones del diccionario de la organización comprobadas en esta tabla:

- horas del mes (días × 24) menos 24 por día de parada (horas_disponibles): 0 filas la incumplen.
- MWh brutos = 1.000 × horas disponibles × factor, a la baja al kWh (mwh_brutos): 0 filas la incumplen.
- MWh brutos × precio, al céntimo (valor_energia): 0 filas la incumplen.
- producción sobre la potencia en las horas disponibles: sin horas disponibles no hay factor (factor_carga): 1 fila la incumple; 2024-03-01: factor 0.8823.

### 4.9 presupuesto_gasto_2025

Según el diccionario de la organización (declarado): El presupuesto de gasto de 2025 por clase y centro, con un mes por columna, en la forma de la plantilla. Fichero: `data/raw/presupuesto_gasto_2025.csv`, con 13 filas y 15 columnas. La clave escenario, clase_coste, centro_coste (declarado) es única en los datos.

Claves hacia otras tablas, declaradas por la organización y comprobadas después en calidad-datos: `clase_coste` → `clases_coste.clase_coste`; `centro_coste` → `centros_coste.centro_coste`.

| Columna | Tipo declarado | Rol | Nulos | Vacíos | Distintos | Rango o valores | Clase | Significado (procedencia) |
|---|---|---|---:|---:|---:|---|---|---|
| `escenario` | texto | categorica | 0 | 0 | 1 | base (13) | resuelto | base (declarado) |
| `clase_coste` | texto | clave | 0 | 0 | 13 | CL01 (1), CL02 (1), CL03 (1), CL04 (1), CL05 (1), CL06 (1), CL07 (1), CL08 (1), CL09 (1), CL11 (1), CL12 (1), CL13 (1), CL14 (1) | resuelto | clase de coste (declarado) |
| `centro_coste` | texto | clave | 0 | 0 | 3 | ESTR (9), MANT (2), OPER (2) | resuelto | centro de coste (declarado) |
| `ene` | decimal2 | magnitud | 0 | 0 | 12 | 0,00 a 7.708.333,33 | resuelto | importe de enero (declarado) |
| `feb` | decimal2 | magnitud | 0 | 0 | 12 | 0,00 a 7.708.333,33 | resuelto | importe de febrero (declarado) |
| `mar` | decimal2 | magnitud | 0 | 0 | 12 | 0,00 a 7.708.333,33 | resuelto | importe de marzo (declarado) |
| `abr` | decimal2 | magnitud | 0 | 0 | 12 | 0,00 a 7.708.333,33 | resuelto | importe de abril (declarado) |
| `may` | decimal2 | magnitud | 0 | 0 | 12 | 0,00 a 7.708.333,33 | resuelto | importe de mayo (declarado) |
| `jun` | decimal2 | magnitud | 0 | 0 | 12 | 0,00 a 7.708.333,33 | resuelto | importe de junio (declarado) |
| `jul` | decimal2 | magnitud | 0 | 0 | 12 | 0,00 a 7.708.333,33 | resuelto | importe de julio (declarado) |
| `ago` | decimal2 | magnitud | 0 | 0 | 12 | 0,00 a 7.708.333,33 | resuelto | importe de agosto (declarado) |
| `sep` | decimal2 | magnitud | 0 | 0 | 13 | 0,00 a 7.708.333,33 | resuelto | importe de septiembre (declarado) |
| `oct` | decimal2 | magnitud | 0 | 0 | 12 | 0,00 a 7.708.333,33 | resuelto | importe de octubre (declarado) |
| `nov` | decimal2 | magnitud | 0 | 0 | 12 | 0,00 a 7.708.333,33 | resuelto | importe de noviembre (declarado) |
| `dic` | decimal2 | magnitud | 0 | 0 | 12 | 0,00 a 7.708.333,37 | resuelto | importe de diciembre (declarado) |

El cero y la fila que falta de cada magnitud:

- `ene` 2, `feb` 2, `mar` 2, `abr` 2, `may` 2, `jun` 2, `jul` 2, `ago` 2, `sep` 1, `oct` 2, `nov` 2, `dic` 2 (ceros por columna). Cero: no se presupuesta importe de esa partida ese mes: el mantenimiento en parada y la baja de la revisión solo van con la recarga; la amortización de la revisión se para entre la baja de la anterior y la revisión nueva; el escenario de prórroga sin el impuesto del 7 % no lleva ese impuesto (reglas de negocio §2, §3, §5 y R10); ceros fuera de lo documentado: 0. Fila que falta: las clases de proyecto y de balance no tienen presupuesto de gasto porque no son gasto (reglas de negocio §4 y §5).

### 4.10 presupuesto_gasto_2026

Según el diccionario de la organización (declarado): El presupuesto de gasto de 2026 por clase y centro, con un mes por columna, en la forma de la plantilla. Fichero: `data/raw/presupuesto_gasto_2026.csv`, con 39 filas y 15 columnas. La clave escenario, clase_coste, centro_coste (declarado) es única en los datos.

Claves hacia otras tablas, declaradas por la organización y comprobadas después en calidad-datos: `clase_coste` → `clases_coste.clase_coste`; `centro_coste` → `centros_coste.centro_coste`.

| Columna | Tipo declarado | Rol | Nulos | Vacíos | Distintos | Rango o valores | Clase | Significado (procedencia) |
|---|---|---|---:|---:|---:|---|---|---|
| `escenario` | texto | categorica | 0 | 0 | 3 | base (13), prorroga (13), prorroga_sin_ivpee (13) | resuelto | base, prorroga o prorroga_sin_ivpee (declarado) |
| `clase_coste` | texto | clave | 0 | 0 | 13 | CL01 (3), CL02 (3), CL03 (3), CL04 (3), CL05 (3), CL06 (3), CL07 (3), CL08 (3), CL09 (3), CL11 (3), CL12 (3), CL13 (3), CL14 (3) | resuelto | clase de coste (declarado) |
| `centro_coste` | texto | clave | 0 | 0 | 3 | ESTR (27), MANT (6), OPER (6) | resuelto | centro de coste (declarado) |
| `ene` | decimal2 | magnitud | 0 | 0 | 13 | 0,00 a 8.333.333,33 | resuelto | importe de enero (declarado) |
| `feb` | decimal2 | magnitud | 0 | 0 | 13 | 0,00 a 8.333.333,33 | resuelto | importe de febrero (declarado) |
| `mar` | decimal2 | magnitud | 0 | 0 | 13 | 0,00 a 8.333.333,33 | resuelto | importe de marzo (declarado) |
| `abr` | decimal2 | magnitud | 0 | 0 | 13 | 0,00 a 8.333.333,33 | resuelto | importe de abril (declarado) |
| `may` | decimal2 | magnitud | 0 | 0 | 13 | 0,00 a 8.333.333,33 | resuelto | importe de mayo (declarado) |
| `jun` | decimal2 | magnitud | 0 | 0 | 13 | 0,00 a 8.333.333,33 | resuelto | importe de junio (declarado) |
| `jul` | decimal2 | magnitud | 0 | 0 | 13 | 0,00 a 8.333.333,33 | resuelto | importe de julio (declarado) |
| `ago` | decimal2 | magnitud | 0 | 0 | 13 | 0,00 a 8.333.333,33 | resuelto | importe de agosto (declarado) |
| `sep` | decimal2 | magnitud | 0 | 0 | 13 | 0,00 a 8.333.333,33 | resuelto | importe de septiembre (declarado) |
| `oct` | decimal2 | magnitud | 0 | 0 | 13 | 0,00 a 8.333.333,33 | resuelto | importe de octubre (declarado) |
| `nov` | decimal2 | magnitud | 0 | 0 | 13 | 0,00 a 8.333.333,33 | resuelto | importe de noviembre (declarado) |
| `dic` | decimal2 | magnitud | 0 | 0 | 13 | 0,00 a 8.333.333,37 | resuelto | importe de diciembre (declarado) |

El cero y la fila que falta de cada magnitud:

- `ene` 7, `feb` 7, `mar` 7, `abr` 7, `may` 7, `jun` 7, `jul` 7, `ago` 7, `sep` 7, `oct` 7, `nov` 7, `dic` 7 (ceros por columna). Cero: no se presupuesta importe de esa partida ese mes: el mantenimiento en parada y la baja de la revisión solo van con la recarga; la amortización de la revisión se para entre la baja de la anterior y la revisión nueva; el escenario de prórroga sin el impuesto del 7 % no lleva ese impuesto (reglas de negocio §2, §3, §5 y R10); ceros fuera de lo documentado: 0. Fila que falta: las clases de proyecto y de balance no tienen presupuesto de gasto porque no son gasto (reglas de negocio §4 y §5).

### 4.11 presupuesto_proyectos

Según el diccionario de la organización (declarado): El presupuesto de los proyectos de 2025 y 2026 por elemento PEP, con un mes por columna, del año del proyecto. Fichero: `data/raw/presupuesto_proyectos.csv`, con 4 filas y 14 columnas. La clave proyecto, elemento_pep (declarado) es única en los datos.

Claves hacia otras tablas, declaradas por la organización y comprobadas después en calidad-datos: `proyecto` → `proyectos.proyecto`; `elemento_pep` → `elementos_pep.elemento_pep`.

| Columna | Tipo declarado | Rol | Nulos | Vacíos | Distintos | Rango o valores | Clase | Significado (procedencia) |
|---|---|---|---:|---:|---:|---|---|---|
| `proyecto` | texto | clave | 0 | 0 | 3 | REC2025 (2), INV2025 (1), INV2026 (1) | resuelto | proyecto (declarado) |
| `elemento_pep` | texto | clave | 0 | 0 | 4 | INV2025-01 (1), INV2026-01 (1), REC2025-MANT (1), REC2025-REV (1) | resuelto | elemento PEP (declarado) |
| `ene` | decimal2 | magnitud | 0 | 0 | 2 | 0,00 a 2.500.000,00 | resuelto | importe de enero (declarado) |
| `feb` | decimal2 | magnitud | 0 | 0 | 2 | 0,00 a 2.500.000,00 | resuelto | importe de febrero (declarado) |
| `mar` | decimal2 | magnitud | 0 | 0 | 2 | 0,00 a 2.500.000,00 | resuelto | importe de marzo (declarado) |
| `abr` | decimal2 | magnitud | 0 | 0 | 2 | 0,00 a 2.500.000,00 | resuelto | importe de abril (declarado) |
| `may` | decimal2 | magnitud | 0 | 0 | 2 | 0,00 a 2.500.000,00 | resuelto | importe de mayo (declarado) |
| `jun` | decimal2 | magnitud | 0 | 0 | 2 | 0,00 a 2.500.000,00 | resuelto | importe de junio (declarado) |
| `jul` | decimal2 | magnitud | 0 | 0 | 2 | 0,00 a 2.500.000,00 | resuelto | importe de julio (declarado) |
| `ago` | decimal2 | magnitud | 0 | 0 | 2 | 0,00 a 2.500.000,00 | resuelto | importe de agosto (declarado) |
| `sep` | decimal2 | magnitud | 0 | 0 | 2 | 2.500.000,00 a 4.400.000,00 | resuelto | importe de septiembre (declarado) |
| `oct` | decimal2 | magnitud | 0 | 0 | 2 | 2.500.000,00 a 5.225.000,00 | resuelto | importe de octubre (declarado) |
| `nov` | decimal2 | magnitud | 0 | 0 | 2 | 0,00 a 2.500.000,00 | resuelto | importe de noviembre (declarado) |
| `dic` | decimal2 | magnitud | 0 | 0 | 2 | 0,00 a 2.500.000,00 | resuelto | importe de diciembre (declarado) |

El cero y la fila que falta de cada magnitud:

- `ene` 2, `feb` 2, `mar` 2, `abr` 2, `may` 2, `jun` 2, `jul` 2, `ago` 2, `sep` 0, `oct` 0, `nov` 2, `dic` 2 (ceros por columna). Cero: mes sin trabajos presupuestados del proyecto: la recarga de 2025 se presupuestó del 15/09 al 19/10 (reglas de negocio R3); ceros fuera de lo documentado: 0. Fila que falta: la tabla trae los proyectos de 2025 y 2026; los de 2024 no tienen fila (declarado).

### 4.12 extracto

Según el diccionario de la organización (declarado): Extracto de SAP de un mes: un apunte por fila. Los 24 ficheros van de enero de 2024 a diciembre de 2025. Fichero: `data/raw/extracto_*.csv (24 ficheros)`, con 911 filas y 18 columnas. La clave id_apunte (declarado) es única en los datos.

Los ficheros que forman la tabla, con su cuadre frente al manifiesto:

| Fichero | Filas | Filas del manifiesto | Suma de importes (€) | Huella igual al manifiesto |
|---|---:|---:|---:|---|
| extracto_202401 | 40 | 40 | 37.990.209,87 | sí |
| extracto_202402 | 33 | 33 | 37.497.629,32 | sí |
| extracto_202403 | 45 | 45 | 40.769.598,39 | sí |
| extracto_202404 | 45 | 45 | 37.713.661,16 | sí |
| extracto_202405 | 36 | 36 | 38.553.793,45 | sí |
| extracto_202406 | 39 | 39 | 38.401.689,69 | sí |
| extracto_202407 | 40 | 40 | 40.993.180,59 | sí |
| extracto_202408 | 32 | 32 | 41.441.978,62 | sí |
| extracto_202409 | 34 | 34 | 40.480.249,79 | sí |
| extracto_202410 | 31 | 31 | 40.675.598,97 | sí |
| extracto_202411 | 35 | 35 | 40.552.489,32 | sí |
| extracto_202412 | 30 | 30 | 41.612.712,04 | sí |
| extracto_202501 | 34 | 34 | 42.720.173,59 | sí |
| extracto_202502 | 38 | 38 | 40.098.907,56 | sí |
| extracto_202503 | 36 | 36 | 42.518.370,40 | sí |
| extracto_202504 | 38 | 38 | 41.039.705,22 | sí |
| extracto_202505 | 38 | 38 | 41.738.098,62 | sí |
| extracto_202506 | 40 | 40 | 39.145.836,79 | sí |
| extracto_202507 | 38 | 38 | 42.424.229,22 | sí |
| extracto_202508 | 35 | 35 | 42.419.064,45 | sí |
| extracto_202509 | 48 | 48 | 41.373.360,23 | sí |
| extracto_202510 | 49 | 49 | 40.871.240,89 | sí |
| extracto_202511 | 42 | 42 | 41.913.136,41 | sí |
| extracto_202512 | 35 | 35 | 42.946.096,11 | sí |

Suma de importes de los 24 ficheros: 975.891.010,70 €.

Claves hacia otras tablas, declaradas por la organización y comprobadas después en calidad-datos: `clase_coste` → `clases_coste.clase_coste`; `centro_coste` → `centros_coste.centro_coste`; `elemento_pep` → `elementos_pep.elemento_pep`; `proyecto` → `proyectos.proyecto`; `activo` → `activos_fijos.activo`.

| Columna | Tipo declarado | Rol | Nulos | Vacíos | Distintos | Rango o valores | Clase | Significado (procedencia) |
|---|---|---|---:|---:|---:|---|---|---|
| `id_apunte` | entero | identificador | 0 | 0 | 911 | 1 a 911 | resuelto | número del apunte, secuencial en los 24 ficheros (declarado) |
| `sociedad` | texto | categorica | 0 | 0 | 1 | MER1 (911) | resuelto | sociedad de SAP (MER1) (declarado) |
| `area_costes` | texto | categorica | 0 | 0 | 1 | MER0 (911) | resuelto | área de contabilidad de costes (MER0) (declarado) |
| `ejercicio` | entero | codigo | 0 | 0 | 2 | 2024 a 2025 | resuelto | año contable (declarado) |
| `periodo` | entero | codigo | 0 | 0 | 12 | 1 a 12 | resuelto | mes contable, de 1 a 12 (declarado) |
| `documento` | texto | codigo | 0 | 0 | 810 | — | resuelto | número del documento de SAP (declarado) |
| `posicion` | entero | codigo | 0 | 0 | 4 | 1 a 4 | resuelto | posición dentro del documento (declarado) |
| `fecha_contabilizacion` | fecha | fecha | 0 | 0 | 422 | 2024-01-02 a 2025-12-31 | resuelto | fecha de contabilización (declarado); cada apunte vale en su fecha, dentro de su mes contable (reglas de negocio §5) |
| `clase_coste` | texto | clave | 0 | 0 | 17 | — | resuelto | clase de coste (declarado) |
| `centro_coste` | texto | clave | 0 | 110 | 3 | ESTR (477), MANT (277), OPER (47) | resuelto | centro de coste que recibe el apunte; vacío si va a un elemento PEP o a balance (declarado) |
| `elemento_pep` | texto | clave | 0 | 829 | 6 | INV2024-01 (24), INV2025-01 (24), REC2025-MANT (9), REC2025-REV (9), REC2024-MANT (8), REC2024-REV (8) | resuelto | elemento PEP que recibe el apunte; vacío si va a un centro o a balance (declarado) |
| `proyecto` | texto | clave | 0 | 829 | 4 | INV2024 (24), INV2025 (24), REC2025 (18), REC2024 (16) | resuelto | proyecto del elemento PEP (declarado) |
| `activo` | texto | clave | 0 | 801 | 7 | INST (24), INV2024 (24), INVPRE (24), REV2024 (19), INV2025 (12), REV2025 (4), REV2022 (3) | resuelto | activo fijo al que se refiere el apunte (amortización, baja o activación) (declarado) |
| `texto` | texto | texto_libre | 0 | 0 | 866 | — | resuelto | texto del apunte (declarado) |
| `importe` | decimal2 | magnitud | 0 | 0 | 695 | -8.680.000,00 a 8.680.000,00 | resuelto | importe en euros, positivo al debe y negativo al haber (declarado); en euros, sin IVA; un importe negativo es un abono: las liquidaciones lo son (reglas de negocio §6) |
| `moneda` | texto | categorica | 0 | 0 | 1 | EUR (911) | resuelto | moneda (EUR) (declarado) |
| `origen` | texto | categorica | 0 | 0 | 6 | factura (625), devengo (140), amortizacion (80), liquidacion (36), activacion (28), baja (2) | resuelto | devengo, factura, liquidacion, amortizacion, baja o activacion (declarado) |
| `fichero` | — | codigo | 0 | 0 | 24 | — | resuelto | fichero del que llega la fila; no viene en el origen: lo añade la lectura (medido) |

El cero y la fila que falta de cada magnitud:

- `importe` 0 (ceros por columna). Cero: no documentado (sin_confirmar); ceros fuera de lo documentado: 0. Fila que falta: un mes sin producción no lleva devengos de las cuatro partidas variables; cualquier otro devengo que falte deja el mes sin cerrar (reglas de negocio §5 y R8).

Vacíos que explica la documentación, comprobados en los dos sentidos:

- `centro_coste`: vacío si el apunte va a un elemento PEP o es una activación (balance) (declarado; reglas de negocio §3); 0 filas no lo siguen.
- `elemento_pep`: vacío si el apunte va a un centro o es una activación (balance) (declarado; reglas de negocio §3); 0 filas no lo siguen.
- `proyecto`: vacío si el apunte no lleva elemento PEP: es el proyecto de su elemento (declarado); 0 filas no lo siguen.
- `activo`: lleno solo en amortización, baja y activación (declarado); 0 filas no lo siguen.

Afirmaciones del diccionario de la organización comprobadas en esta tabla:

- mes contable, de 1 a 12 (periodo): 0 filas la incumplen.
- año y mes contable: los de la fecha de contabilización (ejercicio, periodo): 0 filas la incumplen.
- extracto de SAP de un mes: cada fichero trae su mes (fecha_contabilizacion): 0 filas la incumplen.
- número del apunte, secuencial en los 24 ficheros (id_apunte): 0 filas la incumplen; del 1 al 911; repetidos 0; huecos 0.
- entre 30 y 49 filas por mes (fichero): 0 filas la incumplen; de 30 a 49 filas por fichero.

## 5. Contradicciones con el diccionario de la organización

Mandan los datos. Ninguna se corrige aquí, ni en los datos ni en el documento.

| Tabla | Columna | Documento | Qué dice el documento | Qué dicen los datos |
|---|---|---|---|---|
| operacion_mensual | factor_carga | diccionario.md | producción sobre la potencia en las horas disponibles: sin horas disponibles no hay factor | 1 fila no lo cumplen: 2024-03-01: factor 0.8823 |

## 6. Columnas que no llegan al análisis

Hay otro código en `scripts/`: 02_calidad_datos.py, 03_modelado_datos.py, 04_transformacion_datos.py, 05_analisis_exploratorio.py, 06_indicadores.py, 07_presupuesto_excel.py, 08_informe_ejecutivo.py, 09_informe_final.py, 10_cuadro_de_mando.py, 11_cuadro_de_mando_html.py, 12_diccionario_medidas.py, entorno_del_caso.py, fecha_cierre.py.

## 7. Filtros de negocio

Las reglas dejan filas fuera de una parte del análisis; no las quitan de los datos.

- el gasto del mes son los apuntes a los tres centros: lo cargado a proyectos y las activaciones quedan fuera del gasto hasta que se liquidan (reglas de negocio §5): 110 de 911 filas de extracto.
- las desviaciones, solo en 2025: los apuntes de 2024 quedan fuera de la comparación con el presupuesto (reglas de negocio §7, población del análisis): 440 de 911 filas de extracto.
- la recarga de 2024 no entra en las desviaciones del gasto (reglas de negocio R6): 16 de 911 filas de extracto.
- el coste por MWh, solo en los meses con MWh (reglas de negocio §7, población del análisis): 1 de 24 filas de operacion_mensual.

## 8. Decisiones de negocio pendientes

Ninguna columna queda como decisión de negocio: lo que tiene más de una lectura lo fijan las reglas o la documentación de la organización.

## 9. Lo que no se puede saber

- **activos_fijos.fiscal_acumulada_1_1_2024**: la amortización fiscal acumulada antes de 2024 pasa del 3 % anual y no está leído qué método del artículo 12.1 de la ley se aplicó; afecta solo al ajuste fiscal (reglas de negocio §13).
- **operacion_mensual.factor_carga**: 1 fila incumplen «producción sobre la potencia en las horas disponibles: sin horas disponibles no hay factor» (2024-03-01: factor 0.8823) (declarado).

## 10. Datos personales

No existe `docs/fuentes/proteccion-datos.json`: los datos no pasaron por la protección. Las reglas de negocio (apartado 9) dicen que el caso no tiene datos personales y que los responsables de cada centro aparecen por su cargo.

Ninguna columna de texto trae correos, teléfonos, documentos de identidad ni cuentas bancarias. Este diccionario no usa ni deja ninguna columna de datos personales.

## 11. Límites

- El diccionario describe una tabla cada vez; las claves huérfanas o repetidas entre tablas se ven primero en el apartado «Cruces entre tablas» de calidad-datos y se controlan al cruzarlas con integracion-datos.
- La detección de datos personales mira columnas enteras; un nombre dentro de texto libre no lo caza.
- Las descripciones «sin confirmar» son deducciones y no se usan como regla.
- Un cero que no aparece no se pregunta: si llega en un extracto nuevo, su columna pasa a decisión de negocio.
- Una categoría rara que la documentación nombra no pasa a decisión de negocio; se lista igual.

## Validación

- todas las columnas de la fuente tienen ficha: sí.
- cada significado tiene procedencia o dice sin confirmar: sí.
- ninguna columna de datos personales muestra valores: sí.
- no hay datos personales en claro: sí.
- las filas de cada fichero coinciden con el manifiesto: sí.
- las huellas de cada fichero coinciden con el manifiesto: sí.
- cada decisión de negocio está en pendientes: sí.
- cada contradicción medida está listada: sí.
- data/raw sin cambios: huellas iguales antes y después: sí.
- ninguna salida se escribe en data/raw: sí.

## Parámetros

- orden de codificaciones: utf-8, utf-8-sig, cp1252, latin-1 (por defecto).
- filas donde buscar la cabecera de un Excel: 20 (por defecto; no aplica: no se lee ningún Excel).
- lista completa de valores de un texto: 15 (por defecto).
- categoría rara: menos del 2,5 % de las filas o menos de 5 apariciones (por defecto).
- apertura de bases de datos: solo lectura (por defecto; no aplica: no hay bases de datos).
- ficheros de un ZIP que no se abren: código, pickle, joblib y otro ZIP (por defecto; no aplica: no hay ZIP).
