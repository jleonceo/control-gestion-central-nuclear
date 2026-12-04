# Parámetros del cierre

Aquí está lo que el cierre necesita y los datos de SAP no traen. Lo mantiene control de gestión. Lo leen los scripts
05, 06, 07 y 11. Está fuera de `data/raw/` porque no es una entrega de datos: lo decide la empresa o lo fija la norma.

## paradas_presupuestadas.csv

Una fila por año con la parada de recarga presupuestada: el proyecto, el primer día y el último día parado.

- Un año sin recarga lleva su fila con las fechas vacías. Para ese año, la pregunta 4 sale sin calcular, con su
  motivo.
- Un año sin fila para los scripts. Así no se supone que un año no tiene recarga solo porque falta su fila.
- Los días reales de parada no van aquí. Llegan en la operación de cada mes.

## tarifas.csv

La tarifa por MWh de las tres partidas que siguen a la producción: la prestación a Enresa, la ecotasa y el combustible
consumido. Cada fila lleva la fecha desde la que vale. Si la norma cambia una tarifa, se añade una fila con la tarifa
nueva y su fecha; las filas anteriores no se borran. El presupuesto de un año usa la tarifa vigente el 1 de enero.

## De dónde salen

Las dos tablas se crearon el 04/12/2026 en la versión 1.1 del caso con lo que antes estaba escrito en
el código: las fechas de la parada presupuestada de 2025 y las tarifas de las reglas de negocio, apartado 5 y R3.
