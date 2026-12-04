---
titulo: Entrega y seguimiento del caso, qué se entrega, qué cambia y qué se vigila
estado: escrito el 04/12/2026 al cerrar la fase 6; la implantación espera las decisiones del equipo directivo
fecha_documento: 2026-12-04
dueno: persona responsable del proyecto (decide) · equipo de análisis de datos (escribe)
fuente: `informes/informe_ejecutivo.html`; `informes/informe_final.html`; `informes/indicadores.json`; `informes/cuadro_de_mando_html.json`; `docs/negocio/00_briefing.md`; `docs/negocio/01_ficha_del_caso.md`; `docs/metodo/guia_del_cierre.md`
---

# Entrega y seguimiento

## 1 · Producto

Cinco entregables para el equipo directivo de la Central Nuclear Meridiana, los que pide el briefing:

- el informe ejecutivo, `informes/informe_ejecutivo.html` y su PDF, de dos páginas y un anexo;
- el informe final, `informes/informe_final.html`, de once páginas y seis anexos (A a F), con las cifras de sus gráficos en
  `informes/informe_final_graficos.csv`;
- el cuadro de mando, en Power BI (`powerbi/control_gestion_central_nuclear.pbip`, cuatro páginas) y en HTML
  (`informes/cuadro_de_mando.html`), para seguir el gasto, las desviaciones, la producción y la recarga de cada mes;
- el presupuesto de 2026 en Excel, `informes/presupuesto_2026.xlsx`, con fórmulas vivas y los tres escenarios;
- el cierre de cada mes, con su guía, `docs/metodo/guia_del_cierre.md`.

## 2 · Interpretación

El informe final abre con el dinero en juego: la recarga y el mantenimiento ordinario se pasaron de su presupuesto en
2025 y piden cambiar el de 2026. Después va una página por resultado, los límites, las cuatro decisiones y los anexos.
La tabla que contesta las seis preguntas y la cifra que mide valor, una a una y en su orden, está en el anexo A: en el
resumen no cabía en una página. Los anexos llevan también los términos, el método, el origen de cada cifra y la
comprobación por la segunda vía.

## 3 · Implantación

El cierre mensual ya puede hacerse sin tocar el código. Llegan el extracto de SAP del mes, la operación de la planta y
el manifiesto con su corte; se ejecutan seis scripts y se actualiza Power BI. El cierre de noviembre de 2025 se ensayó
en una copia del caso, con 23 meses cerrados.

Lo demás espera al equipo directivo. Sus cuatro decisiones son aprobar el presupuesto de 2026 del escenario base y
pedir a mantenimiento el plan de su gasto ordinario. También presupuestar la próxima recarga con los días reales y
adoptar el cierre mensual con los ficheros de SAP.

## 4 · Qué se vigila

Cada mes, con el cierre, los indicadores de la ficha. Con datos a 31/12/2025:

| Cifra | Hoy, 2025 | Cada cuánto |
|---|---|---|
| Meses cerrados y cuadrados con SAP | 24 de 24 | Cada mes |
| Ejecución del presupuesto | 100,4 % (457.343.219 € frente a 455.456.018 €) | Cada mes, con lo acumulado |
| Desviaciones que pasan el umbral | 16 de 156; 13 se piden a su responsable | Cada mes |
| Coste por MWh | 65,43 €, frente a 61,36 € en 2024 | Cada mes, acumulado del año |
| Factor de carga | 90,2 % | Cada mes |
| Días de parada de la recarga | 42 frente a 35 presupuestados | En cada recarga |
| Lo que depende de la gestión | 46,0 % de la desviación, neta de lo que se compensa | Al cerrar el año |

Lo que mira un año entero se calcula al cerrar diciembre o con los mismos meses de los dos años: la conciliación
fiscal, la subida del coste por MWh y el presupuesto del año siguiente. La cifra de la gestión va siempre con la
desviación de producir distinto al lado.

## 5 · Siguiente paso

Falta. A qué otro caso lleva este se decide al escalar.

## 6 · Lo que falta para empezar

- Que el equipo directivo apruebe las decisiones y fije sus plazos: el briefing dice que no constan.
- Para el cierre de 2026, el presupuesto de gasto de 2026 aprobado y las fechas de su parada.
- Ensayar en Power BI un cierre que no sea el de diciembre. Desde el 04/12/2026 las fechas y las tarifas salen de los
  datos, pero tres comprobaciones siguen filtrando el proyecto de la recarga de 2025.
- Los tres puntos fiscales abiertos del ajuste con prorrateo y el tipo del impuesto del 7 % en la segunda mitad de
  2026.
