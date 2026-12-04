---
titulo: Guía del cierre de un mes en el caso · qué se entrega, qué se ejecuta y qué se comprueba
estado: escrita el 04/12/2026, aprobada por la persona responsable; puesta al día el mismo día con el cierre preparado para 2026 (versión 1.1)
fecha_documento: 2026-12-04
dueno: persona responsable del proyecto (decide) · equipo de análisis de datos (mantiene)
fuentes: `../negocio/reglas-negocio.md` 1.11, apartado 5; `../negocio/cuestiones-pendientes.md`, CP-003; `../../scripts/fecha_cierre.py`; `../../data/parametros/`; los scripts 01 a 11 y sus pruebas; `../../tests/probar_cierre_simulado.py` y `../../tests/probar_cierre_enero_2026.py`
---

# Guía del cierre de un mes

**En resumen.** El cierre de un mes no toca el código, tampoco el primero de un año nuevo. Llegan los ficheros de SAP
del mes, se ejecutan seis scripts en orden y se comprueba que todos dan la misma fecha de cierre. Esa fecha la saca
cada script del último extracto que ha llegado: si el manifiesto de la entrega declara otro corte, el script para. El
año sale de esa fecha. Lo que los datos de SAP no traen, la parada presupuestada y las tarifas, está en
`data/parametros/`. Lo que mira un año entero espera a diciembre o compara los mismos meses de los dos años (reglas,
apartado 5).

## 1. Qué tiene que llegar

En `data/raw/`, que nadie modifica después de la entrega:

- el extracto del mes, `extracto_AAAAMM.csv`, con el mismo formato que los anteriores;
- la fila del mes en `operacion_mensual.csv`, con sus MWh, su factor de carga y su precio;
- `manifest.json` con su `corte`, el último día del mes que se cierra.

Si el último extracto y el corte no coinciden, la entrega no está completa o el manifiesto no es el suyo. Los scripts
también paran si falta el extracto de un mes entre el primero y el último o si el último es de un mes que no ha
terminado. En los tres casos lo dicen y no escriben ninguna cifra.

En `data/parametros/`, que mantiene control de gestión:

- `paradas_presupuestadas.csv`: una fila por año con el primer y el último día de la parada presupuestada. Un año sin
  recarga lleva su fila con las fechas vacías. Un año sin fila para los scripts: no se supone que no tiene recarga;
- `tarifas.csv`: la tarifa por MWh de Enresa, la ecotasa y el combustible, con la fecha desde la que vale. Si la norma
  cambia una tarifa, se añade una fila con la tarifa nueva y su fecha. El presupuesto de un año usa la vigente el 1 de
  enero.

Los días reales de parada no van aquí: llegan en la operación de cada mes.

## 2. Qué se ejecuta y en qué orden

Siempre con el intérprete del caso y con `-W error`, desde la carpeta del caso:

1. `scripts/01_diccionario_datos.py`: el diccionario del origen.
2. `scripts/02_calidad_datos.py`: el diagnóstico de calidad.
3. `scripts/03_modelado_datos.py`: lo que el diseño del modelo afirma sobre los datos.
4. `scripts/04_transformacion_datos.py`: las tablas de `data/processed/`, con el Calendario.
5. `scripts/06_indicadores.py`: las respuestas a las preguntas.
6. `scripts/11_cuadro_de_mando_html.py`: el cuadro de mando en HTML.

Cada uno lee lo que deja el anterior, así que el orden no se cambia. Después se actualiza el modelo de Power BI, con
una copia de `powerbi/` hecha antes.

## 3. Qué se comprueba

- Cada script termina en OK o AVISO, sin PARADO ni ERROR.
- El `fecha_datos` de los cinco JSON es el último día del mes que se cierra.
- En `informes/indicadores.json`, la pregunta 1 da cerrados todos los meses hasta el que se cierra.
- En Power BI, la tabla `comprobaciones` sale entera en «cuadra».

Si un mes no sale cerrado, la pregunta 1 dice cuál de las comprobaciones del cierre falla (R8). El mes no se da por
cerrado hasta que se corrige en SAP y llega otra entrega.

## 4. Lo que cambia en un cierre que no es el de diciembre

Lo decidió la práctica del control de gestión (CP-003):

- **Pregunta 2.** La conciliación con la amortización fiscal solo usa los años cerrados enteros. En noviembre de 2025
  concilia 2024.
- **Pregunta 5.** La subida del coste por MWh compara los mismos meses de los dos años. En noviembre, de enero a
  noviembre.
- **Pregunta 6.** El presupuesto del año siguiente no se calcula: sale como «sin calcular», con su motivo.

En un año sin recarga, la pregunta 4 sale también como «sin calcular», con su motivo. La cifra que mide valor se
calcula sin la recarga.

Dos cierres se ensayaron en una copia del caso:

- **noviembre de 2025** (`tests/probar_cierre_simulado.py`): 23 meses cerrados, todos con fecha_datos el 30/11/2025 y
  todas las validaciones de los indicadores en verde;
- **enero de 2026** (`tests/probar_cierre_enero_2026.py`), el cambio de año, con una entrega de prueba construida
  desde enero de 2025: 25 meses cerrados, las desviaciones de enero frente al presupuesto base de 2026, la recarga y el
  presupuesto de 2027 sin calcular con su motivo y la subida del coste por MWh con enero de los dos años.

## 5. Lo que se hace solo en diciembre

- `scripts/07_presupuesto_excel.py`, el presupuesto del año siguiente en Excel. Con el cierre de otro mes para, con
  el motivo de la pregunta 6.
- `scripts/08_informe_ejecutivo.py` y `scripts/09_informe_final.py`, los informes del año. Su texto es el aprobado
  para el cierre de 2025.
- `scripts/05_analisis_exploratorio.py` es el exploratorio de 2025: no forma parte del cierre de cada mes.
- `scripts/10_cuadro_de_mando.py` escribe las páginas del Power BI. No cambian con el mes: solo se vuelve a ejecutar si
  cambian las páginas.

## Límites

- **El cierre de enero de 2026 se ensayó con una entrega de prueba**, no con datos de SAP. Demuestra que el código
  cambia de año sin tocarlo. No dice nada de cómo serán los datos reales de 2026.
- **El presupuesto de 2027 no se puede preparar todavía.** El script 07 tiene la tasa del CSN y el tipo del impuesto
  del 7 % de 2026; con el cierre de diciembre de 2026 para y dice cuál le falta. Hace falta además la plantilla de
  2027.
- **Power BI no se ha ensayado con un cierre a mitad de año.** Lee los días de las paradas de `data/parametros/`. Pero tres
  comprobaciones del cuadro de mando filtran la recarga de 2025 y otras miran diciembre de 2025. Con un cierre de noviembre, esas comprobaciones no
  tendrían con qué cuadrar. No se puede saber cuántas fallarían sin ensayarlo.
- **Los textos de los informes son los de 2025.** Un informe de otro cierre necesita su texto aprobado.
