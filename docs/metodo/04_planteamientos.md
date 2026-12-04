---
titulo: Planteamientos del caso · qué se calcula en cada pregunta, sobre qué filas, contra qué se compara y qué caso tiene que fallar
estado: aprobado por la persona responsable el 02/12/2026; su aprobación es también el permiso para los scripts 05 a 07 y sus pruebas
fecha_documento: 2026-12-02
dueno: dirección económico-financiera (decide) · equipo de análisis de datos (redacta)
fuentes: `../negocio/01_ficha_del_caso.md` 1.11 (apartados 1, 5 y 6); `../negocio/reglas-negocio.md` 1.10; `../negocio/01_variables_y_restricciones.md` (CN-06) apartados 2.3 y 7.3; `../modelo/modelo-datos.md` apartado 11; `../../data/processed/`; la auditoría del cierre del ETL
---

# Planteamientos · Control de gestión de una central nuclear

**En resumen.** Cada una de las seis preguntas se calcula con una regla ya aprobada. Aquí queda escrito, antes de
calcular, sobre qué filas, contra qué se compara, qué cifra se espera y qué caso de prueba tiene que salir en rojo.
Ninguna pregunta compara grupos con el total, así que no hay mínimo de casos por grupo: todas son cálculos que se cuadran
al céntimo por dos vías (R12). Toda comparación con el presupuesto lleva su favorable o desfavorable. Toda cifra se
calcula con todos sus decimales (reglas, apartado 6).

## Lo común a las seis

- **Periodo:** los meses cerrados; con los datos de hoy, de enero de 2024 a diciembre de 2025, los 24. Las desviaciones, solo en 2025, el único año
  con presupuesto de gasto. El presupuesto de 2026, en sus tres escenarios.
- **Fecha de referencia:** el último día del mes del último extracto de SAP, contrastado con el corte del manifiesto
  (reglas, apartado 5); con los datos de hoy, el 31/12/2025.
- **Segunda vía:** cada cifra que se entrega sale en Python y en Power BI, cuadrada al céntimo. Python parte de las tablas
  de `data/processed/`; Power BI, de sus medidas sobre el modelo.
- **Orden:** el análisis exploratorio va antes del cálculo. Si cambia alguna cifra que se espera aquí, se dice en este
  documento antes de calcular.
- **Lo que no se calcula:** la cuota del impuesto sobre sociedades, que pagan los socios; el resultado de la central, que
  no vende; la caja.

## Las seis preguntas

| # | Qué decide | Filas | Medida (regla) | Contra qué se compara | Cifra que se espera | Caso que tiene que salir en rojo |
|---:|---|---|---|---|---|---|
| 1 | si cada mes se da por cerrado | el extracto de los 24 meses, la operación y los maestros | las seis comprobaciones del cierre (R8) | la suma de cada fichero de SAP | 24 de 24 meses cerrados; el extracto suma 975.891.010,70 € | un mes al que le falta un apunte y sale cerrado; un mes sin la dozava del CSN |
| 2 | si los proyectos quedan liquidados; el ajuste fiscal | los elementos de proyecto de cada mes; los siete activos en 2024 y 2025 | R8, comprobaciones 4 a 6; amortización contable y fiscal con el prorrateo por meses (R9) | la tabla fiscal que llega, 11 pares de activo y año | 0 de 168 elementos y meses con saldo; el ajuste con prorrateo sube 699.387,50 € sobre el de la tabla | una revisión con dos meses en servicio que toma el 3 % del año entero; una revisión anterior que no se da de baja el mes de la recarga |
| 3 | qué desviación se explica y a quién | las 156 combinaciones de clase, centro y mes de 2025 | umbral frente al flexible (R1); presupuesto flexible (R3); los cuatro tipos (R4); lo que va con la recarga (R6) | el umbral; volumen más precio da la total en cada variable | 16 pasan el umbral: 13 se piden al centro y 3 van con la recarga; el precio del impuesto del 7 %, 297.383,09 € | el umbral aplicado frente al estático; el mantenimiento en parada de octubre pedido al centro |
| 4 | cuánto se desvió la recarga de 2025 y por qué | el proyecto de la recarga por elemento y mes; los días de la operación | eficiencia y coste por día (R6); la energía que no se produjo, aparte (R7) | el presupuesto del proyecto, 19.250.000 € para 35 días | 4.480.000 €: 3.850.000 € por siete días de más y 630.000 € por el coste por día; al lado, 151.200 MWh no producidos, que valen 8.130.024 € al precio de octubre | los días contados hasta el primer día de marcha, que da 43; la energía que no se produjo sumada a la desviación de gasto |
| 5 | cuánto cuesta el MWh y qué lo mueve | el gasto de los tres centros por clase y mes; los MWh de los 23 meses que los tienen | coste por MWh y sus cuatro componentes (reglas, apartado 6) | el mismo componente en el otro año; el cambio de tarifa de Enresa del 01/07/2024 | 61,36 € en 2024 y 65,43 € en 2025; marzo de 2024 sin cifra mensual | marzo de 2024 con un coste por MWh de cero o infinito; el coste del año como media de los doce meses |
| 6 | cuánto presupuestar en 2026 por partida, mes y escenario | el real de 2024 y 2025 por clase y mes; la operación; los activos; el precio de la energía de la plantilla | R10 (abajo) | el presupuesto de 2026 que llega, por clase, mes y escenario | por encima de la plantilla en el mantenimiento ordinario, que la plantilla deja un 6,1 % por debajo del real de 2025; un 0,25 % más de MWh que la plantilla | el año repartido entre doce; la operación y el mantenimiento sobre el presupuesto de 2025; una fórmula que cambia de un escenario a otro |

### Lo que añade cada pregunta

**Pregunta 2.** La amortización fiscal de cada año es la menor entre la contable y el 3 % del coste por los meses en
servicio entre 12, desde el mes siguiente al alta hasta el de la baja. El ajuste con prorrateo se da como hallazgo: la
tabla que llega no se toca. Por revisión y año, la subida es de 216.562,50 € en la de 2022 y de 106.400 € en la de 2024
durante 2024. En 2025 suma 79.800 € en la de 2024 y 296.625 € en la de 2025. Cada revisión cuenta hasta el mes de
su baja, el de la recarga siguiente.

**Pregunta 3.** De las 16 combinaciones que pasan el umbral, 12 son del mantenimiento ordinario y una del impuesto del
7 % en mayo. Las tres de la recarga (el mantenimiento en parada de octubre y la amortización de la revisión de noviembre
y diciembre, 248.888,90 € por encima de su presupuesto) ya se explican en el proyecto y no se piden al centro.

**Pregunta 4.** La energía que no se produjo es 7 días por 24 horas por 1.000 MW por el factor presupuestado del 0,90.
Los días de más cayeron en octubre de 2025, cuyo precio medio real fue de 53,77 €/MWh. Va al lado de la desviación,
nunca sumada, porque no es un gasto de la central.

**Pregunta 5.** Septiembre y octubre de 2025 producen poco por la recarga, así que su coste por MWh sale alto. Se
enseñan con sus días de parada y no se comparan con un mes sin parada. La subida de 2024 a 2025 se separa en dos
partes. Una viene de la tarifa de Enresa, que pasó de 7,98 a 10,36 €/MWh a mitad de 2024; la otra, del resto. Se parte
también por su causa (reglas, apartado 6). Lo que viene de producir distinto se mide con el gasto de 2024; lo que viene
de gastar distinto, con los MWh de 2025. Caso en rojo: el orden al revés, que reparte la subida de otra forma.

**Pregunta 6.** R10 se aplica así, con las cifras de CN-06:
- lo variable, por la tarifa de cada partida y los MWh de cada mes: 1.000 MW por las horas del mes por el factor de carga
  real de 2024 y 2025, que es 0,9022 (CN-06, apartado 7.3). La plantilla usa el 0,90 presupuestado;
- el impuesto del 7 %, con el precio de la energía de cada mes de la plantilla, porque no hay otra previsión;
- el personal, el mantenimiento ordinario y los servicios y seguros, con el real de cada mes de 2025 más un 2 %. En 2025
  no cambian en los meses de la recarga, así que el reparto por meses del real sirve para un año sin parada;
- la tasa del CSN, 5.299.683,90 € en dozavas partes;
- el impuesto sobre el combustible gastado, 3.250.421 € al mes, el ciclo de la recarga de 2025;
- la amortización de la instalación y las inversiones, con la fecha de cierre de cada escenario; la de la revisión de
  2025, en sus 18 meses;
- sin recarga ni mantenimiento en parada.

El resultado sale en la plantilla de Excel, con los meses en columnas. Al lado va la diferencia con la plantilla que
llega, por clase y mes.

## La cifra que mide valor

De cada 100 € de desviación de 2025, cuántos dependen de la gestión de la central (ficha, apartado 6; R5). Cada
desviación se toma sin signo por clase, centro y mes; después se suman los meses cerrados de 2025 por tipo. Dependen de la gestión
tres: la de precio de las tarifas que no fija la norma; la de los fijos, salvo la tasa del CSN y el impuesto sobre el
combustible gastado; la de la recarga en sus dos partes, con la eficiencia y el volumen de sus días de parada de más sumados en neto, porque tienen la misma causa. La amortización de la revisión de noviembre y diciembre entra con la
recarga y no otra vez con los fijos. Va siempre con la desviación de volumen al lado. Va también con la desviación neta
del año y con su rango: la misma cifra sin los fijos que no pasan el umbral, quitados de lo que depende y del total.
Caso en rojo: el rango que quita esos fijos solo de lo que depende y deja el total entero.

La cifra del reconocimiento, 47,2 € de cada 100, es provisional: se midió antes de las decisiones del 02/12/2026. Se
rehace aquí. Caso en rojo: el signo quitado por año en lugar de por mes, que daba 66,8 €.

## Límites

- La amortización fiscal acumulada antes de 2024 pasa del 3 % anual. Tampoco está resuelto cómo se deduce lo que queda
  de una revisión al darla de baja. Las dos cosas afectan solo al ajuste fiscal de la pregunta 2.
- La pregunta 6 usa el 7 %, el tipo que fijaba la ley a 31/12/2025, y el precio de la plantilla. El Real Decreto-ley
  18/2026, de 29 de junio, cambió después el tipo de 2026 a 2028: es posterior al caso y no se usa.
- El reparto del gasto entre centros y el de la recarga, mitad gasto y mitad revisión, son supuestos sin fuente.
- Las medidas de Power BI por mes que pidió la auditoría del cierre del ETL se hacen con la segunda vía.
- Cambio del 02/12/2026 (reglas 1.7): el ajuste con prorrateo de la pregunta 2 pasa de 648.725,00 € a 699.387,50 €.
  Se había contado cada revisión hasta la fecha de fin del maestro de activos; R9 la cuenta hasta el mes de su baja.
- Cambio del 02/12/2026 (reglas 1.8): el volumen de los días de parada de más de la recarga pasa a depender de la
  gestión, con la definición del OIEA. La cifra que mide valor pasa de 46,47 € a 68,18 € de cada 100. Lo vio el
  auditor del análisis.
- Cambio del 04/12/2026 (reglas 1.11): la eficiencia de la recarga y el volumen de sus días de más se suman en neto;
  antes se contaban dos veces los mismos días. La cifra que mide valor pasa de 68,18 € a 46,00 € de cada 100. El impuesto
  del 7 % de enero a junio de 2024 va sobre la base reducida del Real Decreto-ley 8/2023: el total del extracto baja
  4.420.158,47 € y el MWh de 2024 pasa de 61,98 € a 61,36 €. Lo vieron las revisiones externas del 04/12/2026.
- Cambio del 02/12/2026 (reglas 1.9): la subida del coste por MWh se parte en producir y gastar distinto. La cifra que
  mide valor va con su rango y con la desviación neta. Lo pidió el auditor del análisis.
- Cambio del 04/12/2026 (reglas 1.10): la fecha de referencia sale del último extracto, así que el cierre se repite
  cada mes sin tocar el código. Lo de un año entero sigue la práctica del control de gestión. La conciliación fiscal
  de la pregunta 2 se hace solo con los años cerrados. La subida del coste por MWh de la pregunta 5 compara los mismos
  meses de los dos años. La pregunta 6 se calcula al cerrar diciembre. Con los datos de hoy no cambia ninguna cifra.
