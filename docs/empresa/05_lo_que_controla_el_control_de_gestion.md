---
codigo: CN-05
titulo: "Lo que controla el control de gestión de una central nuclear: centros de coste, indicadores, qué mueve cada gasto y las preguntas que el caso tendrá que contestar"
version: "1.0"
fecha: 2026-11-30
estado: borrador, pendiente de revisión de la persona responsable
clasificacion: uso interno
elabora: equipo de análisis de datos
revisa: control de gestión
aprueba: dirección económico-financiera
---

# Lo que controla el control de gestión

**En resumen.** Este documento junta los cuatro anteriores en lo que necesita el futuro dataset: qué mueve cada gasto,
con qué indicadores se mide la central y qué preguntas de presupuesto y gestión tendría que poder contestar el caso. Es
una propuesta para revisar. Ninguna cifra de aquí es todavía un dato de la central del caso.

## 1. Qué mueve cada gasto

| Gasto | Lo que lo mueve | Cuándo se paga | Documento |
|---|---|---|---|
| Plantilla propia | número de personas | cada mes | CN-03 |
| Contratistas de la parada | días de parada y alcance de los trabajos | en la recarga | CN-04 |
| Mantenimiento ordinario | plan de mantenimiento | todo el año | CN-03 |
| Combustible consumido | energía producida y coste de cada elemento | según el quemado | CN-02 |
| Prestación a Enresa | energía bruta del mes, por la tarifa y el coeficiente del reactor | se devenga cada mes y se autoliquida en los tres meses siguientes | CN-03 |
| Impuesto sobre el valor de la producción | ingresos por la energía | a cuenta trimestral, cierre anual | CN-03 |
| Impuesto sobre el combustible gastado | kilogramos de metal pesado descargados | al final del ciclo, a cuenta en junio y diciembre | CN-03 |
| Impuesto sobre los residuos | metros cúbicos acondicionados | año natural, a cuenta en junio y diciembre | CN-03 |
| Tasa del regulador | potencia y número de reactores, actualizada cada año por la Ley de Presupuestos | cada mes, por dozavas partes | CN-03 |
| Seguros | coberturas contratadas | anual | CN-03 |
| Amortización | inversión acumulada y fecha de cierre | cada mes | CN-02 |
| Inversión | modificaciones de diseño, revisión periódica, mejoras | sobre todo en la parada | CN-04 |

## 2. Los indicadores

**De producción**, con las definiciones de Foro Nuclear (documento CN-01): energía bruta y neta, factor de carga,
factor de operación, factor de disponibilidad y factores de indisponibilidad programada y no programada.

**De coste**, propuestos para el caso:

- coste total por MWh producido, separado en fijo, combustible, tasas e impuestos y amortización;
- coste de la parada de recarga y sus días, frente a lo presupuestado;
- coste del combustible por MWh;
- peso de las tasas e impuestos sobre el coste variable, la cifra que CNAT da como «más del 75%».

**De inversión:** grado de ejecución del plan de inversiones y plazo de recuperación frente a la fecha de cierre.

## 3. Los centros de coste

Las fuentes leídas no dan la estructura de centros de coste de una central. Para el caso se propone una por función,
que habrá que validar: operación, mantenimiento, combustible y química, protección radiológica, ingeniería y
modificaciones de diseño, seguridad y licencias, residuos, servicios generales y administración, más un centro
temporal por cada parada de recarga.

## 4. Las preguntas que el caso tendría que contestar

Vienen del análisis previo del 30/11/2026 y se ligan a las tareas habituales de control de gestión:

- ¿Cuánto hay que presupuestar el año que viene, con parada de recarga o sin ella?
- ¿Dónde se desvió la última parada: más días, más horas de contratistas o precios?
- ¿Cuánto cuesta el MWh y qué parte es combustible, explotación, tasas e impuestos y amortización?
- ¿Compensa una inversión que se recupera después de la fecha de cierre?
- ¿Cuánto hay que amortizar cada año hasta el cierre? ¿Qué pasa si se prorroga?
- ¿Cuánto combustible se ha consumido y cuánto queda en el reactor?

La sexta ya tiene respuesta de método: Iberdrola separa el combustible en curso de fabricación del introducido en el
núcleo y lo consume según el quemado (documento CN-02).

## Límites

- La tabla del apartado 1 sale de los documentos CN-02 a CN-04. Cuándo se paga cada gasto viene de la norma, salvo la
  plantilla, el mantenimiento, los seguros y la amortización, que son supuestos razonables.
- Para fijar el tamaño de cada partida, el caso puede partir de la estructura media de PwC (documento CN-03), escalada a
  la producción de la central ficticia. Es una propuesta.
- Los indicadores de coste y los centros de coste son una propuesta. No los ha validado nadie.
- La central del caso, sus cifras y su nombre están sin decidir. Tiene que ser ficticia y no imitar a ninguna real.

## Lo que quedaba por decidir

- Si la estructura de los apartados 1 a 3 sirve como base de la página «cómo funciona la central» del futuro dataset.
- Si el caso sigue con el alcance mínimo de las seis preguntas, como recomendaba el análisis previo, o con un caso
  entero como el de Coureval (repositorio `control-presupuestario-gestion`).

## Historial de cambios

| Versión | Fecha | Cambio |
|---|---|---|
| 1.0 | 30/11/2026 | primera versión |
