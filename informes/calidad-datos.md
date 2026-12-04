# Calidad de los datos de la Central Nuclear Meridiana

## Fuente analizada

- Doce tablas de `data/raw/` en 35 ficheros CSV; el extracto son 24 ficheros leídos como una sola tabla, con el nombre de su fichero en la columna `fichero`.
- Fecha de ejecución: 2026-12-04T12:49:42. Fecha de los datos: 2025-12-31.
- Python 3.13.15 y pandas 3.0.6.
- Se partió del diccionario del origen: sí, con las mismas huellas que los ficheros.
- Plan aprobado por la persona responsable del proyecto el 2026-12-01.
- Teoría aplicada: el orden del diagnóstico; nulos; duplicados; valores únicos; estadísticos y escala; atípicos: esquema de decisión; categorías raras; cargar las fechas y comprobar que lo son; lo que no ve el diagnóstico y qué se entrega. Marca el orden del diagnóstico, cómo se leen los vacíos y los atípicos y cómo se comprueban las fechas.
- Cada fichero con su tamaño y su huella SHA-256:
  - `data/raw/activos_fijos.csv`: 7 filas, 8 columnas, 739 bytes, `399765c914f750829e42f6421f870824d5bb2cf4d55d8743bcfbb96a17d7f787`
  - `data/raw/amortizacion_fiscal.csv`: 11 filas, 6 columnas, 619 bytes, `9a19156f1b9ca7e5dc77dfe7e00a0eea340a0cb02190baee5ad559c7e29dac8b`
  - `data/raw/centros_coste.csv`: 3 filas, 7 columnas, 330 bytes, `7282abbd8c8beaed98342a746e6c6bfabecc8673a882e46e27346c6999010c05`
  - `data/raw/clases_coste.csv`: 17 filas, 5 columnas, 948 bytes, `4b5617f115fcc073e4c58ea5199e5e75cb4acf578aadb157c62e01f2f9d48fc3`
  - `data/raw/elementos_pep.csv`: 7 filas, 5 columnas, 482 bytes, `2da03fcb731b69123dec8223d0f545236f07d201f32bd5d108733fdab7c4c347`
  - `data/raw/extracto_202401.csv`: 40 filas, 17 columnas, 4.955 bytes, `40f3bad8e829bad984b5bba9faf080842d729a37e574b0fb285b1733f588212d`
  - `data/raw/extracto_202402.csv`: 33 filas, 17 columnas, 4.119 bytes, `fce48cb62bed2b486537ce3d78a1540dd5923b209c9d28bfaf041c9e3a52abbb`
  - `data/raw/extracto_202403.csv`: 45 filas, 17 columnas, 5.793 bytes, `3822f840c0c0a61570db3d2b81c3ab275ee52aa4f83903afbb1895973269af81`
  - `data/raw/extracto_202404.csv`: 45 filas, 17 columnas, 5.648 bytes, `71ecaf5c42d65acbd913f482f13e330ce837427904733d176eb91820bf47e645`
  - `data/raw/extracto_202405.csv`: 36 filas, 17 columnas, 4.512 bytes, `19161ebdba13cf3af67748e3ad93b61dfc4cdf91b799b2a43446af56a3857026`
  - `data/raw/extracto_202406.csv`: 39 filas, 17 columnas, 4.885 bytes, `565b7dc0516da7e125856fdcb712596c1ebad6d7070e9cf651b2d3160b4b594c`
  - `data/raw/extracto_202407.csv`: 40 filas, 17 columnas, 5.003 bytes, `e39e4351e29f5d14e9b9c61322cf0a12e1fa098a629f7526713d047e7173d69e`
  - `data/raw/extracto_202408.csv`: 32 filas, 17 columnas, 4.033 bytes, `3b048dca503a8ef5cacebabaa032cd9d50d7335e3d6da5167797254be8f3a9e8`
  - `data/raw/extracto_202409.csv`: 34 filas, 17 columnas, 4.274 bytes, `93ee12338011c21d20149983abc6651ea28a89e00d628c992983786123cb3cd2`
  - `data/raw/extracto_202410.csv`: 31 filas, 17 columnas, 3.953 bytes, `1dcacd8564416e22cba42d860a42dc8269318b50dbeb79f9da54c840449428fa`
  - `data/raw/extracto_202411.csv`: 35 filas, 17 columnas, 4.449 bytes, `e16800cb365798c2506f6c7e8c064c4c4cf315efa5c1e523d9b5d1617fd18b48`
  - `data/raw/extracto_202412.csv`: 30 filas, 17 columnas, 3.825 bytes, `9c4c8a7f3326a8de6c841d90a8fc548a0c5f5561a05dfbb835000088ec818a41`
  - `data/raw/extracto_202501.csv`: 34 filas, 17 columnas, 4.292 bytes, `408fa42a8bde2b7d0fea96d470652a9ea78e076876bf6098a6261e5b40a9817d`
  - `data/raw/extracto_202502.csv`: 38 filas, 17 columnas, 4.762 bytes, `87cd3f538746e02171c322531e612de99b6be1838b67a794408b322cd4b78b22`
  - `data/raw/extracto_202503.csv`: 36 filas, 17 columnas, 4.522 bytes, `85ff1c675b8f6985ca1a7653a1a1bfbfd062bc01637ab6d1f7eb7474018e3fb9`
  - `data/raw/extracto_202504.csv`: 38 filas, 17 columnas, 4.776 bytes, `766b4dd5f528065a6bfa88d9977e0296d5178c537dbe4a41f232280f01c06804`
  - `data/raw/extracto_202505.csv`: 38 filas, 17 columnas, 4.772 bytes, `3ee9fdc826ef3a2165f3df2690afbedfdc285cd2c03798a75e904c75ec5717c6`
  - `data/raw/extracto_202506.csv`: 40 filas, 17 columnas, 5.013 bytes, `d2ff0841cb3d0a55b7d2ef33e461ff39024ab1031efa95ca3e583e81147e7fdd`
  - `data/raw/extracto_202507.csv`: 38 filas, 17 columnas, 4.788 bytes, `1017601a7144a99c34fe1ccdb76355ee2e1345b3cacac8973d0b77b1c4853558`
  - `data/raw/extracto_202508.csv`: 35 filas, 17 columnas, 4.407 bytes, `9ef829946bedccfab200e0e55f96adef84211e0dc478f14ea786a7814d77bda5`
  - `data/raw/extracto_202509.csv`: 48 filas, 17 columnas, 6.097 bytes, `280f83d33cc0960312fca3e24f8cb2ed65513fd5b8c71efec310e6d65f28d914`
  - `data/raw/extracto_202510.csv`: 49 filas, 17 columnas, 6.291 bytes, `2c797d272d73112e526b41a5992ec0f45a14e51f7e8a5813ff1af3929796c054`
  - `data/raw/extracto_202511.csv`: 42 filas, 17 columnas, 5.306 bytes, `81081eac72384c4aed46083f55dc9807e3bf314013775310cea30dab259e972e`
  - `data/raw/extracto_202512.csv`: 35 filas, 17 columnas, 4.446 bytes, `bb12a62dbfd6719d3fa79130426853db91b81bfcf82103df08b1d79831ee72a1`
  - `data/raw/jerarquia_centros.csv`: 6 filas, 4 columnas, 235 bytes, `151ad482262b4369e13ab7f84af4667a16adaa943bf471741df2ea94cc1fff17`
  - `data/raw/operacion_mensual.csv`: 24 filas, 7 columnas, 1.347 bytes, `dd1d8002349442def8e29984c8f6eee2012f1ceafdb8149ee9b82a5cdea0ebc9`
  - `data/raw/presupuesto_gasto_2025.csv`: 13 filas, 15 columnas, 1.834 bytes, `8aaec344122a5d73abe74ce97326d381614baa6744d4fa66ba96256344d4b1f0`
  - `data/raw/presupuesto_gasto_2026.csv`: 39 filas, 15 columnas, 5.474 bytes, `2479692899f55c46d26433327c6fb283d8fe9047fb66a32032ad6fd54a014769`
  - `data/raw/presupuesto_proyectos.csv`: 4 filas, 14 columnas, 557 bytes, `08d94a70ae9313fe4bef0457c70175f56a2a699ef1389a6c6154aaa24a75357a`
  - `data/raw/proyectos.csv`: 5 filas, 7 columnas, 451 bytes, `d03f30c9abec4447f9c324c42e07c217cca0ed99abae83d69c66fb2a541fb694`

**Cuadre de la carga.** Todo lo que llegó se leyó: 911 apuntes en 24 ficheros con 980.311.169,17 €, iguales por la lectura con pandas y por la del módulo csv, con las filas y las huellas del manifiesto.
- `presupuesto_gasto_2025`: de 13 a 156 filas al pasar los meses a filas; 455.456.018,10 € antes y 455.456.018,10 € después.
- `presupuesto_gasto_2026`: de 39 a 468 filas al pasar los meses a filas; 1.288.406.676,42 € antes y 1.288.406.676,42 € después.
- `presupuesto_proyectos`: de 4 a 48 filas al pasar los meses a filas; 79.250.000,00 € antes y 79.250.000,00 € después.

## Resumen

Estado **AVISO**, riesgo medio. Las doce tablas se leyeron enteras, con 911 apuntes en el extracto; las ocho comprobaciones básicas, las reglas del caso y las cinco del apartado 5 tienen 0 filas en contra. Quedan 3 problemas con su cifra y 0 pendientes para la persona responsable.

Lo principal:
- extracto.importe: 2 valores marcados por los dos métodos en clase CL07 (apunte 520 de 202503, 3.859.758,75 €; apunte 556 de 202504, 3.850.443,75 €).
- operacion_mensual.factor_carga: marzo de 2024 trae un factor de 0,8823 con 0 horas disponibles.
- operacion_mensual.factor_carga: junio de 2025 trae un factor de 0,8000, con z robusto -5,64 frente a los otros 19 meses sin parada, cuyo mínimo es 0,8852.

## Inspección general

Las doce tablas suman 1.047 filas; las filas, columnas, tipos y roles son los del diccionario del origen, que este diagnóstico no recalcula.
- `jerarquia_centros`: 6 filas y 4 columnas, clave nodo.
- `centros_coste`: 3 filas y 7 columnas, clave centro_coste; fechas: valido_desde de 1988-01-01 a 1988-01-01; valido_hasta de 9999-12-31 a 9999-12-31.
- `clases_coste`: 17 filas y 5 columnas, clave clase_coste.
- `proyectos`: 5 filas y 7 columnas, clave proyecto; fechas: fecha_liberacion de 2024-01-01 a 2026-01-01; fecha_fin de 2024-04-30 a 2026-12-31.
- `elementos_pep`: 7 filas y 5 columnas, clave elemento_pep.
- `activos_fijos`: 7 filas y 8 columnas, clave activo; fechas: fecha_alta de 1988-01-01 a 2025-12-31; fecha_fin_amortizacion de 2024-04-30 a 2029-12-31.
- `amortizacion_fiscal`: 11 filas y 6 columnas, clave activo, ejercicio.
- `operacion_mensual`: 24 filas y 7 columnas, clave mes; fechas: mes de 2024-01-01 a 2025-12-01.
- `presupuesto_gasto_2025`: 13 filas y 15 columnas, clave escenario, clase_coste, centro_coste.
- `presupuesto_gasto_2026`: 39 filas y 15 columnas, clave escenario, clase_coste, centro_coste.
- `presupuesto_proyectos`: 4 filas y 14 columnas, clave proyecto, elemento_pep.
- `extracto`: 911 filas y 17 columnas, clave id_apunte; fechas: fecha_contabilizacion de 2024-01-02 a 2025-12-31.
- Cobertura: el extracto trae 24 meses, de 202401 a 202512, sin meses que falten (0); la operación trae 24.

## Estructura

Ninguna columna llega vacía entera. Las casi vacías, con más de la mitad de sus filas vacías, son 5:
- `activos_fijos.pendiente_1_1_2024`: 4 vacíos, el 57,14 %.
- `activos_fijos.fiscal_acumulada_1_1_2024`: 4 vacíos, el 57,14 %.
- `extracto.elemento_pep`: 829 vacíos, el 91,00 %.
- `extracto.proyecto`: 829 vacíos, el 91,00 %.
- `extracto.activo`: 801 vacíos, el 87,93 %.
Columnas constantes, con un solo valor: `centros_coste.valido_desde` (1988-01-01); `centros_coste.valido_hasta` (9999-12-31); `centros_coste.centro_beneficio` (MERIDIANA); `presupuesto_gasto_2025.escenario` (base); `extracto.sociedad` (MER1); `extracto.area_costes` (MER0); `extracto.moneda` (EUR).
- Forma de la tabla: 3 tablas traen los meses en columnas (presupuesto_gasto_2025, presupuesto_gasto_2026, presupuesto_proyectos). Cada fila son doce hechos.
- El texto del apunte lleva dentro el mes en 909 filas, el 99,78 %. El número de factura aparece en 551, el 60,48 %. Se registra sin separarlo.
- Celdas con estructuras anidadas: 0.
- La columna `fichero` del extracto la añade la lectura.
- Nombres de columna: 110 revisados; con espacios, tildes, mayúsculas o símbolos, o que colisionan al normalizar: 0.

## Tipos y formatos

Se leyeron las 111 columnas como texto y se convirtió cada una al tipo de su rol. Con avisos de la tabla de tipos: 7.
- `clases_coste.tributo` (booleana): booleano enmascarado; sin forzar, pandas la lee como str.
- `amortizacion_fiscal.ejercicio` (codigo): codigo numerico; sin forzar, pandas la lee como int64.
- `extracto.id_apunte` (identificador): codigo numerico; sin forzar, pandas la lee como int64.
- `extracto.ejercicio` (codigo): codigo numerico; sin forzar, pandas la lee como int64.
- `extracto.periodo` (codigo): codigo numerico; sin forzar, pandas la lee como int64.
- `extracto.documento` (codigo): codigo numerico; sin forzar, pandas la lee como int64.
- `extracto.posicion` (codigo): codigo numerico; sin forzar, pandas la lee como int64.
- Columnas con valores que no convierten a su tipo: 0.
- Escala: 52 magnitudes con su recuento de cifras enteras; con un salto de orden de magnitud, 1.
  - `activos_fijos.fiscal_acumulada_1_1_2024`: cifras {'7': 1, '9': 1, '10': 1}, factor 100, uniforme no. los activos van de una revisión de recarga a la instalación entera: en proporción a su coste, la columna va de 0,6700 a 0,8250, sin salto

## Valores ausentes

Los ficheros traen 2.578 celdas vacías. Es la única forma de vacío: ningún fichero trae comillas vacías ni textos de ausencia. Power Query tiene que contar las mismas, columna a columna:
- `jerarquia_centros`: nodo_padre 1 (de 4 columnas).
- `centros_coste`: ninguna (de 7 columnas).
- `clases_coste`: ninguna (de 5 columnas).
- `proyectos`: ninguna (de 7 columnas).
- `elementos_pep`: ninguna (de 5 columnas).
- `activos_fijos`: pendiente_1_1_2024 4, fiscal_acumulada_1_1_2024 4 (de 8 columnas).
- `amortizacion_fiscal`: ninguna (de 6 columnas).
- `operacion_mensual`: ninguna (de 7 columnas).
- `presupuesto_gasto_2025`: ninguna (de 15 columnas).
- `presupuesto_gasto_2026`: ninguna (de 15 columnas).
- `presupuesto_proyectos`: ninguna (de 14 columnas).
- `extracto`: centro_coste 110, elemento_pep 829, proyecto 829, activo 801 (de 17 columnas).

Reparto de los vacíos por segmento:
- `jerarquia_centros.nodo_padre`: 16,67 % vacío, **no se puede saber**.
  - Ningún segmento llega al mínimo de filas.
  - Documentado: vacío en la raíz del árbol, que no tiene padre; vacíos fuera de lo documentado 0.
- `activos_fijos.pendiente_1_1_2024`: 57,14 % vacío, **no se puede saber**.
  - Ningún segmento llega al mínimo de filas.
  - Documentado: vacío si el alta es posterior al 1/1/2024; vacíos fuera de lo documentado 0.
- `activos_fijos.fiscal_acumulada_1_1_2024`: 57,14 % vacío, **no se puede saber**.
  - Ningún segmento llega al mínimo de filas.
  - Documentado: vacío si el alta es posterior al 1/1/2024; vacíos fuera de lo documentado 0.
- `extracto.centro_coste`: 12,07 % vacío, **concentrados** (por año del 11,89 % al 12,27 %; por mes del 7,14 % al 35,56 %; por clase de coste del 0,00 % al 100,00 %).
  - Concentran: mes 202403 35,56 % de 45 filas; mes 202509 25,00 % de 48 filas; mes 202510 28,57 % de 49 filas; clase de coste CL20 100,00 % de 32 filas.
  - Forma del dato que fijan las reglas (§3): los apuntes a proyectos y las activaciones no llevan centro. Fuera de las clases de proyecto y de balance hay 0 vacíos, así que la concentración por mes viene de los meses con más apuntes de esas clases.
  - Documentado: vacío si el apunte va a un elemento PEP o es una activación (balance); vacíos fuera de lo documentado 0.
- `extracto.elemento_pep`: 91,00 % vacío, **repartidos** (por año del 90,91 % al 91,08 %; por mes del 68,89 % al 95,24 %; por centro de coste del 25,45 % al 100,00 %; por clase de coste del 0,00 % al 100,00 %).
  - Con más de la mitad de las filas vacías, el doble del porcentaje global pasa del 100 %: ningún segmento puede concentrar por esta regla; el reparto se lee en los segmentos.
  - Documentado: vacío si el apunte va a un centro o es una activación (balance); vacíos fuera de lo documentado 0.
- `extracto.proyecto`: 91,00 % vacío, **repartidos** (por año del 90,91 % al 91,08 %; por mes del 68,89 % al 95,24 %; por centro de coste del 25,45 % al 100,00 %; por clase de coste del 0,00 % al 100,00 %).
  - Con más de la mitad de las filas vacías, el doble del porcentaje global pasa del 100 %: ningún segmento puede concentrar por esta regla; el reparto se lee en los segmentos.
  - Documentado: vacío si el apunte no lleva elemento PEP: es el proyecto de su elemento; vacíos fuera de lo documentado 0.
- `extracto.activo`: 87,93 % vacío, **repartidos** (por año del 87,05 % al 88,86 %; por mes del 85,29 % al 91,11 %; por centro de coste del 74,55 % al 100,00 %; por clase de coste del 0,00 % al 100,00 %).
  - Con más de la mitad de las filas vacías, el doble del porcentaje global pasa del 100 %: ningún segmento puede concentrar por esta regla; el reparto se lee en los segmentos.
  - Documentado: lleno solo en amortización, baja y activación; vacíos fuera de lo documentado 0.

Códigos de ausencia candidatos: 80 valores numéricos en un extremo del rango con el 5 % de las filas o más. De ellos, 38 son ceros que el diccionario del origen explica; con forma de código y sin explicación, 0. El resto son extremos ordinarios de tablas pequeñas, donde una sola fila ya pasa del 5 %.
- `centros_coste.valido_hasta` = 9999-12-31: 3 filas; «sin fin» (reglas de negocio §5).

Vacíos por fila en las tablas con columnas casi vacías, contando todas las columnas y sin ellas:
- `activos_fijos`, con todas: 3 filas con 0 celdas vacías; 4 filas con 2 celdas vacías.
- `activos_fijos`, sin pendiente_1_1_2024, fiscal_acumulada_1_1_2024: 7 filas con 0 celdas vacías.
- `extracto`, con todas: 164 filas con 2 celdas vacías; 747 filas con 3 celdas vacías.
- `extracto`, sin elemento_pep, proyecto, activo: 801 filas con 0 celdas vacías; 110 filas con 1 celda vacía.
- En las otras 10 tablas no hay columnas casi vacías; su recuento por fila está en el JSON.

## Duplicados

- `jerarquia_centros`: exactos 0; sin identificadores 0; por clave 0; lógicos 0.
- `centros_coste`: exactos 0; sin identificadores 0; por clave 0; lógicos 0.
- `clases_coste`: exactos 0; sin identificadores 0; por clave 0; lógicos 0.
- `proyectos`: exactos 0; sin identificadores 0; por clave 0; lógicos 0.
- `elementos_pep`: exactos 0; sin identificadores 0; por clave 0; lógicos 0.
- `activos_fijos`: exactos 0; sin identificadores 0; por clave 0; lógicos 0.
- `amortizacion_fiscal`: exactos 0; sin identificadores no aplica, no tiene identificador; por clave 0; lógicos 0.
- `operacion_mensual`: exactos 0; sin identificadores no aplica, no tiene identificador; por clave 0; lógicos 0.
- `presupuesto_gasto_2025`: exactos 0; sin identificadores no aplica, no tiene identificador; por clave 0; lógicos 0.
- `presupuesto_gasto_2026`: exactos 0; sin identificadores no aplica, no tiene identificador; por clave 0; lógicos 0.
- `presupuesto_proyectos`: exactos 0; sin identificadores no aplica, no tiene identificador; por clave 0; lógicos 0.
- `extracto`: exactos 0; sin identificadores 0; por clave 0; lógicos 0. Casi duplicados con la misma clase, centro, mes e importe: 34 filas en 11 grupos, por origen factura 26, liquidacion 8. En 11 de esos grupos cambia el elemento de proyecto: son cargos iguales a dos elementos distintos. Varias facturas de la misma clase en el mismo mes son legítimas.

## Claves y granularidad

La clave que declara la organización es única en 12 de las 12 tablas.
- En el extracto, la pareja de documento y posición es única: sí. Una fila es un apunte.
- En los tres presupuestos cada fila son doce hechos, un mes por columna; el cuadre de la carga los pasó a filas en memoria.

## Categóricas y texto

Categorías raras, tomadas del diccionario del origen: 16, todas nombradas en la documentación. En tablas de 3 a 39 filas casi cualquier categoría queda por debajo de cinco apariciones.
- `jerarquia_centros.tipo` raiz (1); `jerarquia_centros.tipo` nodo (2); `jerarquia_centros.tipo` centro (3); `clases_coste.grupo` balance (1); `clases_coste.grupo` escalonado (3); `clases_coste.grupo` proyecto (3); `clases_coste.grupo` variable (4); `proyectos.tipo` recarga (2); `proyectos.tipo` inversion (3); `proyectos.estado` creado (1); `proyectos.estado` cerrado (4); `elementos_pep.receptor` MANT (2); `activos_fijos.clase` instalacion (1); `activos_fijos.clase` inversion (3); `activos_fijos.clase` revision (3); `extracto.origen` baja (2).
- Valores que colapsan al normalizar: 0. Con espacios por fuera: 0. Celdas de texto con forma de orden: 0.

## Numéricas y outliers

Atípicos de las 52 magnitudes, por rango intercuartílico (1,5) y por z robusto (3,5). Solo detectan: un atípico no es un error.
- `activos_fijos.coste` (toda la columna, 7 valores): rango intercuartílico 1, z robusto 2, los dos 1. Explicación: los valores marcados son de la instalación entera, una clase de activo distinta de las inversiones y las revisiones (reglas de negocio §3).
- `activos_fijos.fiscal_acumulada_1_1_2024` (toda la columna, 3 valores): rango intercuartílico 0, z robusto 1, los dos 0.
- `amortizacion_fiscal.contable` (toda la columna, 11 valores): rango intercuartílico 2, z robusto 2, los dos 2. Explicación: los valores marcados son de la instalación entera, una clase de activo distinta de las inversiones y las revisiones (reglas de negocio §3).
- `amortizacion_fiscal.fiscal_maxima` (toda la columna, 11 valores): rango intercuartílico 2, z robusto 4, los dos 2. Explicación: los valores marcados son de la instalación entera, una clase de activo distinta de las inversiones y las revisiones (reglas de negocio §3).
- `amortizacion_fiscal.fiscal` (toda la columna, 11 valores): rango intercuartílico 2, z robusto 4, los dos 2. Explicación: los valores marcados son de la instalación entera, una clase de activo distinta de las inversiones y las revisiones (reglas de negocio §3).
- `amortizacion_fiscal.ajuste` (toda la columna, 11 valores): rango intercuartílico 0, z robusto 2, los dos 0.
- `operacion_mensual.dias_parada` (toda la columna, 24 valores): rango intercuartílico 4, z robusto sin dato, los dos 0. Desviación absoluta mediana cero: el z robusto no se puede calcular.
- `operacion_mensual.horas_disponibles` (toda la columna, 24 valores): rango intercuartílico 4, z robusto 4, los dos 4. Explicación: los valores marcados son de meses con parada o de junio de 2025 (cuestión del factor de carga): la operación sigue a las horas disponibles y al factor del mes.
- `operacion_mensual.factor_carga` (toda la columna, 24 valores): rango intercuartílico 1, z robusto 1, los dos 1. Explicación: los valores marcados son de meses con parada o de junio de 2025 (cuestión del factor de carga): la operación sigue a las horas disponibles y al factor del mes.
- `operacion_mensual.mwh_brutos` (toda la columna, 24 valores): rango intercuartílico 4, z robusto 4, los dos 4. Explicación: los valores marcados son de meses con parada o de junio de 2025 (cuestión del factor de carga): la operación sigue a las horas disponibles y al factor del mes.
- `operacion_mensual.valor_energia` (toda la columna, 24 valores): rango intercuartílico 3, z robusto 3, los dos 3. Explicación: los valores marcados son de meses con parada o de junio de 2025 (cuestión del factor de carga): la operación sigue a las horas disponibles y al factor del mes.
- `presupuesto_gasto_2025.sep` (toda la columna, 13 valores): rango intercuartílico 1, z robusto 0, los dos 0.
- `presupuesto_gasto_2025.oct` (toda la columna, 13 valores): rango intercuartílico 1, z robusto 0, los dos 0.
- `extracto.importe` (toda la columna, 911 valores): rango intercuartílico 78, z robusto 297, los dos 78. Explicación: la columna mezcla clases que no se comparan (plan §3); se mide también clase a clase.
- `extracto.importe` (clase CL01, 23 valores): rango intercuartílico 1, z robusto 3, los dos 1. Explicación: los meses marcados son meses con parada o junio de 2025: las partidas variables siguen a los MWh del mes (reglas de negocio §4).
- `extracto.importe` (clase CL02, 23 valores): rango intercuartílico 4, z robusto 3, los dos 3. Explicación: los meses marcados son meses con parada o junio de 2025: las partidas variables siguen a los MWh del mes (reglas de negocio §4).
- `extracto.importe` (clase CL03, 23 valores): rango intercuartílico 3, z robusto 3, los dos 3. Explicación: los meses marcados son meses con parada o junio de 2025: las partidas variables siguen a los MWh del mes (reglas de negocio §4).
- `extracto.importe` (clase CL04, 23 valores): rango intercuartílico 4, z robusto 3, los dos 3. Explicación: los meses marcados son meses con parada o junio de 2025: las partidas variables siguen a los MWh del mes (reglas de negocio §4).
- `extracto.importe` (clase CL07, 24 valores): rango intercuartílico 3, z robusto 2, los dos 2. Ninguna regla del caso lo explica: va a problemas.
- `extracto.importe` (clase CL08, 273 valores): rango intercuartílico 3, z robusto 0, los dos 0.
- `extracto.importe` (clase CL09, 278 valores): rango intercuartílico 1, z robusto 0, los dos 0.
- `extracto.importe` (clase CL10, 26 valores): rango intercuartílico 6, z robusto 6, los dos 6. Explicación: cada certificación de la recarga cubre los días de su texto; el importe por día es fijo en cada proyecto: REC2024 280000.0 €, REC2025 282500.0 €.
- `extracto.importe` (clase CL13, 20 valores): rango intercuartílico 4, z robusto sin dato, los dos 0. Desviación absoluta mediana cero: el z robusto no se puede calcular.
- `extracto.importe` (clase CL20, 32 valores): rango intercuartílico 8, z robusto sin dato, los dos 0. Desviación absoluta mediana cero: el z robusto no se puede calcular.
- `extracto.importe` (clase CL30, 28 valores): rango intercuartílico 4, z robusto sin dato, los dos 0. Desviación absoluta mediana cero: el z robusto no se puede calcular.
- `operacion_mensual.factor_carga` (meses sin parada, 20 valores): rango intercuartílico 1, z robusto 1, los dos 1. Explicación: los valores marcados son de meses con parada o de junio de 2025 (cuestión del factor de carga): la operación sigue a las horas disponibles y al factor del mes.
- Sin ningún valor marcado en toda la columna: 38 magnitudes.
- Colas: cada magnitud tiene en el JSON sus diez valores más bajos y más altos con su recuento y su mayor salto (52).

## Fechas

Todas las fechas llegan como texto aaaa-mm-dd y se convierten con ese formato.
- `centros_coste.valido_desde`: de 1988-01-01 a 1988-01-01; no válidas 0; posteriores al 2025-12-31 0; ningún valor tiene el día mayor que 12, así que la convención la fija la documentación de los datos.
- `centros_coste.valido_hasta`: de 9999-12-31 a 9999-12-31; no válidas 0; posteriores al 2025-12-31 3 (31/12/9999 es «sin fin» (reglas de negocio §5)); la convención se demuestra con días mayores que 12.
- `proyectos.fecha_liberacion`: de 2024-01-01 a 2026-01-01; no válidas 0; posteriores al 2025-12-31 1 (los proyectos recogen su vida entera: la inversión de 2026 empieza el 01/01/2026 (reglas de negocio §3)); ningún valor tiene el día mayor que 12, así que la convención la fija la documentación de los datos.
- `proyectos.fecha_fin`: de 2024-04-30 a 2026-12-31; no válidas 0; posteriores al 2025-12-31 1 (los proyectos recogen su vida entera (reglas de negocio §3)); la convención se demuestra con días mayores que 12.
- `activos_fijos.fecha_alta`: de 1988-01-01 a 2025-12-31; no válidas 0; posteriores al 2025-12-31 0; la convención se demuestra con días mayores que 12.
- `activos_fijos.fecha_fin_amortizacion`: de 2024-04-30 a 2029-12-31; no válidas 0; posteriores al 2025-12-31 5 (el plan de amortización llega hasta la fecha de cierre o la recarga siguiente (reglas de negocio §3 y R9)); la convención se demuestra con días mayores que 12.
- `operacion_mensual.mes`: de 2024-01-01 a 2025-12-01; no válidas 0; posteriores al 2025-12-31 0; ningún valor tiene el día mayor que 12, así que la convención la fija la documentación de los datos.
- `extracto.fecha_contabilizacion`: de 2024-01-02 a 2025-12-31; no válidas 0; posteriores al 2025-12-31 0; la convención se demuestra con días mayores que 12.

## Reglas lógicas e integridad

Las 8 comprobaciones básicas de que un dato es posible tienen 0 filas en contra. Si una tuviera alguna, el diagnóstico pararía con error: un dato imposible no se diagnostica.
- CB-01, la validez de un centro empieza antes de acabar (`centros_coste`: valido_desde, valido_hasta): 0 en contra de 3.
- CB-02, un proyecto se libera antes de su fecha de fin (`proyectos`: fecha_liberacion, fecha_fin): 0 en contra de 5.
- CB-03, lo pendiente de amortizar y la amortización fiscal acumulada de un activo no pasan de su coste (`activos_fijos`: pendiente_1_1_2024, fiscal_acumulada_1_1_2024, coste): 0 en contra de 7.
- CB-04, el factor de carga está entre 0 y 1; el precio de la energía es positivo (`operacion_mensual`: factor_carga, precio_eur_mwh): 0 en contra de 24.
- CB-05, los días de parada de un mes no pasan de los días de ese mes (`operacion_mensual`: dias_parada, mes): 0 en contra de 24.
- CB-06, los porcentajes de los elementos de un proyecto suman 100 (`elementos_pep`: proyecto, porcentaje): 0 en contra de 5.
- CB-07, el presupuesto de un proyecto repartido por meses suma su presupuesto total (`presupuesto_proyectos`: proyecto, ene a dic, proyectos.presupuesto): 0 en contra de 3.
- CB-08, un activo termina de amortizarse después de su fecha de alta (`activos_fijos`: fecha_alta, fecha_fin_amortizacion): 0 en contra de 7.

Las reglas de negocio que se miden en los datos son 28; las filas en contra suman 0.
- RN-01, cada apunte de gasto va a un solo objeto: un centro o un elemento de proyecto, nunca a los dos ni a ninguno (reglas de negocio §3): 0 en contra de 911. Con los dos 0; sin ninguno 28, de ellos activaciones 28. Por año: 2024 0, 2025 0.
- RN-02, una activación no lleva objeto de coste (reglas de negocio §3): 0 en contra de 28. Por año: 2024 0, 2025 0.
- RN-03, los nodos del árbol solo agrupan: no reciben apuntes (reglas de negocio §3): 0 en contra de 801. Por año: 2024 0, 2025 0.
- RN-04, un proyecto creado no admite apuntes (reglas de negocio §3): 0 en contra de 82. Proyectos creados: INV2026. Por año: 2024 0, 2025 0.
- RN-05, un apunte a un proyecto cae entre su fecha de liberación y su fecha de fin (reglas de negocio §5): 0 en contra de 82. Por año: 2024 0, 2025 0.
- RN-06, un apunte a un centro cae dentro de la validez del centro (reglas de negocio §5): 0 en contra de 801. Por año: 2024 0, 2025 0.
- RN-07, un mes sin producción no tiene devengos de Enresa, ecotasa, impuesto del 7 % ni combustible; un mes con producción los tiene (reglas de negocio §5 y R8): 0 en contra de 96. Meses con cada partida variable: CL01 23, CL02 23, CL03 23, CL04 23; meses sin ellas: 202403. Por año: 2024 0, 2025 0.
- RN-08, el impuesto sobre el combustible gastado, la dozava del CSN y la amortización están todos los meses (reglas de negocio §5 y R8): 0 en contra de 72. CL05 en 24 meses, CL06 en 24 meses, CL12 en 24 meses. Por año: 2024 0, 2025 0.
- RN-09, la tarifa de Enresa cambia el 01/07/2024: 7,98 y 10,36 €/MWh por el coeficiente 0,99 (reglas de negocio §5): 0 en contra de 23. Hasta junio de 2024: 7,9002 €/MWh; desde julio de 2024: 10,2564 €/MWh. Por año: 2024 0, 2025 0.
- RN-10, una parada se fecha de su primer a su último día parado: del 01/03/2024 al 07/04/2024 y del 15/09/2025 al 26/10/2025 (reglas de negocio §5): 0 en contra de 24. Días de parada por año: 2024 38, 2025 42. Por año: 2024 0, 2025 0.
- RN-11, la parada de 2025 se presupuestó del 15/09 al 19/10/2025 (35 días): se lee en el presupuesto de Enresa (reglas de negocio §5 y R3): 0 en contra de 12. Días de parada que da el presupuesto de Enresa de 2025: 35. Por año: 2025 0.
- RN-12, los importes van en euros (reglas de negocio §6): 0 en contra de 911. Por año: 2024 0, 2025 0.
- RN-13, una liquidación deja el proyecto a cero: saldo de cada elemento al cierre de cada mes con movimiento (reglas de negocio §5): 0 en contra de 32. 32 combinaciones de elemento y mes. Por año: 2024 0, 2025 0.
- RN-14, cierre del mes 1: está el extracto de cada mes (reglas R8): 0 en contra de 24. Por año: 2024 0, 2025 0.
- RN-17, cierre del mes 4: cada recarga terminada se liquida entera, la mitad a gasto y la mitad a activo en curso (reglas R8 y §3): 0 en contra de 2. REC2024: liquidado 21.280.000,00 €, a mantenimiento el 50,00 %, saldo final 0,00 €; REC2025: liquidado 23.730.000,00 €, a mantenimiento el 50,00 %, saldo final 0,00 €. Por año: 2024 0, 2025 0.
- RN-18, cierre del mes 5: la revisión anterior se da de baja el mes de la recarga siguiente (reglas R8 y §5): 0 en contra de 2. REV2022 en 202403; REV2024 en 202509. Por año: 2024 0, 2025 0.
- RN-19, cierre del mes 6: cada proyecto de inversión terminado ha pasado a activo (reglas R8): 0 en contra de 2. INV2024, INV2025. Por año: 2024 0, 2025 0.
- RN-20, la amortización del extracto (CL12 y CL13) de cada activo y año es la contable de la tabla fiscal (reglas R9; ficha, pregunta 2): 0 en contra de 11. 11 pares de los años cerrados; del extracto sin fila fiscal 0. Por año: 2024 0, 2025 0.
- RN-21, la amortización fiscal máxima es el 3 % del coste del activo (reglas R9; diccionario de la organización): 0 en contra de 11. Por año: 2024 0, 2025 0.
- RN-22, las activaciones de cada activo suman su coste (reglas R9 y §3): 0 en contra de 4. INV2024, INV2025, REV2024, REV2025. Por año: 2024 0, 2025 0.
- RN-23, la amortización nunca sale negativa (reglas R9): 0 en contra de 80. Por año: 2024 0, 2025 0.
- RN-V-jerarquia_centros.nodo_padre, vacío en la raíz del árbol, que no tiene padre (declarado; reglas de negocio §3; comprobado en el diccionario del origen): 0 en contra de 6.
- RN-V-activos_fijos.pendiente_1_1_2024, vacío si el alta es posterior al 1/1/2024 (declarado; reglas de negocio §3; comprobado en el diccionario del origen): 0 en contra de 7.
- RN-V-activos_fijos.fiscal_acumulada_1_1_2024, vacío si el alta es posterior al 1/1/2024 (declarado; reglas de negocio §3; comprobado en el diccionario del origen): 0 en contra de 7.
- RN-V-extracto.centro_coste, vacío si el apunte va a un elemento PEP o es una activación (balance) (declarado; reglas de negocio §3; comprobado en el diccionario del origen): 0 en contra de 911.
- RN-V-extracto.elemento_pep, vacío si el apunte va a un centro o es una activación (balance) (declarado; reglas de negocio §3; comprobado en el diccionario del origen): 0 en contra de 911.
- RN-V-extracto.proyecto, vacío si el apunte no lleva elemento PEP: es el proyecto de su elemento (declarado; comprobado en el diccionario del origen): 0 en contra de 911.
- RN-V-extracto.activo, lleno solo en amortización, baja y activación (declarado; comprobado en el diccionario del origen): 0 en contra de 911.
- RN-15, cierre del mes 2: están los devengos del mes: se comprueba en RN-07 y RN-08.
- RN-16, cierre del mes 3: ningún apunte de gasto va sin objeto: se comprueba en RN-01.
- RN-R10, los presupuestos llegan con los meses en columnas: misma suma antes y después de pasarlos a filas: se comprueba en cuadre de la carga.

Afirmaciones del diccionario de la organización: 12, rehechas fila a fila. El total coincide con el del diccionario del origen en 12.
- `amortizacion_fiscal.ajuste`, contable − fiscal: 0 en contra (por año 2024 0, 2025 0).
- `amortizacion_fiscal.fiscal`, la menor de la contable y la máxima: 0 en contra (por año 2024 0, 2025 0).
- `amortizacion_fiscal.fiscal`, sin pasar de la contable acumulada: 0 en contra (por año 2024 0, 2025 0).
- `operacion_mensual.horas_disponibles`, horas del mes (días × 24) menos 24 por día de parada: 0 en contra (por año 2024 0, 2025 0).
- `operacion_mensual.mwh_brutos`, MWh brutos = 1.000 × horas disponibles × factor, a la baja al kWh: 0 en contra (por año 2024 0, 2025 0).
- `operacion_mensual.valor_energia`, MWh brutos × precio, al céntimo: 0 en contra (por año 2024 0, 2025 0).
- `operacion_mensual.factor_carga`, producción sobre la potencia en las horas disponibles: sin horas disponibles no hay factor: 1 en contra (por año 2024 1, 2025 0).
- `extracto.periodo`, mes contable, de 1 a 12: 0 en contra (por año 2024 0, 2025 0).
- `extracto.ejercicio, periodo`, año y mes contable: los de la fecha de contabilización: 0 en contra (por año 2024 0, 2025 0).
- `extracto.fecha_contabilizacion`, extracto de SAP de un mes: cada fichero trae su mes: 0 en contra (por año 2024 0, 2025 0).
- `extracto.id_apunte`, número del apunte, secuencial en los 24 ficheros: 0 en contra (por año 2024 0, 2025 0).
- `extracto.fichero`, entre 30 y 49 filas por mes: 0 en contra (por año 2024 0, 2025 0).

Las cuestiones que dejó el reconocimiento, con la medida del script:
- Factor de carga de marzo de 2024 con 0 horas disponibles: factor 0,8823 con 0 horas; MWh 0,000. Con factor 1 saldrían 0,000. El mes trae 0 partidas variables. No mueve ninguna cifra: con 0 horas los MWh son 0 con cualquier factor; qué representa el valor no se puede saber con los datos.
- Factor de carga de junio de 2025, 0,8000 justo: factor 0,8000 frente a una mediana de 0,9113 en los otros 19 meses sin parada, cuyo mínimo es 0,8852. Z robusto -5,64; a -7,15 desviaciones típicas de la media. Fuera del rango intercuartílico: sí. Sus 576.000,000 MWh son los de la fórmula (576.000,000). Si el dato es bueno solo lo puede decir la planta: no se puede saber con los datos.
- Apuntes de mantenimiento en parada unidos a su proyecto solo por el documento: 4 apuntes, con proyecto o elemento 0; se comprueba en RA-05.
- INV2024 e INV2025 son a la vez código de proyecto y de activo: INV2024 en CL12 de 2025: 12 apuntes, 6.000.000,00 €; INV2024 en CL30 de 2024: 12 apuntes, 30.000.000,00 €; INV2025 en CL30 de 2025: 12 apuntes, 30.000.000,00 €.
- Apuntes contabilizados en sábado o domingo: 257 apuntes, el 28,21 %: 116 en sábado y 141 en domingo. Por origen: factura 178, devengo 38, amortizacion 23, liquidacion 10, activacion 8. Fuera del mes de su fichero: 0.
- Partidas fijas que cargan el redondeo de las dozavas en diciembre: 2025 base CL06 ESTR: diciembre -0,02 € sobre el mes, 5.247.211,78 € en el año; 2025 base CL08 MANT: diciembre -0,04 € sobre el mes, 35.000.000,00 € en el año; 2025 base CL12 ESTR: diciembre +0,04 € sobre el mes, 92.500.000,00 € en el año; 2026 base CL06 ESTR: diciembre -0,06 € sobre el mes, 5.299.683,90 € en el año; 2026 base CL12 ESTR: diciembre +0,04 € sobre el mes, 100.000.000,00 € en el año; 2026 prorroga CL06 ESTR: diciembre -0,06 € sobre el mes, 5.299.683,90 € en el año; 2026 prorroga CL12 ESTR: diciembre +0,04 € sobre el mes, 44.444.444,44 € en el año; 2026 prorroga_sin_ivpee CL06 ESTR: diciembre -0,06 € sobre el mes, 5.299.683,90 € en el año; 2026 prorroga_sin_ivpee CL12 ESTR: diciembre +0,04 € sobre el mes, 44.444.444,44 € en el año.
- Texto vacío frente a nulo: una sola forma de vacío, la celda sin nada: se comprueba en celdas_vacias y codigos_de_ausencia.

No hay riesgos para un modelo que señalar: el caso no entrena ninguno.

## Cruces entre tablas

Se revisaron 20 relaciones. Claves hijas sin padre: 0. Relaciones con padres sin uso que ningún documento explica: 0.
- `extracto` a `clases_coste` (N:1): sin pareja a la izquierda 0 claves (0 filas, 0,00 €); sin pareja a la derecha 0; clave única en el maestro: sí.
- `extracto` a `centros_coste` (N:1): sin pareja a la izquierda 0 claves (0 filas, 0,00 €); sin pareja a la derecha 0; clave única en el maestro: sí.
- `extracto` a `elementos_pep` (N:1): sin pareja a la izquierda 0 claves (0 filas, 0,00 €); sin pareja a la derecha 1 (INV2026-01); clave única en el maestro: sí.
  - La inversión de 2026 está creada y no admite apuntes (reglas de negocio §3).
- `extracto` a `proyectos` (N:1): sin pareja a la izquierda 0 claves (0 filas, 0,00 €); sin pareja a la derecha 1 (INV2026), 30.000.000,00 €; clave única en el maestro: sí.
  - La inversión de 2026 está creada y no admite apuntes (reglas de negocio §3).
- `extracto` a `activos_fijos` (N:1): sin pareja a la izquierda 0 claves (0 filas, 0,00 €); sin pareja a la derecha 0; clave única en el maestro: sí.
- `elementos_pep` a `proyectos` (N:1): sin pareja a la izquierda 0 claves (0 filas); sin pareja a la derecha 0; clave única en el maestro: sí.
- `centros_coste` a `jerarquia_centros` (N:1): sin pareja a la izquierda 0 claves (0 filas); sin pareja a la derecha 4 (ESTR, MANT, MERIDIANA, OPER); clave única en el maestro: sí.
  - El árbol tiene raíz, nodos y centros: no todos son padre de algo (reglas de negocio §3).
- `jerarquia_centros` a `jerarquia_centros` (N:1): sin pareja a la izquierda 0 claves (0 filas); sin pareja a la derecha 3 (ESTR, MANT, OPER); clave única en el maestro: sí.
  - El árbol tiene raíz, nodos y centros: no todos son padre de algo (reglas de negocio §3).
- `amortizacion_fiscal` a `activos_fijos` (N:1): sin pareja a la izquierda 0 claves (0 filas, 0,00 €); sin pareja a la derecha 0; clave única en el maestro: sí.
- `presupuesto_gasto_2025` a `clases_coste` (N:1): sin pareja a la izquierda 0 claves (0 filas, 0,00 €); sin pareja a la derecha 4 (CL10, CL15, CL20, CL30); clave única en el maestro: sí.
  - Las clases de proyecto y de balance no tienen presupuesto de gasto porque no son gasto (reglas de negocio §4 y §5).
- `presupuesto_gasto_2025` a `centros_coste` (N:1): sin pareja a la izquierda 0 claves (0 filas, 0,00 €); sin pareja a la derecha 0; clave única en el maestro: sí.
- `presupuesto_gasto_2026` a `clases_coste` (N:1): sin pareja a la izquierda 0 claves (0 filas, 0,00 €); sin pareja a la derecha 4 (CL10, CL15, CL20, CL30); clave única en el maestro: sí.
  - Las clases de proyecto y de balance no tienen presupuesto de gasto porque no son gasto (reglas de negocio §4 y §5).
- `presupuesto_gasto_2026` a `centros_coste` (N:1): sin pareja a la izquierda 0 claves (0 filas, 0,00 €); sin pareja a la derecha 0; clave única en el maestro: sí.
- `presupuesto_proyectos` a `proyectos` (N:1): sin pareja a la izquierda 0 claves (0 filas, 0,00 €); sin pareja a la derecha 2 (INV2024, REC2024), 50.900.000,00 €; clave única en el maestro: sí.
  - El presupuesto de proyectos solo trae los de 2025 y 2026; faltan los de 2024 (diccionario de la organización).
- `presupuesto_proyectos` a `elementos_pep` (N:1): sin pareja a la izquierda 0 claves (0 filas, 0,00 €); sin pareja a la derecha 3 (INV2024-01, REC2024-MANT, REC2024-REV); clave única en el maestro: sí.
  - El presupuesto de proyectos solo trae los de 2025 y 2026; faltan los de 2024 (diccionario de la organización).
- `extracto` a `elementos_pep` (N:1): sin pareja a la izquierda 0 claves (0 filas, 0,00 €); sin pareja a la derecha 1 (INV2026-01|INV2026); clave única en el maestro: sí.
  - La inversión de 2026 está creada y no admite apuntes (reglas de negocio §3).
- `presupuesto_proyectos` a `elementos_pep` (N:1): sin pareja a la izquierda 0 claves (0 filas, 0,00 €); sin pareja a la derecha 3 (INV2024-01|INV2024, REC2024-MANT|REC2024, REC2024-REV|REC2024); clave única en el maestro: sí.
  - El presupuesto de proyectos solo trae los de 2025 y 2026; faltan los de 2024 (diccionario de la organización).
- `centros_coste` a `jerarquia_centros` (1:1): sin pareja a la izquierda 0 claves (0 filas); sin pareja a la derecha 0; clave única en el maestro: sí.
- `extracto` a `operacion_mensual` (N:1, supuesta): sin pareja a la izquierda 0 claves (0 filas); sin pareja a la derecha 0; clave única en el maestro: sí.
- `extracto 2025 a centros` a `presupuesto_gasto_2025` (N:1, supuesta): sin pareja a la izquierda 0 claves (0 filas, 0,00 €); sin pareja a la derecha 0; clave única en el maestro: sí.
- INV2024 e INV2025 como activo: INV2024 en CL12 de 2025, 12 apuntes; INV2024 en CL30 de 2024, 12 apuntes; INV2025 en CL30 de 2025, 12 apuntes.

## Reglas candidatas para aprobar

De las doce reglas candidatas del plan, cinco son reglas de negocio de esta central y su SAP: están aprobadas en las reglas de negocio 1.4, apartado 5, «Lo que cumplen siempre los datos que llegan». Se comprueban aquí como reglas del caso. Las filas en contra suman 0. Las otras siete, con la que el script vio después, son comprobaciones básicas de que un dato es posible: no se aprueban y están en «Reglas lógicas e integridad».
- RA-01, ningún apunte tiene importe cero (`extracto`: importe): 0 en contra de 911. Por año: 2024 0, 2025 0.
- RA-02, solo las liquidaciones tienen importe negativo (`extracto`: importe, origen): 0 en contra de 911. Por año: 2024 0, 2025 0.
- RA-03, los devengos, las amortizaciones, las liquidaciones y las activaciones se contabilizan el último día del mes (`extracto`: origen, fecha_contabilizacion): 0 en contra de 284. Por año: 2024 0, 2025 0.
- RA-04, las posiciones de cada documento van seguidas desde la 1 (`extracto`: documento, posicion): 0 en contra de 810. Por año: 2024 0, 2025 0.
- RA-05, cada apunte de mantenimiento en parada comparte documento con su liquidación, por el importe contrario (`extracto`: clase_coste, documento, importe): 0 en contra de 4. Por año: 2024 0, 2025 0.
El script no encontró otras reglas candidatas.

## Resumen de problemas detectados

- C-01 (bloque 3.8), `extracto.importe`: 2 valores marcados por los dos métodos en clase CL07 (apunte 520 de 202503, 3.859.758,75 €; apunte 556 de 202504, 3.850.443,75 €). Mediana 3.679.026,30; ninguna regla del caso los explica. Un atípico no es un error.
- C-02 (bloque 3.10), `operacion_mensual.factor_carga`: marzo de 2024 trae un factor de 0,8823 con 0 horas disponibles. Contradice al diccionario de la organización: sin horas no hay factor. No mueve ninguna cifra: los MWh del mes son 0 con cualquier factor. Qué representa no se puede saber con los datos.
- C-03 (bloque 3.8), `operacion_mensual.factor_carga`: junio de 2025 trae un factor de 0,8000, con z robusto -5,64 frente a los otros 19 meses sin parada, cuyo mínimo es 0,8852. Sus MWh son los de la fórmula con ese factor y de ellos salen los 4 devengos variables del mes, 15.362.438,40 €. Si el dato es bueno solo lo puede decir la planta: no se puede saber con los datos.

## Posibles acciones

Se derivan de los resultados y no se ejecutan en esta fase. Si quitar o corregir algo cambia alguna respuesta lo mide la corrección.
- Para C-01: preguntar a administración si esos meses llevan algo extraordinario; la corrección mide si cambia alguna respuesta.
- Para C-02: ninguna sobre las cifras; si se quiere saber qué representa, preguntar a operación.
- Para C-03: confirmar el dato con operación; la corrección mide si cambia alguna respuesta.

## Parámetros usados

- Límite del rango intercuartílico: 1,5. Sale de: por defecto; las reglas no fijan otro.
- Límite del z robusto: 3,5. Sale de: por defecto; las reglas no fijan otro.
- Segmento mínimo para el reparto de vacíos: 30. Sale de: por defecto.
- Concentración de vacíos en un segmento: 2. Sale de: por defecto: el doble del porcentaje global.
- Dimensiones del reparto de vacíos: año, mes, centro de coste, clase de coste y tabla. Sale de: plan de calidad §5.
- Categoría rara: menos del 2,5 % de las filas o menos de 5 apariciones. Sale de: la de diccionario-datos; las reglas no fijan otra.
- Código de ausencia numérico candidato: 5. Sale de: por defecto: un valor en un extremo del rango con el 5 % de las filas o más.
- Colas de cada magnitud: 10. Sale de: por defecto: diez valores por cada lado.
- Fecha de Excel candidata: número entre 20.000 y 60.000 en una columna de fecha. Sale de: por defecto; no se da: las fechas llegan como texto aaaa-mm-dd.
- Horizonte de fechas futuras: 2025-12-31. Sale de: reglas de negocio §5 (fecha de referencia), en el real: extracto y operación.
- Columna casi vacía: más de la mitad de las filas vacías. Sale de: aprobado por la persona responsable el 01/12/2026 (plan §11, decisión 2).

## Datos personales

- No existe docs/fuentes/proteccion-datos.json: los datos no pasaron por la protección. Ninguna columna llegó protegida, así que no hay técnica, aprobación ni protocolo que nombrar.
- Las reglas de negocio (apartado 9) dicen que no hay datos personales: los responsables de cada centro aparecen por su cargo. El diccionario del origen no encontró ninguno en claro.
- Columnas de datos personales que usa o deja este diagnóstico: 0.

## Límites de esta revisión

- Relaciones revisadas en el bloque 3.11: 20, con sus claves sin pareja en los dos lados.
- Dimensiones del reparto de vacíos: año, mes, centro de coste y clase de coste en el extracto; la tabla en las maestras, donde ningún segmento llega a 30 filas. Un segmento no revisado, como el origen o el documento, puede esconder una concentración.
- Riesgos para un modelo. El caso no entrena ningún modelo (ficha, «El problema»).
- Rangos de la tabla «Lo esperable». Las reglas no tienen esa tabla; los rangos de negocio son los que fijan las propias reglas, comprobados en el bloque 3.10.
- Fechas de Excel. Todas las fechas llegan como texto aaaa-mm-dd; se buscó un número entre 20.000 y 60.000 y no hay ninguno.
- Veredicto de concentración en columnas con más de la mitad vacía. El doble del porcentaje global pasa del 100 %: la regla no puede dar «concentrados»; se dan los porcentajes de cada segmento.
- Correlación entre variables. No es un bloque del método; las columnas calculadas de la operación ya se comprueban con sus fórmulas declaradas.
- Cómo cuenta Power Query las celdas vacías. Se comprueba en el paso siguiente con el recuento por columna de este JSON.
- Si el factor de carga de junio de 2025 es bueno. No se puede saber con los datos: solo lo dice la planta.
- Las reglas de análisis R1 a R7, R10, R11 y R12. Son criterios de cálculo, no propiedades de los datos que llegan.
