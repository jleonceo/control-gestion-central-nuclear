---
titulo: "Las medidas de Power BI del caso: la segunda vía de las seis preguntas y de la cifra que mide valor"
estado: hecho y cuadrado el 02/12/2026; puesto al día ese día con las cascadas de las reglas 1.8 y 1.9; las 70 cifras y las 468 celdas del presupuesto de 2026, iguales a Python; el 03/12/2026, las 27 medidas del cuadro de mando, con sus 19 comprobaciones cuadradas; el 04/12/2026, la versión 1.1: nombres sin año, parámetros leídos de data/parametros/, la cifra que mide valor neta, el puente y 101 medidas, con 22 comprobaciones del cuadro
fecha_documento: 2026-12-02
dueno: persona responsable del proyecto (decide) · equipo de análisis de datos (redacta y mantiene)
---

# Las medidas de Power BI del caso

El modelo `powerbi/control_gestion_central_nuclear.pbip` calcula en Power BI las 70 cifras de `informes/indicadores.json`, desde sus
propias tablas y sin leer el JSON. Las 70 dan lo mismo que Python dentro de la tolerancia de su unidad. Las 468 celdas
del presupuesto de 2026 coinciden una a una. Con eso queda hecha la segunda vía en Power BI que pide la regla R12.

## Qué medidas hay

Están en la tabla `_Medidas`, que no tiene datos, en una carpeta por pregunta:

- **P1 Cierre del mes,** 4 medidas: los meses, los meses que pasan las seis comprobaciones del cierre, los apuntes y el
  total del extracto.
- **P2 Proyectos y amortización,** 7: los elementos por mes, los que quedan con saldo, los pares de activo y año, los que
  tienen la contable distinta de la tabla fiscal y los tres ajustes fiscales.
- **P3 Desviaciones del último año,** 10: combinaciones, real, presupuesto, las que pasan el umbral con a quién van, la
  desviación de precio y la de volumen.
- **P4 Recarga del último año,** 11: coste, presupuesto, días, coste por día, sus dos partes y la energía no producida.
  Los días presupuestados salen de `data/parametros/paradas_presupuestadas.csv`.
- **P5 Coste por MWh,** 18: el coste y sus componentes del primer y del último año, la subida y los meses con coste. Desde las
  reglas 1.9, la subida se parte también en producir distinto y gastar distinto, en el orden de R4.
- **P6 Presupuesto del año siguiente,** 15: el factor de carga, los MWh, los totales de cada escenario con su plantilla y su
  diferencia, el mantenimiento ordinario y el cuadre celda a celda.
- **VALOR Cifra que mide valor,** 6: el porcentaje de la desviación que depende de la gestión (46,0 %); lo que depende,
  el total sin signo, las dos partes del volumen y el rango (39,2 %). Desde la versión 1.1 lo que depende es neto: la
  eficiencia de la recarga y el volumen de sus días de más se suman con su signo antes de tomar el valor absoluto,
  porque son el mismo hecho y se compensan. Desde las reglas 1.8, el volumen de los días de parada de más
  de la recarga depende de la gestión y el resto, no. Desde las 1.9, el rango quita de lo que depende y del total los
  fijos que no pasan el umbral.

La descripción de cada medida dice qué cifra del JSON rehace, por ejemplo «JSON: P3 pasan_umbral». Cada medida quita
los filtros de la página, así que da siempre la cifra del caso entero, como Python.

Cuatro tablas calculadas preparan el trabajo de las medidas, para que ninguna fórmula repita un cálculo largo:

- `desviaciones_ultimo_anio`: la tabla de las desviaciones de 2025 por clase, centro y mes. Los días de más de cada
  mes salen de los días de parada de la operación frente a la parada presupuestada; en Python, de las fechas de la
  parada.
- `ajuste_fiscal_prorrateo`: la amortización fiscal prorrateada de cada activo y año.
- `coste_mwh_por_anio`: el gasto y los MWh de cada año.
- `presupuesto_siguiente_anio`: el presupuesto de 2026 por escenario, clase, centro y mes.

El apartado 11.4 del diseño del modelo (`docs/modelo/modelo-datos.md`) las describe.

## Cómo se comprobaron

- **Las cifras de Python** entran en el modelo por dos consultas de Power Query que leen `informes/indicadores.json`
  tal cual. `control_indicadores` trae las 70 cifras; `control_presupuesto`, las 468 celdas del presupuesto.
- **La tabla `comprobaciones_indicadores`** pone cada medida al lado de su cifra de Python, con la diferencia y el
  estado. La tolerancia depende de la unidad:
  - medio céntimo en los euros y los euros por día;
  - cero en los recuentos de meses, apuntes, combinaciones, pares y días;
  - una millonésima en los cocientes y los MWh.

  Una cifra que falte en un lado sale como «falta», no como cero.
- **El resultado:** las 70 filas dicen «cuadra». La diferencia más grande, medida contra su tolerancia, es 62 veces
  menor que ella: 0,00008 € en el total sin signo de la cifra que mide valor, que suma 11,05 millones de euros.
- **El presupuesto celda a celda:** la medida «P6 Celdas que no cuadran con Python» da 0. Cuenta las celdas que se
  separan medio céntimo o más, en los dos sentidos.
- **Las comprobaciones del ETL,** las 42 de la fase 4, siguen cuadrando.

## Los casos que tenían que salir en rojo

Una comprobación que siempre dice «cuadra» no demuestra nada. Por eso se rompió a propósito una cifra en cada sitio:

- **Los días presupuestados, de 35 a 36.** Salen «NO CUADRA» las cuatro filas que dependen de ellos: los días, el coste
  por día presupuestado, la eficiencia y el coste por día. La desviación total sigue cuadrando, como debe, porque el
  cambio se compensa entre sus dos partes. Se devolvió a 35.
- **Sin la liquidación del mantenimiento de la recarga de 2024.** La medida de los meses cerrados baja de 24 a 3: desde
  abril de 2024 ningún mes pasa la comprobación de proyectos liquidados.
- **Los meses del mantenimiento ordinario corridos uno.** El total de cada escenario no cambia, pero 36 celdas del
  presupuesto salen distintas de Python, las 12 de cada escenario. Es lo que la comparación por totales no ve.
- **La cifra nueva sin su medida** (cascada de las reglas 1.8). Con las medidas ya cambiadas y antes de añadir la
  nueva a la tabla de comprobaciones, salieron 66 filas «cuadra» y una «falta», la del volumen de los días de más.
- **La regla anterior** (cascada de las reglas 1.8). La cifra que mide valor calculada sin el volumen de los días de
  más da 46,47 frente a los 68,18 de Python: «NO CUADRA».
- **Las cifras nuevas sin su medida** (cascada de las reglas 1.9). Con las tres medidas creadas y antes de añadirlas a
  la tabla de comprobaciones, salieron 67 filas «cuadra» y tres «falta».
- **El rango y el reparto mal calculados** (cascada de las reglas 1.9). El rango que deja el total entero da 61,60
  frente a 65,94; la parte de producir medida con el gasto de 2025 da 1,0753 frente a 1,0356. Las dos, «NO CUADRA».

## Lo que se corrigió al comprobar

- **El tipo moneda guarda cuatro decimales.** El coste por MWh salía 61,9791 en lugar de 61,97913443…, porque Power BI
  guarda los importes con cuatro decimales y el cociente heredaba ese tipo. Cabía en la tolerancia, pero rompía la
  regla de no redondear dentro de un cálculo. Los importes pasan a número decimal antes de dividir.
- **Una tabla de control llegó vacía.** Al abrir el proyecto, `control_python_grupos` no tenía filas y 8 de las 42
  comprobaciones del ETL salían «NO CUADRA». El proyecto en disco no guarda los datos. Al actualizar la tabla, las 42
  volvieron a cuadrar.

## Límites

- **Las constantes de las reglas van escritas en las fórmulas,** igual que en Python:
  - el 7 %, el 0,90 y los 1.000 MW;
  - la tasa del CSN y el impuesto mensual del combustible gastado;
  - las fechas de cierre de cada escenario.

  Si cambia una regla, hay que cambiarla en los dos sitios. Los años no van escritos: salen de los meses cerrados del
  Calendario. Desde el 04/12/2026 la parada presupuestada y las tarifas de Enresa, la ecotasa y el combustible se leen
  de `data/parametros/`, los mismos ficheros que usa Python; si falta una, lo dice la fila «Parámetros del último año
  cerrado» de `comprobaciones_cuadro`.
- **Tres comprobaciones del cuadro filtran el proyecto de la recarga de 2025** por su código. Con otra recarga hay que
  cambiarlo.
- **La fiscal prorrateada vale mientras ningún activo llegue a 2024 con la contable acumulada por debajo de la
  fiscal.** Hoy ninguno lo hace: lo comprueba la columna `sin_holgura`. Si uno lo hiciera, el techo acumulado podría
  mandar y la medida sale en blanco, que la tabla de comprobaciones marca como «falta».
- **La primera comprobación del cierre** no puede comparar con los ficheros de SAP por otro camino, porque Power BI lee
  esos mismos ficheros. Comprueba que cada mes tiene su fichero y que todos sus apuntes vienen de él.

## Las medidas del cuadro de mando (03/12/2026)

El cuadro de mando tiene cuatro páginas: el gasto, las desviaciones, la producción con el coste por MWh y la recarga.
Sus 27 medidas están en la carpeta **07 Cuadro de mando**. Se diferencian de las de arriba en una cosa: **respetan los
filtros de la página**, porque el cuadro se mira por año, mes, centro y partida. Las de las carpetas P1 a VALOR los
quitan y dan siempre la cifra del caso entero.

- **El gasto y el presupuesto,** 6: el gasto real; el presupuesto del escenario base; el gasto real de los meses que
  tienen presupuesto; la desviación; la ejecución del presupuesto; el color de la desviación.
- **El flexible y el umbral,** 10: el presupuesto flexible y la desviación frente a él; las combinaciones revisadas;
  las que pasan el umbral y las que van a su responsable; el real, el flexible y la desviación de las que lo pasan; a
  quién se pide cada una; el color del umbral.
- **La producción,** 6: los MWh producidos y los presupuestados; los días de parada; el factor de carga; el coste por
  MWh del mes y el acumulado del año.
- **La recarga,** 5: su coste, su presupuesto y su desviación; los días de parada de los meses de la recarga; el color
  de su desviación.
- **Lo que añadió la versión 1.1,** 3: el puente del presupuesto al real, que parte la desviación en cuatro
  pasos (producir distinto, el precio de las partidas que siguen a los MWh, la recarga y los gastos fijos), con el color
  de cada paso, y el color de la desviación frente al flexible. Los cuatro pasos suman la desviación de la página 1.

Los colores siguen una regla: naranja si la desviación es desfavorable, verde si es favorable; la serie, en azul, y el
presupuesto, en gris. «A quién se pide» da el responsable del centro de cada desviación que pasa el umbral; las de la
recarga van al proyecto.

Las medidas del flexible y del umbral leen la tabla `desviaciones_ultimo_anio`, que no tiene relaciones con el resto
del modelo. Los filtros de la página le llegan con `TREATAS`, que aplica los valores elegidos en la partida, el centro
y el mes a las columnas de esa tabla con el mismo contenido. Así no hace falta ninguna relación nueva.

La línea del coste por MWh usa el acumulado del año. Con el dato de cada mes, octubre de 2025 se disparaba por la
parada de la recarga. Las reglas de negocio (§6) ya usan el acumulado para el mes que no tiene MWh; la línea aplica
ese criterio a todos los meses. Lo decidió la revisión de la página 3, aprobada por la persona responsable.

### Cómo se comprobaron

La tabla `comprobaciones_cuadro` pone cada medida de una tarjeta, con el filtro de la cifra que da el informe final,
al lado de una medida ya cuadrada con Python o de la misma cifra calculada por otro camino. Los MWh presupuestados, por
ejemplo, se rehacen día a día con la regla R3, sin la parada presupuestada. Desde la versión 1.1 son 22
filas: los parámetros del último año, el puente frente a la desviación y las desviaciones sin responsable, que tienen
que ser cero. Las 22 dicen «cuadra» y las 70 de `comprobaciones_indicadores` siguen cuadrando.

El script `scripts/10_cuadro_de_mando.py` escribe las cuatro páginas y se para antes de escribir si encuentra alguno de
estos fallos:

- una tarjeta con una medida que no está en `comprobaciones_cuadro`, o una medida que no está en el modelo;
- un texto fijo con un año, un mes o una cifra de miles;
- una página con menos de tres tarjetas o más de cuatro, o con más de dos gráficos;
- los filtros fuera del orden de lo general a lo concreto;
- dos campos con el mismo nombre interno en un mismo visual.

Cada guardia tiene su caso en rojo en `tests/probar_10_cuadro_de_mando.py`, de A1 a A10. Todos fallaron antes de
escribir el código que los arregla.

### Lo que se corrigió al comprobar y al revisar las páginas

- **El coste por MWh salió «NO CUADRA»,** por una diferencia de 0,000025 €. Es el mismo fallo del tipo moneda de
  arriba: la suma del gasto se pasa a número decimal antes de dividir.
- **Etiquetas con ruido de decimales:** la desviación frente al flexible se redondea a dos decimales.
- **La tabla de la página 2 daba «Error al capturar los datos».** La partida y el centro tenían el mismo nombre
  interno, «nombre». Ahora el script los distingue y la guardia A10 lo vigila.
- **Las tarjetas de la producción mezclaban dos años** cuando no se elegía ninguno. Las cuatro páginas se abren con
  2025 elegido; la de la recarga, además, con la recarga de 2025.
- **La tabla por partida comparaba el real de todo el periodo** con un presupuesto que solo existe en 2025. Ahora usa
  el gasto real de los meses con presupuesto.
- **La recarga enseñaba meses vacíos:** los días de parada salen solo en los meses de la recarga.
- **Etiquetas cortadas:** se amplió el margen del eje de las barras y se quitó la columna del centro de la tabla de la
  página 2, para que «A quién se pide» se lea entera.

## Dónde está cada cosa

- Las medidas: `powerbi/control_gestion_central_nuclear.SemanticModel/definition/tables/_Medidas.tmdl`.
- Las páginas del cuadro de mando: las escribe `scripts/10_cuadro_de_mando.py` en `powerbi/control_gestion_central_nuclear.Report/`.
- Las tablas de trabajo y de control: los ficheros con su nombre en la misma carpeta.
- Cada medida, con su fórmula, su regla y su cifra de Python: `docs/modelo/diccionario-medidas.md`.
