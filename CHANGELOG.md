# Cambios

## v1.1.5 · 20/12/2026

El README, en español y en inglés, empieza por lo que hace el proyecto. Después dice que la central y sus cifras son
inventadas. No cambia ninguna cifra.

## v1.1.4 · 11/12/2026

Revisión del concepto de cada cifra, pregunta a pregunta. Ninguna cifra cambia; se corrigen dos frases.

- **La tarifa de Enresa.** El informe ejecutivo la ponía dentro de la subida por producir menos. Está dentro de la
  subida por gastar más, como ya decía el informe final.
- **La amortización.** Los informes decían que «cuadra con la tabla fiscal». La que coincide es la contable; la fiscal es
  menor, porque la ley limita la deducción al 3 % del coste cada año.

## v1.1.3 · 11/12/2026

La integración continua de la 1.1.2 salió en rojo en GitHub: el diccionario de los datos de origen guarda la huella de
las reglas de negocio y conservaba la anterior al cambio de definiciones. Se pone al día. No cambia ninguna cifra.

## v1.1.2 · 11/12/2026

Corrige dos definiciones del glosario y explica mejor la cifra que mide valor. No cambia ninguna cifra.

- **El comprometido.** El glosario decía que es lo pedido que todavía no está facturado. Es lo pedido que todavía no se
  ha recibido: lo recibido sin factura ya es gasto real y se contaría dos veces.
- **El precio y el volumen.** La desviación de volumen se llamaba también «en cantidad», que es otra cosa: consumir más
  de lo que tocaba para lo producido. Y el real menos el presupuesto flexible se daba por precio sin decir que, en
  general, junta precio y cantidad. En la central coincide porque no hay un consumo que separar.
- **La cifra que mide valor.** El 46,0 % resta al coste de los días de más de la recarga lo que se ahorró al no
  producir. Ahora se dice cuánto daría sin esa resta: el 59,4 %. También se dice que el retraso no salió gratis.

## v1.1.1 · 05/12/2026

La integración continua de la 1.1 salió en rojo en GitHub: el informe ejecutivo paraba porque la salida del script 07,
que allí no se rehace, parecía anterior a su script. Al clonar, git no conserva las fechas de los ficheros. Ahora el
flujo marca esa salida como posterior antes de rehacer la cadena. No cambia ninguna cifra.

## v1.1 · 05/12/2026

Corrige los datos de 2024, cambia cómo se cuenta la cifra que mide valor y deja el cierre preparado para 2026. Sale de
dos revisiones externas de la versión 1.0. Una tercera revisión, sobre esta versión antes de publicarla, encontró
tres fallos más que ya van arreglados: una huella vieja que habría dejado en rojo la integración continua, una función
de pandas obsoleta en la 3.1 que paraba el cierre con `environment.yml`, y cifras de la 1.0 en dos documentos.

- **Los datos de 2024.** El impuesto del 7 % se calculaba sobre la base entera. El Real Decreto-ley 8/2023 la redujo
  a la mitad de enero a marzo y en una cuarta parte de abril a junio. Los extractos de 2024 se rehicieron con esa base:
  el gasto baja 4.420.158,47 €. Marzo no cambia porque la central estuvo parada. Los extractos de la versión 1.0 quedan
  en la etiqueta `v1.0`.
- **Las cifras que cambian.** El MWh de 2025 cuesta 4,07 € más que el de 2024, frente a los 3,45 € de la 1.0, porque
  2024 sale más barato. La cifra que mide valor pasa de 68,18 € de cada 100 al 46,0 %: los días de más de la recarga se
  contaban dos veces, una desfavorable y otra favorable, y ahora se cuentan en neto. Las reglas de negocio pasan a la
  versión 1.11.
- **El cierre de 2026.** Las tarifas y las paradas se leen de `data/parametros/` y no del código, con un ensayo del
  cierre de enero de 2026. `environment.yml` pide versiones mínimas y los scripts avisan, en lugar de parar, si las
  versiones no son las del entorno congelado.
- **Power BI.** Lee los parámetros de los mismos ficheros, añade el puente de la desviación y pasa a 101 medidas, con
  su diccionario generado por el script nuevo `12_diccionario_medidas.py`.
- **La integración continua.** Rehace también los dos informes y el diccionario. Compara los JSON quitando solo los
  campos de fecha y de duración.
- **El README.** Una portada de una pantalla y el detalle en `docs/`, con dos documentos nuevos: las seis preguntas
  con sus respuestas y cómo está hecho el repositorio. El total del extracto se separa en gasto y activaciones. El
  comando de ejecución para si falla un script.

Commits: c19f13a, 8afc69f, 02a81a7, 7d93f40, f29f8fc, 8e93a39, c98a144, 15c6fef, 442e44c, ea2fa87, 5a9fdd4, 344e379,
a476d66, 897e35b, a7b6159 y el de esta entrada.

## v1.0.1 · 04/12/2026

El README ya no dice que no hay datos de personas: con datos ficticios no hace falta decirlo.

## v1.0 · 04/12/2026

Primera versión publicada, con el cierre de diciembre de 2025.

- Las seis preguntas de la dirección económico-financiera y la cifra que mide valor, calculadas en Python por dos
  caminos y rehechas en Power BI con sus propias medidas.
- La cadena de scripts del 01 al 11, con una prueba por script y el ensayo del cierre de noviembre de 2025.
- El modelo de Power BI en formato de proyecto, con las rutas de los datos sacadas de un solo parámetro,
  `CarpetaDatos`, y su cuadro de mando de cuatro páginas, también en HTML.
- El informe final, el informe ejecutivo en HTML y PDF, y el presupuesto de 2026 en Excel con fórmulas.
- La documentación del proyecto en `docs/`, con su índice, la memoria del proyecto y un glosario de control de gestión
  con un ejemplo de la central en cada término.
- El README en español y en inglés, con una portada que dice qué es el proyecto, su resultado principal y dónde está
  cada cosa.
- La integración continua rehace la cadena del cierre, comprueba que sus salidas son las del repositorio y pasa las
  pruebas que no necesitan LibreOffice ni un navegador.

Commits: b303b16, d807c82, 70ef0d3, 7ac2ca8, 7b1e949, b90fcf2, a7254a3, 2975ee6, 8d3a3f5, df1485a, ab398c8 y el de esta
entrada.
