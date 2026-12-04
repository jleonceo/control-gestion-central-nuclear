# Los datos de la Central Nuclear Meridiana

La Central Nuclear Meridiana tiene un reactor de agua a presión de 1.000 MW brutos. Su autorización de explotación vence el 31/12/2029. Recarga cada 18 meses: del 01/03/2024 al 08/04/2024 y del 15/09/2025 al 27/10/2025.

## Qué hay

- **Extracto de SAP:** 24 ficheros `extracto_AAAAMM.csv`, de enero de 2024 a diciembre de 2025, con 911 apuntes. Cada apunte va a un centro de coste o a un elemento PEP; las activaciones no llevan ninguno.
- **Maestros:** el árbol de centros (`jerarquia_centros`), los centros (`centros_coste`), las clases de coste, los proyectos con sus elementos PEP y los activos fijos.
- **Operación:** `operacion_mensual`, un mes por fila, con los días de parada, el factor de carga, los MWh brutos y el precio de la energía.
- **Amortización fiscal:** `amortizacion_fiscal`, por activo y año.
- **Presupuesto:** `presupuesto_gasto_2025` y `presupuesto_gasto_2026` por clase y centro, con un mes por columna; el de 2026 con tres escenarios (base, prorroga y prorroga_sin_ivpee). `presupuesto_proyectos`, por elemento PEP.

## Formato

CSV en UTF-8 sin BOM, separado por comas, con punto decimal y fechas aaaa-mm-dd. `schema.ini` fija los tipos para leerlos con el controlador de texto de Access. La carpeta `excel/` tiene una copia en .xlsx de cada tabla, con el mismo contenido. `diccionario.md` describe cada columna y `manifest.json` lleva las filas y la huella SHA-256 de cada fichero.
