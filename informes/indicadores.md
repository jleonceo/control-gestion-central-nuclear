# Indicadores · Central Nuclear Meridiana

Datos al 31/12/2025. Generado por `scripts/06_indicadores.py` el 2026-12-04T21:12:08. Estado: OK.

Seis preguntas y la cifra que mide valor calculadas por dos vías que coinciden: 24 meses cerrados, 16 combinaciones sobre el umbral y el 46,0 % de la desviación sin signo que depende de la gestión.

## Las preguntas y su planteamiento

Cada pregunta se calcula con una regla aprobada, sobre las filas que fija su planteamiento. Cada cifra se rehace por una segunda vía que tiene que coincidir.

| Pregunta | Qué decide | Filas | Se compara con |
|---|---|---|---|
| ¿Cuadra el real de cada mes con el fichero de SAP y están todos sus gastos? | si cada mes se da por cerrado | el extracto de los meses cerrados, la operación y los maestros (R8) | la suma de cada fichero de SAP |
| ¿Están liquidados los proyectos y es correcta la amortización? | si los proyectos quedan liquidados; el ajuste fiscal | los elementos de proyecto en cada mes cerrado; los activos de la tabla fiscal (R8, R9) | el ajuste de la tabla fiscal que llega, en los mismos pares de activo y año |
| ¿Qué desviaciones de 2025 pasan del umbral? ¿Cuántos euros de cada una vienen de producir distinto y cuántos de pagar o consumir distinto? | qué desviación se explica y a quién | clase, centro y mes cerrado de 2025 con presupuesto base; real de los apuntes a centros | el umbral de R1 frente al flexible: 5 % y 100.000 € a la vez, sin signo |
| ¿Cuántos euros se desvió la recarga de 2025? ¿Qué parte viene de los días de más y qué parte del coste por día? | cuánto se desvió la recarga de 2025 y por qué | el proyecto de la recarga de 2025 con todos sus apuntes; los días de la operación | el presupuesto del proyecto y sus días |
| ¿Cuántos euros cuesta el MWh cada mes? ¿Qué parte es combustible, tributos, operación y mantenimiento y amortización? | cuánto cuesta el MWh y qué lo mueve | el gasto de los tres centros por clase y mes; los MWh de los meses que los tienen | el mismo componente en el otro año; el cambio de tarifa de Enresa del 01/07/2024 |
| ¿Cuántos euros hay que presupuestar en 2026 por partida y mes, en cada escenario? | cuánto presupuestar en 2026 por partida, mes y escenario | el real de 2024 y 2025, la operación, los activos y el precio de la energía de la plantilla | la plantilla de 2026 que llega, por escenario, clase, centro y mes |
| De cada 100 € de desviación de 2025, ¿cuántos dependen de la gestión de la central? | pedir explicaciones solo por lo que la central puede cambiar | las combinaciones de clase, centro y mes cerrado de 2025; la recarga por proyecto | la misma cifra con el signo quitado por año, que deja a un mes favorable tapar uno desfavorable (caso en rojo del planteamiento) |

## Pregunta 1 · El cierre de cada mes

24 de los 24 meses pasan las seis comprobaciones del cierre y quedan cerrados. Los 911 apuntes de los extractos suman 975.891.010,70 €, lo mismo que los ficheros de SAP.

| Comprobación del cierre | Meses que pasan | Meses que fallan | Meses en que no aplica |
|---|---:|---:|---:|
| el extracto cuadra con su fichero de SAP | 24 | 0 | 0 |
| están los devengos del mes | 24 | 0 | 0 |
| ningún apunte de gasto va sin objeto | 24 | 0 | 0 |
| las recargas terminadas están liquidadas | 21 | 0 | 3 |
| la revisión anterior se da de baja en su recarga | 2 | 0 | 22 |
| las inversiones terminadas están activadas | 13 | 0 | 11 |

## Pregunta 2 · Proyectos liquidados y amortización

Ningún elemento de proyecto queda con saldo a fin de mes: 0 de 168 combinaciones de elemento y mes. La amortización del extracto coincide con la contable de la tabla fiscal en 11 de los 11 pares de activo y año.

Con el máximo fiscal prorrateado por los meses en servicio (R9), el ajuste fiscal sube 699.387,50 € sobre el de la tabla fiscal que llega, que es de 30.662.455,54 €. Es un hallazgo: la tabla no se toca. La subida está toda en las revisiones, porque la tabla les aplica el 3 % del año entero:

| Revisión | Año | Meses en servicio | Fiscal de la tabla | Fiscal con prorrateo | Subida del ajuste |
|---|---:|---:|---:|---:|---:|
| REV2022 | 2024 | 3 | 288.750,00 € | 72.187,50 € | 216.562,50 € |
| REV2024 | 2024 | 8 | 319.200,00 € | 212.800,00 € | 106.400,00 € |
| REV2024 | 2025 | 9 | 319.200,00 € | 239.400,00 € | 79.800,00 € |
| REV2025 | 2025 | 2 | 355.950,00 € | 59.325,00 € | 296.625,00 € |

Cada revisión cuenta sus meses en servicio hasta el de su baja, que las reglas fechan el mes de la recarga siguiente (R9). Contados hasta el mes de fin de amortización del maestro de activos, la subida sería de 648.725,00 €; esa lectura no es la de la regla y se da solo como dato.

La cifra vale mientras sigan sin resolver tres puntos abiertos de las reglas (apartado 13): si el 3 % de la tabla vale para las revisiones, si cabe otro método del artículo 12.1 de la ley y cómo se deduce lo que queda de una revisión al darla de baja. Si cambia uno, cambia la cifra.

Proyectos liquidados y activados en todos los meses: sí. Revisión anterior dada de baja el mes de su recarga: sí.

## Pregunta 3 · Las desviaciones de 2025 que se explican

16 de las 156 combinaciones de clase, centro y mes de 2025 pasan el umbral frente al presupuesto flexible. Al centro se le piden 13: 12 al jefe de mantenimiento; 1 al director de administración. Las otras 3 se explican en el proyecto de la recarga (R6).

| Clase | Centro | Mes | Real | Flexible | Desviación | | A quién se pide |
|---|---|---|---:|---:|---:|---|---|
| Impuesto sobre el valor de la producción | ESTR | mayo de 2025 | 2.441.532,48 € | 2.227.511,18 € | 214.021,30 € | D | Director de administración |
| Mantenimiento ordinario | MANT | enero de 2025 | 3.144.890,70 € | 2.916.666,67 € | 228.224,03 € | D | Jefe de mantenimiento |
| Mantenimiento ordinario | MANT | febrero de 2025 | 3.203.049,15 € | 2.916.666,67 € | 286.382,48 € | D | Jefe de mantenimiento |
| Mantenimiento ordinario | MANT | marzo de 2025 | 3.234.035,70 € | 2.916.666,67 € | 317.369,03 € | D | Jefe de mantenimiento |
| Mantenimiento ordinario | MANT | abril de 2025 | 3.162.587,40 € | 2.916.666,67 € | 245.920,73 € | D | Jefe de mantenimiento |
| Mantenimiento ordinario | MANT | mayo de 2025 | 3.160.546,20 € | 2.916.666,67 € | 243.879,53 € | D | Jefe de mantenimiento |
| Mantenimiento ordinario | MANT | junio de 2025 | 3.157.591,50 € | 2.916.666,67 € | 240.924,83 € | D | Jefe de mantenimiento |
| Mantenimiento ordinario | MANT | julio de 2025 | 3.167.013,15 € | 2.916.666,67 € | 250.346,48 € | D | Jefe de mantenimiento |
| Mantenimiento ordinario | MANT | agosto de 2025 | 3.079.474,65 € | 2.916.666,67 € | 162.807,98 € | D | Jefe de mantenimiento |
| Mantenimiento ordinario | MANT | septiembre de 2025 | 3.184.177,50 € | 2.916.666,67 € | 267.510,83 € | D | Jefe de mantenimiento |
| Mantenimiento ordinario | MANT | octubre de 2025 | 3.097.577,70 € | 2.916.666,67 € | 180.911,03 € | D | Jefe de mantenimiento |
| Mantenimiento ordinario | MANT | noviembre de 2025 | 3.181.698,45 € | 2.916.666,67 € | 265.031,78 € | D | Jefe de mantenimiento |
| Mantenimiento ordinario | MANT | diciembre de 2025 | 3.227.678,96 € | 2.916.666,63 € | 311.012,33 € | D | Jefe de mantenimiento |
| Mantenimiento en parada | MANT | octubre de 2025 | 7.345.000,00 € | 5.225.000,00 € | 2.120.000,00 € | D | proyecto REC2025 (Recarga de 2025) |
| Amortización de la revisión | ESTR | noviembre de 2025 | 659.166,67 € | 534.722,22 € | 124.444,45 € | D | proyecto REC2025 (Recarga de 2025) |
| Amortización de la revisión | ESTR | diciembre de 2025 | 659.166,67 € | 534.722,22 € | 124.444,45 € | D | proyecto REC2025 (Recarga de 2025) |

F es favorable y D, desfavorable, por su efecto en el gasto de la central.

La desviación de precio del impuesto del 7 % es de 297.383,09 €, desfavorable: sigue al precio de mercado de la energía. La de Enresa y la ecotasa suma −0,01 € entre las dos; la del combustible, 0,00 €. Su desviación es toda de volumen.

La desviación de volumen de las cuatro partidas variables suma −3.682.684,15 €, favorable para el gasto. Viene de producir 6.989.844 MWh frente a 7.128.000 MWh presupuestados, que en producción es desfavorable. No se imputa a nadie, salvo la parte de los días de parada de más de la recarga, que va a su proyecto (R11).

## Pregunta 4 · La desviación de la recarga de 2025

La recarga de 2025 costó 23.730.000,00 € frente a los 19.250.000,00 € de su proyecto: se desvió 4.480.000,00 €, desfavorable.

- **Días de más:** 42 días de parada frente a 35 presupuestados. Los 7 días de más cuestan 3.850.000,00 € al coste por día presupuestado (desfavorable).
- **Coste por día:** pasó de 550.000,00 € a 565.000,00 €. Por los días reales son 630.000,00 € (desfavorable).

Aparte, sin sumarla a la desviación porque no es un gasto de la central: los días de más dejaron de producir 151.200 MWh. Valen 8.130.024,00 € al precio medio real del mes en que cayeron (octubre de 2025, 53,77 €/MWh).

Como referencia, la recarga de 2024 costó 21.280.000,00 € frente a 20.900.000,00 € de su proyecto, en 38 días (560.000,00 € por día).

## Pregunta 5 · El coste del MWh

El MWh costó 61,36 € en 2024 y 65,43 € en 2025, con el gasto y los MWh de todo el año. De la subida de 4,07 €/MWh, 1,04 € vienen de Enresa. El resto, 3,04 €, viene de las demás partidas.

La misma subida, partida por su causa en el orden de R4: 3,05 € vienen de gastar más y 1,03 € de producir menos. Producir menos sube el coste por MWh aunque el gasto no cambie. La parte de producir se mide con el gasto de 2024; la de gastar, con los MWh de 2025 (reglas, apartado 6).

| Componente | 2024 (€/MWh) | 2025 (€/MWh) |
|---|---:|---:|
| Combustible | 6,10 | 6,10 |
| Tributos | 25,45 | 27,23 |
| Operación y mantenimiento | 16,67 | 17,83 |
| Amortización | 13,14 | 14,27 |
| Total | 61,36 | 65,43 |
| De los tributos, Enresa | 9,22 | 10,26 |

La prestación a Enresa costó 7,90 €/MWh hasta junio de 2024 y 10,26 €/MWh desde julio, por el cambio de tarifa del 01/07/2024.

Cada mes, con sus días de parada:

| Mes | Días de parada | Coste por MWh |
|---|---:|---:|
| enero de 2024 | 0 | 53,89 € |
| febrero de 2024 | 0 | 54,91 € |
| marzo de 2024 | 31 | sin MWh |
| abril de 2024 | 7 | 66,83 € |
| mayo de 2024 | 0 | 53,52 € |
| junio de 2024 | 0 | 54,29 € |
| julio de 2024 | 0 | 58,21 € |
| agosto de 2024 | 0 | 56,61 € |
| septiembre de 2024 | 0 | 58,44 € |
| octubre de 2024 | 0 | 57,86 € |
| noviembre de 2024 | 0 | 59,34 € |
| diciembre de 2024 | 0 | 57,69 € |
| enero de 2025 | 0 | 58,27 € |
| febrero de 2025 | 0 | 62,90 € |
| marzo de 2025 | 0 | 58,03 € |
| abril de 2025 | 0 | 59,69 € |
| mayo de 2025 | 0 | 58,52 € |
| junio de 2025 | 0 | 63,62 € |
| julio de 2025 | 0 | 58,56 € |
| agosto de 2025 | 0 | 57,88 € |
| septiembre de 2025 | 16 | 115,93 € |
| octubre de 2025 | 26 | 293,74 € |
| noviembre de 2025 | 0 | 59,70 € |
| diciembre de 2025 | 0 | 58,92 € |

Septiembre y octubre de 2025 producen poco por la recarga, así que su coste por MWh sale alto. No se comparan con un mes sin parada. Marzo de 2024 estuvo entero en parada: no tiene coste por MWh y su gasto entra en el del año.

## Pregunta 6 · El presupuesto de 2026

Con el factor de carga real de 2024 y 2025, 0,9022, la central produciría 7.903.555 MWh en 2026. Son un 0,2 % más que los 7.884.000 MWh de la plantilla, que usa el 0,90 presupuestado.

| Escenario | Presupuesto del caso | Plantilla que llega | Diferencia |
|---|---:|---:|---:|
| Base, cierre en 2029 | 480.226.508,44 € | 476.860.296,70 € | 3.366.211,74 € |
| Prórroga, cierre en 2034 | 424.670.952,88 € | 421.304.741,14 € | 3.366.211,74 € |
| Prórroga sin el impuesto del 7 % | 393.530.804,92 € | 390.241.638,58 € | 3.289.166,34 € |

El presupuesto del caso queda por encima de la plantilla en 3 de los 3 escenarios. La mayor parte de la diferencia está en el mantenimiento ordinario: en el escenario base, 38.760.327,48 € frente a 35.700.000,00 € de la plantilla, porque sale del real de 2025 más un 2 % (R10).

Diferencia frente a la plantilla por clase, en el escenario base:

| Clase | Centro | Caso | Plantilla | Diferencia |
|---|---|---:|---:|---:|
| Prestación a Enresa | ESTR | 81.062.017,20 € | 80.861.457,60 € | 200.559,60 € |
| Ecotasa | ESTR | 52.558.637,96 € | 52.428.600,00 € | 130.037,96 € |
| Impuesto sobre el valor de la producción | ESTR | 31.140.147,96 € | 31.063.102,56 € | 77.045,40 € |
| Combustible consumido | OPER | 48.211.682,94 € | 48.092.400,00 € | 119.282,94 € |
| Impuesto sobre el combustible gastado | ESTR | 39.005.052,60 € | 39.005.052,60 € | 0,00 € |
| Tasa del CSN | ESTR | 5.299.683,90 € | 5.299.683,90 € | 0,00 € |
| Personal | OPER | 45.641.315,25 € | 45.900.000,00 € | −258.684,75 € |
| Mantenimiento ordinario | MANT | 38.760.327,48 € | 35.700.000,00 € | 3.060.327,48 € |
| Servicios y seguros | ESTR | 30.637.643,10 € | 30.600.000,00 € | 37.643,10 € |
| Mantenimiento en parada | MANT | 0,00 € | 0,00 € | 0,00 € |
| Amortización de la instalación y las inversiones | ESTR | 100.000.000,00 € | 100.000.000,00 € | 0,00 € |
| Amortización de la revisión | ESTR | 7.910.000,04 € | 7.910.000,04 € | 0,00 € |
| Baja de la revisión anterior | ESTR | 0,00 € | 0,00 € | 0,00 € |

Lo variable se reparte por las horas de cada mes: sí. La operación y el mantenimiento salen del real de 2025: sí. Entre escenarios solo cambian sus entradas: sí. El detalle por mes está en el JSON, en `presupuesto_2026.filas`.

## La cifra que mide valor

El 46,0 % de la desviación de 2025, sumada sin signo, depende de la gestión de la central. Al lado va la desviación de volumen que no depende de la gestión: 5.200.070,15 € sin signo, que viene de producir distinto.

La cifra suma las desviaciones sin signo: mide cuánto se movió el gasto, no cuánto se pasó. La desviación neta del gasto de 2025 frente al presupuesto es de 1.887.201,39 €, desfavorable (pregunta 3).

Su rango: sin las desviaciones de los fijos que no pasan el umbral, que nadie tiene que explicar, depende de la gestión el 39,2 %. Esas desviaciones suman 1.232.582,50 € sin signo y salen de lo que depende y del total (R5).

Los días de parada de más de la recarga cuentan una sola vez, en neto (R5): su coste de 3.850.000,00 € se compensa con los 4.069.472,40 € que no se gastaron al no producir esos días, porque tienen la misma causa. El Organismo Internacional de Energía Atómica cuenta la energía perdida por alargar una parada programada como pérdida bajo el control de la dirección de la planta.

| Tipo de desviación, sin signo | ¿Depende de la gestión? | Euros |
|---|---|---:|
| Precio del combustible consumido | sí | 0,00 € |
| Gasto de los fijos y escalonados, salvo la tasa del CSN y el impuesto sobre el combustible gastado | sí | 4.232.903,56 € |
| Días de más de la recarga, en neto: su coste menos el gasto que no se hizo al no producir | sí | 219.472,40 € |
| Recarga, por el coste por día | sí | 630.000,00 € |
| Volumen de las cuatro variables, el resto | no | 5.200.070,15 € |
| Precio de Enresa, ecotasa e impuesto del 7 % | no | 766.688,69 € |
| Tasa del CSN e impuesto sobre el combustible gastado | no | 0,00 € |
| Total | | 11.049.134,80 € |

Cada desviación se toma sin signo por clase, centro y mes. El mantenimiento en parada y la amortización de la revisión de noviembre y diciembre van con la recarga: no se cuentan otra vez como fijos. Con el signo quitado por año saldría el 85,8 %, porque un mes favorable taparía uno desfavorable de la misma partida.

## Lo que no saca conclusión

- Pregunta 4: recarga de 2024, partida en días y coste por día.
- Pregunta 5: marzo de 2024, sin coste por MWh: no produjo.
- Ninguna pregunta compara grupos con el total, así que no hay mínimo de casos por grupo.

## Validaciones

- cada pregunta tiene su planteamiento completo: sí.
- cada cifra dice su población, sus filas y su periodo: sí.
- cada cifra tiene su segunda vía y coinciden: sí.
- ninguna conclusión sale de un grupo por debajo del mínimo: sin calcular (no aplica: no se comparan grupos).
- cada resultado lleva su referencia: sí.
- las comprobaciones tienen su resultado o su motivo: sí.
- dos ejecuciones seguidas dan las mismas cifras: sí.
- el script no lleva ninguna comprobación con el resultado escrito: sí.
- data/raw/ no cambia: sí.

## Parámetros usados

- fecha de referencia: 31/12/2025 (reglas de negocio §5: el último extracto de data/raw/, contrastado con el corte del manifiesto).
- umbral de explicación: 5 % del flexible y 100.000 € a la vez, sin signo (R1).
- tarifas presupuestadas: Enresa 10,2564; ecotasa 6,65; combustible 6,1 €/MWh; impuesto del 7 % por el precio presupuestado del mes (R3; data/parametros/tarifas.csv).
- actividad presupuestada: 1.000 MW; factor 0,90; parada del 15/09 al 19/10/2025 (R3 y §5; data/parametros/paradas_presupuestadas.csv).
- parada real de 2025: del 15/09 al 26/10/2025 (los días de parada de la operación de cada mes).
- coeficiente fiscal: 3 % por los meses en servicio entre 12 (R9).
- operación y mantenimiento de 2026: real de cada mes de 2025 por 1,02 (R10).
- tasa del CSN de 2026: 5.299.683,90 € en dozavas partes (CN-06 2.3).
- impuesto sobre el combustible gastado: el del último mes del extracto, que reparte en 18 meses el ciclo de la última recarga (CN-06 2.3; versión 1.1).
- fecha de cierre por escenario: base 31/12/2029; prórrogas 31/12/2034 (reglas de negocio §5 y R10).
- nivel en que se quita el signo: clase_coste, centro_coste, mes (R5).
- mínimo de casos por grupo: no se usa (planteamientos: no hay grupos).
- confianza del intervalo: no se usa (planteamientos: no hay grupos).

## Datos personales

No existe docs/fuentes/proteccion-datos.json: los datos no pasaron por la protección, porque el caso no tiene datos personales (reglas de negocio §9). Los responsables de los centros van por su cargo, de dim_centro_coste. Este cálculo no usa ni deja ninguna columna con datos de personas.

## Límites

- la segunda vía de los recuentos de meses recuenta las comprobaciones con otro bucle; no rehace cada comprobación por otro camino
- la amortización fiscal acumulada antes de 2024 pasa del 3 % anual; cómo se deduce lo que queda de una revisión al darla de baja no está resuelto: afecta solo al ajuste fiscal (reglas de negocio §13)
- la función estándar no modela el periodo máximo de la tabla, la libertad de amortización ni otros métodos
- precio y cantidad: favorable no siempre es bueno; un gasto de menos puede ser trabajo que no se hizo
- precio y cantidad: un ahorro en un centro puede ser gasto en otro; el cálculo va partida a partida
- la desviación de volumen no se imputa a nadie, salvo la de los días de más de la recarga, que va a su proyecto (R11)
- la energía que no se produjo usa el factor presupuestado del 0,90 y el precio real del mes, como supuestos aprobados (R7); no es un gasto de la central
- la recarga de 2024 no se parte en días y coste por día: los datos no traen sus días presupuestados
- septiembre y octubre de 2025 producen poco por la recarga: su coste por MWh sale alto y no se compara con un mes sin parada
- el precio de la energía de 2026 es el de la plantilla, porque no hay otra previsión (R10); si la empresa da otra, cambia el impuesto del 7 %
- el impuesto del 7 % es el que fijaba la ley a 31/12/2025, la fecha del caso; el Real Decreto-ley 18/2026, de 29 de junio, lo cambió después y no se usa
- la tabla de favorable y desfavorable de las reglas (§6) no tiene fila para un presupuesto frente a otro: la diferencia con la plantilla se dice por encima o por debajo
- puede subir sin que nada mejore: si la central produce lo presupuestado, toda la desviación pasa a ser de gestión; por eso va con la desviación de volumen al lado (ficha, apartado 6)
- el reparto del gasto entre centros y el de la recarga, mitad gasto y mitad revisión, son supuestos sin fuente (reglas de negocio §13)
- las cifras del JSON van sin redondear; el informe las redondea la mitad hacia arriba
