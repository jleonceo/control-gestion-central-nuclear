---
titulo: "Plan del diagnóstico de calidad de los datos de la Central Nuclear Meridiana, antes de escribir su script"
fecha: 2026-12-01
estado: aprobado por la persona responsable el 01/12/2026: el plan, el umbral de columna casi vacía en más de la mitad de las filas vacías y las doce reglas candidatas, que pasan a las reglas de negocio 1.2, apartado 5. Superado en parte el mismo día: ocho de esas doce, con una que vio después el script, son comprobaciones básicas de que un dato es posible y no reglas de negocio; quedan cinco en las reglas 1.4
fuentes: docs/fuentes/diccionario-datos-origen.json (misma ejecución que su .md); reglas de negocio 1.1; ficha del caso 1.5; informes/reconocimiento/reconocimiento_de_los_datos.ipynb, secciones 2, 9, 11, 12, 14 y 15
---

# Plan de calidad de los datos

**En resumen.** El script de calidad revisará las doce tablas del caso tal como llegan, sin tocar ningún dato. Partirá
del diccionario del origen, que ya describe las 111 columnas. Ese diccionario encontró una sola contradicción con el de
la organización: marzo de 2024 trae un factor de carga en un mes sin horas disponibles. Casi todo lo que el diagnóstico
va a encontrar ya lo deciden las reglas de negocio, así que el script lo comprobará sin preguntarlo. Quedan tres cosas
para la persona responsable: dar el visto bueno a este plan, fijar a partir de qué porcentaje de vacíos una columna
cuenta como casi vacía y aprobar o descartar doce reglas que se ven en los datos y que nadie ha escrito todavía.

## 1. De dónde parte

El diagnóstico parte del diccionario del origen (`docs/fuentes/diccionario-datos-origen.json`). Sus
entradas tienen las mismas huellas que los 35 ficheros CSV de `data/raw/`. Por eso el script tomará de él la lectura,
las filas, los tipos, los roles, los nulos, los valores distintos y la clase de cada columna, sin volver a calcularlos.
Si una huella cambia, el diccionario deja de valer y el diagnóstico se hace entero, diciéndolo.

Lo que el diccionario ya dejó medido:

- las 12 tablas suman 1.047 filas; el extracto son 911 apuntes en 24 ficheros, descritos como una sola tabla con el
  nombre de su fichero al lado;
- la clave que declara la organización es única en las doce tablas;
- ninguna columna es de decisión de negocio; dos no se pueden saber del todo: el factor de carga de marzo de 2024 y la
  amortización fiscal acumulada antes de 2024, que las reglas (apartado 13) ya dejan abierta;
- no hay datos personales en claro; no existe `proteccion-datos.json`, así que los datos no pasaron por la protección,
  como corresponde a un caso sin datos personales (reglas, apartado 9).

El diagnóstico sigue un orden fijo, del diccionario del origen a los estadísticos. Los atípicos se leen con un esquema de
decisión: antes de llamarlos error se busca qué los explica. Las fechas se cargan y se comprueba que lo son.

## 2. El cuadre de la carga

Antes de diagnosticar nada, el script comprobará que se leyó todo lo que llegó.

- El extracto, fichero a fichero: las filas y la suma de importes de cada uno de los 24 ficheros, por dos vías. Una es
  la lectura con pandas sumada con decimales exactos; la otra, una lectura aparte con el módulo `csv` de Python. Las
  filas y la huella SHA-256 se comparan además con el manifiesto. El total esperado es de 980.311.169,17 € en 911 filas.
- Las once tablas restantes: filas, columnas y huella contra el manifiesto.
- Los tres presupuestos, antes y después de pasarlos a filas: la suma de los doce meses en columnas tiene que ser la
  misma que tras pasar cada mes a una fila. El reconocimiento lo midió así:
  - presupuesto de gasto de 2025: de 13 a 156 filas, con 455.456.018,10 €;
  - presupuesto de gasto de 2026: de 39 a 468 filas, con 1.288.406.676,42 €;
  - presupuesto de proyectos: de 4 a 48 filas, con 79.250.000,00 €.

Si una cifra no cuadra, el script para con estado de error y no sigue con el diagnóstico.

## 3. Los bloques del método

Se aplican los once. Ninguno se omite entero; lo que no aplica dentro de cada uno se dice en su viñeta.

- 3.1 Inspección general: solo lo que el diccionario no trae, que es la cobertura temporal de cada tabla con fechas.
- 3.2 Estructura: columnas vacías (ninguna), casi vacías (depende del umbral que falta, apartado 11) y constantes. Son
  constantes `sociedad`, `area_costes` y `moneda` del extracto, la validez de los centros, su centro de beneficio y el
  escenario del presupuesto de 2025. En la forma de la tabla entran los tres presupuestos con los meses en columnas. El
  texto del apunte lleva dentro el mes en el 99,8 % de las filas; el número de factura, en el 60,5 %. Se registra sin
  separarlo. Los nombres de columna van con su forma normalizada y sus colisiones.
- 3.3 Tipos y formatos: la tabla de tipos de cada columna con tres valores de muestra. La escala de cada magnitud,
  contando las cifras enteras de cada valor. Los booleanos enmascarados, como `tributo` con «si» y «no». Los códigos que
  parecen números: `id_apunte`, `ejercicio`, `periodo`, `posicion` y `documento`, que pandas lee como entero si no se
  fuerza el texto. Las fechas de Excel no aplican, porque todas las fechas llegan como texto aaaa-mm-dd.
- 3.4 Valores ausentes: los vacíos de cada columna, los códigos de ausencia (apartado 6), los vacíos por fila y su
  reparto por segmento.
- 3.5 Duplicados: filas idénticas; idénticas sin el número de apunte, el documento ni la posición; casi duplicados por
  clase, centro, mes e importe. Varias facturas de la misma clase en el mismo mes son legítimas (reglas, apartado 5): el
  script las cuenta sin llamarlas error.
- 3.6 Claves y granularidad: las doce claves ya son únicas. Se añade la pareja documento y posición del extracto, que el
  reconocimiento midió sin repeticiones. También la granularidad del presupuesto, donde cada fila son doce hechos.
- 3.7 Categóricas y texto: las categorías raras que listó el diccionario, todas nombradas en la documentación; la más
  rara es `baja` en el origen del extracto, con 2 apuntes. Variantes que colapsan al normalizar. Celdas de texto con
  forma de orden, que se apuntan y no se obedecen.
- 3.8 Numéricas y atípicos: solo en las 52 magnitudes, con el rango intercuartílico y el z robusto. El importe del
  extracto mezcla clases que no se comparan: una factura de mantenimiento ronda los 250.000 € y una amortización mensual
  pasa de 7 millones. Por eso se mide sobre toda la columna, como pide el método, también por clase de coste. El factor
  de carga se mide en los 24 meses; aparte, en los 20 sin parada. Cada magnitud lleva sus colas de diez valores por lado.
- 3.9 Fechas: mínimo y máximo, fechas no válidas, cobertura de los 24 meses, fechas futuras y fechas relacionadas que
  no casan (apartado 7). La convención de día y mes no se discute: el diccionario comprobó que todas siguen aaaa-mm-dd.
- 3.10 Reglas lógicas: las reglas del apartado 7 y las candidatas del apartado 10. Las reglas no tienen una tabla «Lo
  esperable», así que no hay más rangos de negocio que comprobar que los que fijan las propias reglas. Los riesgos para
  un modelo no aplican: el caso no entrena ninguno (ficha, «El problema»).
- 3.11 Cruces entre tablas: las relaciones con su recuento sin pareja en los dos sentidos (apartado 8).

## 4. El rol de cada columna

Los roles salen del diccionario del origen. En las 111 columnas hay 52 magnitudes, 15 claves hacia otra tabla, 13
categóricas, 9 de texto libre, 8 fechas, 7 identificadores, 6 códigos y 1 binaria.

- jerarquia_centros: identificador `nodo`; clave `nodo_padre`; categórica `tipo`; texto libre `nombre`.
- centros_coste: identificador `centro_coste`; clave `nodo_padre`; categórica `centro_beneficio`; fechas `valido_desde`
  y `valido_hasta`; texto libre `nombre` y `responsable`.
- clases_coste: identificador `clase_coste`; categórica `grupo`; binaria `tributo`; texto libre `nombre` e `inductor`.
- proyectos: identificador `proyecto`; categóricas `tipo` y `estado`; fechas `fecha_liberacion` y `fecha_fin`; magnitud
  `presupuesto`; texto libre `nombre`.
- elementos_pep: identificador `elemento_pep`; clave `proyecto`; categórica `receptor`; magnitud `porcentaje`; texto
  libre `nombre`.
- activos_fijos: identificador `activo`; categórica `clase`; fechas `fecha_alta` y `fecha_fin_amortizacion`; magnitudes
  `coste`, `pendiente_1_1_2024` y `fiscal_acumulada_1_1_2024`; texto libre `nombre`.
- amortizacion_fiscal: clave `activo`; código `ejercicio`; magnitudes `contable`, `fiscal_maxima`, `fiscal` y `ajuste`.
- operacion_mensual: fecha `mes`; magnitudes `dias_parada`, `horas_disponibles`, `factor_carga`, `mwh_brutos`,
  `precio_eur_mwh` y `valor_energia`.
- presupuesto_gasto_2025 y presupuesto_gasto_2026: categórica `escenario`; claves `clase_coste` y `centro_coste`; los
  doce meses, de `ene` a `dic`, como magnitudes.
- presupuesto_proyectos: claves `proyecto` y `elemento_pep`; los doce meses como magnitudes.
- extracto: identificador `id_apunte`; claves `clase_coste`, `centro_coste`, `elemento_pep`, `proyecto` y `activo`;
  códigos `ejercicio`, `periodo`, `documento`, `posicion` y `fichero` (este lo añade la lectura); categóricas
  `sociedad`, `area_costes`, `moneda` y `origen`; fecha `fecha_contabilizacion`; magnitud `importe`; texto libre `texto`.

Los controles de atípicos y de escala se aplican solo a las magnitudes. Un código o un identificador con cifras no
entra en ellos.

## 5. Los parámetros

| Parámetro | Valor | De dónde sale |
|---|---|---|
| límite del rango intercuartílico | 1,5 × IQR | valor por defecto; las reglas no fijan otro |
| límite del z robusto | 3,5 | valor por defecto; las reglas no fijan otro |
| segmento mínimo para el reparto de vacíos | 30 filas | valor por defecto |
| concentración de vacíos en un segmento | el doble del porcentaje global | valor por defecto |
| dimensiones del reparto de vacíos | año, mes, centro de coste, clase de coste y tabla | plan de calidad |
| categoría rara | menos del 2,5 % de las filas o menos de cinco apariciones | la de diccionario-datos; las reglas no fijan otra |
| código de ausencia numérico candidato | un valor en un extremo del rango con el 5 % de las filas o más | valor por defecto |
| colas de cada magnitud | diez valores por cada lado | valor por defecto |
| fecha de Excel candidata | número entre 20.000 y 60.000 en una columna de fecha | valor por defecto; no se dará, porque las fechas llegan como texto |
| horizonte de fechas futuras | 31/12/2025 en el real: el extracto y la operación | reglas, apartado 5 (fecha de referencia) |
| columna casi vacía | sin valor | no lo fijan ni el método ni las reglas (apartado 11) |

Las excepciones al horizonte no se señalan como fechas futuras, porque las reglas ya las explican. Son las fechas de los
proyectos y de los activos, que recogen su vida entera: la inversión de 2026 empieza el 01/01/2026 y la revisión de 2025
se amortiza hasta el 30/04/2027. También la validez de los centros hasta el 31/12/9999 y los meses del presupuesto de
2026.

Con el segmento mínimo de 30 filas, el reparto solo puede dar «concentrados» o «repartidos» en el extracto. Las tablas
maestras tienen 39 filas o menos; como sus segmentos no llegan a 30, su veredicto será «no se puede saber».

## 6. Los códigos de ausencia

El único código de ausencia que llega es la celda vacía. Ningún fichero trae comillas ni textos como «NA», «null»,
«desconocido» o «-». Pandas, leyendo sin forzar el texto, convierte en nulo exactamente las mismas celdas que están
vacías. Todos los vacíos tienen una explicación escrita, que el diccionario comprobó en los dos sentidos con 0 filas en
contra:

- `jerarquia_centros.nodo_padre`: 1 vacío, la raíz del árbol, que no tiene padre;
- `activos_fijos.pendiente_1_1_2024` y `fiscal_acumulada_1_1_2024`: 4 vacíos cada una, los activos dados de alta
  después del 1/1/2024;
- `extracto.centro_coste`: 110 vacíos (12,07 %). Están todos en los trabajos de la recarga, la inversión, la liquidación
  y la activación, donde el vacío llega al 100 %; en las demás clases es del 0 %. Por año queda en el 12,3 % y el
  11,9 %. Por mes va del 7,1 % al 35,6 %;
- `extracto.elemento_pep` y `extracto.proyecto`: 829 vacíos cada una (91,0 %). Es el 100 % en todas las clases salvo
  los trabajos de la recarga, la inversión y la liquidación, donde es del 0 %;
- `extracto.activo`: 801 vacíos (87,93 %). Es el 0 % en las dos amortizaciones, la baja y la activación; el 100 % en el
  resto.

Con el reparto por clase de coste, el script dará «concentrados» en `centro_coste`: la liquidación tiene 32 apuntes y
ninguno lleva centro. Esa concentración es la forma del dato que fijan las reglas (apartado 3). Se registra con esa
explicación y no se pregunta.

Dos valores parecen un código y no lo son. La validez de los centros hasta el 31/12/9999 significa «sin fin». El cero de
los días de parada, presente en 20 de los 24 meses, significa que ese mes no hubo parada. El script los señalará como
candidatos por su regla y dirá que la documentación los explica.

## 7. Las reglas que ya deciden, con lo que mirará cada una

Estas reglas se comprueban en los datos; no se aplican ni se preguntan.

- Un vacío no se rellena (reglas, apartado 5): el script cuenta y no imputa.
- Un solo objeto por apunte de gasto (apartado 3): apuntes con centro y elemento a la vez; apuntes de gasto sin ninguno
  de los dos, salvo las 28 activaciones, que no llevan objeto. Un apunte a proyecto no lleva centro; uno a centro no
  lleva elemento. El reconocimiento lo midió con 0 casos.
- Un mes sin producción no tiene devengos variables (apartado 5): las cuatro partidas variables tienen que estar en los
  23 meses con MWh y faltar solo en marzo de 2024, el mes entero en parada. El impuesto sobre el combustible gastado, el
  CSN y la amortización de la instalación y las inversiones, en los 24 meses.
- La tarifa de Enresa cambia el 01/07/2024 (apartado 5): el importe entre los MWh de cada mes da 7,9002 €/MWh hasta
  junio de 2024 y 10,2564 €/MWh desde julio. Son las tarifas de la norma por el coeficiente 0,99 de la central.
- Una parada se fecha de su primer a su último día parado (apartado 5): los días de parada de la operación suman 38 en
  2024 y 42 en 2025. La parada presupuestada de 2025 tiene 35.
- Un apunte cae dentro de las fechas de su proyecto y de la validez de su centro (apartado 5): los 82 apuntes a
  proyectos entre la liberación y el fin de su proyecto; los apuntes a centros entre sus fechas de validez.
- Los activos de alta posterior al 1/1/2024 no tienen pendiente ni fiscal acumulada (apartado 3): vacío solo en esos
  activos.
- La validez hasta el 31/12/9999 es «sin fin» y la raíz no tiene padre (apartados 3 y 5).
- Importes en euros, sin IVA, con el negativo como abono (apartado 6): la moneda de los 911 apuntes; que los 32 importes
  negativos sean liquidaciones.
- Una liquidación deja el proyecto a cero (apartado 5): el saldo de cada elemento a fin de mes. El reconocimiento midió 0
  saldos de 168.
- Los presupuestos llegan con los meses en columnas (R10; datos necesarios, apartado 3): la suma antes y después de
  pasarlos a filas, en el apartado 2.
- La amortización del extracto cuadra con la tabla fiscal (ficha, pregunta 2; reglas R9): la amortización de cada activo
  y año contra la contable de la tabla fiscal. También la máxima fiscal contra el 3 % del coste del activo y cada
  activación contra el coste de su activo.

## 8. Los cruces entre tablas

Las cifras son las del reconocimiento (sección 14), en claves distintas. El script añadirá las filas y los importes que
arrastra cada clave sin pareja.

- Ninguna clave hija queda sin padre en las quince relaciones. Son las del extracto a las clases, los centros, los
  elementos, los proyectos y los activos; de los elementos a los proyectos; de los centros y del propio árbol a sus
  nodos; de la tabla fiscal a los activos; de los presupuestos a las clases, los centros, los proyectos y los elementos.
- En el otro sentido hay padres sin uso, todos con explicación:
  - la inversión de 2026 y su elemento, sin apuntes porque el proyecto está creado (1 y 1);
  - en el árbol, los centros y la raíz no son padre de ningún centro (4) y los centros no son padre de ningún nodo (3);
  - los presupuestos de gasto no usan las cuatro clases de proyecto y de balance, en cada año;
  - el presupuesto de proyectos solo trae los de 2025 y 2026: faltan 3 elementos y 2 proyectos de 2024.
- Dos cruces sin clave declarada se marcan como supuestos: los 24 meses del extracto frente a los de la operación, sin
  pareja en ningún lado; los 13 pares de clase y centro del real de 2025 frente a los del presupuesto, que son los
  mismos.
- INV2024 e INV2025 son a la vez código de proyecto y de activo. El script contará en qué apuntes aparece cada uno como
  activo, para que el cruce con los activos no lo tome por un proyecto.

## 9. Las cuestiones que dejó el reconocimiento

Se revisan con la medida que hará el script. Si quitarlas o corregirlas cambia alguna respuesta lo mide la corrección,
no este paso.

- El factor de carga de marzo de 2024, 0,8823 con 0 horas disponibles. El script lo registra como la contradicción del
  diccionario y comprueba que no mueve ninguna otra cifra: los MWh de ese mes salen 0 por su fórmula, con cualquier
  factor. Qué representa ese valor no se puede saber con los datos.
- El factor de carga de junio de 2025, 0,8000 justo. El script mide su distancia a los otros 19 meses sin parada con el z
  robusto y el rango intercuartílico; el reconocimiento midió 3,6 desviaciones típicas. Sus 576.000 MWh son los de la
  fórmula con ese factor. Si el dato es bueno no se puede saber desde los datos: solo lo dice la planta.
- Los 4 apuntes de mantenimiento en parada que solo se unen a su proyecto por el documento. El script comprueba que cada
  uno comparte documento con una sola liquidación de un elemento de mantenimiento en parada, por el importe contrario.
  Medido para preparar este plan: se cumple en los 4.
- Las 24 activaciones de inversión que usan el código del proyecto como activo: 12 de INV2024 y 12 de INV2025. Los dos
  códigos existen en la tabla de activos, así que el cruce con los activos no falla. El script cuenta además las 12
  amortizaciones de INV2024 en 2025, que usan el mismo código.
- Los 257 apuntes contabilizados en sábado o domingo, el 28 %. Las reglas dicen que cada apunte vale en su fecha, dentro
  de su mes contable (apartado 5). El script los cuenta por día y por origen y comprueba que cada uno cae en el mes de su
  fichero. No es una decisión.
- Las partidas fijas que cargan el redondeo de las dozavas en diciembre. En 2025 son tres: el CSN, con 2 céntimos menos
  que enero; el mantenimiento ordinario, con 4 menos; la amortización, con 4 más. En 2026 son dos, en los tres
  escenarios: el CSN, con 6 céntimos menos; la amortización, con 4 más. El script mide la diferencia de diciembre con los
  otros once meses y deja la suma de los doce al lado.
- El texto vacío frente al nulo, porque el caso lo leerán Python y Power Query. En los ficheros solo hay una forma de
  vacío, la celda sin nada: no hay comillas vacías ni textos de nulo. Python la deja como texto vacío si lee como texto
  y como nulo si lee sin forzar; en las dos lecturas son las mismas celdas. Las reglas (apartado 5) dicen qué significa:
  no consta. El script deja, columna a columna, cuántas celdas vacías hay, para que Power Query compruebe en el paso
  siguiente que cuenta las mismas.

## 10. Las reglas candidatas

Se ven en los datos y ninguna regla las escribe. Solo se señalan: ninguna se ejecutará como comprobación del caso hasta
que la persona responsable la apruebe. Las cifras se midieron para preparar este plan; el script las repetirá.

| Regla candidata | Tabla y columnas | Filas que la incumplirían |
|---|---|---:|
| 1. la validez de un centro empieza antes de acabar | centros_coste: `valido_desde`, `valido_hasta` | 0 |
| 2. un proyecto se libera antes de su fin | proyectos: `fecha_liberacion`, `fecha_fin` | 0 |
| 3. lo pendiente y la fiscal acumulada no pasan del coste | activos_fijos: `pendiente_1_1_2024`, `fiscal_acumulada_1_1_2024`, `coste` | 0 |
| 4. ningún apunte tiene importe cero | extracto: `importe` | 0 |
| 5. solo las liquidaciones tienen importe negativo | extracto: `importe`, `origen` | 0 |
| 6. devengos, amortizaciones, liquidaciones y activaciones van el último día del mes | extracto: `origen`, `fecha_contabilizacion` | 0 de 284 |
| 7. las posiciones de cada documento van seguidas desde 1 | extracto: `documento`, `posicion` | 0 documentos |
| 8. cada apunte de mantenimiento en parada comparte documento con su liquidación, por el importe contrario | extracto: `clase_coste`, `documento`, `importe` | 0 de 4 |
| 9. el factor de carga está entre 0 y 1; el precio es positivo | operacion_mensual: `factor_carga`, `precio_eur_mwh` | 0 |
| 10. los días de parada no pasan de los días del mes | operacion_mensual: `dias_parada`, `mes` | 0 |
| 11. los porcentajes de los elementos de un proyecto suman 100 | elementos_pep: `proyecto`, `porcentaje` | 0 proyectos |
| 12. el presupuesto de un proyecto por meses suma su presupuesto total | presupuesto_proyectos y proyectos | 0 de 3 proyectos |

## 11. Lo que tiene que decidir la persona responsable

Lo que las reglas deciden no está aquí. Quedan tres puntos.

**Decisión 1. El visto bueno a este plan.** Cubre los bloques, los roles, los parámetros y las dos formas de medir los
atípicos del importe y del factor de carga (apartado 3). Sin él no se escribe el script.

**Decisión 2. Qué columna cuenta como casi vacía.** El método cuenta los vacíos por fila dos veces: con todas las
columnas y sin las casi vacías. El umbral no lo fijan ni el método ni las reglas. Con estos datos hay dos lecturas que dan
resultados distintos:

- más de la mitad de las filas vacías: quedan fuera `elemento_pep`, `proyecto` y `activo` del extracto. Cualquier
  umbral entre el 12,1 % y el 87,9 % da este mismo resultado;
- más del 90 % de las filas vacías: quedan fuera `elemento_pep` y `proyecto`, con el 91,0 % cada una; `activo` se queda.

**Decisión 3. Las doce reglas candidatas** del apartado 10, una a una: aprobada o descartada. Una regla aprobada pasa a
las reglas de negocio por la cascada del caso y se comprueba en la ejecución siguiente.

## 12. Límites

- El diccionario mira una tabla cada vez. Los cruces del apartado 8 son lo primero que mira dos tablas a la vez; sus
  cifras son del reconocimiento y el script las rehará.
- El reparto de vacíos solo se puede juzgar en el extracto, porque en las tablas maestras ningún segmento llega a 30
  filas.
- En el diccionario, una categoría rara que la documentación nombra no pasa a decisión de negocio; se lista igual. Con
  tablas de 3 a 39 filas, casi cualquier categoría queda por debajo de cinco apariciones.
- Cómo lee Power Query las celdas vacías no se ha medido aquí. Se comprueba en el paso siguiente con el recuento que
  deje el script.
- Si el factor de carga de junio de 2025 es bueno no se puede saber con los datos.
- Las cifras de este plan son de los datos tal como llegan.

## Lo que se puede decidir ya

- Dar el visto bueno al plan o acotarlo.
- Elegir el umbral de columna casi vacía entre las dos lecturas del apartado 11.
- Aprobar o descartar cada una de las doce reglas candidatas.

Con esas tres respuestas se escribe el script de calidad.
