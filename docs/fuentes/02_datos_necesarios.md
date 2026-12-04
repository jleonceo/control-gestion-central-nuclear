---
codigo: CN-10
titulo: "Datos necesarios del caso: qué tablas llegan de SAP, de la plantilla del presupuesto y de la planta, para qué pregunta sirve cada una, en qué orden se usan y qué no dejan saber"
version: "1.1"
fecha: 2026-12-01
estado: aprobado por la persona responsable el 01/12/2026: entran las doce tablas, sin reserva de validación
clasificacion: uso interno
elabora: equipo de análisis de datos
revisa: control de gestión
aprueba: dirección económico-financiera
---

# Datos necesarios

**En resumen.** Las doce tablas que llegan cubren las seis preguntas de partida del briefing. Cada pregunta tiene la
tabla de la que sale. Cada factor que la mueve tiene su columna, salvo tres: los días presupuestados de la recarga, las
tarifas presupuestadas y el precio de la energía para 2026. Los dos primeros salen de las reglas de negocio y se
comprueban contra el presupuesto. El tercero solo lo trae la plantilla de 2026; se puede pedir a la empresa. Ninguna
pregunta acaba en un modelo que aprenda de los datos, así que no se aparta ninguna reserva para validar.

## 1. Entidades y datos de cada una

- **Centro de coste:** tres, con su responsable por cargo, su validez, su nodo del árbol y su centro de beneficio. El
  árbol tiene la raíz, dos nodos y los tres centros.
- **Clase de coste:** diecisiete, con su grupo (variable, escalonado, fijo, proyecto o balance), si es tributo y su
  inductor.
- **Apunte:** cada línea del extracto de SAP, con su fecha, su clase, un solo objeto (un centro o un elemento de
  proyecto; las activaciones, ninguno), su activo si lo tiene y su origen (devengo, factura, liquidación, amortización,
  baja o activación).
- **Proyecto y elemento de proyecto:** dos recargas y tres inversiones anuales, la de 2026 creada sin apuntes; cada
  elemento con su receptor y su porcentaje.
- **Activo:** la instalación, las inversiones y la revisión de cada recarga, con su alta, su coste, lo pendiente al
  1/1/2024, el fin de su plan y la amortización fiscal acumulada.
- **Mes:** la operación de la planta (días de parada, horas disponibles, factor de carga, MWh brutos, precio y valor de
  la energía).
- **Presupuesto:** el de gasto de 2025 y de 2026 por clase, centro y escenario, con los meses en columnas; el de los
  proyectos de 2025 y 2026 por elemento.

## 2. Las tablas

| Tabla | De dónde llega | Grano | Filas | Para qué sirve |
|---|---|---|---:|---|
| extracto de SAP (24 ficheros, uno por mes) | SAP | un apunte | 911 | el real de cada clase, centro y mes; el coste de cada proyecto; las liquidaciones, bajas y activaciones |
| clases de coste | SAP | una clase | 17 | el grupo de cada gasto, que decide si se flexibiliza |
| centros de coste y árbol de centros | SAP | un centro; un nodo | 3; 6 | a quién se pide cada explicación y cómo se agrupa |
| proyectos y elementos de proyecto | SAP | un proyecto; un elemento | 5; 7 | el presupuesto y el estado de cada proyecto; a dónde se liquida cada elemento |
| activos fijos | SAP | un activo | 7 | el registro de activos y la base de la amortización |
| amortización fiscal | cálculo fiscal | activo y año | 11 | la contable, la fiscal y el ajuste de cada año |
| operación mensual | sistema de la planta | un mes | 24 | los MWh, los días de parada y el precio, que mueven el gasto variable |
| presupuesto de gasto de 2025 | plantilla de Excel | escenario, clase y centro, con 12 meses en columnas | 13 | la comparación de cada mes de 2025 |
| presupuesto de gasto de 2026 | plantilla de Excel | lo mismo, con tres escenarios | 39 | la referencia del presupuesto de 2026 |
| presupuesto de los proyectos | plantilla de Excel | proyecto y elemento, con 12 meses en columnas | 4 | la desviación de la recarga de 2025 y de la inversión |

Las filas están medidas el 01/12/2026 en el manifiesto de `data/raw/`.

**El orden de uso.** Primero los maestros, que fijan los códigos válidos. Después el extracto: se juntan los 24 meses y
se cuadra cada fichero con su suma antes de usarlo. Los presupuestos se pasan de un mes por columna a un mes por fila y
se cuadran con su total antes y después. Sobre el extracto se cruzan el presupuesto (por clase, centro y mes), la
operación (por mes) y los proyectos (por elemento). Los activos y la amortización fiscal van aparte y se cuadran con
las amortizaciones del extracto.

## 3. Historial

El real va de enero de 2024 a diciembre de 2025, 24 meses cerrados. Hay presupuesto de gasto de 2025 y de 2026; 2024 no
tiene. Los activos traen fechas anteriores (la instalación es de 1988) y posteriores (la revisión de 2025 se amortiza
hasta 2027) porque recogen su vida entera.

**Sin reserva para validar.** El cierre, las desviaciones, el coste por MWh y el presupuesto de 2026 se calculan con las
reglas del apartado 7 de las reglas de negocio. Si al aprobar el problema alguna pregunta pasara a un modelo, la reserva
se apartaría entonces.

## 4. Fuentes internas

Las doce tablas llegan en CSV con su diccionario, su `schema.ini`, su README, su manifiesto (filas y huella de cada
fichero) y una copia en Excel de cada una para consultarla. Están en `data/raw/` desde el 01/12/2026, de solo lectura,
con las 74 huellas comprobadas contra el manifiesto.

## 5. Fuentes externas

No se trae ningún dato de fuera para calcular. Las tarifas de la norma, la cuota del CSN y los supuestos de la central
están en `../negocio/01_variables_y_restricciones.md` (CN-06) y en las reglas de negocio. La referencia de coste por día
de una recarga es de prensa (CN-04). Sirven para calcular el presupuesto flexible y para juzgar si una cifra es
razonable.

## 6. Datos personales

No hay. Los responsables de los centros van por su cargo.

## 7. Cobertura de cada pregunta

Una fila por cada factor que mueve la pregunta según el negocio. Las preguntas son las seis de partida del briefing.

| Pregunta | Lo que la mueve, según el negocio | Lo cubre | Si falta |
|---|---|---|---|
| 1 · ¿Cuadra cada mes y están todos sus gastos? | el apunte de cada mes | los 24 ficheros del extracto | — |
| 1 | la suma de control de cada fichero | la suma de sus importes y sus filas, contra el manifiesto | el manifiesto trae filas y huella, no importe: la suma se rehace por dos vías |
| 1 | los devengos que tocan cada mes | clase y origen de cada apunte; grupo de cada clase | — |
| 1 | si hubo producción ese mes | MWh de la operación mensual | — |
| 1 | el objeto de cada apunte | centro o elemento de proyecto del extracto | — |
| 2 · ¿Están liquidados los proyectos? | lo cargado a cada proyecto | apuntes a sus elementos | — |
| 2 | a dónde va cada elemento | receptor y porcentaje de los elementos | — |
| 2 | la liquidación y la activación | apuntes de liquidación y de activación | — |
| 2 | la baja de la revisión anterior | apuntes de baja; fin del plan en los activos | — |
| 2 | la amortización correcta | activos fijos, amortización fiscal y apuntes de amortización | — |
| 3 · ¿Qué desviaciones de 2025 pasan del umbral y por qué causa? | real y presupuesto de cada clase, centro y mes | extracto y presupuesto de gasto de 2025, pasado a filas | — |
| 3 | los MWh reales | operación mensual | — |
| 3 | el precio real de la energía | operación mensual | — |
| 3 | las tarifas presupuestadas | falta como columna: salen de las reglas (R3) | se comprueban contra el presupuesto: Enresa entre su tarifa da los MWh presupuestados |
| 4 · ¿Cuánto se desvió la recarga de 2025, en días y en coste por día? | el coste real del proyecto | apuntes a los elementos de la recarga de 2025 | — |
| 4 | su presupuesto | presupuesto del proyecto y de sus elementos | — |
| 4 | los días reales | días de parada de la operación mensual | — |
| 4 | los días presupuestados | falta como columna: 35, de las reglas (R6) | se comprueban contra el presupuesto: 19.250.000 € entre 550.000 € al día |
| 5 · ¿Cuánto cuesta el MWh y de qué se compone? | el gasto de cada mes por clase | extracto, apuntes a los centros | — |
| 5 | los MWh brutos | operación mensual | — |
| 5 | qué clase va a cada componente | clases de coste y reglas (apartado 6) | — |
| 6 · ¿Cuánto hay que presupuestar en 2026? | el factor de carga y la operación y el mantenimiento reales | operación mensual y extracto de 2024 y 2025 | — |
| 6 | las tarifas de 2026 y la cuota del CSN | reglas (R10) y CN-06 | — |
| 6 | la amortización hasta la fecha de cierre de cada escenario | activos fijos y amortizaciones del extracto | — |
| 6 | el precio de la energía de 2026, para el impuesto del 7 % | falta: solo lo trae, implícito, el presupuesto de 2026 de la plantilla | se puede pedir a la empresa una previsión; mientras, se usa el de la plantilla y se dice |
| 6 | el presupuesto que ya llega | presupuesto de gasto de 2026, tres escenarios | es la referencia con que se compara el que construye el caso (reglas, R10) |

**Lo que la granularidad no deja saber:**
- la operación va por mes: se sabe cuántos días de parada tuvo cada mes, no a qué hora se paró ni qué equipo limitó la
  carga;
- el extracto trae cada factura de mantenimiento y de servicios, no la orden de trabajo ni el equipo: una desviación
  del mantenimiento ordinario se localiza en su mes, no en su equipo;
- la recarga va por elemento de proyecto y mes: se sabe cuánto costó y cuántos días duró, no qué trabajo la alargó;
- todo va en MWh brutos: la energía neta, sin el consumo propio de la central, no se puede saber.

## 8. Lo que entra en el caso

Las doce tablas de `data/raw/` tal como llegaron, con su diccionario, su `schema.ini`, su README y su manifiesto. No se
modifican: todo cambio se hace en una copia con un script y queda en el registro de transformaciones.

## 9. Límites y puntos abiertos

- El precio de la energía de 2026 solo llega dentro de la plantilla. Si la empresa da otra previsión, el impuesto del 7 %
  de 2026 cambia.
- Las tarifas y los días presupuestados no son columnas: se usan los de las reglas y el reconocimiento comprueba que
  cuadran con el presupuesto.
- Que cada pregunta tenga los datos suficientes lo mide el reconocimiento de los datos con esta tabla. El veredicto se
  da al aprobar el problema.

## Fuentes

- `../negocio/00_briefing.md`: las seis preguntas y el alcance.
- `../negocio/01_ficha_del_caso.md` y `../negocio/reglas-negocio.md`: palancas, preguntas semilla y decisiones R1 a R12.
- `../../data/raw/manifest.json`, `README.md` y `diccionario.md`: las tablas, sus filas y sus columnas, medidas el
  01/12/2026.

## Historial de cambios

| Versión | Fecha | Cambio |
|---|---|---|
| 0.1 | 01/12/2026 | primera versión |
| 1.0 | 01/12/2026 | aprobado por la persona responsable: entran las doce tablas; sin reserva de validación |
| 1.1 | 01/12/2026 | el presupuesto de 2026 que llega es la referencia con que se compara el del caso; antes se decidía al aprobar el problema. Cascada de las reglas 1.1, aprobada por la persona responsable |
