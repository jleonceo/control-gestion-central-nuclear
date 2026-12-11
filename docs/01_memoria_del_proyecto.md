---
titulo: Memoria del proyecto
fecha_documento: 2026-12-04
---

# Memoria del proyecto

Este documento cuenta cómo se construyó el análisis de la Central Nuclear Meridiana: qué se hizo, en qué orden, por
qué y qué dejó cada etapa. Sirve para leer el repositorio con contexto y para saber de dónde sale cada documento, cada
script y cada cifra.

**Las cifras son las de la versión 1.1.** Esa versión corrige en los datos de entrada el impuesto del 7 % de 2024,
cuenta en neto los dos efectos de los días de más de la recarga en la cifra que mide valor y prepara el cierre para
2026.

## 1 · El proyecto en pocas líneas

**Qué contesta.** La Central Nuclear Meridiana es una central española ficticia de un reactor de 1.000 MW. La explota
una agrupación de interés económico de sus eléctricas propietarias. La agrupación no vende la energía ni tiene margen
propio: reparte la energía y los costes entre sus socios. Por eso su presupuesto es de gasto y su cifra resumen es el
coste por MWh. El equipo directivo pidió seis respuestas sobre 2024 y 2025 más el presupuesto de 2026.

**Las seis preguntas y lo que salió.**

- **Cierre de cada mes.** Los 24 meses de 2024 y 2025 cuadran con los ficheros de SAP. Los 911 apuntes suman
  975.891.011 €: 893.386.011 € de gasto y 82.505.000 € de activaciones, que no son gasto.
- **Proyectos y amortización.** Ningún proyecto queda con saldo a fin de mes y la amortización contable coincide con la de la tabla
  fiscal. Con el prorrateo por meses, el ajuste a la base del impuesto sube 699.387,50 €, mientras sigan abiertos tres
  puntos fiscales.
- **Desviaciones de 2025.** Pasan el umbral 16 de las 156 combinaciones de partida, centro y mes. Se piden 13 a sus
  responsables; las otras tres se explican en el proyecto de la recarga.
- **La recarga de 2025.** Costó 4.480.000 € más de lo previsto. De ellos, 3.850.000 € vienen de los siete días de más y
  630.000 € del coste por día.
- **El coste del MWh.** Pasó de 61,36 € en 2024 a 65,43 € en 2025. De la subida, 3,05 € vienen de gastar más y 1,03 €
  de producir menos.
- **El presupuesto de 2026.** En el escenario base suma 480.226.508 €, que son 3.366.212 € más que la plantilla. Casi
  toda la diferencia es mantenimiento ordinario.

**La cifra que mide valor.** El 46,0 % de la desviación de 2025 depende de la gestión de la central. Las desviaciones
se suman sin signo, para que un mes favorable no tape uno desfavorable. Los dos efectos de los días de más de la
recarga van en neto, porque tienen la misma causa.

**Las cuatro decisiones que propone, en este orden.** Pedir a mantenimiento el plan de su gasto ordinario. Aprobar con
ese plan el presupuesto de 2026 del escenario base. Presupuestar la próxima recarga con los días reales. Adoptar el
cierre mensual con los ficheros de SAP.

## 2 · Cómo se trabajó

El proyecto se construyó por etapas, con un plan escrito antes de empezar. Cada etapa acaba en una revisión: lo que
deja se comprueba y se aprueba antes de abrir la siguiente. Son siete:

1. la petición y los datos;
2. la estructura y las reglas de negocio;
3. qué datos hacen falta y el problema;
4. el modelo de datos;
5. el análisis y el presupuesto de 2026;
6. las salidas;
7. la publicación del repositorio.

Cuatro costumbres se repiten en todas las etapas.

- **Las reglas antes que el código.** Ningún cálculo se programa sin una regla de negocio aprobada que diga cómo se
  hace. Si una regla cambia, primero se apunta qué documentos, scripts y cifras arrastra. Después se cambia todo a la
  vez.
- **Prueba en rojo, después el script.** Cada script de `scripts/` tiene su prueba en `tests/`. La prueba se escribe
  antes y tiene que fallar. Así se sabe que mide algo cuando después pasa.
- **Dos vías para cada cifra.** Python calcula; Power BI vuelve a calcular cada cifra por su cuenta y las dos tienen que
  coincidir al céntimo. El presupuesto de 2026 se cuadra además celda a celda con su libro de Excel.
- **Revisores ajenos al cerrar.** Al final del modelo, del análisis y de la entrega, un auditor que no conoce el
  trabajo revisa lo hecho. Cada informe lo leen también lectores que no saben nada del proyecto. Cada crítica se mide
  contra los datos antes de aceptarla.

## 3 · Antes de empezar: entender la central

**Por qué se empezó por aquí.** Antes de fabricar datos hacía falta saber cómo funciona una central como negocio: quién
es su dueño, qué activos tiene, en qué gasta y qué procesos mueven ese gasto. Se leyó en fuentes oficiales y del sector:
el BOE, el Consejo de Seguridad Nuclear, las cuentas de Iberdrola de 2025, informes de PwC y prensa sobre las paradas.
La lista está en `docs/fuentes/00_fuentes_leidas.md`.

**Lo que dejó.**

- **Cinco documentos sobre la central** en `docs/empresa/`: la propiedad, los activos, los gastos con sus tasas e
  impuestos, los procesos y lo que vigila el control de gestión. Cada cifra va citada.
- **Las variables y las restricciones del proyecto** (`docs/negocio/01_variables_y_restricciones.md`). El alcance se
  redujo a cuatro cosas: la conexión de SAP con Excel y Power BI, el cierre mensual, el control del presupuesto y el
  presupuesto siguiente.
- **Los objetos de coste y la recarga** (`docs/negocio/02_objetos_de_coste_y_recarga.md`). La recarga es la parada
  para cambiar el combustible, cada 18 meses. Se lleva como un proyecto con sus elementos. La mitad de su coste va a
  gasto; la otra mitad es una revisión que se activa y se amortiza hasta la recarga siguiente, como piden el plan
  contable y la NIC 16.

## 4 · La petición y los datos

**El briefing** (`docs/negocio/00_briefing.md`) es la petición del equipo directivo, con sus seis preguntas de partida.
**La ficha** (`docs/negocio/01_ficha_del_caso.md`) convierte cada pregunta en una tabla, un método y un veredicto: si
se puede contestar con los datos.

**Los datos se generaron aparte del análisis**, para que quien analiza no supiera cómo se hicieron. Son 12 tablas:

- el extracto de SAP de 2024 y 2025, partido en 24 ficheros mensuales;
- los maestros: clases de coste, centros, su jerarquía, proyectos, elementos de proyecto y activos;
- la operación mensual de la planta;
- la amortización fiscal;
- los presupuestos de gasto de 2025 y 2026 y el de los proyectos.

En total son 35 ficheros, con su copia en Excel. Antes de entregarlos se comprobaron por varias vías y se cargaron en
Power BI. Desde ese momento `data/raw/` es de solo lectura y cada fichero tiene su huella en `data/raw/manifest.json`.

## 5 · La estructura y las reglas de negocio

**La estructura.** Las carpetas del repositorio, el entorno de Python (`environment.yml`) y las piezas comunes de los
informes en `assets/`.

**Las reglas de negocio** (`docs/negocio/reglas-negocio.md`) deciden cada cálculo. Las que más pesan:

- **el umbral de explicación:** una desviación se explica si supera a la vez el 5 % de su presupuesto flexible y
  100.000 €;
- **el presupuesto flexible:** el presupuesto rehecho con los MWh reales. Solo cambian los gastos variables, con su
  coste por MWh presupuestado; los fijos se quedan como estaban. Así se separa lo que viene de producir distinto de lo
  que viene de precios y gestión;
- **qué depende de la gestión:** las desviaciones de los gastos, las de la recarga y el volumen de sus días de más. No
  dependen las de producir distinto ni las tarifas que fijan la norma o el mercado;
- **el presupuesto de 2026:** lo variable por MWh y tarifa; la operación y el mantenimiento, el real de cada mes de 2025
  con un 2 % más; la amortización, con la fecha de cierre de cada escenario.

## 6 · Qué datos hacen falta y el problema

- **Los datos necesarios** (`docs/fuentes/02_datos_necesarios.md`): qué columnas de cada tabla usa cada pregunta.
- **El reconocimiento de los datos** (`informes/reconocimiento/reconocimiento_de_los_datos.ipynb`): un cuaderno de 72
  consultas para conocer los datos antes de decidir nada. Las cifras grandes se rehicieron por otra vía y coincidieron.
- **El problema.** Con lo que enseñó el reconocimiento se cerró el apartado «El problema» de la ficha.

## 7 · El modelo de datos

| Qué se hizo | Qué dejó |
|---|---|
| Diccionario de los datos y plan de calidad | `scripts/01_diccionario_datos.py`, `docs/fuentes/diccionario-datos-origen.md`, `informes/plan_calidad_datos.md` |
| Diagnóstico de calidad | `scripts/02_calidad_datos.py`, `informes/calidad-datos.md`: tres problemas, ninguno cambia una respuesta |
| Corrección de datos | No hizo falta, porque ningún problema cambiaba una respuesta |
| Diseño del modelo | `docs/modelo/modelo-datos.md`, `scripts/03_modelado_datos.py` |
| Transformación en Python | `scripts/04_transformacion_datos.py` y las diez tablas de `data/processed/` |
| El modelo en Power BI | `powerbi/control_gestion_central_nuclear.pbip`, con las mismas diez tablas y 13 relaciones |
| Auditor al cerrar el modelo | Dos decisiones de negocio y más comprobaciones en Power BI |

**El paso más visible: el presupuesto a filas.** El presupuesto llega como en la plantilla de Excel, con un mes por
columna. Para compararlo con el real hace falta un mes por fila: Power Query lo hace al anular la dinamización. Por qué
se eligió un comando y no otro está en el apartado 11.

**Lo que dejó el auditor.** Se decidió que la tasa del Consejo de Seguridad Nuclear y el impuesto sobre el combustible
gastado no dependen de la gestión. También se decidió que la subida de la amortización de la revisión de noviembre y
diciembre de 2025 va con la recarga. Las comprobaciones de Power BI pasaron de 26 a 42, porque las de antes miraban una
sola magnitud por tabla. De ahí salió también el prorrateo fiscal por meses.

## 8 · El análisis y el presupuesto de 2026

| Qué se hizo | Qué dejó |
|---|---|
| Planteamientos: cómo se calcula cada pregunta | `docs/metodo/04_planteamientos.md` |
| Exploratorio del real frente al presupuesto de 2025 | `scripts/05_analisis_exploratorio.py`, `informes/analisis-exploratorio__real_presupuesto_2025.html` |
| Indicadores: las seis respuestas y la cifra que mide valor | `scripts/06_indicadores.py`, `informes/indicadores.json` e `indicadores.md` |
| El presupuesto de 2026 en Excel con fórmulas | `scripts/07_presupuesto_excel.py`, `informes/presupuesto_2026.xlsx` |
| La segunda vía en Power BI | 70 medidas que cuadran con Python al céntimo (`informes/medidas_power_bi.md`) |
| Auditor al cerrar el análisis | Una corrección de fondo |

**El libro de Excel de 2026.** Tiene nueve hojas, una pregunta por hoja: cómo leerlo, hipótesis, datos de partida,
producción de 2026, una hoja por escenario, los tres escenarios juntos y la plantilla que llega. Las entradas van en
amarillo y cada fila lleva su fórmula. Sus 1.404 celdas cuadran al céntimo con los indicadores. Se rehízo porque al
abrirlo no se entendía, aunque sus cifras eran correctas.

**La corrección de fondo del auditor.** La cifra que mide valor contaba como gestión el coste de los siete días de más
de la recarga, pero no la producción perdida esos días. El glosario del Organismo Internacional de Energía Atómica pone
esa energía bajo el control de la dirección de la planta. Con el volumen de los días de más dentro, la cifra pasó de
46,47 a 68,18 euros de cada 100. Después, una revisión externa vio que así se contaban dos veces los mismos siete días.
Por un lado iba el coste de los trabajos, desfavorable; por otro, lo que no se pagó por no producir, favorable.
Sumados en neto, la cifra quedó en el 46,0 %, que desde la versión 1.1 se escribe como porcentaje.

**Lo que no era un problema.** El gasto de personal de marzo y abril de 2025 llegó a tratarse como un problema. No
pasaba el umbral y era una variación normal de los datos. Las dos cuestiones que se abrieron por él se cerraron sin
cambios.

## 9 · Las salidas

**El informe ejecutivo** (`informes/informe_ejecutivo.html` y `.pdf`, tres páginas). Primero se escribió y se aprobó
el texto (`docs/metodo/informe_ejecutivo_texto.md`). Después se montó con `scripts/08_informe_ejecutivo.py`, que para si
una cifra del texto no sale en el informe. Dos lectores ajenos lo leyeron y se aplicaron diez correcciones. Dos de ellas
arreglaron fallos que el informe ya no tiene: una cifra de gestión que salía sin el volumen al lado y la recarga entera
puesta junto a la desviación neta, cuando solo la mitad de la recarga es gasto.

**El informe final** (`informes/informe_final.html`, once páginas y seis anexos, de la A a la F, en cinco páginas más). Sigue el mismo camino: texto
aprobado (`docs/metodo/informe_final_texto.md`), prueba en rojo, `scripts/09_informe_final.py` y comprobación en el
navegador de que cada página cabe en una pantalla de 1366 × 650. Tres lectores ajenos y la revisión del responsable
dejaron catorce cambios aprobados.

**El cuadro de mando en Power BI** (`powerbi/control_gestion_central_nuclear.pbip`, cuatro páginas: el gasto, las desviaciones, la
producción con el coste por MWh y la recarga). Las páginas las escribe `scripts/10_cuadro_de_mando.py`, que para si una
tarjeta usa una medida sin comprobar o si un texto lleva una cifra escrita a mano. Cada tarjeta se cuadra con la cifra
del informe en la tabla `comprobaciones_cuadro`: 22 de 22. Las cuatro páginas están exportadas en
`powerbi/cuadro_de_mando.pdf` y en imagen en `powerbi/capturas/`.

**El mismo cuadro en HTML** (`informes/cuadro_de_mando.html`). Es un solo fichero que se abre en cualquier navegador
sin conexión. Repite las cuatro páginas del Power BI con filtros de año, mes, centro, partida y proyecto, etiquetas al
pasar el ratón y la descarga de las desviaciones en CSV. Lo escribe `scripts/11_cuadro_de_mando_html.py`, que antes de
escribir compara 12 cifras sin filtros con `informes/indicadores.json` y para si alguna no coincide. Su prueba abre el
HTML en el navegador y compara las cifras que pinta con las de Python en siete combinaciones de filtros.

**El cierre de cada mes** (`docs/metodo/guia_del_cierre.md`). La fecha de cierre no está escrita en el código: la da el
último extracto de SAP que llega, contrastado con el corte que declara la entrega (`scripts/fecha_cierre.py`). Un mes
está cerrado si es el de esa fecha o anterior. Lo de un año entero sigue la práctica del control de gestión: la
conciliación fiscal, con los años cerrados; la subida del coste por MWh, con los mismos meses de los dos años; el
presupuesto siguiente, al cerrar diciembre. El cierre de noviembre de 2025 se ensayó en una copia del proyecto, con 23
meses cerrados y todas las validaciones en verde. El de enero de 2026, el cambio de año, se ensayó con una entrega de
prueba: la parada presupuestada y las tarifas se leen de `data/parametros/` y no del código.

**El entorno y la revisión final.** `environment_congelado.yml` fija las versiones exactas de todo el entorno y
`environment.yml`, las mínimas. En un entorno creado desde cero con el congelado pasan todas las pruebas. Con otras
versiones de Python o de pandas, los scripts avisan de que las cifras pueden no ser exactamente las publicadas
(`scripts/entorno_del_caso.py`). Un auditor que no conocía el proyecto revisó la entrega
entera; cada crítica se midió antes de aceptarla. Qué se entrega y qué se vigila lo dice
`docs/metodo/05_entrega_y_seguimiento.md`.

## 10 · Los conceptos de modelado en el proyecto

Esta sección relaciona los conceptos de modelado de datos con el proyecto. Cada ejemplo está comprobado contra los
datos.

| Concepto | Qué es | En el proyecto |
|---|---|---|
| Dato atómico | El nivel en que nace la transacción en el sistema de origen, antes de sumar nada | Cada uno de los 911 apuntes de los 24 extractos de SAP |
| Grano | Qué representa cada fila de una tabla | El extracto, un apunte por fila. El control del presupuesto de 2025, partida, centro y mes: 156 combinaciones. El presupuesto de 2026, mes, partida, centro y escenario: 468 filas |
| Taxonomía | Las jerarquías que ordenan los datos de lo general a lo particular | Tres árboles distintos. Los centros: la central; sus nodos, Explotación y Estructura; los tres centros, Operación, Mantenimiento y Estructura y servicios. Las 17 clases de coste, cada una con su comportamiento (variable, fijo, escalonado, proyecto o balance); las de gasto se agrupan en los cuatro componentes del coste por MWh. Los proyectos de recarga e inversión, con sus elementos |
| Esquema en estrella | Tablas de hechos con las cifras, rodeadas de dimensiones que las describen | Cinco tablas de hechos (extracto, operación mensual, presupuesto de gasto, presupuesto de proyectos y amortización fiscal), cuatro dimensiones (clase, centro, elemento de proyecto y activo) y el calendario |
| Cardinalidad | Cuántas filas de una tabla corresponden a cada fila de la otra | Muchos a uno desde los hechos hacia la dimensión: muchos apuntes del extracto para cada clase de coste, como el mantenimiento ordinario. Son 13 relaciones, todas activas |
| Capa semántica | El significado de negocio que convierte los datos en respuestas | Las reglas de negocio: el umbral, el presupuesto flexible, qué depende de la gestión y cómo se presupuesta 2026 |
| Navegación de detalle | Bajar de una cifra agregada a su detalle, o subir de nuevo | En el modelo de Power BI se puede bajar de la desviación de 2025 a los doce meses del mantenimiento ordinario y a sus apuntes. En el cuadro de mando, elegir la partida en el filtro baja las tarjetas y las tablas a sus meses |
| Linaje del dato | De dónde sale cada cifra y qué le pasa por el camino | El registro de transformaciones (`docs/modelo/registro-transformaciones.md`), las comprobaciones de Power BI frente a Python y el anexo D del informe final, que dice de qué fichero sale cada cifra |

Tres aclaraciones evitan confusiones frecuentes. El presupuesto de 2026 no es anual: va por mes. Las clases de coste
son 17: trece de gasto y cuatro técnicas, que son los trabajos de la recarga, la inversión, la liquidación y la
activación. El modelo de Power BI no tiene una dimensión de
escenarios: los escenarios van en una columna de las tablas del presupuesto de 2026. Es una decisión de tamaño: son
tres escenarios y cada medida de 2026 fija el suyo, así que nunca se suman entre sí.

## 11 · Lo que se aprendió por el camino

**Elegir la transformación por cómo cambiará el origen.** Power Query tiene tres comandos para anular la dinamización.
Con los datos de hoy los tres dan las mismas filas y la misma suma, así que se distinguen por lo que hacen cuando la
plantilla cambia de forma. Se eligió «Anular dinamización de otras columnas», que pasa a filas todo lo que no es clave,
un mes nuevo incluido: la ayuda de Microsoft lo recomienda cuando llegan columnas de fecha nuevas. Su riesgo es
que un total del año entraría como un mes más y duplicaría el presupuesto. Por eso el paso siguiente forma la fecha
con la lista de los doce meses y para con el error «Columna que no es un mes»: si la plantilla cambia, la
actualización falla a la vista en lugar de cuadrar mal en silencio.

**Una cifra neta puede tapar los sobrecostes.** En 2025 la central gastó 1.887.201 € más de lo presupuestado, un 0,4 %.
Esa cifra esconde un exceso de 3.000.321 € del mantenimiento ordinario, compensado en parte por el gasto que bajó al
producir menos. Por eso la cifra que mide valor suma las desviaciones sin signo, partida a partida y mes a mes: al nivel del
año, un mes favorable tapaba uno desfavorable.

**Las fechas de un maestro describen el maestro y no el hecho.** El ajuste fiscal con prorrateo se calculó primero hasta
la fecha de fin que da el registro de activos y salió 648.725 €. La regla cuenta cada revisión hasta el mes de su baja,
el de la recarga siguiente: con ella da 699.387,50 €.

**El orden de un reparto cambia el reparto.** La subida del coste por MWh se parte en lo que viene de producir distinto
y lo que viene de gastar distinto. Medir primero una parte o la otra da cifras diferentes, así que la regla fija el
orden antes de calcular. La prueba del script tiene el orden al revés como caso que tiene que fallar.

**Cuadrar filas y una suma no basta.** Las primeras comprobaciones de Power BI miraban una sola magnitud por tabla: un
error en otra columna no se habría visto. Pasaron de 26 a 42.

**Lo imposible no es una regla de negocio.** Que un activo no se dé de alta antes de acabar de amortizarse el anterior
no se decide: es una comprobación que el script hace y que para con error si no se cumple.

**La fecha de cierre la dan los datos.** Con la fecha escrita en el código, el cierre de noviembre daba cifras de un año
entero sin sentido y avisos falsos de calidad. Ahora la da el último extracto que llega. Lo que mira un año entero
espera a diciembre o compara los mismos meses.

**Reproducir es fijar versiones, no carpetas.** Al crear un entorno nuevo desde las versiones congeladas, tres scripts
paraban porque comprobaban la carpeta donde estaba instalado Python. Lo que importa son las versiones de Python y de
pandas: eso es lo que miran ahora. Desde la versión 1.1, una versión distinta da un aviso y el script sigue.

## 12 · Dónde está cada cosa

- `docs/02_glosario_de_control_de_gestion.md`: los términos de control de gestión del proyecto, con su ejemplo.
- `docs/03_las_preguntas_y_sus_respuestas.md`: cada respuesta con su detalle y la función que la calcula.
- `docs/04_como_esta_hecho_el_repositorio.md`: los datos, los árboles, los scripts, el modelo de Power BI y las pruebas.
- `docs/empresa/`: los cinco documentos sobre la central como negocio.
- `docs/negocio/`: briefing, ficha, reglas de negocio y de transformación, variables, objetos de coste y cuestiones
  pendientes.
- `docs/fuentes/`: las fuentes leídas, los datos necesarios y el diccionario de origen.
- `docs/modelo/`: el diseño del modelo, el diccionario de las medidas de Power BI y el registro de transformaciones.
- `docs/metodo/`: los planteamientos, los textos aprobados de los dos informes, la guía del cierre y la entrega y su
  seguimiento.
- `data/raw/`: los datos tal como llegaron, de solo lectura. `data/processed/`: las diez tablas del modelo.
  `data/parametros/`: la parada presupuestada de cada año y las tarifas por MWh, que SAP no trae.
- `scripts/` y `tests/`: los doce scripts, los módulos de la fecha de cierre y del entorno, sus pruebas y los ensayos
  del cierre de noviembre de 2025 y de enero de 2026.
- `environment.yml` y `environment_congelado.yml`: el entorno de Python con sus versiones mínimas y con las exactas.
- `informes/`: lo que deja cada etapa, los dos informes, el cuadro de mando en HTML y el libro de Excel de 2026.
- `powerbi/`: el modelo de Power BI, su exportación en PDF y sus capturas.
