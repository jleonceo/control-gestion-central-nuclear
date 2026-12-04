---
codigo: CN-07
titulo: "Dónde se imputa cada gasto de la central: centros de coste, órdenes y proyectos; y cómo trata la norma contable el coste de una recarga"
version: "1.2"
fecha: 2026-12-01
estado: aprobado por la persona responsable el 01/12/2026; aplicado a CN-06
clasificacion: uso interno
elabora: equipo de análisis de datos
revisa: control de gestión
aprueba: dirección económico-financiera
---

# Objetos de coste y tratamiento de la recarga

**En resumen.** El 01/12/2026 se marcó como alarma la definición de centros, órdenes y proyectos. El análisis con
la norma y la documentación de SAP da dos respuestas. La primera: la recarga no es un centro de coste ni una orden
interna; el sector la lleva como un proyecto al que se cuelgan las órdenes de trabajo. La segunda: la norma contable
activa las grandes reparaciones e inspecciones generales periódicas y las amortiza hasta la siguiente. EDF, en sus
cuentas de 2025, activa las revisiones mayores de sus centrales y da de baja lo que sustituyen sus visitas periódicas.
Qué parte de una recarga de 18 meses es inspección periódica no lo dice ninguna fuente: será un supuesto del caso. La primera
versión de CN-06 trataba la recarga entera como gasto del año: hubo que ajustarla.

## 1. Lo que dice la norma contable sobre una revisión periódica

**El Plan General de Contabilidad** (Real Decreto 1514/2007), norma de registro y valoración 3.ª, letra g), dice que
en el valor del inmovilizado «se tendrá en cuenta la incidencia de los costes relacionados con grandes reparaciones».
Ese importe «se amortizará de forma distinta a la del resto del elemento», hasta la gran reparación. «Cuando se realice
la gran reparación, su coste se reconocerá en el valor contable del inmovilizado como una sustitución». Se da de baja
lo que quede de la anterior.

**La Resolución del ICAC de 1 de marzo de 2013**, norma segunda, apartado 2.1.3.c), lo concreta para las inspecciones
generales periódicas. La inspección es un componente del activo. «Este componente se amortizará durante el periodo de
tiempo que transcurra hasta la fecha en que se realice la revisión.» Cuando se hace, su coste se reconoce como mayor
valor del inmovilizado y se amortiza hasta la siguiente.

**La NIC 16**, que aplican las propietarias en sus cuentas consolidadas, dice lo mismo en el párrafo 14 con el ejemplo
de una aeronave: el coste de una inspección general se reconoce en el importe en libros. El párrafo 12 deja como gasto
el mantenimiento diario, «reparaciones y conservación».

**Lo que hace una eléctrica nuclear: EDF.** Sus cuentas consolidadas de 2025, leídas el 01/12/2026 en su versión web,
dan tres hechos:

- **activa las revisiones mayores:** el inmovilizado en curso sube en 2.809 millones de euros por las «révisions
  majeures» del programa Grand Carénage, el de renovación de su parque nuclear;
- **da de baja lo que sustituyen:** el inmovilizado en servicio baja 1.952 millones en Francia por las revisiones
  mayores «et des visites périodiques». Solo se da de baja lo que antes se activó, así que esas visitas periódicas son
  componentes del activo;
- **el combustible es existencia:** se consume en proporción a la producción prevista al cargarlo en el reactor, como en
  Iberdrola.

**Lo que no se sabe.** EDF no dice si activa cada parada de recarga o solo las visitas periódicas más grandes. Ninguna
fuente leída dice qué parte de una recarga española se activa. Las cuentas de Iberdrola de 2025 dicen que amortiza por
separado los componentes con vidas útiles distintas (nota 3.e) y que el combustible se consume según su quemado (nota
3.g). No mencionan la recarga.

## 2. Qué es cada parte de una recarga

Con la norma del apartado 1 y lo que se hace en una recarga (CN-04), el coste de la parada tiene cuatro partes:

| Parte | Ejemplos de CN-04 | Tratamiento |
|---|---|---|
| Combustible nuevo | 60 elementos de 157 | existencias; se consume según su quemado (Iberdrola, nota 3.g); ya está en el caso como combustible consumido |
| Inspección y revisión periódica | inspección de la vasija, de su tapa y de un generador de vapor; revisión de turbinas | se activa como componente y se amortiza hasta la siguiente recarga, 18 meses |
| Mantenimiento ordinario hecho en la parada | el 90 % de las órdenes de Vandellòs II eran de mantenimiento; cuáles solo conservan no lo dice la fuente | gasto del año (NIC 16, párrafo 12); una sustitución de una parte significativa se activa (párrafo 13) |
| Modificaciones de diseño | 30 en Vandellòs II, 35 en Ascó II | inversión; se activa y se amortiza hasta el cierre de la central |

**Cómo se reparte el coste entre esas partes no está en las fuentes.** Tiene que ser un supuesto del caso, dicho como
tal. Tampoco se ha encontrado en fuentes de Estados Unidos, que se admiten para fijar parámetros: la búsqueda del
01/12/2026 no dio ningún reparto entre gasto y activo. Sí da un orden de magnitud del coste: una media de 24,4 millones
de dólares por recarga y unidad, con un rango de 7 a 44 millones, según un artículo sin fecha de Power Engineering. Es
coherente con los 24,7 M€ de Vandellòs II.

## 3. Dónde se imputa cada gasto en SAP

**Los tres objetos de coste** de la contabilidad de costes de SAP: cada apunte va a un solo objeto real, que es
un centro de coste, una orden o un elemento de proyecto (PEP).

**El trabajo de una parada se hace con órdenes de mantenimiento,** entre 9.000 y 11.000 por recarga (CN-04). Al
liquidarse, cada orden pasa su coste a un receptor. La ayuda de SAP lista entre los receptores el centro de coste, el
elemento PEP, el activo y el activo en curso. El mantenimiento rutinario suele ir al centro de coste del equipo.

**La parada entera se organiza como un proyecto.** La práctica del sector monta la parada como una estructura de
proyecto a la que se cuelgan las órdenes, con presupuesto, real y lo que falta por gastar en cada elemento (Plant
Services; Power Engineering). La forma exacta en que una central española lo configura en SAP no está en las fuentes.

## 4. La propuesta para el caso

| Prioridad | Objeto | Qué recoge | A dónde va su coste |
|---|---|---|---|
| 1 | Un proyecto por recarga, «Recarga 2024» y «Recarga 2025» | todo el coste de la parada salvo el combustible | según su elemento PEP, en las tres filas siguientes |
| 1a | PEP «inspección y revisión» | la parte de inspección periódica | activo en curso; se amortiza en los 18 meses hasta la siguiente recarga |
| 1b | PEP «mantenimiento en parada» | lo que solo conserva | centro de mantenimiento, gasto del año |
| 1c | PEP «modificaciones de diseño» | lo que mejora la central | activo en curso; se amortiza hasta el cierre de la central |
| 2 | Tres centros de coste: operación, mantenimiento y estructura | el gasto que se repite todos los años | gasto del año |
| 3 | Un proyecto de inversión al año | los 30 M€ de inversión recurrente | activo en curso; se amortiza hasta el cierre |

**Los centros cuelgan de un árbol, la jerarquía estándar.** En SAP todos los centros de coste de un área cuelgan de un
árbol que copia la estructura de mando. Los nodos agrupan y no reciben apuntes;
los apuntes van a las hojas. Para la central:

```
Central Nuclear Meridiana          (raíz)
├── Explotación                    (nodo)
│   ├── Operación                  (centro)
│   └── Mantenimiento              (centro)
└── Estructura                     (nodo)
    └── Estructura y servicios     (centro)
```

Los proyectos tienen su propio árbol: cada proyecto, con sus elementos PEP debajo. Los dos árboles no se mezclan: un
apunte va a una hoja de uno de ellos.

**Las órdenes de mantenimiento no se simulan una a una.** El extracto de SAP trae cada apunte con su centro o su
elemento PEP, en dos columnas, como un extracto de partidas individuales de SAP. Simular miles de órdenes no cambia ninguna
respuesta del caso.

**Lo que cambia en el resto de documentos al aprobarlo:**

- **CN-06:** la parada deja de ser un gasto entero del año en que se hace. La amortización gana una línea, la de la
  revisión, que se reparte en los 18 meses del ciclo. Los centros pasan de cuatro a tres. El cierre mensual suma dos
  comprobaciones: que cada proyecto se ha liquidado y que un proyecto terminado ha pasado a activo.
- **Un año con recarga frente a uno sin ella:** con la norma, en el año de la parada solo pesa el mantenimiento en
  parada más la amortización de la revisión, no los 25 M€ enteros de la parada.
- **Una parada que se alarga** se sigue controlando en euros en su proyecto. Cambia dónde acaba el coste, no la
  desviación.

## 5. La amortización contable y la fiscal

La central del caso es española, así que se aplican el Plan General de Contabilidad para la amortización contable y la
Ley 27/2014 del Impuesto sobre Sociedades para la fiscal. Son dos cifras distintas: la contable sigue la vida útil; la
fiscal dice cuánto de esa amortización se deduce en el impuesto.

### 5.1 La contable

| Elemento | Cómo se amortiza | Fuente |
|---|---|---|
| La instalación | en línea recta hasta la fecha de cierre; si cambia la fecha, la cuota cambia hacia delante | PGC, norma 2.ª, 2.1; Iberdrola, nota 3.e (vida útil de 44 a 47 años) |
| La revisión de cada recarga | aparte, en los 18 meses hasta la siguiente recarga; lo que quede se da de baja al hacer la nueva | PGC, norma 3.ª g); ICAC 2013, norma segunda, 2.1.3.c) |
| Las modificaciones de diseño y la inversión anual | desde que entran en servicio hasta la fecha de cierre | PGC, norma 2.ª, 2.1 |
| El combustible | no se amortiza: es existencia y se consume según el quemado | Iberdrola, nota 3.g |
| El desmantelamiento | no lo lleva la central: lo hace Enresa con la prestación; la central solo provisiona el tramo hasta que Enresa se hace cargo | CN-02, apartado 4 |

### 5.2 La fiscal

**La tabla.** El artículo 12.1.a) de la Ley 27/2014 fija para las «Centrales nucleares» un coeficiente lineal máximo
del 3 % y un periodo máximo de 60 años. Las filas vecinas del mismo bloque son las hidráulicas (2 % y 100 años), las de
carbón (4 % y 50), las renovables (7 % y 30) y las demás centrales (5 % y 40).

**Los dos techos**, los mismos de la guía de control de gestión de referencia (apartado 8):

- **cada año**, la deducción no pasa del 3 % del coste del elemento;
- **en total**, no se deduce lo que no se ha llevado a gasto en la contabilidad. El artículo 11.3.1.º dice que no son
  deducibles «los gastos que no se hayan imputado contablemente en la cuenta de pérdidas y ganancias».

**Lo que pasa en una central que cierra pronto.** La amortización contable de los últimos años es muy alta, porque lo
pendiente se reparte entre pocos años hasta el cierre. Si pasa del 3 % del coste, el exceso no se deduce ese año: es
un ajuste positivo en el impuesto que se recupera en años siguientes o al dar de baja la central. La revisión de cada
recarga, amortizada en 18 meses, va muy por encima del 3 % anual y daría el mismo ajuste.

**Otra vía de la misma ley.** El artículo 12.1 admite otros métodos: porcentaje constante, números dígitos, un plan
aceptado por la Administración o que el contribuyente justifique el importe (letra e). Una central con fecha de cierre
fijada por una orden ministerial podría justificar una amortización más rápida que la tabla. Si las propietarias lo
hacen no está en las fuentes. El caso usa la tabla y dice que la otra vía existe.

**Quién paga el impuesto.** La central la explota una agrupación de interés económico (CN-01). Según el artículo 43 de
la ley, la agrupación no paga el impuesto por la base que imputa a sus socios: cada socio la integra en su propio
impuesto. Este punto se ha leído en un resumen de la ley, no en su texto literal. Para el caso, la amortización fiscal
se calcula para la central entera y no se reparte entre socios.

### 5.3 Lo que falta para hacer las cuentas

El caso tiene lo pendiente de amortizar, pero no el coste original de cada elemento ni su fecha de puesta en marcha. El
3 % se aplica sobre el coste original. Hay que fijar los dos como supuestos al generar los datos, del orden de las
centrales españolas. Después se calculan con código las dos amortizaciones y su diferencia año a año.

## Límites

- La forma en que una central española reparte el coste de su recarga entre gasto y activo no está en las fuentes. El
  reparto del caso será un supuesto.
- La configuración de SAP de una central concreta no está en las fuentes. Lo que se propone sigue la ayuda de SAP y la
  práctica general de paradas, no la de una central nuclear española.
- Si las propietarias amortizan fiscalmente con la tabla o justifican otro importe no está en las fuentes.
- El régimen de la agrupación de interés económico (artículo 43 de la Ley 27/2014) se ha leído en un resumen. No se ha
  comprobado en el texto literal.
- Los textos de la norma se han leído en el BOE y en la web de la IFRS Foundation con citas cortas. Las fuentes del
  sector (Plant Services, Power Engineering) se han leído en el buscador, no abiertas.

## Lo que se aprobó

- La propuesta del apartado 4, con el árbol de centros.
- La amortización del apartado 5: contable por componentes y fiscal con la tabla.
- Que se corrija CN-06 como dice el apartado 4.

## Fuentes

- Real Decreto 1514/2007, Plan General de Contabilidad: norma 2.ª, apartado 2.1; norma 3.ª, letra g). BOE-A-2007-19884.
- Resolución del ICAC de 1 de marzo de 2013, norma segunda, apartados 2.1.3.c) y 3.8.1. BOE-A-2013-2557.
- NIC 16, párrafos 12 a 14 y 43 a 45, en la web de la IFRS Foundation, versión en español de 2025.
- Ley 27/2014 del Impuesto sobre Sociedades, texto consolidado del BOE actualizado el 21/11/2026: artículos 11.3 y 12.1;
  artículo 43, en resumen. BOE-A-2014-12328.
- Iberdrola, Información financiera anual 2025, notas 3.d, 3.e y 3.g.
- EDF, Comptes consolidés 2025, versión web (resultats-annuels-2025-comptes-consolides-au-format-esef.xhtml):
  inmovilizado en curso y en servicio, existencias de combustible.
- Power Engineering, «Focus: nuclear power plant outages», sin fecha: coste medio de una recarga en Estados Unidos.
- Ayuda de SAP: receptores de la liquidación de una orden (Settlement Receiver; Settling the Maintenance Order).
- Plant Services, «Is that a work breakdown structure in your CMMS?»; Power Engineering, «The four Ps of outage
  management».
- Documento CN-04 de este caso.

## Historial de cambios

| Versión | Fecha | Cambio |
|---|---|---|
| 1.0 | 01/12/2026 | primera versión, por la alarma sobre centros, órdenes y proyectos |
| 1.1 | 01/12/2026 | árbol de centros de coste; amortización contable por componentes y fiscal con la tabla de la Ley 27/2014; orden de magnitud de una recarga en Estados Unidos |
| 1.2 | 01/12/2026 | lo que hace EDF con sus revisiones y visitas periódicas; el resumen separa lo que dice la norma de lo que es supuesto del caso |
