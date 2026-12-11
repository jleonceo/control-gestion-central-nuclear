---
titulo: Contenido del informe ejecutivo del caso, escrito antes de montarlo
estado: versión 3 del 04/12/2026, aprobada por la persona responsable, con las cifras de las reglas 1.11 y los cambios de la versión 1.1: la cifra que mide valor como porcentaje y en neto, el puente del presupuesto al real, primero el plan de mantenimiento y después el presupuesto, quién decide y quién ejecuta, los límites nuevos y sin la línea de datos personales. Al montarla se devolvió la frase del volumen sin signo, que la propuesta había perdido y R5 exige al lado de la cifra que mide valor. La versión 2 (03/12/2026) llevaba las diez correcciones de los dos lectores
fuente: informes/indicadores.json y presupuesto_2026.json del 04/12/2026; ficha del caso, apartados 1, 4 y 6; reglas de negocio 1.11 (R1, R5, R6 y R10)
---

# El presupuesto de 2026 necesita 3,4 millones más que la plantilla del presupuesto sobre todo por el mantenimiento ordinario

Informe para el equipo directivo · datos de enero de 2024 a diciembre de 2025 · cierre de diciembre de 2025 · situación a 31/12/2025

## Resumen ejecutivo

- La recarga de 2025 costó **4.480.000 € de más (desfavorable)**. Duró 42 días, siete más de los previstos.
- El mantenimiento ordinario se pasó de su presupuesto **los doce meses de 2025**: 3.000.321 € de más (desfavorable).
- El **46,0 %** de la desviación de 2025, sumada sin signo, depende de la gestión de la central. El resto viene de
  producir una cantidad distinta de la prevista y del impuesto del 7 %, que sigue al precio de la energía.
- El MWh costó **65,43 € en 2025**, 4,07 € más que en 2024. De esa subida, 3,05 € vienen de gastar más; la tarifa de
  Enresa pone 1,04 € de ellos.
- El presupuesto de 2026 que proponemos, en el escenario base, es de **480.226.508 €**. Supera en 3.366.212 € al de la
  plantilla del presupuesto.
- Los 24 meses de 2024 y 2025 quedan **cerrados y cuadrados con SAP**.

Se pide a la dirección económico-financiera que decida cuatro acciones:
1. Pedir a mantenimiento el plan de su gasto ordinario.
2. Aprobar el presupuesto de 2026 con ese plan.
3. Presupuestar la próxima recarga con los días reales.
4. Adoptar el cierre mensual con los ficheros de SAP.

## Conclusiones y recomendaciones

### Lo que hemos encontrado

- **Del presupuesto al real.** La central gastó 457.343.219 € frente a 455.456.018 € presupuestados, 1.887.201 € más:
  - producir menos de lo previsto bajó el gasto que sigue a los MWh en 3.682.684 €;
  - el precio de la energía subió el impuesto del 7 % en 297.383 €;
  - la recarga añadió 2.240.000 €, la mitad de su desviación que va a gasto;
  - los gastos fijos añadieron 3.032.502 €.
- **La recarga se alargó una semana.** Su proyecto costó 23.730.000 € frente a 19.250.000 €. Los siete días de más
  explican 3.850.000 €. Otros 630.000 € vienen del coste por día: se presupuestaron 550.000 € y fueron 565.000 €. Esos días no se produjeron 151.200 MWh, que
  valían 8.130.024 € a precio de mercado: se dan aparte y no suman a la desviación de gasto.
- **El sobrecoste del mantenimiento es de todo el año.** Doce de las 16 desviaciones de 2025 que pasan el umbral de
  explicación son suyas. Gastó 38.000.321 € frente a 35.000.000 €. Es un 8,6 % más.
- **La desviación neta es pequeña, pero tapa movimientos grandes.** Sumadas sin signo, las
  desviaciones suman 11.049.135 €; de ellas, 5.082.376 € dependen de la central. Los días de más de la recarga
  cuentan una sola vez, porque su coste de 3.850.000 € se compensa con los 4.069.472 € que no se gastaron al no
  producir. Las desviaciones de producir una cantidad distinta de la prevista suman 5.200.070 €. Sin las
  desviaciones pequeñas de los gastos fijos, las que no pasan el umbral, la parte de la gestión baja al 39,2 %.
- **El MWh sube por las dos vías.** La central produjo 6.989.844 MWh, menos que los 7.106.633 de 2024. Gastar más
  explica 3,05 € de la subida y producir menos, el resto. Dentro de gastar más está la tarifa de Enresa:
  pasó de 9,22 a 10,26 € por MWh con el cambio de julio de 2024.
- **El presupuesto de 2026 parte del real de 2025.** El mantenimiento ordinario queda en 38.760.327 € frente a
  35.700.000 € de la plantilla del presupuesto. 2026 no tiene recarga; se prevén 7.903.555 MWh.
- **El cierre se hace con los ficheros que llegan.** Hay seis comprobaciones: tres se pasan todos los meses y las otras
  tres, en los meses en que se aplican. Ningún proyecto queda con saldo y la amortización contable coincide con la tabla fiscal.

### Límites

- Los datos no dicen por qué se alargó la recarga: se toma como causa propia.
- Los datos dan el mismo coste cada día de parada: no se puede separar el efecto de los trabajos del de los días.
- El precio de la energía de 2026 es el de la plantilla del presupuesto; si cambia, cambia el impuesto del 7 %.
- El reparto del gasto entre centros y el de la recarga, mitad gasto y mitad activo, son supuestos.
- Python y Power BI dan cada cifra igual: eso prueba que se reproduce, no que el método sea el único posible.

### Recomendaciones

Las cuatro las decide la dirección económico-financiera, que pidió el trabajo. Los plazos no constan en el briefing: quedan pendientes.

1. **Pedir a mantenimiento el plan de su gasto ordinario.** Que explique el exceso de 2025 y si seguirá en 2026.
   Lo ejecuta el jefe de mantenimiento. Sale de los doce meses sobre el umbral.
2. **Aprobar el presupuesto de 2026 con ese plan.** Tomar los 480.226.508 € del escenario base en lugar de la
   plantilla del presupuesto, ajustados a lo que diga el plan. Lo ejecuta la dirección
   económico-financiera. Sale de los 3.366.212 € de diferencia.
3. **Presupuestar la próxima recarga con los días reales.** Revisar los 35 días previstos y el coste por día antes de
   presupuestarla. Lo ejecuta el jefe de mantenimiento. Sale de los 3.850.000 € de los
   días de más.
4. **Adoptar el cierre mensual con los ficheros de SAP.** Cerrar cada mes con los ficheros que llegan, sin trabajo a
   mano. Lo ejecuta control de gestión. Sale de los 24 meses cerrados.

## Anexo: trabajo realizado

- **Tablas:** los 24 extractos mensuales de SAP, de enero de 2024 a diciembre de 2025, con 911 apuntes y sus maestros;
  la plantilla del presupuesto de 2025 y de 2026; la operación mensual de la planta; la tabla de amortización fiscal.
- **Pasos:** reconocimiento de los datos; calidad, sin correcciones, porque ninguna alerta cambiaba una respuesta;
  modelo de datos en Power BI, con Power Query; las mismas tablas en Python; las seis preguntas en Python y en Power BI,
  con 70 cifras cuadradas al céntimo; el presupuesto de 2026 en Excel con fórmulas, con 1.404 celdas cuadradas.
- **Términos:** la recarga es la parada para cambiar el combustible, cada 18 meses. La plantilla del presupuesto es la
  hoja de Excel con la que la central presupuesta cada año, un mes por columna. El escenario base supone el cierre de la
  central en 2029 y el impuesto del 7 %. El presupuesto flexible ajusta el gasto que sigue a la producción a los MWh
  producidos. Enresa, la empresa pública de los residuos radiactivos, cobra por cada MWh. Una desviación pasa el umbral
  de explicación si supera a la vez el 5 % del presupuesto flexible y 100.000 €.
- **Consultas:**
  - ¿Cuadra cada mes con SAP? Sí, los 24. El extracto suma 975.891.011 €: 893.386.011 € de gasto y 82.505.000 € de
    activaciones.
  - ¿Están liquidados los proyectos? Sí: 0 de 168 combinaciones de elemento y mes con saldo a fin de mes.
  - ¿Cuántas desviaciones de 2025 pasan el umbral? 16 de 156. Se piden a su centro 13: doce de mantenimiento y una del
    impuesto del 7 %, en mayo. Las otras 3 van con la recarga.
  - ¿Cambia el ajuste fiscal con el prorrateo por meses? Sube 699.387,50 €, pendiente de tres puntos fiscales abiertos.
  - ¿Cuánto cuesta 2026 en los otros escenarios? Prórroga, 424.670.953 €: toda la diferencia con el base es
    amortización, que no sale de caja. Prórroga sin el impuesto del 7 %, 393.530.805 €.
- **De dónde sale cada cifra:** `informes/indicadores.json`, con su segunda vía en Power BI (tabla de comprobaciones),
  y `informes/presupuesto_2026.xlsx`.
- **Fuente externa:** [1] Organismo Internacional de Energía Atómica, glosario de PRIS: la energía perdida por alargar
  una parada programada está bajo el control de la dirección de la planta. Por eso los días de más cuentan como gestión.
