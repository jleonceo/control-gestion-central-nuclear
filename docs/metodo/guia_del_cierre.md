---
titulo: Guía del cierre de un mes en el caso · qué se entrega, qué se ejecuta y qué se comprueba
estado: escrita el 04/12/2026, aprobada por la persona responsable
fecha_documento: 2026-12-04
dueno: persona responsable del proyecto (decide) · equipo de análisis de datos (mantiene)
fuentes: `../negocio/reglas-negocio.md` 1.10, apartado 5; `../negocio/cuestiones-pendientes.md`, CP-003; `../../scripts/fecha_cierre.py`; los scripts 01 a 11 y sus pruebas; `../../tests/probar_cierre_simulado.py`
---

# Guía del cierre de un mes

**En resumen.** El cierre de un mes no toca el código. Llegan los ficheros de SAP del mes, se ejecutan seis scripts en
orden y se comprueba que todos dan la misma fecha de cierre. Esa fecha la saca cada script del último extracto que ha
llegado: si el manifiesto de la entrega declara otro corte, el script para. Lo que mira un año entero espera a
diciembre o compara los mismos meses de los dos años (reglas, apartado 5).

## 1. Qué tiene que llegar

En `data/raw/`, que nadie modifica después de la entrega:

- el extracto del mes, `extracto_AAAAMM.csv`, con el mismo formato que los anteriores;
- la fila del mes en `operacion_mensual.csv`, con sus MWh, su factor de carga y su precio;
- `manifest.json` con su `corte`, el último día del mes que se cierra.

Si el último extracto y el corte no coinciden, la entrega no está completa o el manifiesto no es el suyo. Los scripts
paran con ese motivo y no escriben ninguna cifra.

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

El cierre de noviembre de 2025 se ensayó en una copia del caso (`tests/probar_cierre_simulado.py`). Salieron 23 meses
cerrados, todos con fecha_datos el 30/11/2025 y todas las validaciones de los indicadores en verde.

## 5. Lo que se hace solo en diciembre

- `scripts/07_presupuesto_excel.py`, el presupuesto del año siguiente en Excel. Solo sirve con el cierre del
  31/12/2025: con otra fecha para.
- `scripts/08_informe_ejecutivo.py` y `scripts/09_informe_final.py`, los informes del año. Su texto es el aprobado
  para el cierre de 2025.
- `scripts/05_analisis_exploratorio.py` es el exploratorio de 2025: no forma parte del cierre de cada mes.
- `scripts/10_cuadro_de_mando.py` escribe las páginas del Power BI. No cambian con el mes: solo se vuelve a ejecutar si
  cambian las páginas.

## Límites

- **El cierre de 2026 no se puede hacer todavía.** `scripts/06_indicadores.py` está escrito para 2025 y para si la
  fecha es de otro año. Para 2026 hacen falta su presupuesto de gasto aprobado y las fechas de su parada, que no están
  en las fuentes.
- **Power BI no se ha ensayado con un cierre a mitad de año.** Tiene fijos los días de la recarga de 2025 y algunas
  comprobaciones del cuadro de mando que miran diciembre de 2025. Con un cierre de noviembre, esas comprobaciones no
  tendrían con qué cuadrar. No se puede saber cuántas fallarían sin ensayarlo.
- **Los textos de los informes son los de 2025.** Un informe de otro cierre necesita su texto aprobado.
