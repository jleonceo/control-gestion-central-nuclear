Versión en español: [README.md](README.md)

# Management accounting for a nuclear power plant (Central Nuclear Meridiana, 2024-2025)

**A practice case with fictitious data.** Central Nuclear Meridiana does not exist and no data belongs to a person.
Fees and taxes follow Spanish regulations.

The project runs management accounting for a nuclear power plant from start to finish. Each month it closes the actual
costs that come from SAP, compares them with the budget and asks the manager of each cost centre to explain each
variance. At year end it prepares the next year's budget. Python, Power BI and Excel do the work. The figures from
Python and Power BI match to the cent.

**The main result.** In 2025 the refuelling outage lasted 42 days against the 35 budgeted. It cost €4.48 million more
than planned. Of that, €3.85 million comes from the extra days and €0.63 million from the cost of each day. Half of
the outage cost is an expense of the year; the other half is an overhaul that is capitalised and depreciated until the
next outage.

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

## Contents

| Looking for | Where it is |
|---|---|
| The answers | [The six questions and their answers](#the-six-questions-and-their-answers) · [The reports](#the-reports) |
| How the project was done | [Project report](docs/01_memoria_del_proyecto.md) (in Spanish): the problem, the decisions and the lessons learned |
| Management accounting terms | [Glossary](docs/02_glosario_de_control_de_gestion.md) (in Spanish), with an example from the plant for each term |
| Running it | [How to run it](#how-to-run-it) · [The monthly close](#the-monthly-close) |
| The data and the company | [The data](#the-data) · [The cost centre tree](#the-cost-centre-tree) |
| The tools | [Python, Power BI and Excel](#the-tools) · [The Power BI model](#the-power-bi-model) |
| Reviewing the code | [Reviewing the code](#reviewing-the-code) · [Tests](#tests) |
| The whole repository | [Repository structure](#repository-structure) · [Documentation index](docs/00_indice.md) (in Spanish) |

## The six questions and their answers

The plant's finance department asked for six questions to be answered with the December 2025 close. Each answer links
to the page of the final report that explains it. The six answers together are in appendix A of the
[final report](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p12).

| Question | Answer |
|---|---|
| 1. Does each month's actual match the SAP file, and are all its costs there? | [The 24 months of 2024 and 2025 are closed](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p8): 911 postings totalling €980,311,169.17, the same as the SAP files |
| 2. Are the projects settled, and is depreciation correct? | [No project is left with a balance and depreciation matches the tax table](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p9) in all 11 asset-year pairs. With tax depreciation spread over the months in service, the tax adjustment rises by €699,387.50 |
| 3. Which 2025 variances exceed the threshold? How many euros come from producing a different amount, and how many from paying or consuming differently? | [16 of 156 combinations of cost item, cost centre and month](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p4); 13 go to the cost centre managers and 3 are explained in the refuelling project |
| 4. How far did the 2025 refuelling outage deviate? How much comes from the extra days and how much from the cost per day? | [€4,480,000 over budget](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p2): €3,850,000 from lasting 42 days instead of 35 and €630,000 from the cost of each day |
| 5. What does a MWh cost each month, and how much of it is fuel, taxes, operation and maintenance, and depreciation? | [€61.98 in 2024 and €65.43 in 2025](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p6): of the €3.45 increase, €1.04 comes from producing less and €2.41 from spending more |
| 6. How much should be budgeted for 2026 by cost item and month, in each scenario? | [€480,226,508.44 in the base scenario](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p7), €3,366,211.74 more than the template received |
| The value metric: of every €100 of 2025 variance, how many depend on the plant's management? | [€68.18](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html#p5) |

Some terms used in the table:

- **A settled project** has passed all its cost to whoever receives it, a cost centre or fixed assets, and is left
  with a zero balance. That step is called **settlement**.
- **The refuelling outage** is the planned shutdown in which part of the reactor's fuel is replaced and the periodic
  inspection and overhaul are carried out. The 2025 outage was budgeted at 35 days.
- **A capitalised overhaul** is the part of the outage that is not an expense of the year: it is added to fixed assets
  and depreciated over the 18 months until the next outage.
- **The flexible budget** is the budget with its variable costs adjusted to the MWh actually produced. Against it, a
  variance no longer mixes what was spent with what was produced.
- **The three 2026 budget scenarios** change the inputs, never the formulas: base, with the plant closing in 2029;
  extension, closing in 2034; and extension without the 7 % tax on the value of electricity production.
- **Depending on management** means the plant can change it: fixed costs, consumption per MWh and the length of the
  outage. Tariffs set by law and output lost for reasons outside its control do not depend on it.

## The reports

All reports are in Spanish.

- **Final report** ([open](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_final.html),
  [`informes/informe_final.html`](informes/informe_final.html)): eleven pages and an appendix for the finance
  department, with six limits and four decisions. The figures behind its charts are in
  [`informes/informe_final_graficos.csv`](informes/informe_final_graficos.csv).
- **Executive report** ([open](https://jleonceo.github.io/control-gestion-central-nuclear/informes/informe_ejecutivo.html),
  [`informes/informe_ejecutivo.html`](informes/informe_ejecutivo.html), [PDF](informes/informe_ejecutivo.pdf)): what
  the management team is asked to approve.
- **Dashboard** ([open](https://jleonceo.github.io/control-gestion-central-nuclear/informes/cuadro_de_mando.html),
  [`informes/cuadro_de_mando.html`](informes/cuadro_de_mando.html)): the four pages of the Power BI dashboard in HTML,
  to view them without Power BI. The variances above the threshold are in
  [`informes/cuadro_de_mando_desviaciones.csv`](informes/cuadro_de_mando_desviaciones.csv).
- **2026 budget** ([`informes/presupuesto_2026.xlsx`](informes/presupuesto_2026.xlsx)): an Excel workbook with one
  sheet per scenario and live formulas, by cost item, cost centre and month.
- **The reports of each step**, in [`informes/`](informes/): data quality, model check, transformation, exploratory
  analysis and indicators. Each one leaves a JSON with all its figures and a Markdown or HTML file generated from that
  same JSON.

## How to run it

You need conda. In a bash shell (on Windows, Git Bash):

```bash
git clone https://github.com/jleonceo/control-gestion-central-nuclear.git && cd control-gestion-central-nuclear
conda env create -f environment_congelado.yml && conda activate control_gestion_central_nuclear
for s in 01_diccionario_datos 02_calidad_datos 03_modelado_datos 04_transformacion_datos 06_indicadores 11_cuadro_de_mando_html; do PYTHONUTF8=1 python -W error "scripts/$s.py" || break; done
```

The last command is the monthly close: from the input data in [`data/raw/`](data/raw/) it rebuilds the tables in
[`data/processed/`](data/processed/), the reports of each step, the indicators and the HTML dashboard.
[`environment_congelado.yml`](environment_congelado.yml) pins the exact version of every package. Scripts `09`, `10`
and `11` stop if Python or pandas do not have the versions they were checked with.

The other scripts rebuild the year's outputs and are run the same way:

- `05_analisis_exploratorio.py`, the exploratory analysis of 2025 actual against budget;
- `07_presupuesto_excel.py`, the 2026 Excel workbook, which needs LibreOffice to recalculate the formulas;
- `08_informe_ejecutivo.py`, which prints the PDF with Microsoft Edge;
- `09_informe_final.py` and `10_cuadro_de_mando.py`, the final report and the Power BI pages.

## The data

The data are synthetic: they describe a fictitious plant, Central Nuclear Meridiana, with one 1,000 MW reactor. There
are no personal data: each manager appears by job title. The data simulate what arrives each month from three
systems: the SAP cost extract, the budget template and the plant system, with output and outage days. Tariffs and
taxes follow Spanish law, cited in [`docs/fuentes/00_fuentes_leidas.md`](docs/fuentes/00_fuentes_leidas.md).

- [`data/raw/`](data/raw/): twelve CSV tables from January 2024 to December 2025, as delivered. The SAP extract comes
  as one file per month, 24 in all. They come with their data dictionary ([`diccionario.md`](data/raw/diccionario.md)),
  the rows and SHA-256 hash of each file ([`manifest.json`](data/raw/manifest.json)) and a `.xlsx` copy of each table
  for browsing. How to load them is in their [`README.md`](data/raw/README.md). They are never modified.
- [`data/processed/`](data/processed/): the ten Parquet tables written by script `04`: five fact tables, four
  dimensions and the calendar. They are the same tables Power BI builds.

The data are small: the SAP extract has 911 postings over the two years.

## The cost centre tree

In SAP, each cost is posted to a **cost object**, which is whatever receives it. The plant has two kinds of object,
each with its own tree.

```
Cost centre tree                                  Project tree

Central Nuclear Meridiana   (root)                2024 refuelling outage       (project)
├── Explotación             (node)                ├── Outage maintenance       (element) → settled to the Maintenance centre
│   ├── Operación           (centre) ◄ postings   └── Inspection and overhaul  (element) → settled to assets under construction
│   └── Mantenimiento       (centre) ◄ postings   2025 refuelling outage       (project)
└── Estructura              (node)                ├── Outage maintenance       (element) → Maintenance centre
    └── Estructura y        (centre) ◄ postings   └── Inspection and overhaul  (element) → assets under construction
        servicios                                 2024, 2025 and 2026 investment  (one project per year)
                                                  └── Modifications and investment  (element) → assets under construction
```

- **Nodes only group.** The plant, Explotación (operations) and Estructura (overheads) receive no postings: they add up
  the centres below them.
- **Postings go to the cost centres**, the leaves of the tree: Operación (operations), Mantenimiento (maintenance) and
  Estructura y servicios (overheads and services). Each centre has a manager, named by job title, who is asked to
  explain its variances.
- **Projects have their own tree.** A project is a refuelling outage or one year's investment. It is split into **WBS
  elements** (elementos PEP in SAP), the parts of a project, each with its own budget and receiver. When the project
  closes, settlement passes its cost to the receiver: outage maintenance goes to the Maintenance centre as an expense
  of the year; inspection and investment go to assets under construction, which are depreciated later.
- **Each posting goes to one object only**: a cost centre or a project element, never both.

Costs are also grouped into 17 cost items, the SAP cost elements. One of the largest is the fee paid to **Enresa**,
the Spanish public company that manages radioactive waste and plant decommissioning: each plant pays it a tariff for
every kWh it produces.

## The tools

**Python** runs the whole chain, in scripts numbered in process order. The header of each one says what it reads,
what it writes, which earlier step it depends on and when it stops.

| Script | What it does |
|---|---|
| [`01_diccionario_datos.py`](scripts/01_diccionario_datos.py) | profiles every column of the twelve tables and compares it with the organisation's data dictionary |
| [`02_calidad_datos.py`](scripts/02_calidad_datos.py) | diagnoses data quality without correcting anything |
| [`03_modelado_datos.py`](scripts/03_modelado_datos.py) | checks what the data model design states about the data |
| [`04_transformacion_datos.py`](scripts/04_transformacion_datos.py) | builds the dimensions, fact tables and calendar, the same as Power BI |
| [`05_analisis_exploratorio.py`](scripts/05_analisis_exploratorio.py) | describes 2025 actual against budget |
| [`06_indicadores.py`](scripts/06_indicadores.py) | answers the six questions and the value metric, each figure in two ways |
| [`07_presupuesto_excel.py`](scripts/07_presupuesto_excel.py) | writes the 2026 budget to Excel with formulas and reconciles it with the indicators |
| [`08_informe_ejecutivo.py`](scripts/08_informe_ejecutivo.py) | builds the executive report in HTML and prints it to PDF |
| [`09_informe_final.py`](scripts/09_informe_final.py) | builds the final report in HTML and the CSV of its charts |
| [`10_cuadro_de_mando.py`](scripts/10_cuadro_de_mando.py) | writes the four pages of the Power BI dashboard |
| [`11_cuadro_de_mando_html.py`](scripts/11_cuadro_de_mando_html.py) | rebuilds the dashboard in HTML from the Python figures |

Two modules serve several scripts: [`fecha_cierre.py`](scripts/fecha_cierre.py) takes the close date from the latest
extract received, for scripts 01 to 04 and 06, and [`entorno_del_caso.py`](scripts/entorno_del_caso.py) checks the
Python and pandas versions, for scripts 09 to 11. The shared report pieces (SVG charts, page assembly, style sheet and
the test bench that checks an HTML file against the layout rules) are in [`assets/`](assets/), with the
[output rules](assets/reglas_de_salida.md) and the pattern for each report.

**Power Query and Power BI.** The model in [`powerbi/control_gestion_central_nuclear.pbip`](powerbi/control_gestion_central_nuclear.pbip)
reads the files in `data/raw/` with Power Query as delivered and prepares them itself. It reads the Python tables only
to check that Power BI gives the same result. It has 22 tables, 13 relationships and 98 DAX measures. Every figure of
the six questions has its measure, which reconciles with `informes/indicadores.json` in the
`comprobaciones_indicadores` table ([`informes/medidas_power_bi.md`](informes/medidas_power_bi.md)). The dashboard has
four pages, with the December 2025 close:

| Page | What it answers |
|---|---|
| [1. El gasto (costs)](powerbi/capturas/01_el_gasto.png) | each month's and each cost item's spending against its budget |
| [2. Las desviaciones (variances)](powerbi/capturas/02_las_desviaciones.png) | the variances against the flexible budget and who is asked to explain each one (question 3) |
| [3. Producción y coste por MWh (output and cost per MWh)](powerbi/capturas/03_produccion_y_coste_por_mwh.png) | the MWh of each month and the year-to-date cost per MWh (question 5) |
| [4. La recarga (refuelling outage)](powerbi/capturas/04_la_recarga.png) | the cost of the outage against its budget, by element and by month (question 4) |

The four pages exported are in [`powerbi/cuadro_de_mando.pdf`](powerbi/cuadro_de_mando.pdf).

To open the model:

1. Open `powerbi/control_gestion_central_nuclear.pbip` in Power BI Desktop.
2. In **Transform data**, **Edit parameters**, set `CarpetaDatos` to the full path of the repository folder on your
   computer, ending in a backslash. The value it ships with, `<carpeta del repositorio>\`, is only an example. The
   paths of `data/raw/`, `data/processed/` and `informes/` are built from it.
3. **Apply changes** and **Refresh**. The model is published without its data cache, so the first load reads every
   table.

**Excel.** The 2026 budget is delivered as a workbook with live formulas, one sheet per scenario. Script `07` writes
it, LibreOffice recalculates it without opening a window and the script checks that its 1,404 amount cells match the
indicators to the cent.

## The Power BI model

The full design, with the reason for each decision, is in the [data model](docs/modelo/modelo-datos.md) document
(Spanish); its section 11 describes the model as built.

### The tables

| Table | Type | Source | Purpose |
|---|---|---|---|
| `hechos_extracto` | fact | the 24 SAP extracts, combined by Power Query | actual spending: one posting per row (911) |
| `hechos_operacion` | fact | `operacion_mensual.csv` | MWh, outage days and energy price for each month (24) |
| `hechos_presupuesto_gasto` | fact | the 2025 and 2026 cost budgets, turned into one month per row | the budget by scenario, cost item, cost centre and month (624) |
| `hechos_presupuesto_proyectos` | fact | `presupuesto_proyectos.csv`, turned into one month per row | the budget of each project element by month (48) |
| `hechos_amortizacion_fiscal` | fact | `amortizacion_fiscal.csv` | book and tax depreciation for each asset and year (11) |
| `dim_clase_coste` | dimension | `clases_coste.csv` | the 17 cost items, with their group and their cost-per-MWh component |
| `dim_centro_coste` | dimension | `centros_coste.csv` with the cost centre tree inside | the three cost centres, with their node and root |
| `dim_elemento_pep` | dimension | `elementos_pep.csv` with its project inside | the seven project elements |
| `dim_activo` | dimension | `activos_fijos.csv` | the seven assets |
| `Calendario` | dimension | the Python calendar Parquet file | one day per row from 2024 to 2026, with the closed-month flag |
| `desviaciones_ultimo_anio` | calculated | DAX over the fact tables | actual, budget, flexible budget and variance types by cost item, centre and month of 2025 (question 3 and the value metric) |
| `coste_mwh_por_anio` | calculated | DAX | each year's spending and MWh, by component (question 5) |
| `ajuste_fiscal_prorrateo` | calculated | DAX | tax depreciation spread over the months in service (question 2) |
| `presupuesto_siguiente_anio` | calculated | DAX | the 2026 budget by scenario, cost item, centre and month, against the template (question 6) |
| `control_python`, `control_python_grupos` | control | the Parquet files in `data/processed/` | Python's rows and totals, by table and by group |
| `control_indicadores`, `control_presupuesto` | control | `informes/indicadores.json` | Python's figures and the 2026 budget cells |
| `comprobaciones` | control | DAX | each Power BI table against the Python one, and keys without a match or repeated |
| `comprobaciones_indicadores` | control | DAX | each measure against its Python figure, with its tolerance |
| `comprobaciones_cuadro` | control | DAX | each dashboard figure against a measure already reconciled |
| `_Medidas` | measures | DAX | holds the 98 measures |

### The relationships

All 13 relationships are many-to-one, from the fact table to the dimension, with single-direction filtering from the
dimension to the facts. All are active.

| From (many) | To (one) | Columns |
|---|---|---|
| `hechos_extracto` | `dim_clase_coste` | `clase_coste` → `clase_coste` |
| `hechos_extracto` | `dim_centro_coste` | `centro_coste` → `centro_coste` |
| `hechos_extracto` | `dim_elemento_pep` | `elemento_pep` → `elemento_pep` |
| `hechos_extracto` | `dim_activo` | `activo` → `activo` |
| `hechos_extracto` | `Calendario` | `fecha_contabilizacion` → `fecha` |
| `hechos_operacion` | `Calendario` | `mes` → `fecha` |
| `hechos_presupuesto_gasto` | `dim_clase_coste` | `clase_coste` → `clase_coste` |
| `hechos_presupuesto_gasto` | `dim_centro_coste` | `centro_coste` → `centro_coste` |
| `hechos_presupuesto_gasto` | `Calendario` | `fecha_mes` → `fecha` |
| `hechos_presupuesto_proyectos` | `dim_elemento_pep` | `elemento_pep` → `elemento_pep` |
| `hechos_presupuesto_proyectos` | `Calendario` | `fecha_mes` → `fecha` |
| `hechos_amortizacion_fiscal` | `dim_activo` | `activo` → `activo` |
| `hechos_amortizacion_fiscal` | `Calendario` | `fecha_ejercicio` → `fecha` |

A posting goes to a cost centre or to a project element, never both. That is why 110 postings have no cost centre,
829 no element and 801 no asset. Power BI links them to the blank row it adds to the dimension; the spending measure
only adds postings with a cost centre.

```mermaid
erDiagram
    dim_clase_coste ||--o{ hechos_extracto : "clase_coste"
    dim_centro_coste |o--o{ hechos_extracto : "centro_coste"
    dim_elemento_pep |o--o{ hechos_extracto : "elemento_pep"
    dim_activo |o--o{ hechos_extracto : "activo"
    Calendario ||--o{ hechos_extracto : "fecha_contabilizacion"
    Calendario ||--o{ hechos_operacion : "mes"
    dim_clase_coste ||--o{ hechos_presupuesto_gasto : "clase_coste"
    dim_centro_coste ||--o{ hechos_presupuesto_gasto : "centro_coste"
    Calendario ||--o{ hechos_presupuesto_gasto : "fecha_mes"
    dim_elemento_pep ||--o{ hechos_presupuesto_proyectos : "elemento_pep"
    Calendario ||--o{ hechos_presupuesto_proyectos : "fecha_mes"
    dim_activo ||--o{ hechos_amortizacion_fiscal : "activo"
    Calendario ||--o{ hechos_amortizacion_fiscal : "fecha_ejercicio"
```

### What Power Query does before loading

Power Query reads the files and prepares them; each step is saved and repeated the same way on every refresh.

1. **Combines the 24 extracts** in the `data/raw/` folder, without its subfolders, and keeps each file's name. A new
   month enters through the same steps.
2. **Sets each column's type** with the English (United States) locale, because the files use a decimal point.
   Amounts are fixed decimal numbers, which add up to the cent.
3. **Turns every empty cell into null**: 2,578 in total, the same count as the data quality diagnosis.
4. **In the extract**, removes the project column, which arrives through the element, and adds to each outage
   maintenance posting the outage element it is settled to.
5. **Turns the budgets from one month per column into one month per row.** This is called **unpivoting**: the twelve
   month columns become two, one with the month and one with the amount. Without this step the budget cannot be
   compared with actual month by month. It uses "Unpivot other columns" with the key columns selected, so that a new
   month in the template also becomes rows. If the template brings a column that is not a month, the refresh fails
   with the message «Columna que no es un mes» instead of duplicating the budget.

   | Budget | Key columns | Rows before | Rows after | Total, which must not change |
   |---|---|---:|---:|---:|
   | 2025 cost budget | scenario, cost item, centre | 13 | 156 | €455,456,018.10 |
   | 2026 cost budget | scenario, cost item, centre | 39 | 468 | €1,288,406,676.42 |
   | project budget | project, element | 4 | 48 | €79,250,000.00 |

   It then builds the month's date and appends the 2025 and 2026 budgets into one table of 624 rows.
6. **Builds the dimensions**: puts the cost centre tree inside each centre and the project inside each element.
7. **Reads the calendar** from the Python Parquet file, with no steps.

## The monthly close

Closing a month does not touch the code. The month's extract, the month's operations row and the manifest with its
cut-off date arrive in `data/raw/`. The six close scripts are run in order (01, 02, 03, 04, 06 and 11) and they must
all give the same close date. Scripts 01 to 04 and 06 take it from the latest extract received; if the manifest
declares a different one, they stop without writing any figure. Then the Power BI model is refreshed and the
`comprobaciones` table must show «cuadra» (reconciled) on every row.

Whatever looks at a whole year waits for December or compares the same months of both years. The November 2025 close
was rehearsed on a copy of the project ([`tests/probar_cierre_simulado.py`](tests/probar_cierre_simulado.py)): 23
months closed and every indicator validation green. The steps and the checks are in the
[close guide](docs/metodo/guia_del_cierre.md) (Spanish).

## Repository structure

```
control-gestion-central-nuclear/
├── data/
│   ├── raw/             the twelve input tables (24 extract files), their dictionary, manifest and .xlsx copy
│   └── processed/       the ten Parquet tables written by script 04
├── scripts/             the chain from 01 to 11 and its two shared modules
├── tests/               one test per script, the November close rehearsal and the reference figures
├── informes/            the reports, the HTML dashboard, the 2026 workbook and the reports of each step
│   ├── reconocimiento/  the notebook of the first look at the data
│   └── capturas_cuadro_mando/  the screenshots of the HTML dashboard
├── powerbi/             the Power BI model in project format (.pbip), its screenshots and its PDF
├── assets/              the shared report pieces and their layout rules
├── docs/                the project documentation: business, company, sources, model and method
├── environment.yml      the conda environment packages
└── environment_congelado.yml  the same environment, with the exact version of every package
```

The documentation (in Spanish) is read in the order of its index, [`docs/00_indice.md`](docs/00_indice.md): first how
the project was done and what management asks for, then how the plant works, then the rules and the data. The main
documents:

- [Briefing](docs/negocio/00_briefing.md) and [case sheet](docs/negocio/01_ficha_del_caso.md): the problem, the six
  questions, the indicators and the value metric.
- [Business rules](docs/negocio/reglas-negocio.md): what each term means and how the plant closes, controls and
  budgets.
- [Open questions](docs/negocio/cuestiones-pendientes.md): each criterion that was missing, what was decided and where
  it was recorded.
- [Data model](docs/modelo/modelo-datos.md) and [transformation log](docs/modelo/registro-transformaciones.md): what a
  row is in each table, how they are joined and what was changed in the data.
- [Approaches](docs/metodo/04_planteamientos.md): what is calculated for each question and which case must fail.

## Reviewing the code

Each answer can be followed from the question to the report page, from there to the indicator in
[`informes/indicadores.json`](informes/indicadores.json), which carries its number (P1 to P6, and VALOR for the value
metric), and from there to the function in [`scripts/06_indicadores.py`](scripts/06_indicadores.py) that calculates
it.

| Question | Final report page | Indicator (`preguntas`, `cifras`) | Function |
|---|---|---|---|
| 1. Monthly close | 8 | P1 · `meses_cerrados`, `total_extracto`, `apuntes_extracto` | [`pregunta_1`](scripts/06_indicadores.py#L374) |
| 2. Projects and depreciation | 9 | P2 · `elementos_mes_con_saldo`, `pares_contable_distinta`, `subida_ajuste_prorrateo` | [`pregunta_2`](scripts/06_indicadores.py#L544) |
| 3. 2025 variances | 4 | P3 · `combinaciones`, `pasan_umbral`, `con_la_recarga`, `al_centro` | [`pregunta_3`](scripts/06_indicadores.py#L752) |
| 4. 2025 refuelling outage | 2 | P4 · `desviacion_recarga`, `eficiencia`, `coste_por_dia` | [`pregunta_4`](scripts/06_indicadores.py#L877) |
| 5. Cost per MWh | 6 | P5 · `coste_mwh_2024`, `coste_mwh_2025`, `subida_por_producir`, `subida_por_gastar` | [`pregunta_5`](scripts/06_indicadores.py#L985) |
| 6. 2026 budget | 7 | P6 · `total_base`, `plantilla_base`, `diferencia_base` | [`pregunta_6`](scripts/06_indicadores.py#L1177) |
| The value metric | 5 | VALOR · `pct_gestion`, `depende`, `total_sin_signo` | [`cifra_que_mide_valor`](scripts/06_indicadores.py#L1366) |

The figures in the six-question table were also recalculated with pandas for this README, from the tables in
`data/processed/` and without using the indicators script. All match to the cent except one: what depends on
management adds up to €12,782,375.99 that way and €12,782,375.96 in the indicators, because each row is rounded to the
cent. The percentage, €68.18, is the same. The split of the 16 variances between cost centres (13) and the outage (3)
was not recalculated separately. The 2026 budget total was also checked in the recalculated Excel workbook.

## Tests

Each script has its test in [`tests/`](tests/), with small hand-written cases that must fail and, with `--datos`, a
check of the real outputs by another route. They run with `-W error`, which turns any warning into a failure:

```bash
PYTHONUTF8=1 python -W error tests/probar_06_indicadores.py --datos
```

Continuous integration ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) reruns the close chain on every
change, checks that its outputs match the repository and runs the tests of scripts 01 to 06, 08, 09 and 10, the
environment test, the close date test and the November close rehearsal. These are run locally:

- the test of `07`, which needs LibreOffice;
- the test of `11`, which takes screenshots with headless Chrome or Edge;
- the Power BI model, checked on refresh with its `comprobaciones`, `comprobaciones_indicadores` and
  `comprobaciones_cuadro` tables.

## Related repositories

- [control-presupuestario-gestion](https://github.com/jleonceo/control-presupuestario-gestion): budget and management
  control for a fictitious industrial group with a copper plant and a solar division, with the same chain of scripts,
  tests, reports and Power BI model.

## License

[MIT](LICENSE).
