---
codigo: CN-09
titulo: "Reglas de negocio de la Central Nuclear Meridiana para el cierre, el control del presupuesto y el presupuesto siguiente: qué es cada objeto de coste, cada importe y cada fecha; las decisiones que se toman antes de mirar los datos"
version: "1.12"
fecha: 2026-12-11
estado: vigente (v1.12, con la diferencia entre precio y cantidad explicada; la v1.11, con el impuesto del 7 % de 2024 y los días de más en neto; la v1.10, con la fecha de referencia del último extracto y lo de un año entero al cerrar diciembre); aprobado por la persona responsable el 01/12/2026; la 1.1, con los cuatro criterios del paso 1; la 1.2, con las doce reglas de los datos; la 1.3, con la regla 13 de los datos; la 1.4, sin las ocho comprobaciones básicas; la 1.5, con las dos decisiones de la auditoría del cierre del ETL; la 1.6, con el prorrateo fiscal; la 1.7, con la cifra del prorrateo corregida; la 1.8, con el volumen de los días de más de la recarga; la 1.9, con el reparto de la subida del coste por MWh y el rango de la cifra que mide valor; la 1.11, con el impuesto del 7 % de 2024 y los días de más de la recarga en neto
elabora: equipo de análisis de datos
revisa: control de gestión
aprueba: dirección económico-financiera
---

# Reglas de negocio de la Central Nuclear Meridiana

**En resumen.** La Central Nuclear Meridiana es una central ficticia con datos fabricados para el caso. Este documento
dice qué significa cada término que usan las preguntas del caso y fija, antes de mirar los datos, las doce decisiones
del cierre, del control del presupuesto y del presupuesto de 2026. Lo que no sale de la norma, de los documentos del
caso ni de los datos va marcado **(supuesto)**. Las cifras de la norma y los supuestos de la central están en
`01_variables_y_restricciones.md` (CN-06); los objetos de coste y la recarga, en `02_objetos_de_coste_y_recarga.md`
(CN-07). Aquí se recogen como reglas para que quien calcule no tenga que interpretarlos.

## 1. Lo que pide la dirección

Lo que pide la dirección económico-financiera está en `00_briefing.md`: el problema, los objetivos, las preguntas de
partida, el alcance y lo que se entrega. Este documento no lo repite. Las preguntas que se contestan son las que se
aprueben en el paso 1, en «El problema» de `01_ficha_del_caso.md`.

## 2. Contexto del negocio

La central tiene un reactor de agua a presión de 1.000 MW brutos y produce unos 7 millones de MWh al año. La explota
una agrupación de sus eléctricas propietarias, que no vende la energía: la reparte entre sus socios, que la venden en
el mercado. Por eso la central se analiza por su gasto. La energía se valora al precio de mercado del mes solo para el
impuesto del 7 % (supuesto). La central se detiene para recargar combustible cada 18 meses: 2024 y 2025 tienen una recarga cada uno; 2026,
ninguna. Un año con parada no se compara con uno sin ella, ni un mes de parada con el anterior: cada mes se compara con
su presupuesto.

### Personas

| Papel | Quién | Qué hace en el proyecto |
|---|---|---|
| Patrocinador | dirección económico-financiera (supuesto) | encarga el caso, decide las reglas y aprueba lo que sale |
| Usuario | la dirección de la central y los responsables de los tres centros (supuesto) | usan el cierre y explican sus desviaciones |
| Dueño de los datos | administración, desde SAP; operación, desde el sistema de la planta (supuesto) | entregan los ficheros de cada cierre |
| Quien valida | control de gestión (supuesto) | comprueba cada cifra antes de que salga |

La persona responsable del proyecto es quien resuelve las cuestiones pendientes.

Este documento recoge el contexto funcional, las definiciones y los criterios acordados para el proyecto. No define
la estructura técnica de los datos, las relaciones entre tablas ni las decisiones de implementación.

## 3. Los objetos de coste

### El centro de coste

Un **centro de coste** es una parte de la central que recibe gasto todos los años y tiene un responsable, nombrado por
su cargo. Hay tres:
- **Operación**, del jefe de operación: el personal y el combustible consumido;
- **Mantenimiento**, del jefe de mantenimiento: el mantenimiento ordinario y el mantenimiento hecho en la parada;
- **Estructura y servicios**, del director de administración: los tributos, los servicios y seguros, la tasa del CSN y la
  amortización.

El reparto de cada gasto entre los tres centros es un supuesto sin fuente (CN-06, apartado 5). Las preguntas se
contestan por partida; el centro dice a quién se pide la explicación.

Los centros cuelgan de un árbol: la raíz es la central; debajo, los nodos Explotación (operación y mantenimiento) y
Estructura (estructura y servicios). **Los nodos solo agrupan:** no reciben apuntes.

No implica: un centro no es una unidad que gane dinero. Los tres son centros de coste de una central que no vende.

### El proyecto y el elemento de proyecto

Un **proyecto** es una recarga o la inversión de un año, con un presupuesto para toda su vida. Se divide en
**elementos de proyecto**, cada uno con su presupuesto y su receptor:
- **recarga:** un proyecto por parada, con dos elementos. **Mantenimiento en parada**, la mitad del coste, se liquida al
  centro de mantenimiento como gasto del año. **Inspección y revisión**, la otra mitad, se liquida a activo en curso y
  se amortiza hasta la recarga siguiente (supuesto, CN-07);
- **inversión:** un proyecto al año de 30 millones de euros, con un elemento que se liquida entero a activo en curso
  (CN-06, apartado 2.4).

Un proyecto pasa por tres estados:
- **creado:** existe, pero no admite apuntes;
- **liberado:** admite apuntes, desde su fecha de liberación hasta su fecha de fin;
- **cerrado:** liquidado entero; ya no admite apuntes.

Un proyecto no vuelve a un estado anterior. Se mira en el estado que tiene a la fecha de referencia.

### El apunte

Un **apunte** es una línea del extracto de SAP con su importe. Cada apunte de gasto va a un solo objeto: un centro de
coste o un elemento de proyecto, nunca a los dos (CN-06, restricción 11). Un apunte de gasto sin objeto, o con los dos,
es un error de los datos y se pregunta.

Excepción: una **activación** pasa lo liquidado de un proyecto al inmovilizado. Es un movimiento de balance, no un
gasto: no lleva objeto de coste.

### El activo

Un **activo** es un elemento del inmovilizado con su clase, su fecha de alta y su coste. Hay tres clases:
- **la instalación**, que se amortiza en línea recta hasta la fecha de cierre de la central;
- **la inversión**, la de antes de 2024 y la de cada año, que se amortiza desde el año siguiente al de su alta hasta la
  fecha de cierre;
- **la revisión de cada recarga**, que se amortiza en los 18 meses hasta la recarga siguiente. Al hacerse la siguiente,
  lo que quede se da de baja (PGC, norma 3.ª g).

El **activo en curso** es lo liquidado de un proyecto que aún no se amortiza. El combustible no es activo: es existencia
y se consume por MWh. El desmantelamiento lo hace Enresa con su prestación (CN-07, apartado 5.1).

## 4. Agrupaciones

- **Centros:** central, nodo y centro de coste. Cuando una petición dice «la central» sin más, son los tres centros.
- **Proyectos:** proyecto y elemento de proyecto. Los dos árboles no se mezclan.
- **Clases de coste:** cada clase tiene un **grupo** que dice cómo se mueve su importe:
  - **variable:** sigue a los MWh o al valor de la energía. Son la prestación a Enresa, la ecotasa, el impuesto del 7 %
    y el combustible consumido;
  - **escalonado:** salta con la recarga. Son el impuesto sobre el combustible gastado, repartido en los 18 meses del
    ciclo, el mantenimiento en parada y la baja de la revisión anterior;
  - **fijo:** no depende de producir. Son la tasa del CSN, el personal, el mantenimiento ordinario, los servicios y
    seguros y las dos amortizaciones;
  - **proyecto:** se carga a un proyecto y se liquida. Son los trabajos de la recarga, la inversión y la liquidación;
  - **balance:** la activación.
- **Tributos:** de las clases de gasto, cinco son tributos o prestaciones públicas: Enresa, la ecotasa, el impuesto del
  7 %, el impuesto sobre el combustible gastado y la tasa del CSN. Su tarifa la fija la norma y el controller no la
  decide (CN-06, restricción 5).

No existe un nivel de «área» o «departamento» por encima de los centros, salvo los dos nodos del árbol.

## 5. Operaciones y tiempo

### Qué representa cada apunte

- **Devengo:** el gasto de un mes que nace aunque no se haya pagado. Enresa, la ecotasa, el impuesto del 7 %, el
  combustible consumido, la parte del mes del impuesto sobre el combustible gastado y la dozava parte del CSN se
  devengan cada mes.
- **Factura:** el personal, el mantenimiento ordinario, los servicios y seguros, los trabajos de la recarga y la
  inversión. Varias facturas de la misma clase en el mismo mes son legítimas.
- **Liquidación:** al cerrar un proyecto, su coste sale del proyecto hacia su receptor. Una liquidación deja el
  proyecto a cero.
- **Amortización:** la cuota del mes de cada activo.
- **Baja:** lo que queda por amortizar de la revisión anterior, el mes de la recarga siguiente.
- **Activación:** el paso de lo liquidado al inmovilizado.

**El gasto de un mes** es la suma de los apuntes a los tres centros de coste. Lo cargado a un proyecto no es gasto
hasta que se liquida: si se sumara al cargarlo y al liquidarlo, contaría dos veces.

### Fechas

- Cada apunte vale en su **fecha de contabilización**, dentro de su mes contable.
- La **fecha de referencia** es el último día del último mes con real: el del último extracto de SAP que ha llegado,
  que es también el corte que declara la entrega. Con los datos de hoy, el **31/12/2025**. «Hoy», «a la fecha» o
  «este año» se cuentan desde ella, nunca desde la fecha en que se calcula.
- El ejercicio coincide con el año natural (supuesto).
- **Un mes está cerrado** si es el de la fecha de referencia o anterior: con los datos de hoy, los 24 meses de 2024 y
  2025. Los meses siguientes no tienen real. Solo se comparan meses cerrados (CN-06, restricción 8).
- Un **cierre de mes** es la foto de todos los datos a su último día. El cierre se repite con cada extracto nuevo.
- **Lo que es de un año entero se calcula al cerrar diciembre.** En el cierre de cualquier otro mes, cada cifra sale
  con lo acumulado desde enero hasta la fecha de referencia, salvo tres que siguen la práctica del control de gestión:
  - el presupuesto del año siguiente (R10) no se rehace: se prepara al cerrar el año;
  - la amortización contable se concilia con la fiscal (R9) solo en los años cerrados enteros, porque la fiscal es
    anual, como el impuesto sobre sociedades;
  - la subida del coste por MWh entre dos años se mide con los mismos meses de los dos años.
- **Una parada se fecha de su primer a su último día parado.** Sus días son los de la operación mensual, que es lo que
  se usa en cada cálculo. Las **recargas reales** van del 01/03/2024 al 07/04/2024 (38 días) y del 15/09/2025 al
  26/10/2025 (42 días). La de 2025 se presupuestó del 15/09 al 19/10/2025 (35 días). El README de los datos fecha el
  fin con el primer día de marcha (08/04/2024 y 27/10/2025). No se cambia, porque los datos no se tocan; los días son
  los mismos.
- **Las tarifas cambian en su fecha legal.** La de Enresa pasa de 7,98 a 10,36 €/MWh el 01/07/2024, por el coeficiente
  0,99 de la central. Un mes vale con la tarifa vigente en él (CN-06, apartado 2.2).
- **La fecha de cierre de la central** es el 31/12/2029 en el escenario base y el 31/12/2034 en los dos de prórroga. Si
  cambia, la amortización cambia hacia delante, nunca hacia atrás.

### Datos vacíos y valores especiales

- Un vacío significa que no consta y no se rellena.
- **Un mes sin producción no tiene devengos de las partidas variables.** Marzo de 2024 está entero en parada: sus MWh son
  cero y no lleva Enresa, ecotasa, impuesto del 7 % ni combustible. No es un hueco del cierre.
- Un apunte fuera de las fechas de liberación y de fin de su proyecto, o fuera de la validez de su centro, es un error
  de los datos y se pregunta.
- 2026 sin real no es un gasto de cero ni una desviación del −100 %.

### Lo que cumplen siempre los datos que llegan

Cinco reglas de cómo trabajan esta central y su SAP, que se vieron en los datos y nadie había escrito; aprobadas por
la persona responsable el 01/12/2026 al aprobar el plan de calidad. Hoy las cumplen todas las filas. Como el cierre se
repite cada mes con un extracto nuevo, una fila que incumpla una de ellas avisa de que algo llegó mal de SAP. Esa fila se
pregunta antes de usarla. Son estas:

1. ningún apunte tiene importe cero;
2. solo las liquidaciones tienen importe negativo;
3. los devengos, las amortizaciones, las liquidaciones y las activaciones se contabilizan el último día del mes;
4. las posiciones de cada documento van seguidas desde la 1;
5. cada apunte de mantenimiento en parada comparte documento con su liquidación, por el importe contrario.

Lo que no puede ser en ningún dato no es una regla de negocio: fechas al revés, un factor de carga fuera de 0 a 1, más
días de parada que días tiene el mes, porcentajes que no suman 100, un activo que acaba de amortizarse antes de su alta.
Son las comprobaciones básicas del script de calidad, que no se aprueban ni se preguntan: si una falla, el diagnóstico
para con error.

## 6. Información económica

Todos los importes van en euros, sin IVA. El IVA queda fuera del caso. Un importe positivo es un cargo y uno negativo,
un abono.

| Importe | Qué representa | Con qué se confunde |
|---|---|---|
| presupuesto de gasto | lo aprobado por clase de coste, centro y mes | el presupuesto de un proyecto, que es por elemento y para toda su vida |
| presupuesto de un proyecto | el techo de una recarga o de la inversión de un año | el gasto del año, que solo recoge la parte que se liquida a gasto |
| real | la suma de los apuntes del mes a los centros | lo cargado a los proyectos, que aún no es gasto |
| valor de la energía | MWh brutos del mes por el precio medio de mercado del mes | un ingreso de la central, que no vende |

**El impuesto del 7 % en 2024.** Su base es el valor de la energía, salvo en el primer semestre de 2024: el Real
Decreto-ley 8/2023 la reduce a la mitad de enero a marzo y en una cuarta parte de abril a junio. En esos meses el
impuesto es el 3,5 % y el 5,25 % del valor de la energía. Desde julio de 2024 se aplica entero.

### Las métricas

- **Desviación** = real − presupuesto, en euros y en porcentaje del presupuesto. Positiva es gastar de más.
- **Favorable o desfavorable, siempre.** Toda comparación entre presupuesto y real lleva al lado F (favorable) o D
  (desfavorable), por su efecto en el gasto de la central. En el texto que lee quien llega sin conocer el proyecto se
  escribe la palabra entera; la letra se queda en tablas y gráficos. Una diferencia de cero es «sin desviación».

| Comparación | D, desfavorable | F, favorable |
|---|---|---|
| desviación de un gasto | real por encima del presupuesto | real por debajo |
| desviación de volumen | se produjo más de lo presupuestado; no es un error | se produjo menos |
| desviación de precio | se pagó más por unidad | se pagó menos |
| desviación de eficiencia de la recarga | más días de los presupuestados | menos días |
| ejecución de un gasto | por encima del 100 % | por debajo |
| MWh reales frente a los presupuestados | por debajo | por encima |
| coste por MWh real frente al presupuestado | por encima | por debajo |

- **Ejecución** = real acumulado desde enero ÷ presupuesto de los mismos meses cerrados.
- **Coste por MWh** = gasto del periodo ÷ MWh brutos del mismo periodo, por componente: combustible (combustible
  consumido), tributos (los cinco del apartado 4), operación y
  mantenimiento (personal, mantenimiento ordinario, mantenimiento en parada y servicios y seguros) y amortización (las
  dos amortizaciones y la baja de la revisión). Un mes sin MWh no tiene coste por MWh: se dice y se usa el acumulado.
  El impuesto sobre el combustible gastado va con los tributos, no con el combustible: es un tributo.
- **La subida del coste por MWh de un año a otro se parte en dos**, en el orden de R4. La parte de **producir distinto**
  se mide con el gasto del año anterior: gasto anterior ÷ MWh nuevos − gasto anterior ÷ MWh anteriores. La parte de
  **gastar distinto** se mide con los MWh del año nuevo: (gasto nuevo − gasto anterior) ÷ MWh nuevos. Las dos suman la
  subida. Producir menos sube el coste por MWh aunque el gasto no cambie.
- **Factor de carga** = MWh brutos ÷ (1.000 MW × horas del mes sin parada).
- **Coste por día de parada** = coste del proyecto de la recarga ÷ días de parada.
- **Ajuste fiscal por amortización** = amortización contable − amortización fiscal del año, en base. No se calcula la
  cuota del impuesto: la pagan los socios de la agrupación (CN-07, apartado 5.2).
- Un porcentaje de varios meses se calcula con los totales, nunca como media de los porcentajes de cada mes.
- **Redondeo y decimales.** Se calcula siempre con todos los decimales. Solo se redondea al enseñar la cifra, con la
  mitad hacia arriba, como Excel: euros con 2 decimales (sin decimales en las cifras grandes para la dirección),
  porcentajes con 1, euros por MWh con 2 y MWh sin decimales.

### Lo que no se puede calcular

- El resultado de la central ni el de los socios: la venta de la energía queda fuera del caso.
- La caja y los plazos de pago.
- Una reprevisión guardada: el presupuesto solo trae la versión inicial de cada año.

## 7. Criterios analíticos acordados

Las doce decisiones del caso, cada una con su origen, aprobadas por la persona responsable el 01/12/2026.

| # | Decisión | Regla | Origen |
|---|---|---|---|
| R1 | umbral de explicación | se explica la desviación de una clase de coste y un centro en un mes cerrado que pase a la vez del 5 % de su presupuesto flexible y de 100.000 €, tomada sin signo: el gasto de menos también se explica | CN-06, apartado 7.2; fijado a petición de la persona responsable el 01/12/2026 |
| R2 | la recarga se explica siempre | la recarga se explica pase o no el umbral, en su proyecto (R6) | CN-06, apartado 7.2 |
| R3 | presupuesto flexible | lo variable se compara con su tarifa presupuestada por la actividad real (abajo); lo demás, con el presupuesto | CN-06, apartado 7.2; ficha, apartado 6 |
| R4 | los cuatro tipos de desviación | volumen, precio, eficiencia y gasto de los fijos; no hay mezcla de productos (abajo) | ficha, apartado 6, aprobada por la persona responsable el 01/12/2026 |
| R5 | qué depende de la gestión | la cifra que mide valor de la ficha (abajo) | ficha, apartado 6 |
| R6 | la desviación de la recarga | en días y en coste por día, en su proyecto (abajo) | ficha, palanca secundaria; CN-06, apartado 7.2 |
| R7 | la energía que no se produjo | cada día de parada de más se valora aparte y no suma a la desviación de gasto (abajo) | ficha, apartado 4; supuesto aprobado por la persona responsable el 01/12/2026 |
| R8 | el cierre del mes | seis comprobaciones antes de dar el mes por cerrado (abajo) | CN-06, apartado 7.1 |
| R9 | amortización contable y fiscal | contable por componentes; fiscal con la tabla del 3 % y sus dos techos (abajo) | CN-07, apartado 5 |
| R10 | presupuesto de 2026 | por inductor y tarifa, sin recarga, con los tres escenarios (abajo) | CN-06, apartado 7.3 |
| R11 | quién responde | cada desviación, al responsable del centro que la recibe; la de volumen no se imputa a nadie, salvo la de los días de más de la recarga, que va a su proyecto (R5) | ficha, apartado 6 |
| R12 | segunda vía | cada cifra que sale se calcula por dos vías que coinciden al céntimo: Power BI y Python o SQL | briefing, «Cómo se trabaja» |

### R3 · El presupuesto flexible

El presupuesto va en euros, sin cantidades. Lleva dentro la actividad que se presupuestó: 1.000 MW, el 90 % de factor
de carga y 35 días de parada, del 15/09 al 19/10/2025 (CN-06, apartado 2.1). Con esas cifras, los **MWh presupuestados
del mes** = 1.000 MW × horas del mes sin parada presupuestada × 0,90. Son los que salen de dividir el presupuesto de
Enresa o del combustible entre su tarifa.

**Presupuesto flexible** de cada partida variable = su tarifa presupuestada × la actividad real del mes:
- **Enresa:** 10,2564 €/MWh × MWh brutos reales;
- **ecotasa:** 6,65 €/MWh × MWh brutos reales;
- **combustible consumido:** 6,1 €/MWh × MWh brutos reales;
- **impuesto del 7 %:** 7 % × MWh brutos reales × precio presupuestado del mes. El precio presupuestado sale de dividir
  el presupuesto del impuesto entre el 7 % y entre los MWh presupuestados.

Las partidas escalonadas y fijas no se flexibilizan: su presupuesto flexible es su presupuesto.

### R4 · Los cuatro tipos de desviación

Todas restan lo real menos lo presupuestado o lo flexible.

| Desviación | Fórmula | Dónde sale |
|---|---|---|
| total | real − presupuesto | todas las partidas |
| volumen, o actividad | presupuesto flexible − presupuesto | las cuatro variables |
| precio | real − presupuesto flexible, en las variables | Enresa, ecotasa y combustible por la tarifa; el impuesto del 7 % por el precio de la energía |
| eficiencia | días reales − días presupuestados, por el coste por día presupuestado | la recarga (R6) |
| gasto de los fijos | real − presupuesto, en las escalonadas y las fijas | personal, mantenimiento ordinario, servicios y seguros, CSN, impuesto sobre el combustible gastado y amortización |

En general, real − presupuesto flexible junta el precio y la cantidad consumida. Aquí toda es de precio: las cuatro
variables son una tarifa por los MWh reales, sin un consumo aparte que se pueda desviar.

Comprobación: volumen + precio = total en cada variable. En la recarga, eficiencia + coste por día = total del proyecto.

No hay desviación de mezcla de productos: la central produce una sola cosa, el MWh, con un solo reactor.

### R5 · La cifra que mide valor

**De cada 100 € de desviación de 2025, cuántos dependen de la gestión de la central.** Cada desviación se toma sin signo
por clase de coste, centro y mes cerrado, que es el nivel en que se explica (R1). Después se suman los meses cerrados de
2025 por tipo. Así, un mes favorable no tapa uno desfavorable de la misma partida: medido en el reconocimiento de los
datos, el signo quitado por año daba más de lo que dependía de la gestión que el quitado por mes. La desviación de la recarga va por
proyecto, en sus dos partes de R6.
- **depende de la gestión:** la de precio de las tarifas que no cambian por norma; la de los fijos, salvo la tasa del
  CSN y el impuesto sobre el combustible gastado; la de la recarga, con los días de más en neto (ver abajo) y el coste
  por día;
- **no depende:** la de volumen, salvo la de los días de más de la recarga; la de precio del impuesto del 7 %, que sigue al precio de mercado de la energía
  (aprobado por la persona responsable el 01/12/2026); la de la tasa del CSN y la del impuesto sobre el combustible gastado, cuya tarifa
  fija la norma (decidido por la persona responsable el 02/12/2026).

**El volumen de los días de más de la recarga** es la parte de la desviación de volumen de cada partida variable que
viene de los días de parada por encima de los presupuestados. Por partida y mes: los días de más × 24 horas × 1.000 MW ×
0,90, por la tarifa presupuestada; en el impuesto del 7 %, por el 7 % y el precio presupuestado del mes. El resto del
volumen del mes sigue sin depender de la gestión. La regla sigue al Organismo
Internacional de Energía Atómica (OIEA), que en su sistema de información de reactores (PRIS) cuenta la energía perdida
por alargar una parada programada como pérdida no planificada, por causas bajo el control de la dirección de la planta.
Si una ampliación viniera de una causa externa a la central, como la red o el regulador, quedaría fuera; los datos no
dicen la causa de los 7 días de 2025 (apartado 13).

**Los días de más, en neto.** La eficiencia de la recarga y el volumen de sus días de más tienen la misma causa: los días
de parada por encima de los presupuestados. La eficiencia es desfavorable, porque los trabajos duran más; el volumen es
favorable, porque sin producir no se pagan Enresa, la ecotasa, el impuesto del 7 % ni el combustible. Se suman con su
signo por recarga y la suma entra sin signo. Tomadas por separado, un mismo hecho contaría dos veces.

Va siempre con la desviación de volumen al lado: si la central produce lo presupuestado, toda la desviación pasa a ser de
gestión sin que nada mejore (ficha, apartado 6).

**Va también con su rango y con la desviación neta.** La cifra suma sin signo, así que mide cuánto se movió el gasto y no
cuánto se pasó: al lado va la desviación neta del año (real − presupuesto). El rango es la misma cifra sin las
desviaciones de los fijos que no pasan el umbral (R1), quitadas de lo que depende y del total. Dice cuánto pesan en la
cifra las desviaciones pequeñas que nadie tiene que explicar.

### R6 · La desviación de la recarga

La recarga se mide en su proyecto, con todo su coste, antes de liquidarse:
- **coste por día presupuestado** = presupuesto del proyecto ÷ días presupuestados: 19.250.000 € ÷ 35 = 550.000 € en 2025;
- **eficiencia** = (días reales − días presupuestados) × coste por día presupuestado;
- **coste por día** = (coste por día real − coste por día presupuestado) × días reales;
- las dos suman el real del proyecto menos su presupuesto.

El mantenimiento en parada que llega al centro de mantenimiento es la mitad de ese mismo coste. Su desviación ya está
explicada en el proyecto y no se pide otra vez al centro. Lo mismo vale para la subida de la amortización de la revisión
en noviembre y diciembre de 2025, que empieza con la recarga de ese año: 248.888,90 € por encima de su presupuesto. Va
con la recarga y no se pide al centro (decidido por la persona responsable el 02/12/2026). La recarga de 2024 se mide igual contra su presupuesto de
proyecto, como referencia para presupuestar la siguiente; no entra en las desviaciones del gasto, porque 2024 no tiene
presupuesto de gasto.

### R7 · La energía que no se produjo (supuesto aprobado por la persona responsable el 01/12/2026)

Cada día de parada de más deja de producir energía. Se valora aparte, sin sumarla a la desviación de gasto, porque no
es un gasto de la central:
- **energía no producida** = días de más × 24 horas × 1.000 MW × 0,90, el factor presupuestado;
- **su valor** = esa energía × el precio medio real del mes en que cayeron los días de más.

### R8 · El cierre del mes

Un mes se da por cerrado cuando pasa las seis comprobaciones de CN-06, apartado 7.1:
1. está su extracto; el total en Power BI cuadra al céntimo con la suma del fichero de SAP;
2. están los devengos del mes: Enresa, ecotasa, impuesto del 7 % y combustible si hubo MWh; la parte del impuesto
   sobre el combustible gastado, la dozava del CSN y la amortización, siempre;
3. ningún apunte de gasto va sin objeto (las activaciones no llevan, apartado 3);
4. cada proyecto de recarga terminado se ha liquidado, la mitad a gasto y la mitad a activo en curso;
5. la revisión anterior se ha dado de baja el mes de la recarga siguiente;
6. cada proyecto de inversión terminado ha pasado a activo.

Si una falla, el mes no entra en la comparación con el presupuesto hasta que se resuelve.

### R9 · La amortización contable y la fiscal

- **Contable:** la instalación y las inversiones, lo pendiente al 1 de enero entre los años que quedan hasta la fecha
  de cierre, en dozavas partes cada mes; la inversión de un año empieza a amortizarse el año siguiente. La revisión de cada recarga, en sus 18 meses;
  lo que quede al llegar la siguiente se da de baja. La amortización deja a cero lo pendiente en la fecha de cierre y
  nunca sale negativa (CN-06, restricción 7).
- **Fiscal:** cada año, lo menor entre la contable y el 3 % del coste del elemento por los meses en servicio entre 12,
  desde el mes siguiente al de su alta hasta el de su baja (Ley 27/2014, artículo 12.1.a). En total, nunca más de lo
  llevado a gasto en la contabilidad (artículo 11.3.1.º). La ley y su reglamento dicen que la amortización empieza con
  la puesta en funcionamiento, pero no cómo se reparte el coeficiente en un año incompleto. El prorrateo por meses es
  criterio de la empresa y se explica en la memoria (decidido por la persona responsable el 02/12/2026).
- El exceso de la contable sobre la fiscal es un ajuste positivo del año, que se recupera en años siguientes o al dar de
  baja la central.

### R10 · El presupuesto de 2026

- Se prepara a finales de 2025 con lo aprendido de 2024 y 2025. 2026 no tiene recarga.
- Lo variable, por inductor y tarifa, partida a partida; los MWh, con las horas de cada mes y el factor de carga.
- **La operación y el mantenimiento (personal, mantenimiento ordinario y servicios y seguros), sobre el real de 2025
  con una subida del 2 %.** No sobre el presupuesto de 2025: el mantenimiento ordinario se pasó de su presupuesto los
  doce meses, un 8,6 % en el año. Partir del presupuesto repetiría ese desfase. Es lo que dice CN-06, apartado 7.3,
  que parte del real. El CSN, su cuota actualizada en dozavas partes. La amortización, con la fecha de cierre de cada
  escenario.
- Se reparte por meses según cuándo se gasta, nunca el año entre doce.
- **Tres escenarios** que cambian las entradas, nunca las fórmulas: base (cierre en 2029 e impuesto del 7 %), prórroga
  (cierre en 2034) y prórroga sin el impuesto del 7 % (CN-06, apartado 4).
- Sale de la plantilla de Excel con los meses en columnas.

**El presupuesto de 2026 que llega en los datos es la versión actual de la plantilla.** El caso construye el suyo con
estas reglas y lo compara con él, para que se vea qué cambia el método. Su precio de la energía de cada mes sí se usa,
porque no hay otra previsión de precio para 2026 (`../fuentes/02_datos_necesarios.md`, apartado 7). Si la empresa da
otra, se usa esa y se dice.

### Población del análisis

- El gasto de los tres centros, con los apuntes de enero de 2024 a la fecha de referencia (hoy, diciembre de 2025).
- Las desviaciones, solo en 2025, el único año con presupuesto de gasto, frente al presupuesto de los mismos meses.
- Los proyectos, con todos sus apuntes desde su liberación hasta su liquidación.
- El coste por MWh, en los meses con MWh; marzo de 2024 se da sin él.
- Los activos, los que tienen amortización en el mes; las bajas, en el mes de baja.

Cada exclusión se cuenta y se dice. Ninguna se elige mirando el resultado.

## 8. Criterios específicos del análisis

Cuando una petición fije una comparación, un umbral o un indicador para un requerimiento concreto, se respeta esa
definición en esa petición.

Esas definiciones no se aplican a otros análisis.

## 9. Datos personales

No hay datos personales. Los responsables de cada centro aparecen por su cargo. Si en los datos aparece un nombre o un
dato de una persona, el trabajo para y se avisa.

## 10. Criterios de interpretación

Los términos de negocio se interpretan según las definiciones de este documento y no solo por su significado
habitual.

Debe distinguirse especialmente entre:

- gasto del mes y lo cargado a un proyecto;
- presupuesto de gasto, anual y por meses, frente al presupuesto de un proyecto, para toda su vida;
- presupuesto estático y presupuesto flexible;
- desviación de volumen y desviación de precio;
- mantenimiento en parada, que es gasto, frente a revisión, que se activa;
- amortización contable y amortización fiscal;
- MWh brutos y MWh netos, que el caso no tiene;
- valor de la energía e ingreso de la central, que no existe.

No deben inferirse estructuras de datos, relaciones, fórmulas o criterios de exclusión que no estén confirmados por el
contexto disponible.

Cuando una petición requiera una interpretación no recogida en estas reglas, se identifica como una cuestión
pendiente antes de adoptar un criterio.

## 11. Información adicional del proyecto

Estas reglas se complementan con la documentación de los sistemas de origen, que se guarda en
`docs/fuentes/`, con los cinco documentos de `docs/empresa/` y con CN-06 y CN-07.

La documentación técnica que se genere durante el proyecto se mantiene separada de estas reglas.

## 12. Vocabulario

| Palabra | Qué significa en este caso | Con qué se confunde |
|---|---|---|
| gasto | lo que llega a los tres centros de coste | lo cargado a un proyecto |
| recarga | la parada para cambiar combustible, con su proyecto | el combustible nuevo, que es existencia |
| revisión | la inspección periódica de la recarga, que se activa y se amortiza en 18 meses | el mantenimiento en parada, que es gasto |
| liquidación | el paso del coste de un proyecto a su receptor | el pago de una factura |
| activación | el paso de lo liquidado al inmovilizado | un gasto |
| presupuesto flexible | la tarifa presupuestada por la actividad real | el presupuesto aprobado |
| volumen | la parte de la desviación que viene de producir más o menos MWh | un gasto de más |
| tarifa | el precio por MWh que fija la norma o el presupuesto | el precio de la energía |
| mes cerrado | el de la fecha de referencia o anterior | mes con datos |
| F y D | favorable y desfavorable, por el efecto en el gasto | el signo: en un gasto, positiva es D |

## 13. Límites y puntos abiertos

**Decididos por la persona responsable al aprobar estas reglas (01/12/2026):**

1. **El impuesto del 7 % no depende de la gestión.** Su desviación sobre el flexible viene del precio de mercado de la
   energía, que la central no fija. La ficha (apartado 6) lo ponía como precio que sí depende de la gestión: se corrige
   por la cascada del caso.
2. **La energía que no se produjo (R7):** el factor del 90 % y el precio real del mes, como supuestos.

**Decididos por la persona responsable al aprobar los criterios del paso 1 (01/12/2026):**

3. **La cifra que mide valor (R5)** quita el signo por clase, centro y mes.
4. **La operación y el mantenimiento de 2026 (R10)** suben un 2 % sobre el real de 2025.
5. **El presupuesto de 2026 que llega (R10)** es una referencia para comparar; su precio de la energía se usa.
6. **Una parada se fecha hasta su último día parado** (apartado 5).

**Decididos por la persona responsable tras la auditoría del cierre del ETL (02/12/2026):**

7. **La tasa del CSN y el impuesto sobre el combustible gastado no dependen de la gestión (R5):** su tarifa la fija la
   norma.
8. **La subida de la amortización de la revisión en noviembre y diciembre de 2025 va con la recarga (R6)** y no se pide
   al centro.
9. **El máximo fiscal de un año incompleto se prorratea por los meses en servicio (R9).** La norma no lo resuelve de
   forma literal; es criterio de la empresa, explicado en la memoria. La tabla fiscal que llega aplica el 3 % del año
   entero a las revisiones: con el prorrateo, el ajuste sube 699.387,50 € entre 2024 y 2025, contando cada revisión
   hasta el mes de su baja.

**Decidido por la persona responsable tras la auditoría del análisis (02/12/2026):**

10. **El volumen de los días de más de la recarga depende de la gestión (R5)**, con la definición del OIEA. Los datos
    no dicen por qué la recarga de 2025 duró 7 días más: se toma como causa propia de la central. Si se supiera que
    fue externa, ese volumen volvería a no depender de la gestión.

**Decidido al preparar el cierre de cada mes (04/12/2026):**

11. **El cierre se repite con cada extracto nuevo y lo de un año entero se calcula al cerrar diciembre** (apartado 5).
    La fecha de referencia sale del último extracto que ha llegado. La persona responsable lo aprobó; lo de un año
    entero no lo decide ella: lo resuelve la práctica del control de gestión (cuestión CP-003).

**Lo que queda de fases anteriores:**

- CN-06 llevaba en su cabecera «borrador; horizonte aprobado». Lo que estas reglas recogen de él queda aprobado con
  ellas.
- La amortización fiscal acumulada antes de 2024 pasa del 3 % anual. Tampoco está leído si el 3 % de la tabla vale para
  las revisiones, si cabe otro método del artículo 12.1 de la ley ni cómo se deduce lo que queda de una revisión al
  darla de baja. Afecta solo al ajuste fiscal (R9).
- El reparto del gasto entre centros y el de la recarga, mitad gasto y mitad revisión, son supuestos sin fuente.

## Fuentes

- `00_briefing.md` y `01_ficha_del_caso.md` (CN-08), aprobados por la persona responsable el 01/12/2026.
- `01_variables_y_restricciones.md` (CN-06, versión 1.5) y `02_objetos_de_coste_y_recarga.md` (CN-07, aprobado).
- Los maestros de `data/raw/`, leídos el 01/12/2026: clases de coste y su grupo, centros y responsables, proyectos,
  elementos de proyecto y activos. La forma del extracto, medida ese día: lo cargado a proyectos suma cero tras la
  liquidación.
- Las reglas del control presupuestario de Coureval (repositorio `control-presupuestario-gestion`): el cuadro de favorable y desfavorable, el redondeo y la forma de este documento.

## Historial de cambios

| Versión | Fecha | Cambio | Quién lo decidió | Qué se revisó por el cambio |
|---|---|---|---|---|
| 0.1 | 01/12/2026 | primera versión | equipo de análisis de datos, para revisión | — |
| 1.0 | 01/12/2026 | aprobado entero, con el impuesto del 7 % como desviación que no depende de la gestión (R5) y la valoración de la energía que no se produjo (R7) | persona responsable | apartados 7 y 13; la ficha, por la cascada |
| 1.1 | 01/12/2026 | los cuatro criterios que dejó el reconocimiento de los datos. R5: el signo se quita por clase, centro y mes, antes daba igual el nivel. R10: la operación y el mantenimiento de 2026 suben sobre el real de 2025, antes decía «el año anterior» sin decir si real o presupuesto; el presupuesto de 2026 que llega es referencia y su precio se usa, antes se dejaba para el paso 1. Apartado 5: la parada se fecha hasta su último día parado; antes, la real hasta el primer día de marcha (27/10/2025) y la presupuestada hasta el último parado (19/10/2025): la real salía con un día de más | persona responsable | apartados 5, 7 (R5 y R10) y 13; CN-06, los datos necesarios y la ficha, por la cascada |
| 1.2 | 01/12/2026 | apartado 5, «Lo que cumplen siempre los datos que llegan»: doce reglas que se vieron en los datos al hacer el diccionario y nadie había escrito; todas las filas las cumplen hoy. Entran porque el cierre se repite cada mes y una fila que incumpla avisa de un fichero mal llegado | persona responsable, al aprobar el plan de calidad | apartado 5; el plan de calidad, que las ejecuta como comprobaciones |
| 1.3 | 01/12/2026 | apartado 5: regla 13, un activo termina de amortizarse después de su fecha de alta. La vio el script de calidad en los datos (0 filas en contra de 7); antes no estaba escrita | persona responsable: sin activo no hay nada que amortizar | apartado 5; el script de calidad, que la contaba como candidata |
| 1.4 | 01/12/2026 | apartado 5: quedan las cinco reglas de cómo trabajan la central y su SAP (antes 4 a 8). Salen las ocho que son comprobaciones básicas de que un dato es posible (antes 1, 2, 3, 9, 10, 11, 12 y 13): no son reglas de negocio; el script de calidad las ejecuta siempre y para con error si una falla | persona responsable: es una comprobación básica, no una regla de negocio | apartado 5; el script de calidad, su prueba y sus cifras de referencia |
| 1.5 | 02/12/2026 | R5: la tasa del CSN y el impuesto sobre el combustible gastado pasan a la desviación que no depende de la gestión, porque su tarifa la fija la norma; antes entraban con los fijos. R6: la subida de la amortización de la revisión en noviembre y diciembre de 2025 (248.888,90 €) va con la recarga y no se pide al centro; antes no se decía. Las dos salen de la auditoría del cierre del ETL | persona responsable, con la tabla de la cascada | apartados 7 (R5 y R6) y 13; la ficha (pregunta 3 y apartados 4 y 6) y el modelo de datos (pregunta 3), por la cascada |
| 1.6 | 02/12/2026 | R9: el máximo fiscal de un año incompleto se prorratea por los meses en servicio, desde el mes siguiente al alta hasta el de la baja; antes no se decía y la tabla que llega aplica el año entero. Leídos la ley (artículos 10 a 15), el reglamento (artículos 3 a 7) y las páginas de la Agencia Tributaria: ninguno lo resuelve de forma literal. Apartado 13: cerrada esa duda; se añade la de cómo se deduce lo que queda de una revisión al darla de baja | persona responsable: el prorrateo es práctica normal si se aplica conforme a la ley y se explica en la memoria | R9 y apartado 13; la ficha (pregunta 2), por la cascada |
| 1.7 | 02/12/2026 | apartado 13, punto 9: la subida del ajuste con prorrateo pasa de 648.725,00 € a 699.387,50 €. La regla no cambia: R9 cuenta los meses hasta el de la baja, que es el de la recarga siguiente (marzo de 2024 y septiembre de 2025). La cifra anterior se midió hasta la fecha de fin del maestro de activos (abril y octubre). Lo vio el script de indicadores al aplicar R9 | persona responsable | apartado 13; la ficha (pregunta 2) y los planteamientos, por la cascada |
| 1.8 | 02/12/2026 | R5: el volumen de los días de parada de más de la recarga pasa a depender de la gestión, en las cuatro partidas variables; antes todo el volumen quedaba fuera. R11: ese volumen va al proyecto de la recarga. Sigue la definición del OIEA (PRIS): la energía perdida por alargar una parada programada es pérdida no planificada, bajo el control de la dirección de la planta. Lo señaló el auditor del análisis. R5 deja de citar las cifras provisionales 66,8 y 47,2. Apartado 13, punto 10 | la definición del sector, con la tabla de la cascada aprobada por la persona responsable | R5, R11 y apartado 13; la ficha, los planteamientos, las fuentes leídas, el script 06 y su prueba, el modelo de Power BI, el borrador de hallazgos y el registro de transformaciones, por la cascada |
| 1.9 | 02/12/2026 | apartado 6: la subida del coste por MWh se parte en producir distinto y gastar distinto, en el orden de R4 (primero el volumen con el gasto anterior, después el gasto con los MWh nuevos); antes no se decía y el otro orden daba otro reparto. R5: la cifra va con su rango (sin los fijos que no pasan el umbral) y con la desviación neta; antes solo con el volumen. Lo pidió el auditor del análisis | persona responsable | apartado 6 y R5; la ficha, los planteamientos, el script 06 y su prueba, el modelo de Power BI y el borrador de hallazgos, por la cascada |
| 1.10 | 04/12/2026 | apartado 5: la fecha de referencia sale del último extracto que ha llegado y un mes está cerrado si es el de esa fecha o anterior; antes los dos fijaban el 31/12/2025, y el cierre no se podía repetir con otro mes. Lo de un año entero (presupuesto del año siguiente, conciliación fiscal y subida del coste por MWh) se calcula al cerrar diciembre o con los mismos meses de los dos años. R5 suma los meses cerrados de 2025, antes «los doce». Apartado 13, punto 11 | persona responsable; lo de un año entero sale de la práctica (CP-003) | apartados 5, 7 (R5 y población), 12 y 13; las reglas de transformación, los planteamientos, los scripts 01 a 04 y 06 y sus pruebas, la guía del cierre y el registro de transformaciones, por la cascada |
| 1.11 | 04/12/2026 | apartado 6: el impuesto del 7 % de enero a junio de 2024 va sobre la base reducida del Real Decreto-ley 8/2023 (la mitad hasta marzo, una cuarta parte de abril a junio); antes, sobre el valor entero, y los datos de 2024 lo llevaban así: la entrega del 04/12/2026 los corrige. R5: la eficiencia de la recarga y el volumen de sus días de más se suman con su signo por recarga y entran sin signo; antes cada uno sin signo por separado, que contaba dos veces los mismos días. Lo señalaron las revisiones externas del 04/12/2026 | persona responsable, con la tabla de la cascada | apartado 6 y R5; la ficha, las variables, los gastos, las fuentes leídas, los planteamientos, los textos de los informes, la memoria, la entrega, el glosario, el modelo de datos, las reglas de transformación, el script 06 y su prueba, las cifras de referencia, el modelo de Power BI, las medidas y el registro de transformaciones, por la cascada |
| 1.12 | 11/12/2026 | R4: se explica por qué real − presupuesto flexible es aquí solo precio, cuando en general junta precio y cantidad. Ninguna cifra cambia | persona responsable | apartado 7, R4; glosario |
