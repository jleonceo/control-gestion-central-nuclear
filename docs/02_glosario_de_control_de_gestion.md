---
titulo: Glosario de control de gestión
fecha_documento: 2026-12-04
---

# Glosario de control de gestión

Este glosario explica los términos de control de gestión y presupuestario que usa el proyecto. Cada uno lleva su
definición general, la que vale para cualquier empresa y cualquier ERP. Después dice cómo se aplica en la Central
Nuclear Meridiana, con un ejemplo de sus datos. Los nombres siguen el uso habitual de SAP, el sistema del que salen los datos.
Al final están los términos habituales que este proyecto no usa, con el motivo.

Las cifras son de 2025 y salen de `informes/indicadores.json`. Son las de la versión 1.1, que corrige el impuesto del
7 % de 2024 en los datos de entrada: por eso el coste por MWh de 2024 pasa de 61,98 € a 61,36 €.

## 1 · El presupuesto y su comparación con el real

### La desviación entre el plan y el real

El plan es lo que se presupuestó gastar; el real, lo que se gastó; la desviación, la
diferencia entre los dos. Es la comparación que más usa un controller: por partida, por centro y por mes. En el
proyecto, la desviación siempre es real menos presupuesto. Una desviación positiva en un gasto es desfavorable, porque
se gastó más de lo previsto. En 2025 la central gastó 457.343.219 € frente a 455.456.018 € presupuestados.

### Desviación absoluta y relativa

La absoluta es la diferencia en euros; la relativa, esa diferencia como porcentaje
del presupuesto. Hacen falta las dos, porque cada una sola engaña: 100.000 € es mucho en una partida pequeña y poco en
una grande. En el proyecto, una desviación se explica si pasa a la vez de 100.000 € y del 5 % de su presupuesto
flexible. Es el **umbral de explicación**. En el mantenimiento ordinario, cuyo presupuesto es de 2.916.667 € al mes, el
umbral queda en 145.833 € cada mes.

### Presupuesto estático y presupuesto flexible

El estático es el presupuesto tal como se aprobó. El flexible es el
mismo presupuesto rehecho con la actividad real: los gastos variables se recalculan con su tarifa presupuestada y la
producción que hubo de verdad; los fijos se quedan como estaban. Comparar con el flexible separa lo que viene de
producir distinto de lo que viene de gastar distinto. En la central la actividad son los MWh producidos.

### Desviación de volumen o de actividad

La parte de la desviación que viene de producir más o menos de lo previsto. No es la desviación en cantidad, que es
consumir más o menos de lo que tocaba para lo que de verdad se produjo. Se calcula como presupuesto flexible menos presupuesto. En 2025
la central produjo menos MWh de los presupuestados: el gasto que sigue a la producción quedó 3.682.684 € por debajo, una desviación favorable que no depende de la gestión.

### Desviación en precio o de tarifa

La parte de la desviación que viene de pagar cada unidad a otro precio: la diferencia entre el precio real y el
presupuestado, por la cantidad real. En general, el real menos el presupuesto flexible junta dos cosas, el precio y la
cantidad. En la central coincide con la de precio porque las cuatro partidas variables son una tarifa por los MWh
producidos: no hay un consumo que separar. En 2025 el impuesto del 7 % sobre el valor de la producción pagó 297.383 €
más porque el precio de la energía fue más alto de lo previsto. Las tarifas que fija la norma, como la de Enresa, la empresa
pública de los residuos radiactivos, no tuvieron desviación de precio: se pagó la tarifa presupuestada.

### Desviación de los gastos fijos

En un gasto fijo no hay volumen que separar: el flexible es el presupuesto y toda la
desviación es de gasto. El mantenimiento ordinario se pasó de su presupuesto los doce meses de 2025: 3.000.321 € en el
año, un 8,6 % más.

### Desviación de eficiencia

En un proyecto que se mide por tiempo, la parte de la desviación que viene de tardar más
de lo previsto. En la recarga de 2025, los siete días de parada de más costaron 3.850.000 €. El resto de su desviación,
630.000 €, vino de que cada día costó más de lo presupuestado.

### Efecto calendario

Una desviación que solo es de fecha: una factura que llega un mes antes o después de lo previsto
hace parecer que un mes se gastó de más y el siguiente de menos, aunque el año esté controlado. Es la falsa alarma más
habitual. El proyecto la evita desde el registro: los gastos se **devengan** cada mes, se paguen cuando se paguen. La
tasa del Consejo de Seguridad Nuclear, que es anual, entra en dozavas partes. El cierre del mes comprueba que estén
todos los devengos, así que una desviación mensual es real y no una factura adelantada.

## 2 · Dónde se imputa cada gasto

### Objeto de imputación

El destino obligatorio de cada apunte de gasto: un centro de coste o un proyecto. Sin él, el
gasto no se puede controlar porque no tiene responsable. En el proyecto, cada apunte va a un solo objeto y el cierre
comprueba que ningún gasto quede sin él. Las activaciones son la excepción, porque no son gasto.

### Centro de coste

Una parte de la organización que recibe gasto y tiene un responsable, sin ventas propias. La
central tiene tres: Operación, Mantenimiento y Estructura y servicios. El centro dice a quién se pide la explicación
de una desviación.

### Jerarquía de centros de coste

El árbol que ordena los centros de lo general a lo particular. En la central la raíz
es la propia central; debajo están dos nodos, Explotación y Estructura; de ellos cuelgan los tres centros. Los nodos
solo agrupan: los apuntes van siempre a los centros, que son las hojas del árbol.

### Centro de beneficio

Una parte de la empresa a la que se miden ingresos y gastos, como una tienda o una fábrica. La
central no tiene ninguno: no vende la energía, la reparte entre sus socios a coste. Por eso su presupuesto es de gasto
y su cifra resumen es el coste por MWh.

### Proyecto y elemento PEP

Un proyecto recoge el gasto de un trabajo con principio y fin. En SAP se divide en
elementos del plan de estructura del proyecto, los **elementos PEP**, que son sus partes. La recarga es la parada para
cambiar el combustible, cada 18 meses. Se lleva como un proyecto con dos elementos: el mantenimiento en parada y la
inspección y revisión. Las inversiones son también proyectos. Los proyectos tienen su propio árbol y no se mezclan con
el de los centros.

### Clase de coste

El código que dice en qué se gastó: personal, combustible, mantenimiento. El proyecto tiene 17. Trece son de gasto y
reciben los apuntes de los centros; cuatro son técnicas y no llevan centro. Cada una lleva el comportamiento de su
gasto, que decide cómo se compara con el presupuesto:

- variable: sigue a la producción, como el combustible consumido o la prestación a Enresa;
- escalonado: salta con cada recarga, como el mantenimiento en parada;
- fijo: no depende de producir, como el personal o el mantenimiento ordinario;
- de proyecto: se carga a un proyecto y después se liquida;
- de balance: la activación, que pasa un coste al inmovilizado.

### Clase de coste primaria y secundaria

Una primaria recoge gasto que viene de fuera: una factura, una nómina, un
impuesto. Una secundaria solo mueve importes dentro de la empresa, sin gasto nuevo. En el proyecto hace ese papel la clase de
liquidación: saca el coste de un proyecto hacia su destino sin que haya gasto nuevo.

## 3 · El cierre del mes

### Cierre del periodo

El trabajo de fin de mes que deja las cifras completas y comprobadas antes de compararlas con
el presupuesto. En el proyecto un mes se da por cerrado si pasa seis comprobaciones: el extracto cuadra con el fichero
de SAP; están los devengos del mes; ningún gasto va sin objeto; cada recarga terminada está liquidada; la revisión
anterior se ha dado de baja en su recarga; cada inversión terminada ha pasado a activo. Los 24 meses de 2024 y 2025 las
pasan. Cómo se hace el cierre de cada mes lo explica `docs/metodo/guia_del_cierre.md`.

### Devengo

El gasto de un mes que nace aunque todavía no se haya pagado ni facturado. Es lo que permite comparar un
mes con su presupuesto sin depender de cuándo llegan las facturas.

### Liquidación

Al terminar un proyecto, su coste sale de él hacia su destino y el proyecto queda a cero. La recarga
se liquida la mitad a gasto y la otra mitad a activo en curso. En el proyecto ninguno de los 168 pares de elemento y
mes queda con saldo a fin de mes.

### Activación y revisión activada

Activar es pasar un coste al inmovilizado, para amortizarlo en los años en que se
usa. La mitad de cada recarga es una **revisión** que se activa y se amortiza en los 18 meses hasta la recarga
siguiente, como piden el plan contable y la NIC 16.

### Amortización y baja

La amortización es la cuota del mes de cada activo. La baja es lo que queda por amortizar de
una revisión cuando llega la recarga siguiente y la sustituye.

### Amortización contable y fiscal

La contable reparte el coste del activo según su uso. La fiscal es la que admite
Hacienda, con sus propios límites. La diferencia entre las dos es un ajuste a la base del impuesto sobre sociedades:
cambia la base sobre la que se calcula el impuesto; el tipo sigue igual. En el proyecto la fiscal de
las revisiones se prorratea por los meses que están en servicio. Con ese prorrateo el ajuste sube 699.387,50 € frente
a la tabla fiscal que llega.

## 4 · El análisis

### Coste unitario

El gasto entre las unidades producidas. En la central es el coste por MWh: 61,36 € en 2024 y 65,43 €
en 2025. Se parte en cuatro componentes: combustible, tributos, operación y mantenimiento y amortización.

### El informe que compara el plan con el real

La tabla que pone juntos lo presupuestado, lo real y la diferencia, en euros y en
porcentaje, por centro y por partida. En el proyecto es la primera página del cuadro de mando, «El gasto».

### Bajar al detalle

Ir de una cifra agregada a su origen, paso a paso: de la desviación del año a la partida, de la
partida al mes y del mes a los apuntes. En el cuadro de mando, elegir una partida en el filtro baja las tarjetas y las
tablas a sus meses.

## 5 · Lo que este proyecto no usa

- Comprometido, disponible y control de disponibilidad. El comprometido es lo pedido a un proveedor
  que todavía no se ha recibido. Lo recibido sin factura ya es gasto real: contarlo como comprometido lo sumaría dos
  veces. El disponible es lo que queda del presupuesto del año después del real y del comprometido. El
  control de disponibilidad avisa o bloquea un pedido que no cabe. Los datos de la central no traen pedidos de compra,
  así que no hay comprometido que medir. El proyecto de control presupuestario del grupo industrial ficticio Coureval
  sí los trabaja (repositorio `control-presupuestario-gestion`).
- Previsión de cierre. El real acumulado más lo que se espera gastar hasta fin de año. Este proyecto presupuesta el
  año siguiente al cerrar diciembre y no calcula una previsión del año en curso. El repositorio
  `control-presupuestario-gestion` sí la calcula.
- Repartos y subrepartos entre centros. Pasan gasto de un centro de apoyo a los que lo usan. Los datos de la
  central imputan cada gasto directamente a su centro y no traen ciclos de reparto.
- Tarifas de actividad entre centros. Cobran a un centro las horas que le dedica otro. La central no las usa.
