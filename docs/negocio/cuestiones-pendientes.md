---
titulo: Cuestiones pendientes del caso
estado: vivo desde el 03/12/2026
fecha_documento: 2026-12-03
dueno: persona responsable del proyecto (resuelve) · equipo de análisis de datos (apunta)
---

# Cuestiones pendientes

Cada cuestión pide un criterio que las reglas de negocio no recogen. La resuelve la persona responsable del proyecto.

## CP-001 · Cómo se reparte por meses la operación y el mantenimiento de 2026

- **Fecha:** 03/12/2026.
- **Petición:** la persona responsable pidió revisar el presupuesto de 2026 en Excel y corregir lo que estuviera flojo.
- **Motivo:** el script 07 pone en cada mes de 2026 el real del mismo mes de 2025 con un 2 % más. Así copia lo que tuvo
  de raro un mes concreto. El personal de marzo de 2025 quedó 156.140 € por encima de la media del resto del año, y el
  de abril, 146.825 €. Esas subidas pasan a marzo y abril de 2026. R10 dice que se parte del real de 2025 con un 2 %
  más y que se reparte por meses según cuándo se gasta, nunca el año entre doce, pero no dice cómo se decide cuándo se
  gasta.
- **Lo que haría falta:** que la persona responsable elija el criterio. Por ejemplo, seguir con el mes a mes de 2025 o repartir el año
  de 2025 con la forma media de 2024 y 2025. Cambiar R10 va por la cascada del caso.
- **Estado:** resuelta el 03/12/2026: no se cambia nada. Las dos subidas (2,9 % y 2,7 % sobre el presupuesto) no pasan
  el umbral de explicación de R1, y el generador de los datos mueve cada mes de personal al azar hasta un 3 %: es
  variación normal. La cuestión no debió abrirse; la persona responsable lo dio por bueno.

## CP-002 · Si el presupuesto de 2026 recoge la inversión del año

- **Fecha:** 03/12/2026.
- **Petición:** la misma revisión del presupuesto de 2026.
- **Motivo:** los datos traen el proyecto de inversión de 2026 (INV2026, elemento INV2026-01): 30 M€ de presupuesto,
  2,5 M€ cada mes en `hechos_presupuesto_proyectos`. Va a activo en curso, así que no es gasto de 2026: empieza a
  amortizarse en 2027 (R9). Un presupuesto completo llevaría también el de inversiones, pero R10 solo pide el de gasto.
- **Lo que haría falta:** que la persona responsable decida si el libro añade una hoja con el presupuesto de inversiones, tomado de ese
  proyecto, o lo deja fuera como límite.
- **Estado:** resuelta el 03/12/2026: no se cambia nada. La pregunta 6 y R10 piden el presupuesto de gasto; la
  inversión ya tiene su presupuesto en su proyecto y el briefing deja fuera elegir los proyectos de inversión. La
  persona responsable lo dio por bueno.

## CP-003 · Qué cifras se calculan en un cierre que no es el de diciembre

- **Fecha:** 04/12/2026.
- **Petición:** la persona responsable aprobó el cierre de cada mes: que los scripts saquen la fecha de cierre del último extracto y simular el cierre de
  noviembre y después el de diciembre.
- **Motivo:** las reglas definen el cierre de mes («la foto de todos los datos a su último día», §5) y lo acumulado
  desde enero (§6, ejecución). Tres cifras de las seis preguntas son de un año entero y no dicen qué hacer con un año a
  medias:
  - el presupuesto de 2026 (R10) parte del real de los doce meses de 2025; con once, saldría corto;
  - la amortización contable de 2025 se compara con la tabla fiscal del año entero (R9); con once meses no cuadra;
  - la subida del coste por MWh compara 2025 con 2024: con once meses de 2025 se compararía con los doce de 2024.
- **Lo que haría falta:** que la persona responsable elija. Recomendación: lo anual (las tres cifras) se calcula al cerrar diciembre;
  en los demás meses sale vacío con su motivo, y lo demás se calcula con lo acumulado del año hasta la fecha de cierre.
  La otra opción es calcular la subida con los mismos meses de los dos años.
- **Estado:** resuelta el 04/12/2026, sin decisión de la persona responsable: no debió abrirse, porque la
  documentación de buenas prácticas ya la contesta. La práctica de control de gestión resuelve las tres:
  - el presupuesto del año siguiente se hace una vez, al cerrar el año; no forma parte del cierre de cada mes;
  - la conciliación con la amortización fiscal es anual, como el impuesto sobre sociedades: se hace con los años
    cerrados;
  - una comparación entre años con un año a medias se hace con el acumulado del mismo periodo de los dos años.
  Cada mes tiene su real y sus devengos; lo acumulado de enero a la fecha de cierre se calcula igual que hoy.
