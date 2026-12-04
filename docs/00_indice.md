---
titulo: "Índice de la documentación del proyecto: qué documento contesta cada cosa y en qué orden se lee"
version: "1.0"
fecha: 2026-12-04
estado: vigente; se añade una fila con cada documento nuevo
elabora: equipo de análisis de datos
revisa: control de gestión
aprueba: dirección económico-financiera
---

# Índice de la documentación del proyecto

**En resumen.** La documentación del control de gestión de la Central Nuclear Meridiana se lee de lo general a lo
concreto. Primero, cómo se hizo el proyecto, qué significa cada término y qué pide la dirección. Después, cómo funciona una central nuclear como
negocio. Luego, las reglas de negocio, los datos y el modelo. Al final, qué se calcula en cada pregunta y cómo se
cierra cada mes. La central y sus datos son ficticios.

## 1. El orden de lectura de los documentos

| Orden | Código | Documento | Qué contesta |
|---:|---|---|---|
| 1 | — | [Memoria del proyecto](01_memoria_del_proyecto.md) | qué se hizo, en qué orden, por qué y qué se aprendió por el camino |
| 2 | — | [Glosario de control de gestión](02_glosario_de_control_de_gestion.md) | qué significa cada término de control de gestión y presupuestario y cómo se aplica en la central |
| 3 | — | [Briefing](negocio/00_briefing.md) | lo que pide la dirección: cerrar cada mes, controlar el presupuesto y preparar el del año siguiente |
| 4 | CN-08 | [Ficha del caso](negocio/01_ficha_del_caso.md) | el problema aprobado, las seis preguntas, las palancas, los indicadores y la cifra que mide valor |
| 5 | CN-01 | [La central como negocio](empresa/01_la_central_como_negocio.md) | quién es el dueño, quién la explota, de qué vive y cuánto le queda |
| 6 | CN-02 | [Los activos](empresa/02_los_activos.md) | la instalación, el combustible y lo que obliga la fecha de cierre |
| 7 | CN-03 | [Los gastos](empresa/03_los_gastos.md) | cómo se forma el coste por MWh: fijos, combustible, Enresa e impuestos |
| 8 | CN-04 | [Los procesos](empresa/04_los_procesos.md) | qué procesos mueven el gasto: el ciclo de operación, la recarga, los residuos y las modificaciones |
| 9 | CN-05 | [Lo que controla el control de gestión](empresa/05_lo_que_controla_el_control_de_gestion.md) | los centros de coste, los indicadores y qué mueve cada gasto |
| 10 | CN-06 | [Variables y restricciones](negocio/01_variables_y_restricciones.md) | qué entra en el presupuesto, con qué valor y de dónde sale |
| 11 | CN-07 | [Objetos de coste y recarga](negocio/02_objetos_de_coste_y_recarga.md) | dónde se imputa cada gasto y cómo trata la norma contable el coste de una recarga |
| 12 | CN-09 | [Reglas de negocio](negocio/reglas-negocio.md) | qué significa cada término y las reglas del cierre, del control y del presupuesto, R1 a R12 |
| 13 | — | [Cuestiones pendientes](negocio/cuestiones-pendientes.md) | qué criterio de negocio faltaba, qué se decidió y dónde quedó |
| 14 | CN-10 | [Datos necesarios](fuentes/02_datos_necesarios.md) | qué tablas llegan, para qué pregunta sirve cada una y qué no dejan saber |
| 15 | — | [Fuentes leídas](fuentes/00_fuentes_leidas.md) | de dónde sale cada dato del sector y cada norma |
| 16 | — | [Diccionario de datos del origen](fuentes/diccionario-datos-origen.md) | qué contiene cada columna de las tablas que llegan |
| 17 | — | [Modelo de datos](modelo/modelo-datos.md) | qué es una fila en cada tabla, cómo se relacionan, qué hace Power Query y cómo se construyó el modelo de Power BI |
| 18 | CN-10 | [Reglas de transformación](negocio/reglas-transformacion.md) | las tablas del modelo de Power BI rehechas en Python, con sus columnas nuevas |
| 19 | — | [Registro de transformaciones](modelo/registro-transformaciones.md) | qué se cambió en los datos, por qué y cómo deshacerlo |
| 20 | — | [Planteamientos](metodo/04_planteamientos.md) | qué se calcula en cada pregunta, sobre qué filas, contra qué se compara y qué caso tiene que fallar |
| 21 | — | [Guía del cierre de un mes](metodo/guia_del_cierre.md) | qué tiene que llegar, qué se ejecuta y qué se comprueba cada mes |
| 22 | — | [Entrega y seguimiento](metodo/05_entrega_y_seguimiento.md) | qué se entrega, qué cambia con cada cierre y qué se vigila |
| 23 | — | [Texto del informe ejecutivo](metodo/informe_ejecutivo_texto.md) y [del informe final](metodo/informe_final_texto.md) | el texto de los dos informes, escrito antes de montarlos |

## 2. Los informes del proyecto

| Paso | Informe | Qué contesta |
|---|---|---|
| reconocimiento de los datos | [cuaderno del reconocimiento](../informes/reconocimiento/reconocimiento_de_los_datos.ipynb) | si cada pregunta tiene datos suficientes y qué hay que preparar antes de analizar |
| plan de calidad | [plan de calidad](../informes/plan_calidad_datos.md) | qué se comprueba en los datos, con qué valores y sobre qué columnas |
| calidad | [diagnóstico de calidad](../informes/calidad-datos.md) | qué problemas tienen los datos y qué se puede hacer con cada uno |
| diseño del modelo | [comprobación del modelo](../informes/modelado-datos.md) | si los datos cumplen lo que afirma el diseño del modelo |
| transformación | [informe de la transformación](../informes/transformacion-datos.md) | qué tablas se construyeron, con qué cruces y qué controles pasan |
| análisis exploratorio | [exploratorio del real y el presupuesto de 2025](../informes/analisis-exploratorio__real_presupuesto_2025.html) | cómo se reparte el gasto de 2025 y qué desviaciones destacan |
| indicadores | [indicadores](../informes/indicadores.md) | la respuesta a las seis preguntas y la cifra que mide valor, con su segunda vía |
| Power BI | [medidas de Power BI](../informes/medidas_power_bi.md) | cómo se rehacen en Power BI las cifras de Python y con qué diferencia |
| informe ejecutivo | [informe ejecutivo](../informes/informe_ejecutivo.html) ([PDF](../informes/informe_ejecutivo.pdf)) | qué se pide aprobar al equipo directivo |
| informe final | [informe final](../informes/informe_final.html) | la respuesta a cada pregunta, sus límites y las decisiones |
| cuadro de mando | [cuadro de mando en HTML](../informes/cuadro_de_mando.html) y [en PDF, desde Power BI](../powerbi/cuadro_de_mando.pdf) | el gasto, las desviaciones, el coste por MWh y la recarga, mes a mes |
| presupuesto de 2026 | [libro de Excel](../informes/presupuesto_2026.xlsx) | el presupuesto de 2026 por escenario, partida y mes, con fórmulas |

## Historial de cambios

| Versión | Fecha | Cambio |
|---|---|---|
| 1.0 | 04/12/2026 | primera versión, con la publicación del repositorio |
