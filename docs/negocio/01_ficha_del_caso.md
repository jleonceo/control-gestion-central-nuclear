---
codigo: CN-08
titulo: "Ficha del caso: qué pide la dirección de la Central Nuclear Meridiana, en qué punto está, por qué es buen momento y qué palancas e indicadores mueven su gasto"
version: "1.11"
fecha: 2026-12-02
estado: aprobada entera por la persona responsable el 01/12/2026: la ficha y «El problema»; la 1.6 alinea el umbral con R1; la 1.7, por la cascada de las reglas 1.5; la 1.8, por la de las reglas 1.6 (prorrateo fiscal); la 1.9, por la de las reglas 1.7; la 1.10, por la de las reglas 1.8; la 1.11, por la de las reglas 1.9
clasificacion: uso interno
elabora: equipo de análisis de datos
revisa: control de gestión
aprueba: dirección económico-financiera
---

# Ficha del caso

**En resumen.** La central compara cada mes lo gastado con lo presupuestado, pero sin la producción al lado no sabe si
una desviación es suya o viene de producir distinto o de una tarifa. El caso la lleva de juntar ficheros a mano a un
cierre que se hace solo y a un control que separa lo que depende de la central. Propone dos palancas: explicar cada
desviación frente al presupuesto flexible y presupuestar la recarga por días y coste por día. La cifra que dirá si
sirve es la parte de la desviación que depende de la gestión de la central.

## 1. El problema

**Aprobado por la persona responsable el 01/12/2026.** Sale de las seis preguntas de partida del briefing,
revisadas con el reconocimiento de los datos (`../../informes/reconocimiento/reconocimiento_de_los_datos.ipynb`). Las
cifras de este apartado son provisionales: salen de los datos sin limpiar. Las marcadas con (2v) se rehicieron además
por otra vía y coinciden al céntimo.

**Qué se quiere saber.** Si cada mes de 2024 y 2025 queda cerrado con el real de SAP cuadrado y los proyectos
liquidados. Qué parte de las desviaciones de 2025 depende de la gestión de la central y qué parte de producir distinto.
Cuánto cuesta el MWh y por qué cambia. Cuánto hay que presupuestar en 2026. Ninguna pregunta acaba en un modelo que
aprenda de los datos: cada respuesta sale de una regla del apartado 7 de las reglas de negocio.

**Alcance y restricciones.** Los del briefing y las reglas: real de enero de 2024 a diciembre de 2025, todos los meses
cerrados. Solo 2025 tiene presupuesto de gasto, así que las desviaciones son de 2025. No se aparta reserva para validar,
porque no hay modelo (`../fuentes/02_datos_necesarios.md`).

### Las seis preguntas

**1. ¿Cuadra el real de cada mes con el fichero de SAP y están todos sus gastos?**
- Tabla: el extracto de los 24 meses, un apunte por fila, con su clase y los MWh del mes.
- Método: las seis comprobaciones del cierre (reglas, R8).
- Lo que exige y lo medido: los 24 meses, con su suma por fichero y un objeto en cada apunte de gasto. Están los 24; el
  total cuadra por dos vías, 975.891.010,70 € (2v); ningún apunte de gasto va sin objeto.
- Veredicto: **se contesta.**

**2. ¿Están liquidados los proyectos y es correcta la amortización?**
- Tabla: los apuntes a proyectos, las liquidaciones, las bajas y las activaciones, con los activos y la amortización
  fiscal.
- Método: las comprobaciones 4 a 6 del cierre (R8) y la amortización contable y fiscal (R9).
- Lo que exige y lo medido: el saldo de cada elemento de proyecto a fin de mes y la amortización de cada activo. Ningún
  elemento queda con saldo: 0 de 168 combinaciones de elemento y mes. Las amortizaciones del extracto cuadran con la
  tabla fiscal en los 11 pares de activo y año.
- Veredicto: **se contesta.** El ajuste fiscal lleva escritos sus dos límites (reglas, apartado 13). La tabla fiscal
  que llega aplica el 3 % del año entero a las revisiones que solo están unos meses en servicio. Con el prorrateo por
  meses de R9, el ajuste sube 699.387,50 € entre 2024 y 2025; se da como hallazgo, sin tocar la tabla. La cifra vale
  mientras sigan sin resolver tres puntos abiertos de las reglas (apartado 13): si el 3 % de la tabla vale para las
  revisiones, si cabe otro método del artículo 12.1 de la ley y cómo se deduce lo que queda de una revisión al darla de
  baja. Si cambia uno, cambia la cifra.

**3. ¿Qué desviaciones de 2025 pasan del umbral? ¿Cuántos euros de cada una vienen de producir distinto y cuántos de
pagar o consumir distinto?**
- Tabla: real y presupuesto de 2025 por clase de coste, centro y mes, con los MWh y el precio de la energía.
- Método: el umbral (R1), el presupuesto flexible (R3) y los cuatro tipos de desviación (R4).
- Lo que exige y lo medido: el presupuesto pasado a filas, 156 filas que suman lo mismo que antes. Los 13 pares de clase
  y centro del real coinciden con los del presupuesto. Lo que el presupuesto lleva dentro (MWh, días, coste por día y
  precio) se cumple los 12 meses. Enresa, ecotasa y combustible no tienen desviación de precio, −0,01 € en el año entre las tres: su
  desviación es toda de volumen. La del impuesto del 7 % por precio es de 297.383 € (2v). Pasan del umbral 16 (2v) de las
  156 combinaciones de clase, centro y mes: 12 del mantenimiento ordinario, la del impuesto del 7 % de mayo y tres de la
  recarga (el mantenimiento en parada de octubre y la amortización de la revisión de noviembre y diciembre). Esas tres
  ya se explican en el proyecto de la recarga (reglas, R6), así que al centro se le piden 13.
- Veredicto: **se contesta.**

**4. ¿Cuántos euros se desvió la recarga de 2025? ¿Qué parte viene de los días de más y qué parte del coste por día?**
- Tabla: la recarga de 2025 por elemento de proyecto y mes, con su presupuesto pasado a filas y los días de parada.
- Método: la desviación de la recarga (R6) y, aparte, la energía que no se produjo (R7).
- Lo que exige y lo medido: el coste real del proyecto, su presupuesto y los días. Los 35 días presupuestados se
  confirman por cuatro vías; los reales son 42. La desviación es de 4.480.000 € (2v): 3.850.000 € por los siete días de
  más y 630.000 € por el coste por día.
- Veredicto: **se contesta.**

**5. ¿Cuántos euros cuesta el MWh cada mes? ¿Qué parte es combustible, tributos, operación y mantenimiento y
amortización?**
- Tabla: el gasto de cada clase y mes con los MWh brutos del mes.
- Método: el coste por MWh y sus cuatro componentes (reglas, apartado 6).
- Lo que exige y lo medido: el gasto y los MWh de cada mes. Hay MWh en 23 de los 24 meses; marzo de 2024 está entero
  en parada y entra en el acumulado del año. El MWh costó 61,36 € en 2024 y 65,43 € en 2025 (2v). La subida se parte
  en lo que viene de producir distinto y lo que viene de gastar distinto, en el orden de R4 (reglas, apartado 6).
- Veredicto: **se contesta**, sin cifra mensual en marzo de 2024.

**6. ¿Cuántos euros hay que presupuestar en 2026 por partida y mes, en cada escenario?**
- Tabla: el presupuesto de 2026 que construye el caso, por escenario, clase y mes, con el real de 2024 y 2025 y los
  activos.
- Método: R10. Lo variable, por inductor y tarifa; la operación y el mantenimiento, sobre el real de 2025 con un 2 %; la
  amortización, con la fecha de cierre de cada escenario. Se compara con el presupuesto de 2026 que llega, que es la
  versión actual de la plantilla.
- Lo que exige y lo medido: el factor de carga y la operación y el mantenimiento reales, que están en los 24 meses; lo
  pendiente de amortizar de cada activo; el precio de la energía de 2026, que solo trae la plantilla. La plantilla suma
  476.860.297 € (2v) en el escenario base y parte del presupuesto de 2025. Su mantenimiento ordinario queda un 6,1 % (2v) por
  debajo del real de 2025, que se pasó de su presupuesto los doce meses, un 8,6 % (2v).
- Veredicto: **se contesta, solo con el precio de la energía de la plantilla.** Si la empresa da otra previsión, cambia
  el impuesto del 7 % de 2026.

**La pregunta que propuso el reconocimiento** (el mantenimiento ordinario se pasa los doce meses) no entra como pregunta
nueva. La contesta la 3, que mide su desviación; la 6 lo presupuesta sobre el real.

### Cuándo está contestado

Cada pregunta, con su cifra calculada por dos vías que coinciden al céntimo: Power BI frente a Python o SQL (R12). Las
respuestas salen en las tres salidas del briefing y en la plantilla de Excel de 2026.

### Lo que no aplica

Las seis comprobaciones que el método pide a una pregunta que acaba en una regla o un modelo que decide no aplican:
ninguna respuesta decide sola sobre nada ni sobre nadie. El caso informa a la dirección y su valor se mide con la cifra
del apartado 6. No hay datos de personas.

## 2. Dónde está la empresa

**Business analytics**, el segundo de los cinco peldaños de la analítica de negocio (supuesto). Tiene el primero: SAP,
del que baja el extracto de cada mes con sus maestros. Tiene también una plantilla de Excel para el presupuesto. Sobre ellos compara
el gasto con el presupuesto, que es describir lo que pasó. No lo junta con la producción de la planta, así que no
separa lo que se debe a producir distinto de lo que se debe a gastar distinto.

El caso la sube a **data analytics**. Junta el extracto de SAP, el presupuesto pasado de columnas a filas y la
operación de la planta en un modelo de datos cuadrado con SAP. Con él explica cada desviación por su causa y prepara
el presupuesto siguiente con reglas. No llega a data science, porque ninguna cifra sale de un modelo que aprende de los
datos.

## 3. Por qué es buen momento

| Condición | Lo que la sostiene |
|---|---|
| Caso de uso | En la agenda: el cierre de 2025, una recarga más larga de lo previsto y el presupuesto de 2026 por hacer. Accionable: cada desviación explicada tiene un responsable. Medible: cada cifra se cuadra al céntimo con SAP. Rápido: los ficheros de SAP, la plantilla y la operación ya están en `data/raw/` |
| Usuario | La dirección de la central y los responsables de los tres centros (supuesto). Su interés no se puede comprobar |
| Sponsor | La dirección económico-financiera, que encarga el caso (supuesto). Tiene poder, porque aprueba el presupuesto. Tiene visibilidad, porque el cierre llega cada mes a la dirección |

Las tres condiciones se dan a la vez. El usuario y el sponsor se dan por supuestos.

## 4. Objetivo y palancas

**Objetivo.** Cerrar cada mes con el real cuadrado, explicar cada desviación por lo que depende de la central y
preparar el presupuesto del año siguiente con lo aprendido.

| Palanca | A qué coste sirve | Indicador | Referencia |
|---|---|---|---|
| **Explicar cada desviación frente al presupuesto flexible** (principal) | el gasto que sigue a los MWh: Enresa, ecotasa, impuesto del 7 % y combustible. Una desviación que solo viene de producir menos no se pide explicar como gasto; una que viene de pagar o consumir más por MWh, sí, salvo el impuesto del 7 %, que se explica pero no se imputa a la central | desviación frente al flexible; coste por MWh | la tarifa por MWh de cada partida la fija la norma (CN-06, apartado 2.2) |
| **Presupuestar la recarga por días y coste por día** (secundaria) | la parada de recarga. Cada día de más cuesta su coste por día y, además, la energía que no se produce | días de parada; coste por día; desviación de la recarga en días y en precio | unos 543.478 € por día en la recarga de Vandellòs II de 2024, de prensa (CN-04) |

Los fijos (personal, mantenimiento ordinario, servicios y seguros, CSN, impuesto sobre el combustible gastado y
amortización) entran por la primera palanca
frente al presupuesto estático, porque no dependen de los MWh. Las preguntas 1 y 2 del briefing no mueven ninguna
palanca: dejan cuadrado el cierre sobre el que se leen las dos.

## 5. Indicadores

| Indicador | Cómo se calcula | Mejor si | Punto de corte | Desfavorable si |
|---|---|---|---|---|
| Ejecución del presupuesto | real acumulado entre presupuesto acumulado de los mismos meses cerrados | cerca del 100 % | ninguno | pasa del 100 % en un gasto |
| Desviación frente al estático | real menos presupuesto, por partida, objeto y mes, en euros y en % | cerca de 0 | el de la fila siguiente: en las partidas fijas y escalonadas el flexible es el presupuesto | es positiva en un gasto |
| Desviación frente al flexible | real menos tarifa presupuestada por MWh reales, en las partidas variables | cerca de 0 | se explica si pasa a la vez del 5 % de su presupuesto flexible y de 100.000 €, sin signo (reglas, R1) | es positiva |
| Coste por MWh | gasto del mes entre MWh brutos, por componente | baja | ninguno | sube sin cambio de tarifa |
| Factor de carga | MWh brutos entre 1.000 MW por las horas sin parada | cerca del presupuestado | ninguno | baja del presupuestado |
| Días de parada | días de la recarga en el año | los presupuestados o menos | la parada se explica siempre (CN-06, apartado 7.2) | pasa de los presupuestados |
| Coste por día de parada | coste del proyecto de recarga entre sus días | baja | ninguno | pasa del presupuestado |

Un porcentaje de varios meses se calcula con los totales, nunca como media de los porcentajes de cada mes. Solo se
comparan meses cerrados (CN-06, restricción 8).

## 6. La cifra que mide valor

**De cada 100 € de desviación de 2025 frente al presupuesto, cuántos dependen de la gestión de la central y cuántos de
producir distinto.** Lo que depende de la gestión es la desviación frente al flexible, salvo la del impuesto del 7 %, que sigue
al precio de mercado. También dependen la de la recarga y la de los fijos, salvo la tasa del CSN y el impuesto sobre el
combustible gastado: su tarifa la fija la norma (reglas, R5; decidido por la persona responsable el 02/12/2026). Lo que no depende es la diferencia entre el flexible y el estático, salvo la parte que viene de los días de parada de más de la recarga: esa energía se perdió por alargar una parada programada, que el OIEA cuenta bajo el control de la dirección de la planta (reglas, R5; decidido por la persona responsable el 02/12/2026). Aprobada por la persona responsable el 01/12/2026 como
buena práctica. Cada desviación se toma sin signo por clase de coste, centro y mes, el
nivel en que se explica, para que un mes favorable no tape uno desfavorable (reglas, R5; decidido por la persona responsable el 01/12/2026). La eficiencia de la recarga y el volumen de sus días de más tienen la misma causa: se suman con su signo y la suma entra sin signo, para no contar dos veces los mismos días (reglas, R5; decidido por la persona responsable el 04/12/2026).

La desviación se separa en cuatro tipos, todos frente al presupuesto flexible:

| Tipo | Qué es | Dónde sale en la central | ¿Depende de la gestión? |
|---|---|---|---|
| Volumen | se produjo más o menos MWh de lo presupuestado | Enresa, ecotasa, impuesto del 7 % y combustible | no, salvo la de los días de parada de más de la recarga |
| Precio | se pagó distinto por cada unidad | el combustible consumido por MWh; el coste por día de la recarga | sí; el precio del impuesto del 7 %, no: sigue al precio de mercado de la energía |
| Eficiencia o cantidad | se usó más o menos de lo previsto para hacer lo mismo | los días de parada de la recarga | sí |
| Gasto de los fijos | un gasto que no depende de producir se pasa o se queda corto | personal, mantenimiento ordinario, servicios y seguros, CSN, impuesto sobre el combustible gastado y amortización | sí, salvo el CSN y el impuesto sobre el combustible gastado: su tarifa la fija la norma |

No hay desviación de mezcla de productos: la central produce una sola cosa, el MWh, con un solo reactor.

| Pregunta | Respuesta |
|---|---|
| ¿Qué consigue quien la recibe? | Pide explicaciones solo por lo que la central puede cambiar |
| ¿De quién? | De la dirección y de cada responsable de centro |
| ¿Se mide cada periodo? | Sí, cada mes cerrado, con el real, el presupuesto y los MWh |
| ¿Se puede actuar en semanas? | En parte: los fijos y el consumo por MWh, sí; las tarifas, no |
| ¿Puede subir sin más valor? | Sí: si la central produce lo presupuestado, toda la desviación pasa a ser de gestión sin que nada mejore. Por eso va con la desviación de volumen al lado. Va también con la desviación neta, porque suma sin signo. Al lado va su rango sin los fijos que no pasan el umbral (reglas, R5) |

## 7. Preguntas semilla

Se contestan en el reconocimiento de los datos, antes de aprobar el problema.

**El cierre**
- ¿Están los 24 meses? ¿Cuadra el total de cada fichero con su suma? ¿Hay algún apunte sin objeto?
- ¿Qué gastos aparecen cada mes y cuáles faltan en algún mes? ¿Por qué?
- ¿Queda algún elemento de proyecto con saldo a fin de mes?

**El gasto frente a la producción** (primera palanca)
- ¿Qué meses tienen parada y cuánto produce la central en ellos?
- ¿Qué parte del gasto de cada mes sigue a los MWh?
- ¿Cuánto cambia el coste por MWh de 2024 a 2025 y en qué partidas?

**La recarga** (segunda palanca)
- ¿Cuánto costaron las recargas de 2024 y 2025, en total y por día?
- ¿Cómo se reparte su coste entre gasto del año y revisión activada?

**El presupuesto**
- ¿Cómo queda el presupuesto de 2025 al pasarlo a un mes por fila? ¿Suma lo mismo antes y después?
- ¿En qué se diferencian los tres escenarios de 2026?

## 8. Límites y puntos abiertos

- El peldaño, el usuario y el sponsor son supuestos.
- La referencia del coste por día es de prensa, de una sola recarga.
- El presupuesto de 2026 llega en `data/raw/` como sale de la plantilla. Es la referencia con que se compara el que
  construye el caso; su precio de la energía se usa porque no hay otro (reglas, R10, decidido por la persona responsable el 01/12/2026).

## 9. Lo que falta para empezar

Nada: el problema está aprobado. Sigue la fase 4: el modelo de datos en Power BI. Desde aquí los datos no se cambian.

## Fuentes

- `00_briefing.md`: lo que pide la dirección.
- `01_variables_y_restricciones.md` (CN-06): variables, restricciones, umbral y los tres trabajos.
- `02_objetos_de_coste_y_recarga.md` (CN-07): centros, proyectos y tratamiento de la recarga.
- `../empresa/04_los_procesos.md` (CN-04): la recarga de Vandellòs II de 2024.

## Historial de cambios

| Versión | Fecha | Cambio |
|---|---|---|
| 1.0 | 01/12/2026 | primera versión: dónde está la empresa, por qué es buen momento, objetivo, palancas, indicadores, cifra que mide valor y preguntas semilla; el problema, en borrador hasta el paso 1 |
| 1.1 | 01/12/2026 | la cifra que mide valor, aprobada por la persona responsable, con los cuatro tipos de desviación (volumen, precio, eficiencia y gasto de los fijos) y sin la de mezcla |
| 1.2 | 01/12/2026 | aprobados por la persona responsable dónde está la empresa, por qué es buen momento, objetivo, palancas, indicadores y preguntas semilla |
| 1.3 | 01/12/2026 | el impuesto del 7 % sale de lo que depende de la gestión, porque sigue al precio de mercado de la energía; cascada de las reglas de negocio, versión 1.0 (R5), aprobada por la persona responsable |
| 1.4 | 01/12/2026 | «El problema» propuesto con el reconocimiento de los datos, pendiente de la persona responsable. Por la cascada de las reglas 1.1: el uso del presupuesto de 2026 que llega queda decidido (apartado 8) y la cifra que mide valor dice en qué nivel se quita el signo (apartado 6) |
| 1.5 | 01/12/2026 | «El problema» aprobado por la persona responsable: seis preguntas, cada una con su tabla, su método y su veredicto |
| 1.6 | 01/12/2026 | apartado 5: el umbral de explicación se aplica frente al presupuesto flexible, como fija R1; antes la tabla lo ponía también frente al estático, que en las cuatro partidas variables daba otro corte. Lo vio el diseño del modelo; lo aprobó la persona responsable con el diseño |
| 1.7 | 02/12/2026 | por la cascada de las reglas 1.5, que salen de la auditoría del cierre del ETL. Pregunta 3: de las 16 combinaciones que pasan del umbral, tres son de la recarga y se explican en su proyecto; al centro se le piden 13. Antes decía solo que 12 eran del mantenimiento ordinario. Apartados 4 y 6: los fijos son los de R4, con el impuesto sobre el combustible gastado y la amortización; la tasa del CSN y ese impuesto no dependen de la gestión |
| 1.8 | 02/12/2026 | por la cascada de las reglas 1.6. Pregunta 2: la tabla fiscal que llega aplica el 3 % del año entero a las revisiones; con el prorrateo por meses de R9, el ajuste sube 648.725,00 € entre 2024 y 2025. Antes no se decía |
| 1.9 | 02/12/2026 | por la cascada de las reglas 1.7. Pregunta 2: el ajuste con prorrateo sube 699.387,50 €; antes decía 648.725,00 €, contado hasta la fecha de fin del maestro de activos y no hasta el mes de la baja |
| 1.10 | 02/12/2026 | por la cascada de las reglas 1.8. Apartado 6: el volumen de los días de parada de más de la recarga depende de la gestión, con la definición del OIEA; antes todo el volumen quedaba fuera |
| 1.11 | 02/12/2026 | por la cascada de las reglas 1.9, con las correcciones del auditor del análisis. Pregunta 2: el ajuste con prorrateo dice de qué puntos abiertos depende. Pregunta 3: Enresa, ecotasa y combustible suman −0,01 € de precio en el año; antes decía 0,03 €, una cifra que no salía de ningún fichero. Pregunta 5: la subida del MWh se parte en producir y gastar distinto. Apartado 6: la cifra va con la neta y su rango |
