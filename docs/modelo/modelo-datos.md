---
titulo: "Modelo de datos del caso: qué tablas entran en Power BI, cómo se relacionan y qué hace Power Query antes de cargarlas"
estado: aprobado por la persona responsable el 01/12/2026, con «Anular dinamización de otras columnas» para el paso a filas (D10); construido en Power BI ese día (apartado 11); sin la relación inactiva R06 desde el 04/12/2026, por decisión de la persona responsable (apartado 11.6); con el mes cerrado que sigue a la fecha de referencia del último extracto desde el mismo día (apartado 11.7); con los parámetros leídos de data/parametros/, el puente y los nombres sin año desde la versión 1.1, el mismo día (apartado 11.8); las cuatro carpetas que lee el modelo dependen de `CarpetaDatos` en la copia publicada (apartado 11.4)
fecha_documento: 2026-12-01
dueno: persona responsable del proyecto (decide) · equipo de análisis de datos (mantiene)
---

# Modelo de datos de la Central Nuclear Meridiana

**En resumen.** Las doce tablas que llegan se organizan en Power BI como un esquema en estrella: cuatro tablas de
hechos, que registran lo que pasa con sus importes, rodeadas de cuatro dimensiones, que describen a quién o a qué se
refiere cada importe, más un calendario común. Los hechos son el extracto de SAP, la operación de la planta, el
presupuesto de gasto de 2025 y 2026 en una sola tabla, el presupuesto de los proyectos y la amortización fiscal. Las
dimensiones son la clase de coste, el centro de coste con su árbol dentro, el elemento de proyecto con su proyecto
dentro y el activo. Antes de cargar, Power Query junta los 24 ficheros del extracto, pone los tipos, pasa los
presupuestos de un mes por columna a un mes por fila y añade dos columnas que este caso necesita. El script de
comprobación confirma en los datos las 27 afirmaciones del diseño. El comando con el que se pasan los presupuestos a
filas lo decidió la persona responsable (D10). El modelo ya está construido en Power BI y cuadra con Python (apartado 11).

Este documento lo aprueba la persona responsable y lo lee también quien llega al repositorio sin conocer el caso. Por
eso cada término de SAP o de la central se explica la primera vez que aparece. Las cifras salen de
`informes/modelado-datos.json`, que escribe `scripts/03_modelado_datos.py`.

## 1. Fuentes consultadas

- La ficha del caso, con las seis preguntas y los indicadores.
- Las reglas de negocio, en su versión 1.4.
- El documento de objetos de coste y recarga, con el árbol de centros y el de proyectos.
- El diccionario de la organización que acompaña a los datos, su README y el diccionario del origen.
- Los datos necesarios y el diagnóstico de calidad (`informes/calidad-datos.json`): sus cruces, sus comprobaciones
  básicas y sus tres problemas, que no cambian ninguna respuesta.
- Las doce tablas de `data/raw/`, leídas como texto y sin modificar.

No hay datos corregidos, porque la corrección no hizo falta. Tampoco hay todavía reglas de transformación: se
escriben después de este diseño.

## 2. Preguntas y lo que necesitan

La central compara cada mes su gasto con el presupuesto. El caso añade la producción al lado para separar la
desviación que depende de la gestión de la que viene de producir distinto. Cada pregunta mide algo distinto, por ejes
distintos y con una fecha distinta.

| Pregunta | Qué se mide | Por qué ejes | Con qué fecha |
|---|---|---|---|
| 1. ¿Cuadra el real de cada mes con el fichero de SAP y están todos sus gastos? | importe y número de apuntes | fichero, mes, clase, objeto | fecha de contabilización |
| 2. ¿Están liquidados los proyectos y es correcta la amortización? | saldo de cada elemento; amortización contable y fiscal | proyecto, elemento, activo, año | fecha de contabilización; ejercicio fiscal |
| 3. ¿Qué desviaciones de 2025 pasan del umbral y cuántos euros vienen de producir distinto? | real, presupuesto, presupuesto flexible | clase, centro, mes | fecha de contabilización; mes del presupuesto |
| 4. ¿Cuántos euros se desvió la recarga de 2025, por días y por coste por día? | coste del proyecto, su presupuesto, días de parada | proyecto, elemento, mes | fecha de contabilización; mes del presupuesto; mes de la operación |
| 5. ¿Cuántos euros cuesta el MWh cada mes y de qué se compone? | gasto y MWh brutos | componente, clase, mes | fecha de contabilización; mes de la operación |
| 6. ¿Cuántos euros hay que presupuestar en 2026 por partida y mes, en cada escenario? | presupuesto de 2026 frente al real de 2025 | escenario, clase, centro, mes | mes del presupuesto; fecha de contabilización |

Todas se pueden contestar con las doce tablas. La sexta compara con un presupuesto de 2026 que todavía no existe:
lo construye el caso más adelante, con la plantilla de Excel. Su forma no se puede saber hoy y queda en el apartado 10.

### Cada pregunta de punta a punta

Las celdas copian la ficha y las reglas de negocio. Los números entre corchetes remiten al registro de exclusiones del
apartado 2.1. El «mínimo» es la condición que las reglas ponen para dar la cifra: aquí no hay muestras, porque cada
cifra se calcula sobre todos los apuntes.

| Pregunta | Tabla de partida | Cruces | Cifra final | Fórmula | Estadístico | Población | Exclusiones | Mínimo |
|---|---|---|---|---|---|---|---|---|
| 1 | «el extracto de los 24 meses, un apunte por fila, con su clase y los MWh del mes» | extracto con la operación por mes (cruce 8) | «los 24 meses, con su suma por fichero y un objeto en cada apunte de gasto» | «el total en Power BI cuadra al céntimo con la suma del fichero de SAP» y las otras cinco comprobaciones de R8 | suma y recuento por fichero y mes | todos los apuntes de cada fichero | ninguna; «las activaciones no llevan» objeto (R8, comprobación 3) | «Si una falla, el mes no entra en la comparación con el presupuesto hasta que se resuelve» |
| 2 | «los apuntes a proyectos, las liquidaciones, las bajas y las activaciones, con los activos y la amortización fiscal» | amortización fiscal con la amortización del extracto por activo y año (cruce 9) | «el saldo de cada elemento de proyecto a fin de mes y la amortización de cada activo» | «Una liquidación deja el proyecto a cero»; fiscal, «lo menor entre la contable y el 3 % del coste del elemento»; «Ajuste fiscal por amortización = amortización contable − amortización fiscal del año» | suma por elemento y mes; suma por activo y año | «Los proyectos, con todos sus apuntes desde su liberación hasta su liquidación»; «Los activos, los que tienen amortización en el mes; las bajas, en el mes de baja» | [EX-05] [EX-06] | las comprobaciones 4 a 6 de R8 |
| 3 | «real y presupuesto de 2025 por clase de coste, centro y mes, con los MWh y el precio de la energía» | presupuesto de 2025 con el real agregado (cruce 6); presupuesto con la operación (cruce 7) | las desviaciones que pasan del umbral, con su parte de volumen y de precio | «Desviación = real − presupuesto»; «volumen: presupuesto flexible − presupuesto»; «precio: real − presupuesto flexible»; umbral R1: «pase a la vez del 5 % de su presupuesto flexible y de 100.000 €, tomada sin signo» | suma por clase, centro y mes; recuento de combinaciones | «Las desviaciones, solo en 2025, el único año con presupuesto de gasto, frente al presupuesto de los mismos meses» | [EX-01] [EX-02] [EX-04]; el mantenimiento en parada: «Su desviación ya está explicada en el proyecto y no se pide otra vez al centro» (R6); lo mismo, la subida de la amortización de la revisión en noviembre y diciembre de 2025: «Va con la recarga y no se pide al centro» (R6, reglas 1.5) | «Solo se comparan meses cerrados» |
| 4 | «la recarga de 2025 por elemento de proyecto y mes, con su presupuesto pasado a filas y los días de parada» | presupuesto de proyectos con los cargos del extracto por elemento y mes (cruce 10) | la desviación de la recarga «en días y en coste por día» | «eficiencia = (días reales − días presupuestados) × coste por día presupuestado»; «coste por día = (coste por día real − coste por día presupuestado) × días reales» | suma; coste por día como cociente de sumas | «Los proyectos, con todos sus apuntes desde su liberación hasta su liquidación» | [EX-06]; la energía no producida «no suma a la desviación de gasto» (R7) | «la recarga se explica pase o no el umbral» (R2) |
| 5 | «el gasto de cada clase y mes con los MWh brutos del mes» | real agregado por clase y mes con la operación (cruce 8) | el coste por MWh de cada mes y sus cuatro componentes | «Coste por MWh = gasto del periodo ÷ MWh brutos del mismo periodo, por componente» | cociente de sumas: «se calcula con los totales, nunca como media de los porcentajes de cada mes» | «El coste por MWh, en los meses con MWh; marzo de 2024 se da sin él» | [EX-03] [EX-04] | «Un mes sin MWh no tiene coste por MWh: se dice y se usa el acumulado» |
| 6 | «el presupuesto de 2026 que construye el caso, por escenario, clase y mes, con el real de 2024 y 2025 y los activos» | por separado, por las dimensiones comunes; el presupuesto del caso aún no existe | «Cuántos euros hay que presupuestar en 2026 por partida y mes, en cada escenario» | R10: lo variable «por inductor y tarifa»; la operación y el mantenimiento «sobre el real de 2025 con una subida del 2 %»; la amortización «con la fecha de cierre de cada escenario» | suma por escenario, clase y mes | el real de 2025 y los activos | [EX-01] | el real de los doce meses de 2025, cerrados |

La cifra final de la pregunta 3 se definía distinto en la ficha y en las reglas; quedó alineada con R1 (apartado 10).

### 2.1 Registro de exclusiones

Cada fila es una clase de registro que sale de algún cálculo, por las reglas de la población del análisis (reglas de
negocio, apartado 7). Los recuentos los saca el script.

| Id | Qué sale | De qué cálculo | Cuántos | Importe | Cómo se trata | ¿Se puede recuperar? |
|---|---|---|---:|---:|---|---|
| EX-01 | los meses posteriores a la fecha de referencia, que no tienen real; hoy, los de 2026 | ejecución y desviaciones (3 y 6) | 12 meses; 468 filas de presupuesto; 0 apuntes | 1.288.406.676,42 € | fuera de la comparación; no son un gasto de cero | sí, cuando llegue el real de 2026 |
| EX-02 | los apuntes a centros de 2024 | desviaciones de gasto (3) | 386 apuntes de 12 meses | 440.462.949,68 € | entran en el cierre, el gasto y el coste por MWh | no: 2024 no tiene presupuesto de gasto |
| EX-03 | los meses sin MWh: marzo de 2024 | coste por MWh del mes (5) | 1 mes; 29 apuntes a centros | 29.589.598,39 € | sin cifra mensual; su gasto entra en el acumulado | no: el mes no produjo |
| EX-04 | los apuntes que no van a un centro | gasto, desviaciones y coste por MWh (3, 5 y 6) | 110 apuntes: 50 cargos y 32 liquidaciones de proyectos, 28 activaciones | 82.505.000,00 € | entran en los proyectos y en los activos (2 y 4) | no hace falta: se cuentan en su pregunta |
| EX-05 | los pares de activo y mes cerrado sin amortización | amortización de cada activo (2 y 6) | 88 pares | sin importe | el activo no entra ese mes | no hace falta: ese mes no le toca amortizar |
| EX-06 | los proyectos sin apuntes: la inversión de 2026 | liquidación y desviación de proyectos (2 y 4) | 1 proyecto; 12 filas de presupuesto | 30.000.000,00 € | sin real | sí, cuando se libere |

Los 82.505.000,00 € de la fila EX-04 son las activaciones. Los cargos a proyectos y sus liquidaciones suman cero,
porque cada liquidación devuelve lo cargado. Los 88 pares de EX-05 se reparten así: la inversión de 2024, 12 (no se
amortiza hasta 2025); la de 2025, 24; la revisión de 2022, 22; la de 2024, 8; la de 2025, 22.

## 3. Tablas

### 3.1 Las doce tablas que llegan

Cuatro orígenes alimentan el caso. **SAP**, el sistema de gestión de la empresa, da el extracto de cada mes y los
maestros, que son las listas de códigos con su descripción. **La plantilla de Excel del presupuesto** da los
presupuestos, con un mes en cada columna, que es como se leen y se aprueban. **Los datos de operación de la planta**
dan lo que produjo cada mes. **El cálculo fiscal** da la amortización que admite el impuesto.

| Tabla que llega | Origen | Grano: qué es una fila | Clave del grano | Filas | Tipo | En el modelo | Para qué pregunta sirve |
|---|---|---|---|---:|---|---|---|
| extracto (24 ficheros) | SAP | un apunte | id_apunte | 911 | hechos | hechos_extracto | 1 a 6: el real, el coste de cada proyecto, liquidaciones, amortizaciones y activaciones |
| operacion_mensual | operación de la planta | un mes | mes | 24 | hechos | hechos_operacion | 1, 3, 4, 5 y 6: MWh, días de parada, precio |
| presupuesto_gasto_2025 | plantilla de Excel | un escenario, una clase y un centro, con 12 meses en columnas | escenario, clase_coste, centro_coste | 13 | hechos | hechos_presupuesto_gasto | 3 |
| presupuesto_gasto_2026 | plantilla de Excel | lo mismo, con tres escenarios | escenario, clase_coste, centro_coste | 39 | hechos | hechos_presupuesto_gasto | 6 |
| presupuesto_proyectos | plantilla de Excel | un elemento de proyecto, con 12 meses en columnas | proyecto, elemento_pep | 4 | hechos | hechos_presupuesto_proyectos | 4 |
| amortizacion_fiscal | cálculo fiscal | un activo en un año | activo, ejercicio | 11 | hechos | hechos_amortizacion_fiscal | 2 |
| clases_coste | SAP | una clase de coste | clase_coste | 17 | dimensión | dim_clase_coste | 3, 5 y 6 |
| centros_coste | SAP | un centro de coste | centro_coste | 3 | dimensión | dim_centro_coste | 1, 3 y 5 |
| jerarquia_centros | SAP | un nodo del árbol de centros | nodo | 6 | dimensión | dentro de dim_centro_coste | 3: agrupar por nodo |
| elementos_pep | SAP | un elemento de proyecto | elemento_pep | 7 | dimensión | dim_elemento_pep | 2 y 4 |
| proyectos | SAP | un proyecto | proyecto | 5 | dimensión | dentro de dim_elemento_pep | 2 y 4 |
| activos_fijos | SAP | un activo | activo | 7 | dimensión | dim_activo | 2 y 6 |

Son 1.047 filas. Cada clave del grano es única, comprobado por el script. En el extracto también es única la pareja
documento y posición: un documento de SAP agrupa varios apuntes, numerados desde la posición 1.

Una tabla de hechos con grano más grueso que otra no se puede unir a ella fila a fila. El extracto va por apunte; la
operación, por mes; el presupuesto de gasto, por clase, centro y mes; el de proyectos, por elemento y mes; la tabla
fiscal, por activo y año. El apartado 5 dice cómo se comparan.

### 3.2 El papel de cada columna

Una columna es una **medida** si tiene sentido sumarla, un **atributo** si sirve para filtrar o agrupar y una
**clave** si une su tabla con otra. Los nombres son los del modelo; si cambian respecto al que llega, va entre
paréntesis el de origen.

- **hechos_extracto.** Claves: id_apunte (la del grano), fecha_contabilizacion, clase_coste, centro_coste,
  elemento_pep y activo. Medida: importe. Atributos: fichero (lo añade Power Query con el nombre de cada fichero),
  sociedad, area_costes, ejercicio, periodo, documento, posicion, texto, moneda, origen y la columna nueva
  elemento_pep_liquidado (apartado 3.4). La columna proyecto no se carga: el proyecto llega por el elemento (decisión D4).
- **hechos_operacion.** Clave: mes. Medidas que se suman: dias_parada, horas_disponibles, mwh_brutos, valor_energia.
  Medidas que no se suman: factor_carga y precio_eur_mwh, porque son niveles; en varios meses se recalculan con los
  totales (factor = MWh entre 1.000 MW por las horas; precio = valor entre MWh).
- **hechos_presupuesto_gasto.** Claves: clase_coste, centro_coste y fecha_mes, que se forma con el año y la columna
  del mes. Atributo: escenario. Medida: importe, que sale de las doce columnas ene a dic.
- **hechos_presupuesto_proyectos.** Claves: elemento_pep y fecha_mes. Atributo: proyecto. Medida: importe, de las doce
  columnas de mes.
- **hechos_amortizacion_fiscal.** Claves: activo y fecha_ejercicio, el 31 de diciembre del ejercicio. Atributo:
  ejercicio. Medidas: contable, fiscal_maxima, fiscal, ajuste.
- **dim_clase_coste.** Clave: clase_coste. Atributos: nombre, grupo, tributo, inductor y componente_mwh, una columna
  nueva que dice a cuál de los cuatro componentes del coste por MWh va cada clase, sacada de las reglas de negocio
  (apartado 6).
- **dim_centro_coste.** Clave: centro_coste. Atributos: nombre, responsable, valido_desde, valido_hasta,
  centro_beneficio, nodo (nodo_padre), nombre_nodo, raiz y nombre_raiz, estos tres del árbol.
- **dim_elemento_pep.** Clave: elemento_pep. Atributos: nombre_elemento (nombre), receptor, porcentaje, proyecto,
  nombre_proyecto, tipo_proyecto, estado, fecha_liberacion, fecha_fin y presupuesto_vida_proyecto (presupuesto). Este
  último es una medida de un proyecto entero que no se suma por elemento (decisión D2).
- **dim_activo.** Clave: activo. Atributos: nombre, clase, fecha_alta, fecha_fin_amortizacion. Medidas de saldo:
  coste, pendiente_1_1_2024 y fiscal_acumulada_1_1_2024. Un saldo se suma entre activos, nunca entre fechas.
- **Calendario.** Clave: fecha. Atributos: anio, mes, primer_dia_mes, mes_cerrado.

### 3.3 El árbol de centros y el de proyectos

En SAP, cada gasto se apunta a un **objeto de coste**, que es quien lo recibe. Esta central tiene dos clases de objeto
y cada una cuelga de su propio árbol.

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

Cuatro ideas hacen entendible el dibujo a quien no conoce SAP:

- **Los nodos solo agrupan.** La central, Explotación y Estructura no reciben ningún apunte; sirven para sumar lo de
  los centros que cuelgan de ellos. El script lo comprueba: ningún apunte va a un nodo.
- **Los apuntes van a los centros**, las hojas del árbol. Un centro de coste es una parte de la central que recibe
  gasto todos los años y tiene un responsable, nombrado por su cargo.
- **Los proyectos tienen su propio árbol.** Un proyecto es una recarga, la parada para cambiar combustible, o la
  inversión de un año. Se divide en **elementos PEP**, que en SAP son las partes de un proyecto, cada una con su
  presupuesto y su receptor. Al cerrar el proyecto, una **liquidación** pasa su coste al receptor: el mantenimiento en
  parada va al centro Mantenimiento como gasto del año; la inspección y la inversión van a activo en curso, que se
  amortiza después.
- **Cada apunte va a un solo objeto**: un centro o un elemento de proyecto, nunca a los dos. Las activaciones, que
  pasan lo liquidado al inmovilizado, no van a ninguno.

### 3.4 Las dimensiones que se aplanan y las dos columnas nuevas

**El árbol de centros va dentro de dim_centro_coste** (decisión D1). Cada centro lleva como columnas su nodo y su raíz.
El árbol tiene tres niveles fijos y los nodos no reciben apuntes, así que una tabla aparte solo añadiría una relación
más para seis filas. En Power BI se monta además una jerarquía raíz, nodo y centro para bajar de un nivel a otro. La
tabla jerarquia_centros se usa en Power Query y no se carga en el modelo.

**El proyecto va dentro de dim_elemento_pep** (decisión D2). Cada elemento pertenece a un solo proyecto y los apuntes
llegan al elemento, nunca al proyecto. Aplanar tiene un riesgo medido: el presupuesto de vida de cada proyecto se
repite en cada uno de sus elementos. Sumado por proyecto da 130.150.000,00 €; sumado por elemento daría
170.300.000,00 €. Por eso esa columna se renombra presupuesto_vida_proyecto y su medida toma un valor por proyecto.

**Los dos presupuestos de gasto son una sola tabla**, hechos_presupuesto_gasto (decisión D3). Tienen el mismo grano,
las mismas columnas y las mismas dimensiones. Juntas suman 156 más 468 filas, 624. El año queda en la fecha del mes y
el escenario en su columna. Su riesgo es sumar escenarios: en 2026 la base suma 476.860.296,70 € y los tres juntos,
1.288.406.676,42 €. Cada medida de 2026 fija el escenario; 2025 solo tiene la base.

**Los códigos INV2024 e INV2025 son a la vez proyecto y activo.** Como proyecto reciben los cargos de la inversión y
sus liquidaciones, que suman cero: 48 apuntes. Como activo reciben su activación y su amortización: 36 apuntes por
66.000.000,00 €. En el modelo no se mezclan porque cada código vive en una columna distinta y en una dimensión
distinta. El proyecto solo llega al extracto por el elemento, en la relación R03. El activo llega por la columna
activo, en la relación R04. Ningún apunte lleva a la vez elemento y activo, comprobado. Así, filtrar el proyecto
INV2024 recoge sus 24 apuntes de proyecto y ninguno de activo. Si alguien uniera las dos columnas en un solo «objeto»,
el filtro recogería 84 apuntes y 66.000.000,00 € de más.

**Los cuatro apuntes de mantenimiento en parada llegan a su recarga por su documento.** Van al centro Mantenimiento
sin proyecto ni elemento, como manda la regla de un solo objeto. Cada uno comparte documento con la liquidación que
los originó, por el importe contrario (reglas, apartado 5, regla 5). Power Query añade la columna
elemento_pep_liquidado: busca en el mismo documento la línea de liquidación y copia su elemento, solo en esos cuatro
apuntes (decisión D5). La columna no se une con dim_elemento_pep: unida, esos apuntes entrarían en el saldo del
proyecto, que tiene que quedar a cero tras liquidarse. La comprobación de que cada proyecto está bien liquidado la lee
directamente, en Python y en Power BI.

| Apunte | Mes | Importe | Elemento del que sale | Recarga |
|---|---|---:|---|---|
| 114 | marzo de 2024 | 8.680.000,00 € | REC2024-MANT | Recarga de 2024 |
| 159 | abril de 2024 | 1.960.000,00 € | REC2024-MANT | Recarga de 2024 |
| 780 | septiembre de 2025 | 4.520.000,00 € | REC2025-MANT | Recarga de 2025 |
| 829 | octubre de 2025 | 7.345.000,00 € | REC2025-MANT | Recarga de 2025 |

## 4. Relaciones

Todas van de muchos a uno, de los hechos a la dimensión, con el filtro en un solo sentido, de la dimensión a los
hechos. Ninguna cardinalidad sale de mirar los datos: salen de las reglas de negocio, del documento de objetos de coste
y del diccionario de la organización, que declara la clave primaria de cada tabla y a qué tabla apunta cada columna.
El script comprueba que las claves de cada pareja tienen el mismo tipo y no traen espacios.

| Id | Desde (muchos) | Hacia (uno, maestro) | Columnas | Activa | De dónde sale | Por qué está |
|---|---|---|---|---|---|---|
| R01 | hechos_extracto | dim_clase_coste | clase_coste → clase_coste | sí | reglas de negocio §4; diccionario | repartir el real por clase y por grupo |
| R02 | hechos_extracto | dim_centro_coste | centro_coste → centro_coste | sí | reglas de negocio §3, un apunte va a un solo objeto; diccionario | el gasto es lo que llega a los centros |
| R03 | hechos_extracto | dim_elemento_pep | elemento_pep → elemento_pep | sí | reglas de negocio §3; árbol de proyectos; diccionario | el coste y el saldo de cada proyecto |
| R04 | hechos_extracto | dim_activo | activo → activo | sí | reglas de negocio §3 y §5; diccionario | amortización, baja y activación de cada activo |
| R05 | hechos_extracto | Calendario | fecha_contabilizacion → fecha | sí | reglas de negocio §5: un apunte vale en su fecha de contabilización | el mes de cada apunte |
| R07 | hechos_operacion | Calendario | mes → fecha | sí | diccionario: el mes es su primer día | los MWh del mes junto al gasto del mes |
| R08 | hechos_presupuesto_gasto | dim_clase_coste | clase_coste → clase_coste | sí | reglas de negocio §6; diccionario | comparar con el real por clase |
| R09 | hechos_presupuesto_gasto | dim_centro_coste | centro_coste → centro_coste | sí | reglas de negocio §6 y R1; diccionario | comparar con el real por centro |
| R10 | hechos_presupuesto_gasto | Calendario | fecha_mes → fecha | sí | reglas de negocio §6: el presupuesto es por mes | comparar con el real del mismo mes |
| R11 | hechos_presupuesto_proyectos | dim_elemento_pep | elemento_pep → elemento_pep | sí | reglas de negocio §3; diccionario | el presupuesto de la recarga frente a su coste |
| R12 | hechos_presupuesto_proyectos | Calendario | fecha_mes → fecha | sí | diccionario: los meses son del año del proyecto | el presupuesto del proyecto mes a mes |
| R13 | hechos_amortizacion_fiscal | dim_activo | activo → activo | sí | reglas R9; diccionario | la amortización de cada activo |
| R14 | hechos_amortizacion_fiscal | Calendario | fecha_ejercicio → fecha | sí | reglas de negocio §5: el ejercicio es el año natural | la tabla fiscal junto a la amortización del mismo año |

**Lo que cambia respecto al listado de partida.** Se confirman siete de sus nueve relaciones. Las dos de los
presupuestos de gasto con la clase pasan a ser una, R08, porque los dos presupuestos se juntan. La del centro con el
árbol y la del elemento con el proyecto desaparecen, porque esas dos ramas se aplanan dentro de su dimensión. Se
añaden siete. Cinco unen con el Calendario el extracto, la operación, los dos presupuestos y la tabla fiscal. Las otras
dos son la del presupuesto de gasto con el centro y la del presupuesto de proyectos con el elemento. La relación del
presupuesto con el centro falta en el listado y sin ella la desviación no se puede dar por centro, que es el grano en
que se explica (R1). Son 13, todas activas. Los nombres saltan de R05 a R07 porque la R06, una relación inactiva que
ninguna medida usaba, se quitó el 04/12/2026 (apartado 11.6).

**Las claves vacías.** Un apunte va a un centro o a un elemento, nunca a los dos. Por eso 110 apuntes llegan sin
centro, 829 sin elemento y 801 sin activo. Power BI une cada uno de ellos con la fila en blanco que añade a la
dimensión: al repartir por centro, aparecen en una fila «(en blanco)». La medida del gasto solo suma los apuntes con
centro (exclusión EX-04), así que esa fila no entra en el gasto. En la medida del coste de un proyecto pasa lo mismo
con el elemento.

### 4.1 Diagrama del modelo

Cada línea va de la dimensión, que tiene una fila por clave, a los hechos, que tienen muchas. El lado de la dimensión
marcado con un círculo admite apuntes sin pareja: los de clave vacía.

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

    hechos_extracto {
        int id_apunte PK
        date fecha_contabilizacion FK
        string clase_coste FK
        string centro_coste FK
        string elemento_pep FK
        string activo FK
        string elemento_pep_liquidado
        decimal importe
        string origen
        string fichero
    }
    hechos_operacion {
        date mes PK
        int dias_parada
        decimal mwh_brutos
        decimal valor_energia
    }
    hechos_presupuesto_gasto {
        string escenario
        string clase_coste FK
        string centro_coste FK
        date fecha_mes FK
        decimal importe
    }
    hechos_presupuesto_proyectos {
        string elemento_pep FK
        date fecha_mes FK
        decimal importe
    }
    hechos_amortizacion_fiscal {
        string activo FK
        date fecha_ejercicio FK
        decimal contable
        decimal fiscal
        decimal ajuste
    }
    dim_clase_coste {
        string clase_coste PK
        string grupo
        string componente_mwh
    }
    dim_centro_coste {
        string centro_coste PK
        string nombre_nodo
        string nombre_raiz
        string responsable
    }
    dim_elemento_pep {
        string elemento_pep PK
        string proyecto
        string receptor
        decimal presupuesto_vida_proyecto
    }
    dim_activo {
        string activo PK
        string clase
        decimal coste
    }
    Calendario {
        date fecha PK
        int anio
        int mes
        date primer_dia_mes
        boolean mes_cerrado
    }
```

## 5. Hechos con grano distinto

El real y el presupuesto no se unen fila a fila: un presupuesto de un mes repetido en cada apunte multiplicaría la
suma. Cada pareja se compara de una de dos formas. Una lleva la tabla de detalle al grano de la gruesa antes de unir.
La otra mide cada tabla en su grano y compara por las dimensiones que comparten. En Power BI se usa siempre la segunda,
porque las relaciones con las dimensiones comunes ya lo hacen. En Python, para la segunda vía de cada cifra, se usa la
primera, con los cruces del apartado 8.

- **El real frente al presupuesto de gasto** se compara por clase, centro y mes, que es el grano de la desviación
  (reglas de negocio §6 y R1). En Python el real de 2025 a centros se suma por esos tres ejes y se une al presupuesto, de uno a
  uno (cruce 6). Los 13 pares de clase y centro del real coinciden con los del presupuesto, según el diagnóstico de
  calidad.
- **El extracto frente a la operación** se compara por mes. Los MWh del mes dan el coste por MWh y el presupuesto
  flexible, que es la tarifa presupuestada por la producción real (cruces 7 y 8).
- **El extracto frente a la tabla fiscal** se compara por activo y año: la amortización del extracto se suma por
  activo y ejercicio y se pone al lado de la contable de la tabla fiscal (cruce 9).
- **El proyecto frente a su presupuesto** se compara por elemento y mes, con los cargos del extracto sin las
  liquidaciones (cruce 10). La desviación de la recarga se da por proyecto entero (R6). Los días de parada salen de la
  operación del año, sin unir filas.

Las dimensiones que comparten dos tablas de hechos son las mismas tablas, con los mismos códigos.

## 6. Fechas y calendario

El **Calendario** es una tabla con una fila por día, del 01/01/2024 al 31/12/2026: 1.096 días, 36 meses. Llega hasta
diciembre de 2026 porque el presupuesto de 2026 llega a ese mes. Lleva el año, el mes, el primer día del mes y una
marca de mes cerrado. Es cerrado el mes de la fecha de referencia y los anteriores; la fecha es el último día del mes del
último extracto de SAP (reglas de negocio §5). Con los datos de hoy son cerrados los 24 meses de enero de 2024 a diciembre de 2025.
Los 12 de 2026 no tienen real: no son un gasto de cero. Sirve para que un mes sin datos aparezca vacío en vez de desaparecer.

El Calendario se construye en Python, en `data/processed/calendario.parquet`, cuando la persona responsable apruebe
este diseño. Power BI lo carga como una tabla más.

| Hecho | Fecha con que se une | Qué representa | Cómo se forma |
|---|---|---|---|
| hechos_extracto | fecha_contabilizacion | el día en que vale el apunte | llega así, del 02/01/2024 al 31/12/2025 |
| hechos_operacion | mes | el mes de operación | llega como su primer día |
| hechos_presupuesto_gasto | fecha_mes | el mes presupuestado | el primer día del mes, con el año de la tabla y la columna del mes |
| hechos_presupuesto_proyectos | fecha_mes | el mes presupuestado | el primer día del mes, con el año del proyecto (decisión D7) y la columna del mes |
| hechos_amortizacion_fiscal | fecha_ejercicio | el año fiscal | el 31 de diciembre del ejercicio (decisión D6) |

El primer mes del real está completo y el último acaba el 31/12/2025, la fecha de referencia. Ningún mes falta y cada
apunte cae en el mes de su fichero.

**Las fechas de los maestros son atributos.** El alta de los activos empieza en 1988, el fin de la amortización llega
a 2029 y la validez de los centros, a 9999. Describen el maestro: no son el momento de un hecho. Por eso no se
relacionan con el Calendario, que además no las cubre.

## 7. Forma de entrega al análisis

Las tablas se entregan separadas, unidas en Power BI por sus relaciones, con un cruce propio por pregunta en Python.
Una sola tabla plana no sirve, porque los hechos tienen cinco granos distintos.

### 7.1 Lo que hace Power Query antes de cargar

Power Query es la herramienta de Power BI que lee los ficheros y los prepara antes de cargarlos: cada paso queda
guardado y se repite igual cada vez que se actualizan los datos. Trabaja en este orden.

**1. Juntar los 24 extractos de la carpeta en una tabla.** Con «Obtener datos» desde una carpeta, se filtran los
ficheros cuyo nombre empieza por `extracto_` en la carpeta `data/raw`, sin sus subcarpetas, porque `excel/` guarda una
copia de cada tabla. Se combinan en una sola tabla y se guarda el nombre de cada fichero en la columna fichero. El mes
que llegue después entra con los mismos pasos. Cada fichero se lee como UTF-8, para que los textos con acento no se
estropeen. Control: 24 ficheros, 911 apuntes y 975.891.010,70 €; la suma de cada fichero es la del diagnóstico de
calidad.

**2. Poner el tipo de cada columna**, el del diccionario: texto, número entero, número decimal o fecha. Los ficheros
usan el punto como separador decimal. En un equipo configurado en español, Power Query leería «1234.56» como un número
mil veces mayor, así que el cambio de tipo se hace con la configuración regional Inglés (Estados Unidos). Los
importes van como número decimal fijo, que suma al céntimo sin errores de redondeo. Los códigos que parecen números,
como documento, se quedan en texto. Control: la suma del paso 1 no cambia.

**3. Dejar las celdas vacías como nulo**, el valor que Power BI entiende como «no consta». En las columnas de texto
una celda vacía llega como texto vacío, así que se reemplaza por nulo. En las numéricas el cambio de tipo ya la deja
nula. El recuento tiene que ser el del diagnóstico de calidad, columna a columna:

- extracto: centro_coste 110, elemento_pep 829, proyecto 829 y activo 801;
- activos_fijos: pendiente_1_1_2024 4 y fiscal_acumulada_1_1_2024 4;
- jerarquia_centros: nodo_padre 1, la raíz;
- el resto de columnas, 0. En total, 2.578.

El perfil de columna de Power Query mira por defecto las primeras 1.000 filas. Para contar hay que cambiarlo a «todo
el conjunto de datos».

**4. Lo propio de este caso, en el extracto.** Se quita la columna proyecto, después de contar sus vacíos, porque el
proyecto llega por el elemento (decisión D4). Se añade elemento_pep_liquidado (decisión D5): una consulta auxiliar
toma las liquidaciones (clase CL20) de los documentos que tienen un apunte de mantenimiento en parada (clase CL11), con
su documento y su elemento. Se combina con el extracto por documento, con «Combinar consultas» por la izquierda. La
columna se deja vacía en todo lo que no sea CL11. Control: 911 filas, la misma suma y 4 apuntes con la columna llena.
Para los códigos INV2024 e INV2025 no hace falta ningún paso. Basta con no juntar nunca las columnas activo y
elemento_pep.

**5. Pasar los tres presupuestos de un mes por columna a un mes por fila.** Esto se llama **anular la
dinamización**: las doce columnas de mes se convierten en dos, una con el nombre del mes y otra con el importe. Sin este
paso el presupuesto no se puede comparar con el real mes a mes.

| Presupuesto | Columnas que son la clave | Filas antes | Filas después | Suma, que no puede cambiar |
|---|---|---:|---:|---:|
| presupuesto_gasto_2025 | escenario, clase_coste, centro_coste | 13 | 156 | 455.456.018,10 € |
| presupuesto_gasto_2026 | escenario, clase_coste, centro_coste | 39 | 468 | 1.288.406.676,42 € |
| presupuesto_proyectos | proyecto, elemento_pep | 4 | 48 | 79.250.000,00 € |

Power Query tiene tres comandos para hacerlo, en la pestaña Transformar. Con los datos de hoy los tres dan las mismas
filas y la misma suma, medido en los tres presupuestos. Se distinguen por lo que pasa si la plantilla cambia de forma,
según la [ayuda oficial de Microsoft](https://learn.microsoft.com/power-query/unpivot-column), leída el 01/12/2026. La elección
la hizo la persona responsable el 01/12/2026: «Anular dinamización de otras columnas» (decisión D10).

- **«Anular dinamización de columnas», con los doce meses seleccionados.** Aunque se señalen los meses, el paso queda
  definido por las columnas que no se señalaron, las de clave. Al actualizar, cualquier columna nueva de la plantilla
  pasa también a filas.
- **«Anular dinamización de otras columnas», con las columnas de clave seleccionadas.** Hace lo mismo que el anterior,
  dicho al revés: todo lo que no es clave pasa a filas, también lo que llegue nuevo. La ayuda lo recomienda cuando
  llegan columnas de fecha nuevas.
- **«Anular dinamización solo de las columnas seleccionadas», con los doce meses seleccionados.** El paso queda con
  los doce nombres escritos. Una columna nueva se queda como está y no pasa a filas.

Lo que rompe cada forma, si la plantilla cambia:

- **Las dos primeras:** si la plantilla añade un total del año, ese total entra como un mes más y el presupuesto se
  duplica; lo caza el control de la suma, que deja de cuadrar. Si añade una nota, su texto no se puede convertir en
  importe y la actualización falla. Si se renombra un mes, pasa a filas con el nombre nuevo y falla al formar la fecha.
- **La tercera:** un mes renombrado o borrado hace fallar la actualización con un error que se ve. Una columna nueva,
  sea un total, una nota o un mes con otro nombre, se queda fuera sin avisar; si era un mes, su importe falta y solo
  lo caza el control de la suma.

Los nombres en español cambian entre versiones de la ayuda; el comando se reconoce por la función que escribe en la
barra de fórmulas, que la ayuda no nombra y se mira al construir el modelo (apartado 10).

Una advertencia común a los tres: Power Query quita al anular la dinamización las celdas nulas. Hoy no hay ninguna
celda de mes vacía, así que no se pierde ninguna fila.

Después, el mes se convierte en fecha. Una lista de los doce nombres (ene, feb… dic) da el número del mes. Con el año
se forma el primer día del mes. El año es 2025 o 2026 en los presupuestos de gasto, según la tabla; en el de proyectos
es el del proyecto, que se trae de la tabla proyectos con «Combinar consultas» (cruce 4). Después se anexan los
presupuestos de 2025 y 2026 en hechos_presupuesto_gasto, de 624 filas. Control: filas y sumas de la tabla de arriba,
ninguna fecha vacía y la suma de cada escenario de 2026 (base, 476.860.296,70 €).

**6. La operación mensual y la tabla fiscal.** Solo tipos, con la misma configuración regional. A la tabla fiscal se
le añade fecha_ejercicio, el 31 de diciembre de su ejercicio. Control: 24 y 11 filas.

**7. Las dimensiones.** dim_clase_coste recibe componente_mwh. dim_centro_coste se forma con dos combinaciones con
jerarquia_centros, por el nodo padre y por el padre del nodo (cruces 1 y 2). dim_elemento_pep se forma combinando
elementos_pep con proyectos (cruce 3). Las consultas jerarquia_centros, proyectos y los presupuestos sin pasar a filas
se dejan sin cargar en el modelo: se desmarca «Habilitar carga». Control: 3, 7, 7 y 17 filas, sin ninguna repetida.

**8. El Calendario** se carga desde su Parquet, sin ningún paso.

## 8. Plan de cruces

El plan es la configuración que leerá la integración de datos, en `plan_cruces` del JSON. Los cinco primeros preparan
columnas y dimensiones; los cinco últimos sirven a la segunda vía de cada pregunta en Python. Todos van por la
izquierda, desde la tabla que no puede perder filas.

| Orden | Fase | Partida | Se une | Claves | Cardinalidad | Antes de unir | Lo que no puede cambiar |
|---:|---|---|---|---|---|---|---|
| 1 | transformación | centros_coste | jerarquia_centros | nodo_padre → nodo | N:1 | no | las 3 filas |
| 2 | transformación | resultado del 1 | jerarquia_centros | padre del nodo → nodo | N:1 | no | las 3 filas |
| 3 | transformación | elementos_pep | proyectos | proyecto | N:1 | no | las 7 filas y el porcentaje |
| 4 | transformación | presupuesto de proyectos en filas | proyectos | proyecto | N:1 | pasar a filas | las 48 filas y el importe |
| 5 | transformación | extracto | liquidaciones de los documentos con CL11 | documento | N:1 | quedarse con esas liquidaciones | las 911 filas y el importe |
| 6 | análisis, pregunta 3 | presupuesto de 2025 en filas | real de 2025 a centros | clase, centro, mes | 1:1 | sumar el real por clase, centro y mes | presupuesto y real |
| 7 | análisis, pregunta 3 | presupuesto de 2025 en filas | operacion_mensual | mes | N:1 | no | el presupuesto |
| 8 | análisis, preguntas 1 y 5 | real a centros por clase y mes | operacion_mensual | mes | N:1 | sumar el real por clase y mes | el importe |
| 9 | análisis, pregunta 2 | amortizacion_fiscal | amortización del extracto | activo, ejercicio | 1:1 | sumar CL12 y CL13 por activo y año | contable e importe |
| 10 | análisis, pregunta 4 | presupuesto de proyectos en filas | cargos del extracto a elementos | elemento, mes | 1:1 | sumar CL10 y CL15 por elemento y mes | presupuesto y real |

**La integración de datos no tiene nada que cruzar antes de la transformación.** Los cruces 1 a 5 son de maestro con
maestro o búsquedas dentro del extracto, para crear columnas que dirán las reglas de transformación. Los hace la
transformación, con los controles de la integración: unicidad en el maestro, filas antes y después, sumas. Ninguna
tabla de hechos recibe atributos pegados, porque las tablas se entregan separadas. Los cruces 6 a 10 los hace cada
pregunta en su análisis.

En pandas, a diferencia de SQL, las claves vacías se emparejan entre sí al cruzar. Ningún cruce del plan usa una
columna con vacíos como clave: el cruce 5 une por documento, que siempre está lleno.

## 9. Decisiones de modelado

Cada decisión que se aparta de lo esperable, para que nadie corrija el modelo hacia el manual y lo rompa. Las propone
el equipo de análisis de datos el 01/12/2026; valen cuando la persona responsable apruebe el diseño.

- **D1. El árbol de centros va dentro de dim_centro_coste.** Tres niveles fijos, ningún apunte a un nodo y seis filas:
  una tabla aparte solo añade una relación.
- **D2. Los proyectos van dentro de dim_elemento_pep.** Los apuntes llegan al elemento. El presupuesto de vida del
  proyecto queda como presupuesto_vida_proyecto y no se suma por elemento: sumado así pasaría de 130.150.000,00 € a
  170.300.000,00 €.
- **D3. Un solo hecho para los presupuestos de gasto de 2025 y 2026.** Mismo grano, mismas columnas y mismas
  dimensiones. Cada medida de 2026 fija el escenario.
- **D4. La columna proyecto del extracto no se carga.** El proyecto de cada apunte es siempre el de su elemento, 0
  apuntes en contra, así que llega por la relación R03. Con dos caminos al proyecto, un filtro podría tomar uno y una
  medida el otro.
- **D5. El mantenimiento en parada llega a su recarga por una columna nueva, sin relación.** Unida a dim_elemento_pep,
  sumaría esos apuntes al saldo del proyecto, que tiene que quedar a cero tras liquidarse (pregunta 2). La comprobación
  de la liquidación lee la columna directamente. Hasta el 04/12/2026 la unía una relación inactiva, la R06, que ninguna
  medida usaba (apartado 11.6).
- **D6. La tabla fiscal se une al Calendario por el 31 de diciembre de su ejercicio.** Es una cifra del año entero, que
  se conoce al cerrarlo; así no se reparte en meses que no tiene.
- **D7. El año del presupuesto de proyectos es el de la fecha de liberación del proyecto.** El diccionario dice «del
  año del proyecto» sin decir qué fecha. En los tres proyectos con presupuesto mensual la liberación y el fin caen en
  el mismo año, comprobado, así que hoy no cambia nada.
- **D8. El escenario es una columna del hecho, sin dimensión propia.** Solo lo usan los presupuestos de gasto.
- **D9. Las tablas se entregan separadas**, por los cinco granos de los hechos.
- **D10. Los presupuestos pasan a filas con «Anular dinamización de otras columnas»,** con las columnas de clave
  seleccionadas: escenario, clase y centro en los de gasto; proyecto y elemento en el de proyectos. Si la plantilla trae
  una columna que no es un mes, entra como un mes más y la suma deja de cuadrar: el control de la suma lo caza. Con el
  comando que nombra solo los meses, un mes nuevo se quedaría fuera sin avisar. Lo decidió la persona responsable.

La persona responsable aprueba el diseño escribiendo debajo de este párrafo una línea que empiece por «Aprobado: sí»,
seguida de su nombre y de la fecha en formato AAAA-MM-DD, separados por « · ». El script solo lee esa línea en este
apartado.

Aprobado: sí · la dirección económico-financiera · 2026-12-01

## 10. Observaciones y pendientes

**Comprobado por el script** (`informes/modelado-datos.json`): las doce claves del grano y la pareja documento y
posición, sin repetidas; los tipos de las claves de cada relación, iguales y sin espacios; todas las fechas de los
hechos dentro del calendario; los presupuestos, con la misma suma al pasarlos a filas de las dos formas; el árbol de
tres niveles; los cuatro apuntes de mantenimiento en parada con su liquidación; las huellas de los 35 ficheros de
`data/raw/`, iguales antes y después e iguales a las del diagnóstico de calidad.

**Pendiente de la persona responsable:**

- Ninguno. El comando del paso a filas quedó decidido en D10.

**Comprobado al construir el modelo en Power BI (01/12/2026, apartado 11):**

- La celda vacía queda como nulo en todas las columnas, porque se reemplaza antes de poner el tipo. Recuentos en Power
  BI: centro_coste 110, elemento_pep 829 y activo 801 en el extracto; pendiente_1_1_2024 4 y fiscal_acumulada_1_1_2024
  4 en los activos; ningún texto vacío que no sea nulo.
- El paso a filas usa la función `Table.UnpivotOtherColumns`, que conserva las columnas de clave y pasa a filas todas
  las demás, como describe la ayuda para «otras columnas». Que el botón de la pestaña Transformar escriba esa misma
  función no se ha mirado en pantalla: la consulta se escribió directamente.

**Discrepancia entre documentos, resuelta.** El umbral de la pregunta 3 se definía distinto en las reglas (R1, frente
al presupuesto flexible) y en la tabla de indicadores de la ficha, que lo ponía también frente al estático. Con la
aprobación de este diseño, la ficha (versión 1.6) dice lo mismo que R1: el umbral se aplica frente al flexible, que en
las partidas fijas y escalonadas es el presupuesto.

**Lo que no se puede saber hoy.** La forma del presupuesto de 2026 que construirá el caso, que compara la pregunta 6:
se diseñará su entrada cuando exista. Si lleva escenarios, el escenario pasará a una dimensión compartida por los dos
presupuestos de 2026.

**Límites del diseño:**

- El script comprueba el grano y los tipos de las claves. Si las claves casan entre tablas lo midió el diagnóstico de
  calidad en sus cruces, sin ninguna huérfana en los hechos; lo volverá a medir la integración con el plan aprobado.
- Un maestro que cambia con el tiempo se modela con la versión que hay, no con la vigente en la fecha de cada hecho.
- Este diseño no ejecuta los pasos de Power Query: los ejecuta el modelo del apartado 11, que repite sus cifras de
  control.
- **Datos personales.** No existe `docs/fuentes/proteccion-datos.json`: no hay datos personales (reglas
  de negocio §9). Los responsables de los centros van por su cargo. Este diseño no usa ni deja ninguna columna con
  datos de personas.

## 11. El modelo construido en Power BI

El modelo está en `powerbi/control_gestion_central_nuclear.pbip`, construido el 01/12/2026 con este diseño. Lee los
ficheros de `data/raw/` tal como llegan y los prepara con Power Query, con los pasos del apartado 7.1. Las tablas de
Python de `data/processed/` no las lee, salvo el Calendario: sirven para comprobar que Power BI da lo mismo.

### 11.1 Las consultas

Una consulta de Power Query es una receta guardada: lee un fichero y le aplica pasos, siempre los mismos, cada vez que
se actualiza. Unas cargan una tabla en el modelo y otras solo sirven a las demás.

**Las que no se cargan:**

| Consulta | Qué hace |
|---|---|
| CarpetaDatos, RutaRaw y RutaProcesada | la carpeta del repositorio, como parámetro, y las dos carpetas de los datos, que salen de ella. Si el repositorio cambia de sitio, solo se cambia `CarpetaDatos` |
| LeerCsv | lee un fichero de `data/raw/` en UTF-8, toma la primera fila como nombres de columna y deja como nulo cada celda vacía. La usan las tablas que salen de un solo fichero |
| extracto_origen | junta los 24 extractos de la carpeta, sin subcarpetas, con el nombre de cada fichero, sus tipos y los vacíos como nulo |
| liquidaciones_cl11 | las liquidaciones de los documentos que tienen un apunte de mantenimiento en parada, con su documento y su elemento |
| jerarquia_centros y proyectos | los dos maestros que se meten dentro de su dimensión |
| NumeroDelMes | la lista de los doce meses de la plantilla, ene a dic, para formar la fecha |

**Las que cargan una tabla:** las diez del diseño (apartado 3.2), con el mismo nombre y las mismas columnas que las de
Python. Cada tabla lleva en el modelo una descripción con su regla.

- **dim_clase_coste:** añade componente_mwh con la lista de las reglas de negocio (apartado 6).
- **dim_centro_coste:** combina dos veces con el árbol, por el nodo y por la raíz (D1).
- **dim_elemento_pep:** combina con los proyectos; el presupuesto del proyecto queda como presupuesto_vida_proyecto (D2).
- **dim_activo:** solo tipos.
- **hechos_extracto:** parte de extracto_origen, quita la columna proyecto (D4) y combina por documento con
  liquidaciones_cl11 para llenar elemento_pep_liquidado solo en la clase CL11 (D5).
- **hechos_presupuesto_gasto:** pasa a filas los presupuestos de 2025 y de 2026 con «Anular dinamización de otras
  columnas», dejando como claves el escenario, la clase y el centro (D10). Forma la fecha con el año del fichero y el
  número del mes. Después junta los dos años (D3).
- **hechos_presupuesto_proyectos:** igual, con el proyecto y el elemento como claves; el año sale de la liberación de
  su proyecto (D7).
- **hechos_operacion y hechos_amortizacion_fiscal:** tipos; la fiscal añade el 31 de diciembre de su ejercicio (D6).
- **Calendario:** se lee del Parquet de Python sin ningún paso y se marca como tabla de fechas.

Si la plantilla del presupuesto trae una columna que no es un mes, la fecha no se puede formar y la actualización
falla con el mensaje «Columna que no es un mes». Así el error se ve, en lugar de duplicar el presupuesto en silencio.

Los tipos se ponen con la configuración regional Inglés (Estados Unidos), porque los ficheros usan el punto decimal.
Los importes en euros van como número decimal fijo; los MWh y los factores, como número decimal.

**Por qué todo se lee desde la carpeta.** La primera versión leía los extractos desde la carpeta y cada maestro por su
nombre de fichero. Para Power BI eso son orígenes distintos. Al combinar consultas de dos orígenes pide un nivel de
privacidad para cada uno. El aviso paraba la actualización. Ahora LeerCsv busca cada fichero dentro de la misma
carpeta: hay un solo origen y el aviso no sale.

### 11.2 Lo demás del modelo

- **Las 13 relaciones del apartado 4,** con los mismos nombres, de R01 a R14 sin la R06 (apartado 11.6). Todas de
  muchos a uno, activas y con el filtro en un sentido.
- **La jerarquía «Arbol de centros»** en dim_centro_coste: raíz, nodo y centro (apartado 3.4).
- **control_python:** las filas y la suma de cada tabla de Python, leídas de sus Parquet. Es la segunda vía dentro del
  propio modelo.
- **control_python_grupos:** lo mismo, por grupo: las sumas del extracto por clase, centro y mes; las de los dos
  presupuestos por escenario o elemento y mes; el valor de cada columna que crea la transformación, clave a clave; siete
  magnitudes que control_python no suma.
- **comprobaciones:** 42 controles, cada uno con lo esperado, lo que da Power BI, la diferencia y su estado:
  - diez tablas frente a Python, en filas y en suma, al céntimo;
  - claves sin pareja en cada relación y en el elemento liquidado;
  - fechas fuera del Calendario;
  - claves repetidas;
  - cinco sumas por grupo frente a Python: cuentan los grupos que no coinciden o faltan en un lado;
  - tres columnas creadas, clave a clave frente a Python: el componente del coste por MWh, el nodo y la raíz de cada
    centro y el elemento liquidado de cada apunte;
  - el mes cerrado frente a su regla, porque el Calendario sale del mismo Parquet que Python: un mes está cerrado si el
    extracto de SAP tiene apuntes en él;
  - siete magnitudes más: días de parada, horas y valor de la energía; amortización contable y fiscal; lo pendiente y
    lo fiscal acumulado de los activos al 01/01/2024.

  Antes de crearla se probó su fórmula con un caso que tenía que fallar: un apunte repetido y otro con un centro que no
  existe dieron 2 filas de más, 151.643,07 € de más y una clave sin pareja. Los 16 controles del 02/12/2026 los pidió
  el auditor del cierre del ETL: un error que no cambia las filas ni la suma pasaba. Se probaron igual antes de crearlos.
  Con dos meses del presupuesto intercambiados la suma total no cambia y el control por grupo da 2. Con una clase en
  otro componente da 1, sin febrero de 2025 en los meses con apuntes da sus 28 días y con el mantenimiento en parada
  llevado a la otra recarga da sus 2 apuntes.

### 11.3 Cómo se comprobó

- Abierto de nuevo desde sus ficheros y actualizado el 01/12/2026: 12 tablas, 14 relaciones y las 26 comprobaciones a
  cero. El 02/12/2026, con los controles nuevos: 13 tablas y las 42 comprobaciones a cero.
- Las cifras de Power BI, iguales a las de Python al céntimo: 911 apuntes y 975.891.010,70 €; 624 filas de presupuesto
  de gasto, con los tres escenarios de 2026; 48 filas de proyectos y 79.250.000,00 €; 14.096.476,8 MWh; 1.096 días,
  731 de ellos de meses cerrados.
- Las relaciones filtran como dice el diseño. Rehecho desde los ficheros de origen con Python, sin Power BI:
  - real de 2025 del centro Mantenimiento, 142 apuntes y 49.865.321,06 €; su presupuesto, 44.625.000,00 €;
  - el proyecto INV2024 recoge sus 24 apuntes de proyecto, que suman cero; ninguno de activo;
  - la relación inactiva R06, activada en la medida, lleva a su recarga los 4 apuntes de mantenimiento en parada,
    22.505.000,00 € (comprobado el 01/12/2026; la relación se quitó el 04/12/2026, apartado 11.6).
- `data/raw/` no se toca: Power Query solo lee.

**De dónde sale el proyecto.** Se copió el proyecto de Power BI con el que se revisaron los datos al generarlos, solo
por sus ficheros de proyecto. Sus doce tablas tal como llegan y sus nueve relaciones se quitaron. Todo lo que tiene el
modelo sale de este diseño.

### 11.4 Lo que añadieron las medidas y su segunda vía (02/12/2026)

El modelo tiene desde el 02/12/2026 las cifras de `informes/indicadores.json` calculadas en Power BI: 66 al hacerse y
67 desde la cascada de las reglas 1.8, que separa el volumen de los días de más de la recarga, y 70 desde la de las
reglas 1.9, que parte la subida del coste por MWh y da el rango de la cifra que mide valor. Están
explicadas en `informes/medidas_power_bi.md`; aquí solo se dice qué tablas entraron y para qué.

| Tabla | Qué es | Para qué |
|---|---|---|
| `_Medidas` | sin datos; guarda 71 medidas, en una carpeta por pregunta | las 70 cifras y el cuadre del presupuesto celda a celda |
| `desviaciones_ultimo_anio` | calculada: una fila por clase, centro y mes cerrado de 2025, con el real, el presupuesto, el flexible, los tipos de desviación y, desde las reglas 1.8, el volumen de los días de más de la recarga separado del resto | pregunta 3 y cifra que mide valor |
| `ajuste_fiscal_prorrateo` | calculada: una fila por activo y año de la tabla fiscal, con los meses en servicio y la fiscal prorrateada | pregunta 2 |
| `coste_mwh_por_anio` | calculada: una fila por año, con los MWh y el gasto por componente | pregunta 5 |
| `presupuesto_siguiente_anio` | calculada: el presupuesto de 2026 por escenario, clase, centro y mes, al lado de la plantilla | pregunta 6 |
| `control_indicadores` | Power Query: las 70 cifras del JSON, leídas tal cual | segunda vía |
| `control_presupuesto` | Power Query: las 468 celdas del presupuesto de 2026 del JSON | segunda vía, celda a celda |
| `comprobaciones_indicadores` | calculada: cada medida frente a su cifra de Python, con su tolerancia y su estado | el cuadre: 70 filas, todas «cuadra» |

La consulta `RutaInformes` da la carpeta de `informes/`, como `RutaRaw` y `RutaProcesada` dan las suyas. En la copia
publicada estas tres consultas y `RutaParametros` (apartado 11.8) salen de un solo parámetro, `CarpetaDatos`, la carpeta
del repositorio en el equipo de quien abre el modelo; es el único valor que hay que cambiar. Las cuatro tablas
calculadas no tienen relaciones: las medidas las leen enteras.

**El proyecto en disco no guarda los datos.** Al abrir `control_gestion_central_nuclear.pbip` el 02/12/2026, `control_python_grupos`
llegó vacía y 8 de las 42 comprobaciones del ETL salían «NO CUADRA», porque no tenían con qué comparar. Al actualizar
esa tabla, las 42 volvieron a cuadrar. Quien abra el proyecto tiene que actualizarlo entero antes de mirar las
comprobaciones.

### 11.5 Lo que añadió el cuadro de mando (03/12/2026)

El modelo lleva desde el 03/12/2026 las cuatro páginas del cuadro de mando, que escribe `scripts/10_cuadro_de_mando.py`.
Sus medidas están explicadas en `informes/medidas_power_bi.md`; aquí solo se dice qué cambió en el modelo.

| Pieza | Qué cambia | Para qué |
|---|---|---|
| `_Medidas` | 27 medidas más, en la carpeta «07 Cuadro de mando»: 98 en total | las tarjetas, los gráficos y las tablas de las cuatro páginas, que respetan los filtros de la página |
| `comprobaciones_cuadro` | tabla calculada nueva: cada medida de una tarjeta con el filtro de la cifra del informe, frente a una medida ya cuadrada o a la misma cifra por otro camino | el cuadre del cuadro de mando: 19 filas, todas «cuadra» |
| `Calendario[primer_dia_mes]` | el formato pasa a «mmm yyyy» | que los ejes y las tablas enseñen «ene 2025» en lugar de la fecha entera |

No entra ninguna relación nueva. Las medidas del flexible y del umbral filtran `desviaciones_ultimo_anio` con `TREATAS`
por la partida, el centro y el mes, así que la tabla sigue sin relaciones, como dice el apartado 11.4.

### 11.6 Lo que quitó el 04/12/2026: la relación inactiva R06

El modelo tenía 14 relaciones. La R06 unía la columna elemento_pep_liquidado con dim_elemento_pep y estaba inactiva.
Este diseño decía que una medida la activaba para saber qué gasto de cada recarga llegó al centro Mantenimiento. No la
activaba ninguna: ninguna de las 98 medidas ni de las tablas calculadas usa `USERELATIONSHIP`. La comprobación de la
liquidación de cada proyecto, en Python y en Power BI, lee la columna directamente, sin pasar por la relación.

Lo decidió la persona responsable el 04/12/2026, con un criterio: lo que no responde a ninguna pregunta se quita. Se
quitó la relación; la columna se queda, porque la usa esa comprobación. Cambiaron el modelo de Power BI
(`relationships.tmdl`), este documento y `scripts/03_modelado_datos.py`, que ya no la lista. La prueba del script
compara ahora las relaciones del JSON con las del modelo de Power BI, leídas de su fichero de definición. El modelo cargado desde sus
ficheros da 22 tablas, 98 medidas y 13 relaciones. Ninguna cifra de los indicadores ni de los informes depende de ella.

### 11.7 Lo que cambió el cierre de cada mes: el mes cerrado sigue a los datos (04/12/2026)

Hasta el 04/12/2026 la fecha de referencia, el 31/12/2025, estaba escrita en los scripts. Desde las reglas 1.10 la da el
último extracto de SAP que ha llegado, contrastada con el corte del manifiesto, y la columna `mes_cerrado` del
Calendario la sigue. El diseño del modelo no cambia: ni tablas, ni columnas, ni relaciones.

Con los datos de hoy el Calendario sale igual, con 731 días de meses cerrados. Las diez tablas de `data/processed/`
conservan su huella. En una copia del caso con la entrega de noviembre de 2025, el cierre cuenta 23 meses. Lo comprueba `tests/probar_cierre_simulado.py`. Cómo se hace el cierre de un mes lo
dice `../metodo/guia_del_cierre.md`.

### 11.8 Lo que añadió la versión 1.1: parámetros, puente y nombres sin año (04/12/2026)

Hasta la versión 1.1 las fechas de la parada presupuestada y las tarifas del último año cerrado estaban escritas en las
fórmulas del modelo. Desde ese día las lee de `data/parametros/`, los mismos ficheros que usa Python. El modelo cargado
desde sus ficheros da 25 tablas, 101 medidas y 13 relaciones.

| Pieza | Qué cambia | Para qué |
|---|---|---|
| `RutaParametros` | consulta nueva con la carpeta `data/parametros/`, que sale de `CarpetaDatos` como las otras tres | que el modelo lea los parámetros de donde los lee Python |
| `parametros_paradas` | Power Query: la parada presupuestada de cada año, con su primer y último día | los días presupuestados de la recarga y los MWh presupuestados |
| `parametros_tarifas` | Power Query: la tarifa de cada partida que sigue a los MWh, con la fecha desde la que vale | el flexible del último año y el presupuesto del siguiente |
| `pasos_puente` | calculada: los cuatro pasos del puente del presupuesto al real, con su orden | el gráfico del puente de la página 1 |
| `_Medidas` | tres medidas más: el puente y los colores de la desviación frente al flexible y de cada paso del puente | la página 1 y el color de las tarjetas |
| `comprobaciones_cuadro` | tres filas más: los parámetros del último año, el puente frente a la desviación y «A quién se pide» sin responsable | el cuadre del cuadro de mando: 22 filas, todas «cuadra» |

Los nombres de las medidas y de sus carpetas ya no llevan el año: «del primer año» y «del último año» en lugar de 2024 y
2025. La cifra que mide valor pasa a «VALOR Porcentaje que depende de la gestión», en tanto por ciento. Si falta un
parámetro, el modelo no para la actualización: la fila «Parámetros del último año cerrado» de `comprobaciones_cuadro`
sale «NO CUADRA». Tres filas siguen filtrando el proyecto de la recarga de 2025. No entra ninguna relación nueva: las
tablas de parámetros y del puente se leen enteras desde las medidas. Cada medida se explica en
`diccionario-medidas.md`, en esta carpeta.
