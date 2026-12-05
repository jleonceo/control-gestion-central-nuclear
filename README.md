English version: [README.en.md](README.en.md)

# Control de gestión de una central nuclear (Central Nuclear Meridiana, 2024-2025)

**Caso de práctica con datos ficticios.** La Central Nuclear Meridiana no existe. Las tarifas y los
impuestos siguen la norma española.

El proyecto lleva el control de gestión de una central nuclear de principio a fin. Cada mes cierra el gasto real que
llega de SAP, lo compara con el presupuesto y pide la explicación de cada desviación al responsable de su centro. Al
cerrar el año prepara el presupuesto del siguiente.

**Construido con Python, Power Query, Power BI y Excel.** Power BI recalcula cada cifra de Python y las dos coinciden al
céntimo. El presupuesto de 2026 cuadra además celda a celda con su libro de Excel.

**El resultado principal.** En 2025 la parada para recargar el combustible duró 42 días en lugar de los 35 presupuestados.
Costó 4,48 millones de euros más de lo previsto. De ellos, 3,85 millones vienen de los días de más y 0,63 millones de lo
que costó cada día. La mitad del coste de la recarga es gasto del año; la otra mitad es una revisión que se activa y se
amortiza hasta la recarga siguiente.

**Limitaciones de los datos.** Los datos son sintéticos y dan el mismo coste para cada día de parada. Con ellos no se
puede separar lo que la recarga costó por sus trabajos de lo que costó por sus días: es un análisis que habría que
hacer, pero falta el dato que lo permite.

[![CI](https://github.com/jleonceo/control-gestion-central-nuclear/actions/workflows/ci.yml/badge.svg)](https://github.com/jleonceo/control-gestion-central-nuclear/actions/workflows/ci.yml)

Informes: [informe final](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html) ·
[informe ejecutivo](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_ejecutivo.html)
([PDF](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_ejecutivo.pdf)) ·
[cuadro de mando](https://jleonceo.github.io/control-gestion-central-nuclear/informes/cuadro_de_mando.html)

![La página «El gasto» del cuadro de mando de Power BI: el gasto de 2025 frente al presupuesto, por mes y por partida](powerbi/capturas/01_el_gasto.png)

*El cuadro de mando de Power BI, página «El gasto»: el gasto de 2025 frente a su presupuesto, por mes y por partida.*

## Cómo está montado

```text
Extracto de costes de SAP ─┐
Plantilla del presupuesto ─┼─► Python cierra el mes, contesta las seis
Datos de la planta        ─┘   preguntas y prepara el presupuesto de 2026
                                 │
                                 ├─► Informe final e informe ejecutivo
                                 ├─► Cuadro de mando en Power BI y en HTML
                                 └─► Presupuesto de 2026 en Excel

Power BI lee los mismos ficheros con Power Query y cuadra cada cifra con Python.
```

## Cómo se ejecuta

Hace falta conda. Con una consola bash (en Windows, Git Bash):

```bash
git clone https://github.com/jleonceo/control-gestion-central-nuclear.git && cd control-gestion-central-nuclear
conda env create -f environment_congelado.yml && conda activate control_gestion_central_nuclear
(for s in 01_diccionario_datos 02_calidad_datos 03_modelado_datos 04_transformacion_datos 06_indicadores 11_cuadro_de_mando_html; do PYTHONUTF8=1 python -W error "scripts/$s.py" || exit; done)
```

El último comando es el cierre de un mes: rehace desde [`data/raw/`](data/raw/) las tablas, los indicadores y el
cuadro de mando en HTML. Si un script falla, el comando para ahí y devuelve un código de error.

## Las seis preguntas

La dirección económico-financiera pidió contestar seis preguntas con el cierre de diciembre de 2025. Cada una enlaza
con la página del informe final que la contesta:

1. [¿Cuadra el real de cada mes con el fichero de SAP y están todos sus gastos?](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p8)
2. [¿Están liquidados los proyectos y es correcta la amortización?](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p9)
3. [¿Qué desviaciones de 2025 pasan del umbral? ¿Cuántos euros vienen de producir distinto y cuántos de pagar o consumir distinto?](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p4)
4. [¿Cuántos euros se desvió la recarga de 2025? ¿Qué parte viene de los días de más y qué parte del coste por día?](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p2)
5. [¿Cuántos euros cuesta el MWh cada mes y qué parte es combustible, tributos, operación y mantenimiento y amortización?](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p6)
6. [¿Cuántos euros hay que presupuestar en 2026 por partida y mes, en cada escenario?](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p7)

Con ellas va la cifra que mide valor: [de cada 100 € de desviación de 2025, ¿cuántos dependen de la gestión de la central?](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p5)

## Más detalle

- [Las seis preguntas y sus respuestas](docs/03_las_preguntas_y_sus_respuestas.md): cada cifra con su detalle y el
  código que la calcula.
- [Cómo está hecho el repositorio](docs/04_como_esta_hecho_el_repositorio.md): los informes, los datos, los dos árboles
  de objetos de coste, los scripts, el modelo de Power BI, el cierre de cada mes y las pruebas.
- [Memoria del proyecto](docs/01_memoria_del_proyecto.md): el problema, las decisiones y lo que se aprendió.
- [Glosario de control de gestión](docs/02_glosario_de_control_de_gestion.md), con un ejemplo de la central en cada
  término.
- [Índice de la documentación](docs/00_indice.md): todos los documentos, en el orden en que se leen.
- [Cambios](CHANGELOG.md): qué cambió en cada versión.

## Repositorios relacionados

- [control-presupuestario-gestion](https://github.com/jleonceo/control-presupuestario-gestion): el control
  presupuestario y de gestión de un grupo industrial ficticio con una planta de cobre y una división solar, con la
  misma cadena de scripts, pruebas, informes y modelo de Power BI.

## Licencia

[MIT](LICENSE).
