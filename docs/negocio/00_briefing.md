---
titulo: El briefing del caso · cerrar cada mes, controlar el presupuesto y preparar el del año siguiente en la Central Nuclear Meridiana
estado: aprobado por la persona responsable el 01/12/2026; las preguntas son de partida y se fijan al aprobar el problema
fecha_documento: 2026-12-01
dueno: persona responsable del proyecto (decide) · equipo de análisis de datos (redacta)
fuentes: la persona responsable, 01/12/2026 (alcance del caso, umbral y llegada de los datos); `docs/negocio/01_variables_y_restricciones.md` (CN-06, apartados 1, 6 y 7); `02_objetos_de_coste_y_recarga.md` (CN-07); `docs/empresa/` (CN-01 a CN-05); la ficha de la central con que se fabricaron los datos
---

# Briefing · Control de gestión de la Central Nuclear Meridiana

| De: | Dirección económico-financiera (supuesto) |
|---|---|
| Para: | Equipo de análisis de datos |
| Fecha: | con el cierre de diciembre de 2025 |

## La empresa
| Empresa | Central Nuclear Meridiana, explotada por una agrupación de sus eléctricas propietarias (supuesto) |
|---|---|
| Sector | Producción de electricidad de origen nuclear en España |
| Tamaño | Un reactor de agua a presión de 1.000 MW brutos. Produce unos 7 millones de MWh al año. Su presupuesto de gasto de 2025 ronda los 38 millones de euros al mes (supuesto). La plantilla no consta |
| Clientes y mercado | La agrupación no vende: reparte la energía y los costes entre sus socios, que la venden en el mercado. El caso valora la energía al precio de mercado del mes |
| Sistemas | SAP, del que se baja cada mes el extracto de partidas de coste con sus maestros (clases de coste, centros, proyectos y activos); una plantilla de Excel para el presupuesto, con un mes por columna; el sistema de la planta, con los días de parada y la producción (supuesto) |

## El problema
La central tiene tres centros de coste (Operación, Mantenimiento y Estructura y servicios) y un proyecto por cada
recarga y por cada año de inversión. Cada mes compara lo gastado con lo presupuestado (supuesto), pero la información no
encaja:
- el real sale de SAP en un fichero por mes, un apunte por fila;
- el presupuesto sale de la plantilla de Excel con los doce meses en columnas;
- la producción, que mueve la mitad del gasto, está en otro sistema.

Juntarlo cuesta trabajo a mano en cada cierre. Además, sin la producción al lado, una desviación no dice si la central
produjo distinto, si pagó una tarifa distinta o si gastó de más. La recarga, que no cae todos los años, mezcla en el
mismo mes un gasto del año y una revisión que se activa.

Lo que cuesta hoy no consta.

## Contexto
La dirección quiere un cierre mensual que se haga solo con los ficheros que llegan, un control del presupuesto que
separe lo que depende de la central de lo que no. También quiere un presupuesto de 2026 preparado con la experiencia
de 2024 y 2025 (supuesto). Ahora, porque 2025 ha tenido una recarga más larga de lo previsto y 2026 no tendrá ninguna. Además, la fecha
de cierre de la central puede cambiar. Con ella cambia la amortización.

Empieza con el real de enero de 2024 a diciembre de 2025 y el presupuesto de 2025. Si sale bien, el cierre y el
control se repetirían cada mes con el fichero nuevo de SAP.

## Objetivos
1. Cerrar cada mes con el real de SAP cuadrado, los gastos del mes completos y los proyectos liquidados.
2. Explicar cada desviación de 2025 frente al presupuesto por su causa: producir distinto, pagar o consumir distinto
   por MWh, o la recarga.
3. Medir cuánto cuesta el MWh y de qué se compone.
4. Preparar el presupuesto de 2026 por partida y mes, con tres escenarios de fecha de cierre y de impuestos.

## Preguntas de partida
Son las preguntas que la empresa quiere contestar. Se revisan con los datos y se fijan al aprobar el problema.
1. ¿Cuadra el real de cada mes con el fichero de SAP? ¿Están todos los gastos que se devengan cada mes y ningún apunte
   sin objeto? (dar el mes por cerrado)
2. ¿Están liquidados los proyectos: el mantenimiento de la parada a gasto, la revisión y la inversión a activo, la
   revisión anterior dada de baja? (cerrar el mes con el inmovilizado y la amortización correctos)
3. ¿Qué desviaciones de 2025 pasan del umbral de explicación? ¿Cuántos euros de cada una se deben a producir distinto y
   cuántos a pagar o consumir distinto por MWh? (pedir la explicación a quien responde de cada causa)
4. ¿Cuántos euros se desvió la recarga de 2025? ¿Qué parte viene de los días de más y qué parte del coste por día?
   (presupuestar la recarga siguiente)
5. ¿Cuántos euros cuesta el MWh cada mes? ¿Qué parte es combustible, cuál tributos, cuál operación y mantenimiento y
   cuál amortización? (explicar a la dirección por qué sube o baja el coste)
6. ¿Cuántos euros hay que presupuestar en 2026 por partida y mes, en cada escenario? (aprobar el presupuesto y saber
   cuánto cambia si se prorroga la central)

Las conclusiones tienen que poder convertirse en pasos concretos que adelanten cada decisión de gasto a antes del
cierre del mes siguiente.

## Alcance
- Periodo: real de enero de 2024 a diciembre de 2025, mes a mes; presupuestos de 2025 y de 2026.
- Fuentes: los ficheros que baja SAP (24 extractos mensuales y sus maestros), la plantilla del presupuesto y los datos
  de operación de la planta.
- Qué entra y qué queda fuera: entran el gasto, los proyectos de recarga y de inversión, la amortización contable y la
  fiscal. Quedan fuera la venta de la energía entre los socios, la caja y los plazos de pago, el IVA y la elección de
  proyectos de inversión.
- Indicadores principales: ejecución del presupuesto, desviación frente al presupuesto estático y al flexible, coste
  por MWh, días y coste por día de la recarga, factor de carga.

## Entregables
- Informe ejecutivo para el equipo directivo, de dos páginas y tres como mucho, con las conclusiones, el plan de acción
  y el trabajo realizado.
- Informe final con la respuesta a cada pregunta, sus límites y las decisiones propuestas.
- Cuadro de mando para seguir el gasto, la producción y la recarga de cada mes, con filtros por partida, centro,
  proyecto y mes.
- La plantilla del presupuesto de 2026 en Excel, con sus tres escenarios.
- El cierre de cada mes, que se repite con el fichero de SAP del mes siguiente.
- Plazos: no consta.

## Cómo se trabaja
- Acceso a los datos: los ficheros llegan en CSV y no se tocan; todo cambio se hace en una copia y queda registrado.
- Método: técnicas que se puedan explicar a quien va a usar el resultado. Power Query recoloca los datos dentro de
  Power BI. Cada cifra se calcula por dos vías que coinciden al céntimo: Power BI y Python o SQL.
- Confidencialidad: los datos no tienen personas. Los responsables de centro van por su cargo.
- Transparencia: los métodos y las herramientas se explican en la documentación técnica.
- Acciones: cada conclusión acaba en una propuesta práctica, o en lo que faltaría saber para proponerla.

## Quién está
| Papel | Quién |
|---|---|
| Encarga y decide | Dirección económico-financiera (supuesto) |
| Usa el resultado | La dirección de la central y los responsables de los tres centros de coste (supuesto) |
| Da los datos | Administración, desde SAP; Operación, desde el sistema de la planta (supuesto) |
| Valida las cifras | Control de gestión (supuesto) |
