---
titulo: Las seis preguntas y sus respuestas
fecha_documento: 2026-12-04
---

# Las seis preguntas y sus respuestas

La dirección económico-financiera de la central pidió contestar seis preguntas con el cierre de diciembre de 2025.
Este documento da cada respuesta con su cifra y el detalle que la sostiene. Cada respuesta enlaza con la página del
informe final que la explica; las seis juntas están en el anexo A del
[informe final](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p12).

Las cifras salen de [`informes/indicadores.json`](../informes/indicadores.json), con datos a 31/12/2025. El presupuesto
de 2026 sale además de su libro de Excel, [`informes/presupuesto_2026.xlsx`](../informes/presupuesto_2026.xlsx). En
las tablas, una desviación positiva es un gasto mayor que el presupuestado y por eso es desfavorable.

## Las respuestas

| Pregunta | Respuesta |
|---|---|
| 1. ¿Cuadra el real de cada mes con el fichero de SAP y están todos sus gastos? | [Los 24 meses de 2024 y 2025 quedan cerrados](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p8): los 911 apuntes suman 975.891.010,70 €, lo mismo que los ficheros de SAP. Ningún apunte de gasto va sin centro ni proyecto |
| 2. ¿Están liquidados los proyectos y es correcta la amortización? | [Ningún proyecto queda con saldo y la amortización contable coincide con la de la tabla fiscal](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p9) en los 11 pares de activo y año. Con la amortización fiscal repartida por los meses en servicio, el ajuste a la base del impuesto sobre sociedades sube 699.387,50 € |
| 3. ¿Qué desviaciones de 2025 pasan del umbral? ¿Cuántos euros vienen de producir distinto y cuántos de pagar o consumir distinto? | [16 de 156 combinaciones de partida, centro y mes](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p4); 13 se piden a los responsables de los centros y 3 se explican en el proyecto de la recarga. Producir menos dejó 3.682.684 € de gasto variable por debajo del presupuesto; el precio de la energía subió 297.383 € el impuesto del 7 % |
| 4. ¿Cuántos euros se desvió la recarga de 2025? ¿Qué parte viene de los días de más y qué parte del coste por día? | [4.480.000 € por encima del presupuesto](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p2): 3.850.000 € por durar 42 días en lugar de 35 y 630.000 € por el coste de cada día |
| 5. ¿Cuántos euros cuesta el MWh cada mes y qué parte es combustible, tributos, operación y mantenimiento y amortización? | [61,36 € en 2024 y 65,43 € en 2025](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p6). De los 4,07 € de subida, 3,05 € vienen de gastar más; el resto, de producir menos |
| 6. ¿Cuántos euros hay que presupuestar en 2026 por partida y mes, en cada escenario? | [480.226.508,44 € en el escenario base](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p7), 3.366.211,74 € más que la plantilla que llegó. La prórroga pide 424.670.952,88 € y la prórroga sin el impuesto del 7 %, 393.530.804,92 € |
| La cifra que mide valor: de cada 100 € de desviación de 2025, ¿cuántos dependen de la gestión de la central? | [El 46,0 %](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p5), con las desviaciones sumadas sin signo por partida, centro y mes |

Algunos términos de la tabla:

- **Un proyecto liquidado** es el que ya ha pasado todo su coste a quien lo recibe, un centro de coste o el
  inmovilizado. Queda con saldo cero. Esa operación se llama **liquidación**.
- **La recarga** es la parada programada en la que se cambia parte del combustible del reactor y se hacen la
  inspección y la revisión periódicas. La de 2025 se presupuestó en 35 días.
- **Una revisión activada** es la parte de la recarga que no es gasto del año: se suma al inmovilizado y se amortiza
  en los 18 meses que faltan hasta la recarga siguiente.
- **El ajuste a la base del impuesto** es la diferencia entre la amortización contable y la fiscal. Cambia la base sobre
  la que se calcula el impuesto sobre sociedades; el tipo del impuesto no cambia.
- **El presupuesto flexible** es el presupuesto con el gasto variable ajustado a los MWh que de verdad se produjeron.
  Frente a él, una desviación ya no mezcla lo que se gastó con lo que se produjo.
- **Los tres escenarios del presupuesto de 2026** cambian las entradas y no las fórmulas: el base, con el cierre de la
  central en 2029; la prórroga, con el cierre en 2034; y la prórroga sin el impuesto del 7 % sobre el valor de la
  producción.
- **Depender de la gestión** quiere decir que la central puede cambiarlo: los gastos fijos, lo que consume por MWh y
  lo que dura la recarga. No dependen de ella las tarifas que fija la norma ni lo que se produjo de menos por causas
  que no controla.

## Lo que suma el extracto de SAP

En la pregunta 1, el total del extracto contesta a si están todos los gastos, pero no es el gasto: lleva dentro las
activaciones, que son movimientos de balance. Por eso se dan las tres cifras por separado.

| Cifra de 2024 y 2025 | Euros | Qué es |
|---|---:|---|
| Total del extracto | 975.891.010,70 | los 911 apuntes de los 24 ficheros de SAP; es lo que se cuadra con cada fichero |
| Gasto | 893.386.010,70 | los apuntes a los tres centros de coste: 436.042.791,21 € en 2024 y 457.343.219,49 € en 2025 |
| Activaciones | 82.505.000,00 | lo liquidado de los proyectos que pasa al inmovilizado; no es gasto y no lleva centro |

Los cargos a los proyectos y sus liquidaciones suman cero en los dos años: lo que entra en un proyecto sale de él al
liquidarlo. Por eso el total del extracto es el gasto más las activaciones.

**Las 17 partidas.** Son las clases de coste de SAP. Trece son de gasto y reciben los apuntes de los centros. Las otras
cuatro son técnicas: los trabajos de la recarga y la inversión se cargan a un proyecto, la liquidación lo vacía y la
activación pasa su coste al inmovilizado. Ninguna de las cuatro lleva centro.

**Lo que cambió en la versión 1.1.** En la versión 1.0 el total del extracto era 980.311.169,17 € y el gasto,
897.806.169,17 €. Los extractos de enero, febrero, abril, mayo y junio de 2024 calculaban el impuesto del 7 % sobre el
valor entero de la energía. La norma de ese semestre, el Real Decreto-ley 8/2023, lo calculaba sobre una base reducida.
La entrega corregida de esos meses baja el impuesto en 4.420.158,47 €. El total y el gasto bajan lo mismo; las
activaciones no cambian. Marzo de 2024 no cambia porque estuvo entero en parada y no produjo.

## Las desviaciones que pasan el umbral

La pregunta 3 pide las desviaciones de 2025 que pasan el umbral. Una desviación lo pasa si supera a la vez el 5 % de su
presupuesto flexible y 100.000 €. Pasan 16 de las 156 combinaciones de partida, centro y mes de 2025. Cada una se parte
en tres tipos: el **volumen**, por producir más o menos de lo previsto; el **precio**, por pagar cada MWh a otro precio;
y el **gasto de los fijos**, en las partidas que no dependen de producir.

| Partida | Centro | Mes de 2025 | Desviación, € | Volumen, € | Precio, € | Gasto de los fijos, € | A quién se pide |
|---|---|---|---:|---:|---:|---:|---|
| Impuesto sobre el valor de la producción | Estructura y servicios | mayo | 216.987 | 2.966 | 214.021 | 0 | Director de administración |
| Mantenimiento ordinario | Mantenimiento | enero | 228.224 | 0 | 0 | 228.224 | Jefe de mantenimiento |
| Mantenimiento ordinario | Mantenimiento | febrero | 286.382 | 0 | 0 | 286.382 | Jefe de mantenimiento |
| Mantenimiento ordinario | Mantenimiento | marzo | 317.369 | 0 | 0 | 317.369 | Jefe de mantenimiento |
| Mantenimiento ordinario | Mantenimiento | abril | 245.921 | 0 | 0 | 245.921 | Jefe de mantenimiento |
| Mantenimiento ordinario | Mantenimiento | mayo | 243.880 | 0 | 0 | 243.880 | Jefe de mantenimiento |
| Mantenimiento ordinario | Mantenimiento | junio | 240.925 | 0 | 0 | 240.925 | Jefe de mantenimiento |
| Mantenimiento ordinario | Mantenimiento | julio | 250.346 | 0 | 0 | 250.346 | Jefe de mantenimiento |
| Mantenimiento ordinario | Mantenimiento | agosto | 162.808 | 0 | 0 | 162.808 | Jefe de mantenimiento |
| Mantenimiento ordinario | Mantenimiento | septiembre | 267.511 | 0 | 0 | 267.511 | Jefe de mantenimiento |
| Mantenimiento ordinario | Mantenimiento | octubre | 180.911 | 0 | 0 | 180.911 | Jefe de mantenimiento |
| Mantenimiento ordinario | Mantenimiento | noviembre | 265.032 | 0 | 0 | 265.032 | Jefe de mantenimiento |
| Mantenimiento ordinario | Mantenimiento | diciembre | 311.012 | 0 | 0 | 311.012 | Jefe de mantenimiento |
| Mantenimiento en parada | Mantenimiento | octubre | 2.120.000 | 0 | 0 | 2.120.000 | se explica en el proyecto de la recarga |
| Amortización de la revisión | Estructura y servicios | noviembre | 124.444 | 0 | 0 | 124.444 | se explica en el proyecto de la recarga |
| Amortización de la revisión | Estructura y servicios | diciembre | 124.444 | 0 | 0 | 124.444 | se explica en el proyecto de la recarga |

**El volumen y el precio del año.** La central produjo 6.989.844 MWh frente a 7.128.000 presupuestados, por los días
de más de la recarga. Las cuatro partidas que siguen a los MWh se partieron así en 2025:

| Partida variable | Volumen, € | Precio, € |
|---|---:|---:|
| Prestación a Enresa | −1.416.983 | −0,01 |
| Ecotasa | −918.737 | 0,00 |
| Impuesto sobre el valor de la producción | −504.212 | 297.383 |
| Combustible consumido | −842.752 | 0,00 |
| Total | −3.682.684 | 297.383 |

El volumen es favorable porque se produjo menos. Enresa, la ecotasa y el combustible se pagaron a su tarifa
presupuestada y no tienen desviación de precio. El impuesto del 7 % sí la tiene, porque sigue al precio de mercado de
la energía. Enresa es la empresa pública que gestiona los residuos radiactivos y el desmantelamiento de las centrales:
cada central le paga una tarifa por cada kWh que produce.

## La recarga de 2025

Es la pregunta 4. Se presupuestaron 35 días a 550.000 € y fueron 42 días a 565.000 €. El proyecto costó 23.730.000 €
frente a 19.250.000 € presupuestados. De los 4.480.000 € de más, 3.850.000 € vienen de los siete días de más y 630.000 €
de lo que costó cada día. Al liquidar el proyecto, la mitad de su coste, 11.865.000 €, fue al centro Mantenimiento como
gasto del año. La otra mitad pasó al inmovilizado como revisión.

En esos siete días se dejaron de producir 151.200 MWh, que valían 8.130.024 € a precio de mercado. No es gasto de la
central, que reparte su energía a coste entre sus socios; por eso esa cifra va aparte.

## El coste de cada mes

La pregunta 5 pide el coste por MWh de cada mes. Es el gasto del mes entre los MWh que produjo. Los meses con parada
producen poco y su coste sale alto: no se comparan con un mes sin parada. Marzo de 2024 estuvo entero en parada y no
tiene coste por MWh propio; su gasto entra en el acumulado del año.

| Mes | Gasto, € | MWh | Días de parada | Coste por MWh, € |
|---|---:|---:|---:|---:|
| enero de 2024 | 35.490.210 | 658.589 | 0 | 53,89 |
| febrero de 2024 | 34.997.629 | 637.327 | 0 | 54,91 |
| marzo de 2024 | 29.589.598 | 0 | 31 | sin coste por MWh |
| abril de 2024 | 33.253.661 | 497.573 | 7 | 66,83 |
| mayo de 2024 | 36.053.793 | 673.692 | 0 | 53,52 |
| junio de 2024 | 35.901.690 | 661.320 | 0 | 54,29 |
| julio de 2024 | 38.493.181 | 661.267 | 0 | 58,21 |
| agosto de 2024 | 38.941.979 | 687.902 | 0 | 56,61 |
| septiembre de 2024 | 37.980.250 | 649.944 | 0 | 58,44 |
| octubre de 2024 | 38.175.599 | 659.779 | 0 | 57,86 |
| noviembre de 2024 | 38.052.489 | 641.232 | 0 | 59,34 |
| diciembre de 2024 | 39.112.712 | 678.007 | 0 | 57,69 |
| enero de 2025 | 40.220.174 | 690.283 | 0 | 58,27 |
| febrero de 2025 | 37.598.908 | 597.744 | 0 | 62,90 |
| marzo de 2025 | 40.018.370 | 689.614 | 0 | 58,03 |
| abril de 2025 | 38.539.705 | 645.624 | 0 | 59,69 |
| mayo de 2025 | 39.238.099 | 670.493 | 0 | 58,52 |
| junio de 2025 | 36.645.837 | 576.000 | 0 | 63,62 |
| julio de 2025 | 39.924.229 | 681.727 | 0 | 58,56 |
| agosto de 2025 | 39.919.064 | 689.688 | 0 | 57,88 |
| septiembre de 2025 | 34.353.360 | 296.318 | 16 | 115,93 |
| octubre de 2025 | 31.026.241 | 105.624 | 26 | 293,74 |
| noviembre de 2025 | 39.413.136 | 660.240 | 0 | 59,70 |
| diciembre de 2025 | 40.446.096 | 686.489 | 0 | 58,92 |

El coste del año es el gasto del año entre los MWh del año. Por eso no coincide con la media de los meses. Se parte en
cuatro componentes:

| Coste por MWh | 2024, € | 2025, € | Diferencia, € |
|---|---:|---:|---:|
| Combustible | 6,10 | 6,10 | 0,00 |
| Tributos | 25,45 | 27,23 | 1,78 |
| Operación y mantenimiento | 16,67 | 17,83 | 1,16 |
| Amortización | 13,14 | 14,27 | 1,13 |
| Total | 61,36 | 65,43 | 4,07 |

De los 4,07 € de subida, 3,05 € vienen de gastar más y 1,03 € de producir menos; redondeadas, las dos partes suman un
céntimo más que la subida. Dentro de gastar más está la tarifa de Enresa, que pasó de 7,90 a 10,26 € por MWh en julio
de 2024. Por ese cambio, Enresa costó de media 9,22 € por MWh en 2024 y 10,26 € en 2025: son 1,04 € de los 3,05 € de
gastar más.

## Los tres escenarios del presupuesto de 2026

La pregunta 6 pide el presupuesto de 2026 de cada escenario.

| Escenario de 2026 | Propuesto, € | Plantilla, € | Diferencia, € |
|---|---:|---:|---:|
| Base, cierre de la central en 2029 | 480.226.508,44 | 476.860.296,70 | 3.366.211,74 |
| Prórroga, cierre en 2034 | 424.670.952,88 | 421.304.741,14 | 3.366.211,74 |
| Prórroga sin el impuesto del 7 % | 393.530.804,92 | 390.241.638,58 | 3.289.166,34 |

Entre escenarios solo cambian dos partidas: el impuesto del 7 % y la amortización de la instalación, que se reparte
hasta la fecha de cierre de cada uno. Casi toda la diferencia con la plantilla es mantenimiento ordinario:
3.060.327 €, el exceso de 2025 con un 2 % más.

**Por partida**, en euros:

| Partida | Base | Prórroga | Prórroga sin el impuesto | Plantilla, base |
|---|---:|---:|---:|---:|
| Prestación a Enresa | 81.062.017 | 81.062.017 | 81.062.017 | 80.861.458 |
| Ecotasa | 52.558.638 | 52.558.638 | 52.558.638 | 52.428.600 |
| Impuesto sobre el valor de la producción | 31.140.148 | 31.140.148 | 0 | 31.063.103 |
| Combustible consumido | 48.211.683 | 48.211.683 | 48.211.683 | 48.092.400 |
| Impuesto sobre el combustible gastado | 39.005.053 | 39.005.053 | 39.005.053 | 39.005.053 |
| Tasa del CSN | 5.299.684 | 5.299.684 | 5.299.684 | 5.299.684 |
| Personal | 45.641.315 | 45.641.315 | 45.641.315 | 45.900.000 |
| Mantenimiento ordinario | 38.760.327 | 38.760.327 | 38.760.327 | 35.700.000 |
| Servicios y seguros | 30.637.643 | 30.637.643 | 30.637.643 | 30.600.000 |
| Mantenimiento en parada | 0 | 0 | 0 | 0 |
| Amortización de la instalación y las inversiones | 100.000.000 | 44.444.444 | 44.444.444 | 100.000.000 |
| Amortización de la revisión | 7.910.000 | 7.910.000 | 7.910.000 | 7.910.000 |
| Baja de la revisión anterior | 0 | 0 | 0 | 0 |

2026 no tiene recarga: el mantenimiento en parada y la baja de la revisión anterior quedan a cero. La tasa del CSN es
la tasa anual del Consejo de Seguridad Nuclear.

**Por mes**, en euros:

| Mes de 2026 | Base | Prórroga | Prórroga sin el impuesto |
|---|---:|---:|---:|
| enero | 40.605.084 | 35.975.454 | 32.958.338 |
| febrero | 38.794.720 | 34.165.091 | 31.558.364 |
| marzo | 40.414.086 | 35.784.456 | 33.292.199 |
| abril | 39.543.232 | 34.913.602 | 32.755.477 |
| mayo | 39.929.402 | 35.299.772 | 33.069.710 |
| junio | 39.523.737 | 34.894.108 | 32.482.246 |
| julio | 40.431.120 | 35.801.491 | 33.046.569 |
| agosto | 40.318.840 | 35.689.211 | 32.934.289 |
| septiembre | 39.697.338 | 35.067.708 | 32.528.978 |
| octubre | 40.397.996 | 35.768.366 | 33.145.012 |
| noviembre | 39.858.565 | 35.228.936 | 32.562.883 |
| diciembre | 40.712.388 | 36.082.758 | 33.196.740 |

La partida de cada mes en cada escenario está en el libro de Excel, una hoja por escenario.

## La cifra que mide valor

De los 11.049.135 € de desviación de 2025, sumados sin signo por partida, centro y mes, 5.082.376 € dependen de la
gestión de la central: el 46,0 %. Se suman sin signo para que un mes favorable no tape uno desfavorable.

- **Dependen de la gestión** 4.232.904 € de los gastos fijos y 849.472 € de la recarga. En la recarga, los
  3.850.000 € de los días de más se compensan con los 4.069.472 € que no se gastaron al no producir esos días: tienen
  la misma causa y cuentan una sola vez, en neto. A eso se suman los 630.000 € del coste por día. Es una elección que
  mueve la cifra: contando solo lo que costaron los días de más, sin restar lo que se ahorró, sería el 59,4 %. La
  compensación tampoco quiere decir que el retraso saliera gratis: la energía que no se produjo valía 8.130.024 €.
- **No dependen** 5.200.070 € de producir una cantidad distinta de la prevista y 766.689 € de las tarifas y el precio
  de mercado.

Sin las desviaciones pequeñas de los gastos fijos, las que no pasan el umbral, la cifra baja al 39,2 %. Puede subir
sin que nada mejore: si la central produce lo presupuestado, toda la desviación pasa a ser de gestión. Por eso va
siempre con la de producir distinto al lado. La desviación neta del gasto de 2025 es de 1.887.201 €, desfavorable.

En la versión 1.0 esta cifra era 68,18, escrita como euros de cada 100. Contaba dos veces los siete días de más, cada
efecto sin signo: su coste, desfavorable; lo que no se pagó por no producir, favorable. En la versión 1.1 los dos
efectos van en neto y la cifra se escribe como porcentaje.

## De la pregunta al código

Cada respuesta se sigue de la pregunta a la página del informe final. De ahí se pasa al indicador de
[`informes/indicadores.json`](../informes/indicadores.json), que lleva su número: P1 a P6, más VALOR para la cifra que
mide valor. Del indicador se llega a la función de [`scripts/06_indicadores.py`](../scripts/06_indicadores.py) que lo
calcula.

| Pregunta | Página del informe final | Indicador (`preguntas`, `cifras`) | Función |
|---|---|---|---|
| 1. El cierre de cada mes | 8 | P1 · `meses_cerrados`, `total_extracto`, `apuntes_extracto` | [`pregunta_1`](../scripts/06_indicadores.py#L439) |
| 2. Proyectos y amortización | 9 | P2 · `elementos_mes_con_saldo`, `pares_contable_distinta`, `subida_ajuste_prorrateo` | [`pregunta_2`](../scripts/06_indicadores.py#L609) |
| 3. Desviaciones de 2025 | 4 | P3 · `combinaciones`, `pasan_umbral`, `con_la_recarga`, `al_centro`, `volumen`, `precio_impuesto_7` | [`pregunta_3`](../scripts/06_indicadores.py#L821) |
| 4. La recarga de 2025 | 2 | P4 · `desviacion_recarga`, `eficiencia`, `coste_por_dia` | [`pregunta_4`](../scripts/06_indicadores.py#L963) |
| 5. El coste del MWh | 6 | P5 · `coste_mwh_2024`, `coste_mwh_2025`, `subida_por_producir`, `subida_por_gastar` | [`pregunta_5`](../scripts/06_indicadores.py#L1073) |
| 6. El presupuesto de 2026 | 7 | P6 · `total_base`, `plantilla_base`, `diferencia_base` | [`pregunta_6`](../scripts/06_indicadores.py#L1269) |
| La cifra que mide valor | 5 | VALOR · `pct_gestion`, `depende`, `total_sin_signo` | [`cifra_que_mide_valor`](../scripts/06_indicadores.py#L1469) |

## Cómo se comprobaron estas cifras

El script de indicadores calcula cada cifra por dos caminos y Power BI la vuelve a calcular con sus propias medidas:
las 70 cifras coinciden al céntimo. Para este documento se rehicieron además desde los ficheros de entrada de
[`data/raw/`](../data/raw/), sin usar el script de indicadores: el total del extracto, el gasto y las activaciones; la
recarga; el coste por MWh de cada mes y de cada año; las 16 desviaciones con su volumen y su precio; y las partes de
la cifra que mide valor. El presupuesto de 2026 se comprobó por partida y por mes en el libro de Excel recalculado.
Coinciden todas al céntimo. La subida del ajuste fiscal no se rehízo por otro camino: sale del script de indicadores,
que la calcula por dos vías.

## Límites

- Los datos son sintéticos y no traen errores sembrados: no se sabe si las comprobaciones del cierre cazarían uno real.
- Los datos dan el mismo coste cada día de parada. No se puede separar lo que la recarga costó por sus trabajos de lo
  que costó por sus días.
- Que Python y Power BI den lo mismo prueba que cada cifra se reproduce; el método podría ser otro.
- La subida del ajuste fiscal vale mientras sigan abiertos tres puntos: si el 3 % de la tabla vale para las revisiones,
  si cabe otro método de la ley y cómo se deduce lo que queda de una revisión al darla de baja.
- El precio de la energía de 2026 es el de la plantilla. Si la empresa da otra previsión, cambia el impuesto del 7 %.

Los ocho límites, con la decisión a la que afecta cada uno, están en la [página 10 del informe
final](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p10).