---
codigo: CN-06
titulo: "Variables y restricciones del caso: qué entra en el presupuesto de la central ficticia, con qué valor y de dónde sale; qué límites lo hacen coherente; qué se deja fuera y por qué"
version: "1.7"
fecha: 2026-12-04
estado: horizonte aprobado por la persona responsable el 01/12/2026; lo que recogen las reglas de negocio (CN-09), aprobado con ellas el mismo día; el resto, pendiente de su revisión
clasificacion: uso interno
elabora: equipo de análisis de datos
revisa: control de gestión
aprueba: dirección económico-financiera
---

# Variables y restricciones del caso

**En resumen.** El caso se monta con pocas variables: una central ficticia de un reactor de 1.000 MW, dos años de datos
reales mes a mes (2024 y 2025) y dos presupuestos. El de 2025 sirve para explicar sus desviaciones frente al real; el
de 2026 lleva tres escenarios. Las tarifas y los impuestos salen de la norma. La central, su calendario y sus costes
fijos son supuestos del caso, del orden de las centrales españolas. El real llega como extracciones simuladas de SAP y
el presupuesto como la hoja de Excel con un mes por columna: el trabajo de Power Query, dentro de Power BI, es
recolocar esa información en un modelo en estrella (apartado 6). Sobre esos datos el caso hace tres trabajos del
puesto: el cierre de cada mes, el control del presupuesto con sus desviaciones y el presupuesto del año siguiente
(apartado 7). Lo que no tiene fuente o no hace falta para eso se deja fuera, con su motivo en el apartado 5.

## 1. La central y el horizonte

| Dato | Valor | Tipo | De dónde sale |
|---|---|---|---|
| Nombre | Central Nuclear Meridiana | supuesto | ficticia, sin imitar a ninguna real |
| Reactor | uno, de agua a presión, 1.000 MW brutos | supuesto | del orden de los reactores españoles; coeficiente de Enresa 0,99 |
| Ubicación | una comunidad con ecotasa al tipo catalán | supuesto | es el único tipo autonómico leído en su norma (CN-03) |
| Datos reales | enero de 2024 a diciembre de 2025, por meses | sintéticos | generados con las variables de este documento |
| Presupuesto de 2025 | preparado a finales de 2024 | sintético | se compara con el real de 2025 |
| Presupuesto de 2026 | preparado a finales de 2025, con la norma vigente entonces | sintético | tres escenarios (apartado 4) |
| Fecha de cierre | 31/12/2029 en el escenario base | supuesto | cuatro años desde 2026 |
| Recargas | cada 18 meses: 01/03/2024 y 15/09/2025 | supuesto | ciclo de 18 meses (CSN, CN-04) |

**El horizonte lo aprobó la persona responsable el 01/12/2026.**

**Por qué dos presupuestos.** Para explicar una desviación hace falta el real y el presupuesto del mismo año. Con el
real de 2024 y 2025 y solo el presupuesto de 2026 no habría nada que comparar. El presupuesto de 2025 da el seguimiento;
el de 2026 da los escenarios.

**El calendario de recargas decide qué año tiene parada.** Con un ciclo de 18 meses, 2024 y 2025 tienen una recarga
cada uno. La siguiente cae en marzo de 2027, así que 2026 es un año sin parada. Así el caso tiene los dos tipos de año: con
recarga y sin ella.

## 2. Las variables

### 2.1 La producción

La producción sale de una fórmula con cuatro entradas:

> MWh brutos del mes = 1.000 MW × horas del mes sin parada × factor de carga

- **Horas del mes:** las del calendario. 2024 tiene 8.784 horas por ser bisiesto; 2025, 8.760.
- **Días de parada:** 35 en el presupuesto de 2025 (del 15/09 al 19/10). En el real, 38 en 2024 (del 01/03 al 07/04) y
  42 en 2025 (del 15/09 al 26/10). Una parada se fecha hasta su último día parado (reglas de negocio, apartado 5). El CSN da unos 30 días nominales; la recarga real de Vandellòs II en 2024 duró 46 (CN-04).
- **Factor de carga en los días sin parada:** 90 % en los presupuestos. En el real, un valor por mes alrededor de esa
  cifra. El parque español estuvo en el 83,22 % en 2025, con las paradas dentro.
- **Precio de la energía:** un valor por mes, sintético, alrededor de los 56,3 €/MWh que PwC espera para 2025-2035,
  con más precio en invierno y en verano.

### 2.2 Los gastos variables

| Partida | Inductor | Tarifa | Fuente |
|---|---|---|---|
| Prestación a Enresa | MWh brutos del mes | 7,98 €/MWh hasta el 30/06/2024 y 10,36 €/MWh desde el 01/07/2024, por 0,99 | Real Decreto 750/2019 y Real Decreto 589/2024 |
| Ecotasa | MWh brutos del mes | 6,65 €/MWh | Ley catalana 5/2020 y Decreto ley 4/2022 |
| Impuesto sobre el valor de la producción | ingresos de la energía (MWh × precio) | 7 % | Ley 15/2012; Iberdrola lo aplicó entero en 2025 |
| Combustible consumido | MWh brutos del mes | 6,1 €/MWh | media de PwC para 2025-2035 |

El cambio de tarifa de Enresa a mitad de 2024 es real: la tarifa efectiva pasa de 7,9002 a 10,2564 €/MWh. No sale en
la comparación con el presupuesto, porque el de 2025 ya lleva la tarifa nueva. Sí explica por qué el coste por MWh de
2025 sube frente al de 2024 sin que la central haya hecho nada distinto.

### 2.3 Los gastos escalonados y los fijos

- **Impuesto sobre el combustible gastado:** se sacan 60 elementos por recarga. Cada uno pesa 445,263 kg: 211,5 t
  de uranio entre 475 elementos (Foro Nuclear). Los 26.715,79 kg de una recarga a 2.190 €/kg dan 58.507.578,95 € por
  ciclo (Ley 15/2012, art. 17 bis). En el gasto se reparte entre los 18 meses del ciclo: 3.250.421,05 € al mes. El
  peso se usa sin redondear: con 445,26 kg el ciclo saldría 414,95 € más bajo.
- **Parada de recarga:** días de parada por 550.000 € al día en el presupuesto. Es un supuesto del orden de la recarga
  de Vandellòs II, 24,7 M€ en 46 días, unos 543.478 € al día. El coste por día real sale distinto en cada recarga. Va a
  un proyecto por recarga (CN-07) y se reparte así, como supuesto sin fuente:
  - la mitad es mantenimiento que solo conserva: gasto del año, en el centro de mantenimiento;
  - la otra mitad es revisión periódica: se activa y se amortiza en los 18 meses hasta la siguiente recarga (PGC,
    norma 3.ª g). Al llegar la siguiente, lo que quede se da de baja.
- **Tasa del CSN:** la cuota de 2022 para un reactor único de más de 500 MW, 5.092.892,06 €, actualizada con un 1,01
  cada año. Quedan 5.195.259,19 € en 2024, 5.247.211,78 € en 2025 y 5.299.683,90 € en 2026. Se reparte en dozavas
  partes.
- **Operación y mantenimiento:** 110 M€ en el presupuesto de 2025. Para 2026, el real de 2025 con una subida del 2 %
  (reglas de negocio, R10). Incluye plantilla,
  mantenimiento ordinario, servicios y seguros.
- **Amortización:** lo que queda por amortizar al 1 de enero, dividido entre los años hasta el cierre. La inversión de
  cada año se suma a lo pendiente del año siguiente. Con 30 M€ de inversión al año salen 86,5 M€ en 2024, 92,5 M€ en
  2025 y 100 M€ en 2026. Con la prórroga a 2034, la de 2026 baja a 44,4 M€. La revisión de cada recarga se amortiza
  aparte, en sus 18 meses. La amortización fiscal sigue la tabla de la Ley 27/2014 (CN-07, apartado 5).

### 2.4 La inversión

La inversión entra como un proyecto al año de 30 M€, la cifra que el director de ANAV dio por grupo (CN-03). Incluye
las modificaciones de diseño que se hacen durante la recarga. Se liquida a activo en curso y empieza a amortizarse al
año siguiente. La elección de proyectos queda fuera (apartado 5).

## 3. Las restricciones

Cada una tiene su motivo. Sin ellas los datos podrían salir imposibles para una central.

1. **La producción del mes no pasa de la potencia por las horas del mes.** Es un límite físico.
2. **Un día de parada produce cero.** El factor de carga se aplica solo a los días sin parada y no pasa del 100 %.
3. **Hay una recarga cada 18 meses.** Un año tiene una o ninguna. El mantenimiento de la parada solo aparece el año que
   toca; la revisión se amortiza en los 18 meses del ciclo.
4. **Una parada presupuestada no baja de 30 días**, la duración nominal que da el CSN.
5. **Las tarifas y los impuestos los fija la norma.** El controller no los decide. Cambian en su fecha legal, como Enresa
   el 01/07/2024, o en un escenario.
6. **El impuesto sobre el combustible gastado va por ciclo.** Los kilos son los elementos descargados por su peso.
7. **La amortización deja a cero lo pendiente en la fecha de cierre.** Nunca sale negativa.
8. **Solo se comparan meses cerrados.** Un mes con presupuesto y sin real daría una desviación del −100 % (guía de
   control de gestión de referencia, apartado 11).
9. **Todo cuadra.** El año es la suma de sus doce meses; el ingreso es MWh por precio; cada partida variable es su
   inductor por su tarifa.
10. **Un escenario cambia las entradas, nunca las fórmulas.**
11. **Cada apunte va a un solo objeto:** un centro de coste o un elemento de proyecto. Si contara en los dos, el gasto
    saldría dos veces (CN-07).

## 4. Los escenarios y las sensibilidades

**Tres escenarios para 2026:**

- base: cierre el 31/12/2029 e impuesto sobre el valor de la producción al 7 %;
- prórroga: cierre el 31/12/2034, que baja la amortización a 44,4 M€;
- prórroga sin el impuesto del 7 %: la propuesta fiscal del PP.

**Sensibilidades:** el factor de carga del 85 % al 95 % y el precio de la energía. En el presupuesto de 2025 se añade
la de los días de parada.

## 5. Lo que no se usa y por qué

Cada punto viene de las propuestas recopiladas o de una partida documentada que el caso deja fuera.

- **Venta con contrato a precio fijo, como el 75 % a precio fijo y el 25 % a mercado.** Una central española la explota
  una agrupación sin margen propio; cada socio vende su parte (CN-01). Los contratos de los socios no están en las
  fuentes. El caso valora la energía al precio de mercado para calcular el resultado y el impuesto del 7 %, y el README
  lo dice.
- **Datos por horas y temperatura del agua de refrigeración.** El presupuesto es mensual. Ninguna pregunta del caso
  necesita la hora.
- **Paradas no programadas como variable aparte.** Ya están dentro del factor de carga. Separarlas contaría dos veces
  los mismos días.
- **Monte Carlo y Solver.** El alcance se redujo a la conexión con SAP, el cierre, el control del presupuesto y el
  presupuesto siguiente, así que las dos herramientas quedan fuera. Los
  percentiles de Monte Carlo tampoco servirían como escenarios: un percentil del resultado es una salida, no un juego
  de hipótesis.
- **La elección de proyectos de inversión.** Era el ejemplo del Solver. La inversión queda como un importe al año que
  alimenta la amortización.
- **El coste nivelado de la energía (LCOE).** Reparte el coste de toda la vida de la central. Para seguir el mes sirve
  el coste por MWh.
- **Un reparto de centros de coste con fuente.** Ninguna fuente dice cómo se reparte la operación y el mantenimiento
  entre centros. El extracto de SAP necesita un objeto en cada apunte, así que el caso usa tres centros y los proyectos
  de CN-07 con un reparto supuesto. Las preguntas se siguen contestando por partida.
- **Impuesto sobre los residuos radiactivos.** La ley da el tipo, pero ninguna fuente da los metros cúbicos que
  acondiciona una central al año.
- **Los «otros» tributos de PwC, 3,07 €/MWh.** Incluyen la tasa del CSN, que el caso calcula aparte, sin desglose del
  resto. Sumarlos la contaría dos veces. Por eso el coste del caso queda por debajo de la media de PwC.
- **Seguros como partida propia.** No hay primas en las fuentes. Quedan dentro de la operación y el mantenimiento.
- **Las cuotas reales del CSN de 2023 a 2026.** No se han encontrado. Se usa la de 2022 con el coeficiente 1,01 de cada
  año como supuesto.
- **Un tipo del impuesto del 7 % distinto en 2026.** El caso se sitúa en el cierre de diciembre de 2025, cuando la ley
  fijaba el 7 % también para 2026. El Real Decreto-ley 18/2026, de 29 de junio, cambió después el tipo de 2026 a 2028:
  es posterior al caso y no se usa.
- **La caja.** El caso trabaja con el gasto de cada mes. Los plazos de pago (Enresa en tres meses, el combustible
  gastado a cuenta en junio y en diciembre) quedan fuera.
- **La energía neta.** Todo va en bruto, que es la base de Enresa. El consumo propio de la central no tiene fuente.
- **El combustible por elemento y quemado.** Se usa la media de 6,1 €/MWh. El método de Iberdrola está explicado en
  CN-02, pero pide datos de cada elemento que el caso no necesita.
- **Errores sembrados a propósito para lucir la limpieza.** El problema que hay que resolver está en la
  forma de los datos, no en su suciedad. El caso no siembra errores. Power Query sí comprueba lo que comprobaría con
  cualquier extracción: el tipo de cada columna, las fechas y los decimales en formato español, que no falte ningún mes
  y que el total cuadre con el del fichero.

## 6. Cómo llegan los datos y qué hace Power Query

El problema que hay que resolver es este: la información sale de SAP y del Excel con una forma pensada para
leerla, no para analizarla. Hay que recolocarla. Las extracciones de SAP son simuladas.

**Lo que llega:**

- El real, de SAP: un fichero por mes con las partidas individuales del gasto, 24 ficheros en una carpeta. Cada fila
  es un apunte: fecha, documento, clase de coste, centro de coste o elemento de proyecto, texto e importe. Las columnas
  son las de un extracto de partidas individuales de SAP, que trae las dos.
- Los maestros, de SAP: las clases de coste, con su grupo (variable, escalonado, fijo, tributo o amortización); los
  tres centros de coste con su árbol (CN-07, apartado 4); los proyectos de recarga y de inversión con sus elementos
  PEP. Los códigos son del caso, no del plan contable.
- El presupuesto, de la plantilla de Excel: una fila por clase de coste, centro y escenario, con los doce meses en
  doce columnas. Es la forma en que se lee y se aprueba un presupuesto.
- La operación y el mercado: una fila por mes con los días de parada, el factor de carga, los MWh brutos y el
  precio. En una central esto sale del sistema de la planta, no de SAP.

**Lo que hace Power Query, en este orden:**

1. **Anexar los 24 meses del real** desde la carpeta, con los mismos pasos para el mes que llegue después.
2. **Poner cada columna en su tipo** y comprobar las fechas, los decimales y que estén los 24 meses.
3. **Anular la dinamización del presupuesto:** los doce meses en columnas pasan a doce filas, con una columna para el
   mes y otra para el importe. Sin este paso el presupuesto no se puede comparar con el real mes a mes.
4. **Agrupar el real por mes, clase de coste y centro**, para que tenga el mismo grano que el presupuesto.
5. **Montar el modelo en estrella:** los hechos del real, del presupuesto y de la operación alrededor del calendario,
   las clases de coste y los centros.
6. **Cuadrar:** el total del real en Power BI contra el total de los ficheros de SAP; el del presupuesto, contra el de la
   plantilla.

El paso 3 sigue la guía de control de gestión de referencia, que pone «anular la dinamización» entre las tareas de
Power Query.

**En Excel**, sin Power Query, el fichero de SAP se abre en una hoja y la plantilla lo lee con SUMAR.SI.CONJUNTO, la
función de control que cita la guía de referencia (apartado 10). Así Excel sirve para preparar el presupuesto y para
comprobar a mano un mes; el modelo de todos los meses vive en Power BI.

**Quién genera qué:** Python genera las extracciones de SAP, los maestros y la operación. La plantilla de Excel calcula el presupuesto. Power BI lo une todo con Power Query.

## 7. El trabajo del caso

El 01/12/2026 el alcance se redujo a la conexión de SAP con Excel y Power BI más tres trabajos de control de gestión. Lo
que hace cada uno sale de la guía de control de gestión de referencia (apartados 3 a 5 y 9), aplicada a una central.

### 7.1 El cierre de cada mes

1. **Bajar el extracto del mes** y dejarlo en la carpeta. Power Query lo anexa al resto.
2. **Comprobar que están los gastos que se devengan cada mes aunque no se paguen:** Enresa, que se devenga el último
   día del mes y se paga en los tres siguientes; la ecotasa; el impuesto del 7 %; la dozava del CSN; la parte del
   combustible gastado; la amortización. Si falta uno, el mes sale bajo y el siguiente alto.
3. **Comprobar que ningún apunte va sin centro de coste.**
4. **Cuadrar** el total de Power BI con el total del extracto de SAP. Si no cuadra, el informe no sale.
5. **Comprobar los proyectos:** que el de la recarga se ha liquidado al terminar la parada, con el mantenimiento a gasto
   y la revisión a activo; que la revisión anterior se ha dado de baja; que un proyecto de inversión terminado ha pasado
   a activo, porque si no, no se amortiza.
6. **Marcar el mes como cerrado.** Desde ese momento entra en la comparación con el presupuesto.

### 7.2 El control del presupuesto cada mes

- Real frente a presupuesto, del mes y acumulado, por partida y por centro.
- Lo variable se compara con el presupuesto flexible: la tarifa por los MWh reales. Así se separa lo que se debe a
  producir distinto (volumen) de lo que se debe a pagar o consumir distinto por MWh (precio o eficiencia).
- La parada de 2025: 42 días reales frente a 35 presupuestados. Se mide en el proyecto de la recarga y se separa lo
  que viene de los días de más y lo que viene del coste por día, con la energía que no se vendió.
- Qué desviaciones se explican: las que pasan un umbral en porcentaje y en importe, que fija la empresa. Cada
  explicación dice qué pasó, si se repetirá y qué se hace. Un favorable también se explica.
- La reprevisión: el real acumulado más el presupuesto de los meses que quedan, reestimado si ya se sabe que
  cambia. Se hace al cierre de cada trimestre y se guarda con su fecha.

**Lo que se sabe del umbral (búsqueda del 01/12/2026).** No hay una cifra oficial ni de la industria: cada empresa fija
la suya. Las fuentes de práctica coinciden en cuatro cosas:

- se usan las dos condiciones, un porcentaje y un importe, porque el porcentaje solo salta con partidas pequeñas y
  el importe solo no ve cambios grandes en partidas pequeñas;
- se fija antes de ver los datos, porque elegirlo después decide qué desviaciones se miran;
- se aplica sobre el presupuesto flexible, para que la producción distinta no dé desviaciones falsas;
- las cifras que se citan son ejemplos, no normas: 5 % o 5.000 dólares en una guía de Xero; 10 % y 5.000 dólares
  en la política de la Universidad de Washington; 15 % en la liquidación de 2015 de un consorcio municipal de
  Barcelona.

**El umbral del caso: 5 % y 100.000 € a la vez.** Se pidió el 01/12/2026 uno coherente y explicado. Se aplica así:

- Se explica la desviación de una clase de coste y un objeto en un mes cerrado que pase a la vez del 5 % de su
  presupuesto flexible y de 100.000 €, tomada sin signo: el gasto de menos también se explica.
- **El 5 %** es el porcentaje más citado en las fuentes y el que usó el control presupuestario de Coureval
  (repositorio `control-presupuestario-gestion`).
- **Los 100.000 €** guardan la proporción de ese proyecto. Allí, 5.000 € eran el 0,34 % del presupuesto de un mes
  (1.468.173 € de mediana). El presupuesto de 2025 de esta central es de unos 38 M€ al mes; su 0,34 % son unos
  130.000 €. Se redondea a la baja, a 100.000 €, para que sea una cifra fácil de recordar y algo más exigente.
- La parada se explica siempre, pase o no el umbral, porque sus días mueven a la vez el gasto de la parada y la
  energía que no se vende. Las fuentes de práctica admiten explicar algo por debajo del umbral cuando importa.
- Se fija ahora, antes de generar los datos, como piden las fuentes.

Cifras calculadas con código el 01/12/2026: la mediana de Coureval sale del fichero
[data/raw/presupuesto.csv](https://github.com/jleonceo/control-presupuestario-gestion/blob/main/data/raw/presupuesto.csv) de su repositorio; el gasto
mensual de esta central, de las variables de los apartados 2.1 a 2.3 para el presupuesto de 2025.

### 7.3 El presupuesto del año siguiente

- Se prepara a finales de 2025 para 2026, partiendo del real de 2024 y 2025: el factor de carga, el coste por día de
  parada y la operación y el mantenimiento.
- El calendario de recargas manda: 2026 no tiene parada.
- Lo variable se presupuesta por inductor y tarifa, partida a partida. La operación y el mantenimiento, sobre el
  real de 2025 con la subida del 2 % (reglas de negocio, R10).
- Se reparte por meses según cuándo se gasta: los MWh según las horas de cada mes, el CSN en dozavas partes. Nunca
  el año entre doce.
- Lleva los tres escenarios del apartado 4.
- Sale de la plantilla de Excel con los meses en columnas. Power Query lo gira para compararlo con el real
  (apartado 6).

## Límites

- La central es ficticia. Sus valores marcados como supuesto son del orden de las centrales españolas; no describen
  ninguna.
- Las cifras de la norma son las leídas en CN-03. Las de 2023 a 2026 del CSN y los metros cúbicos de residuos no están
  en las fuentes.
- El reparto del gasto fijo entre los tres centros de coste es un supuesto, sin fuente.
- El reparto de la recarga, mitad mantenimiento y mitad revisión activada, es un supuesto. La norma y las cuentas de EDF
  activan las revisiones periódicas; ninguna fuente da el reparto (CN-07).
- El comando para pasar los meses a filas está en Power Query como «Anular dinamización de columnas» (ayuda de
  Microsoft en español).
- La forma exacta en que SAP exporta cada informe no se ha visto en pantalla. Las
  extracciones del caso son simuladas.

## Fuentes

- Documentos CN-01 a CN-05 de este caso.
- Las propuestas de estructura y flujo de trabajo recopiladas el 01/12/2026.
- El control presupuestario de Coureval (repositorio `control-presupuestario-gestion`): las columnas de su extracto de
  SAP. Una guía de control de gestión de referencia, apartados 3 a 5, 9, 10 y 11.
- Umbral de desviación: Spendesk, «Análisis de las desviaciones presupuestarias»; Numeric, «Budget variance»; Xero,
  guía de análisis de desviaciones; Universidad de Washington, política de explicación de desviaciones; AAT, guía de
  investigación de desviaciones; Consorci Casa Àsia, liquidación del presupuesto de 2015. Leídas en el buscador, no
  abiertas una a una.
- Microsoft, ayuda de Power Query en español: «Anular dinamización de columnas».
- Cifras derivadas calculadas con código el 01/12/2026: cuotas del CSN, amortización, impuesto del combustible gastado,
  tarifas efectivas de Enresa y fechas de las recargas.

## Historial de cambios

| Versión | Fecha | Cambio |
|---|---|---|
| 1.0 | 01/12/2026 | primera versión |
| 1.1 | 01/12/2026 | horizonte aprobado por la persona responsable; nombre de la central; los datos llegan como extracciones de SAP y el presupuesto con los meses en columnas; el apartado 6 dice qué recoloca Power Query; cuatro centros de coste; sin errores sembrados |
| 1.2 | 01/12/2026 | alcance reducido por la persona responsable: conexión de SAP con Excel y Power BI, cierre mensual, control del presupuesto y presupuesto siguiente (apartado 7); fuera Monte Carlo, Solver y la elección de proyectos; corregido dónde se ve el cambio de tarifa de Enresa |
| 1.3 | 01/12/2026 | lo que se sabe del umbral de desviación, con sus fuentes; confirmado que el paso a filas es anular la dinamización |
| 1.4 | 01/12/2026 | umbral fijado a petición de la persona responsable: 5 % y 100.000 € a la vez, sin signo, con la parada explicada siempre |
| 1.5 | 01/12/2026 | estructura de CN-07 aprobada por la persona responsable: tres centros con su árbol, un proyecto por recarga y uno de inversión al año; la recarga, mitad gasto y mitad revisión activada en 18 meses; un apunte, un objeto; dos comprobaciones nuevas en el cierre |
| 1.6 | 01/12/2026 | cascada de las reglas de negocio 1.1, criterios aprobados por la persona responsable: las paradas reales se fechan hasta su último día parado (07/04/2024 y 26/10/2025; antes, el primer día de marcha, que daba un día de más al contar); la operación y el mantenimiento de 2026 suben sobre el real de 2025, no sobre el presupuesto, porque el mantenimiento ordinario se pasó de su presupuesto los doce meses de 2025 |
| 1.7 | 04/12/2026 | apartado 2.3: el peso de cada elemento sin redondear (445,263 kg, 211,5 t entre 475 elementos) y los kilos de la recarga (26.715,79 kg). Con el peso redondeado que se escribía, 445,26 kg y 26.716 kg, la multiplicación no daba el importe del ciclo. Las cifras del impuesto no cambian. Cascada aprobada por la persona responsable |
