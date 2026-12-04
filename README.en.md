Versión en español: [README.md](README.md)

# Management accounting for a nuclear power plant (Central Nuclear Meridiana, 2024-2025)

**A practice case with fictitious data.** Central Nuclear Meridiana does not exist. Fees and
taxes follow Spanish regulations.

The project runs management accounting for a nuclear power plant from start to finish. Each month it closes the actual
costs that come from SAP, compares them with the budget and asks the manager of each cost centre to explain each
variance. At year end it prepares the next year's budget. Python, Power BI and Excel do the work. The figures from
Python and Power BI match to the cent.

**The main result.** In 2025 the refuelling outage lasted 42 days against the 35 budgeted. It cost €4.48 million more
than planned. Of that, €3.85 million comes from the extra days and €0.63 million from the cost of each day. Half of
the outage cost is an expense of the year; the other half is an overhaul that is capitalised and depreciated until the
next outage.

**What limits it.** The data are synthetic and contain no planted errors, so it is not known whether the month-end
checks would catch a real one. They also give the same cost for every outage day, so what the outage cost because of
its work cannot be separated from what it cost because of its days. Python and Power BI agreeing shows that each
figure can be reproduced; another method could have been chosen.

[![CI](https://github.com/jleonceo/control-gestion-central-nuclear/actions/workflows/ci.yml/badge.svg)](https://github.com/jleonceo/control-gestion-central-nuclear/actions/workflows/ci.yml)

Reports (in Spanish): [final report](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html) ·
[executive report](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_ejecutivo.html)
([PDF](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_ejecutivo.pdf)) ·
[dashboard](https://jleonceo.github.io/control-gestion-central-nuclear/informes/cuadro_de_mando.html)

![The «El gasto» (Spending) page of the Power BI dashboard: 2025 spending against budget, by month and by cost item](powerbi/capturas/01_el_gasto.png)

*The Power BI dashboard, «El gasto» (Spending) page: 2025 spending against its budget, by month and by cost item.*

## How it fits together

```text
SAP cost extract       ─┐
Budget template        ─┼─► Python closes the month, answers the six
Plant operating data   ─┘   questions and prepares the 2026 budget
                              │
                              ├─► Final report and executive report
                              ├─► Dashboard in Power BI and in HTML
                              └─► 2026 budget in Excel

Power BI reads the same files with Power Query
and reconciles each figure with Python.
```

## How to run it

You need conda. In a bash shell (on Windows, Git Bash):

```bash
git clone https://github.com/jleonceo/control-gestion-central-nuclear.git && cd control-gestion-central-nuclear
conda env create -f environment_congelado.yml && conda activate control_gestion_central_nuclear
(for s in 01_diccionario_datos 02_calidad_datos 03_modelado_datos 04_transformacion_datos 06_indicadores 11_cuadro_de_mando_html; do PYTHONUTF8=1 python -W error "scripts/$s.py" || exit; done)
```

The last command is the monthly close: from [`data/raw/`](data/raw/) it rebuilds the tables, the indicators and the
HTML dashboard. If a script fails, the command stops there and returns an error code.

## The six questions

The plant's finance department asked for six questions to be answered with the December 2025 close. Each one links to
the page of the final report (in Spanish) that answers it:

1. [Does each month's actual match the SAP file, and are all its costs there?](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p8)
2. [Are the projects settled, and is depreciation correct?](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p9)
3. [Which 2025 variances exceed the threshold? How many euros come from producing a different amount, and how many from paying or consuming differently?](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p4)
4. [By how much did the 2025 outage exceed its budget? How much comes from the extra days and how much from the cost per day?](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p2)
5. [What does an MWh cost each month, and how much of it is fuel, taxes, operation and maintenance, and depreciation?](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p6)
6. [How much should be budgeted for 2026 by cost item and month, in each scenario?](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p7)

Alongside them comes the value metric: [of every €100 of 2025 variance, how many euros depend on the plant's management?](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p5)

## More detail

All the documentation is in Spanish.

- [The six questions and their answers](docs/03_las_preguntas_y_sus_respuestas.md): each figure with its detail and the
  code that calculates it.
- [How the repository is built](docs/04_como_esta_hecho_el_repositorio.md): the reports, the data, the two cost object
  trees, the scripts, the Power BI model, the monthly close and the tests.
- [Project report](docs/01_memoria_del_proyecto.md): the problem, the decisions and the lessons learned.
- [Management accounting glossary](docs/02_glosario_de_control_de_gestion.md), with an example from the plant for each
  term.
- [Documentation index](docs/00_indice.md): every document, in reading order.
- [Changes](CHANGELOG.md): what changed in each version.

## Related repositories

- [control-presupuestario-gestion](https://github.com/jleonceo/control-presupuestario-gestion): budget and management
  control for a fictitious industrial group with a copper plant and a solar division, with the same chain of scripts,
  tests, reports and Power BI model.

## License

[MIT](LICENSE).
