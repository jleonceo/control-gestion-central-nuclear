---
titulo: Diccionario de las medidas de Power BI del caso, una por una, con su carpeta, su regla, su fórmula y la cifra de Python con la que cuadran
estado: generado por scripts/12_diccionario_medidas.py el 2026-12-05 desde el modelo; no se edita a mano
fecha_documento: 2026-12-05
dueno: persona responsable del proyecto (decide) · equipo de análisis de datos (mantiene el script)
---

# Diccionario de las medidas

Son 101 medidas, en la tabla `_Medidas` del modelo `powerbi/control_gestion_central_nuclear.pbip`, repartidas en 8 carpetas. 70 rehacen una cifra de `informes/indicadores.json`; 19 se comprueban además en el cuadro de mando.

Este documento lo escribe `scripts/12_diccionario_medidas.py` leyendo la definición del modelo, sin abrir Power BI. Si cambia una medida, se cambia en el modelo y se vuelve a ejecutar el script.

## Cómo están ordenadas

- P1 Cierre del mes: 4.
- P2 Proyectos y amortización: 7.
- P3 Desviaciones del último año: 10.
- P4 Recarga del último año: 11.
- P5 Coste por MWh: 18.
- P6 Presupuesto del año siguiente: 15.
- VALOR Cifra que mide valor: 6.
- 07 Cuadro de mando: 30.

Las medidas de las carpetas P1 a VALOR quitan los filtros de la página y dan siempre la cifra del caso entero, como Python. Las de «07 Cuadro de mando» respetan los filtros, porque el cuadro se mira por año, mes, centro y partida.

## Cómo se comprueban

La tabla `comprobaciones_indicadores` pone cada medida de las carpetas P1 a VALOR al lado de su cifra de Python, con una tolerancia que depende de la unidad: medio céntimo en los euros, cero en los recuentos y una millonésima en los cocientes y los MWh. La tabla `comprobaciones_cuadro` compara las medidas de las tarjetas con una medida ya cuadrada o con la misma cifra por otro camino. Las diferencias son las del modelo actualizado y leído el día que dice `informes/medidas_power_bi_valores.json`. La diferencia es la cruda: el valor de Power BI menos el de Python, sin tolerancia.

## Las medidas y su cuadre

| Medida | Carpeta | Cifra del JSON | Python | Diferencia |
|---|---|---|---:|---:|
| P1 Meses | P1 Cierre del mes | P1 meses | 24 | 0 |
| P1 Total del extracto € | P1 Cierre del mes | P1 total_extracto | 975.891.010,7 | 0 |
| P1 Apuntes del extracto | P1 Cierre del mes | P1 apuntes_extracto | 911 | 0 |
| P1 Meses cerrados | P1 Cierre del mes | P1 meses_cerrados | 24 | 0 |
| P2 Elementos por mes | P2 Proyectos y amortización | P2 elementos_mes | 168 | 0 |
| P2 Elementos y meses con saldo | P2 Proyectos y amortización | P2 elementos_mes_con_saldo | 0 | 0 |
| P2 Pares de activo y año | P2 Proyectos y amortización | P2 pares_activo_anio | 11 | 0 |
| P2 Pares con contable distinta | P2 Proyectos y amortización | P2 pares_contable_distinta | 0 | 0 |
| P2 Ajuste de la tabla € | P2 Proyectos y amortización | P2 ajuste_tabla | 30.662.455,539999995 | 0,0000000037 |
| P2 Ajuste con prorrateo € | P2 Proyectos y amortización | P2 ajuste_prorrateo | 31.361.843,039999995 | 0,0000000037 |
| P2 Subida del ajuste con prorrateo € | P2 Proyectos y amortización | P2 subida_ajuste_prorrateo | 699.387,5000000001 | 0 |
| P3 Combinaciones | P3 Desviaciones del último año | P3 combinaciones | 156 | 0 |
| P3 Real € | P3 Desviaciones del último año | P3 real | 457.343.219,49 | 0 |
| P3 Presupuesto € | P3 Desviaciones del último año | P3 presupuesto | 455.456.018,1 | 0 |
| P3 Pasan el umbral | P3 Desviaciones del último año | P3 pasan_umbral | 16 | 0 |
| P3 Pasan con la recarga | P3 Desviaciones del último año | P3 con_la_recarga | 3 | 0 |
| P3 Pasan al centro | P3 Desviaciones del último año | P3 al_centro | 13 | 0 |
| P3 Precio impuesto del 7 % € | P3 Desviaciones del último año | P3 precio_impuesto_7 | 297.383,09384000086 | 0,0000599984 |
| P3 Precio Enresa y ecotasa € | P3 Desviaciones del último año | P3 precio_enresa_ecotasa | -0,011599996476434171 | 0 |
| P3 Precio combustible € | P3 Desviaciones del último año | P3 precio_combustible | 0,0000000010477378964424133 | 0 |
| P3 Volumen € | P3 Desviaciones del último año | P3 volumen | -3.682.684,1522400086 | -0,0000599986 |
| P4 Coste real del proyecto € | P4 Recarga del último año | P4 coste_real_proyecto | 23.730.000 | 0 |
| P4 Presupuesto del proyecto € | P4 Recarga del último año | P4 presupuesto_proyecto | 19.250.000 | 0 |
| P4 Días reales | P4 Recarga del último año | P4 dias_reales | 42 | 0 |
| P4 Días presupuestados | P4 Recarga del último año | P4 dias_presupuestados | 35 | 0 |
| P4 Coste por día presupuestado € | P4 Recarga del último año | P4 coste_dia_presupuestado | 550.000 | 0 |
| P4 Coste por día real € | P4 Recarga del último año | P4 coste_dia_real | 565.000 | 0 |
| P4 Eficiencia € | P4 Recarga del último año | P4 eficiencia | 3.850.000 | 0 |
| P4 Coste por día € | P4 Recarga del último año | P4 coste_por_dia | 630.000 | 0 |
| P4 Desviación de la recarga € | P4 Recarga del último año | P4 desviacion_recarga | 4.480.000 | 0 |
| P4 Energía no producida MWh | P4 Recarga del último año | P4 energia_no_producida_mwh | 151.200 | 0 |
| P4 Valor de la energía no producida € | P4 Recarga del último año | P4 valor_energia_no_producida | 8.130.024,000000001 | 0 |
| P5 Coste por MWh del primer año | P5 Coste por MWh | P5 coste_mwh_2024 | 61,35715795109042 | 0 |
| P5 Amortización por MWh del primer año | P5 Coste por MWh | P5 amortizacion_mwh_2024 | 13,13811764693963 | 0 |
| P5 Combustible por MWh del primer año | P5 Coste por MWh | P5 combustible_mwh_2024 | 6,1 | 0 |
| P5 Operación y mantenimiento por MWh del primer año | P5 Coste por MWh | P5 operacion_mantenimiento_mwh_2024 | 16,66983329432752 | 0 |
| P5 Tributos por MWh del primer año | P5 Coste por MWh | P5 tributos_mwh_2024 | 25,449207009823276 | 0 |
| P5 Enresa por MWh del primer año | P5 Coste por MWh | P5 enresa_mwh_2024 | 9,219147367512784 | 0 |
| P5 Coste por MWh del último año | P5 Coste por MWh | P5 coste_mwh_2025 | 65,42967475239791 | 0 |
| P5 Amortización por MWh del último año | P5 Coste por MWh | P5 amortizacion_mwh_2025 | 14,267763981570978 | 0 |
| P5 Combustible por MWh del último año | P5 Coste por MWh | P5 combustible_mwh_2025 | 6,1 | 0 |
| P5 Operación y mantenimiento por MWh del último año | P5 Coste por MWh | P5 operacion_mantenimiento_mwh_2025 | 17,8328176651725 | 0 |
| P5 Tributos por MWh del último año | P5 Coste por MWh | P5 tributos_mwh_2025 | 27,229093105654435 | 0 |
| P5 Enresa por MWh del último año | P5 Coste por MWh | P5 enresa_mwh_2025 | 10,256399998340449 | 0 |
| P5 Subida del coste por MWh | P5 Coste por MWh | P5 subida_coste_mwh | 4,0725168013074935 | 0 |
| P5 Subida, parte de Enresa | P5 Coste por MWh | P5 subida_parte_enresa | 1,0372526308276644 | 0 |
| P5 Subida, el resto | P5 Coste por MWh | P5 subida_parte_resto | 3,035264170479829 | 0 |
| P5 Meses con coste por MWh | P5 Coste por MWh | P5 meses_con_coste | 23 | 0 |
| P5 Subida por producir distinto | P5 Coste por MWh | P5 subida_por_producir | 1,0251772211966852 | 0 |
| P5 Subida por gastar distinto | P5 Coste por MWh | P5 subida_por_gastar | 3,047339580110805 | 0 |
| P6 Factor de carga | P6 Presupuesto del año siguiente | P6 factor_carga | 0,9022322580645161 | 0 |
| P6 MWh del año | P6 Presupuesto del año siguiente | P6 mwh_2026 | 7.903.554,580645161 | -0,0000000009 |
| P6 MWh de la plantilla | P6 Presupuesto del año siguiente | P6 mwh_plantilla | 7.884.000 | 0 |
| P6 Total base € | P6 Presupuesto del año siguiente | P6 total_base | 480.226.508,43668646 | -0,0000002384 |
| P6 Plantilla base € | P6 Presupuesto del año siguiente | P6 plantilla_base | 476.860.296,70000005 | -0,0000002384 |
| P6 Diferencia base € | P6 Presupuesto del año siguiente | P6 diferencia_base | 3.366.211,7366864085 | 0 |
| P6 Total prórroga € | P6 Presupuesto del año siguiente | P6 total_prorroga | 424.670.952,88113093 | -0,0000001788 |
| P6 Plantilla prórroga € | P6 Presupuesto del año siguiente | P6 plantilla_prorroga | 421.304.741,14 | -0,0000002384 |
| P6 Diferencia prórroga € | P6 Presupuesto del año siguiente | P6 diferencia_prorroga | 3.366.211,741130948 | 0,0000000596 |
| P6 Total prórroga sin impuesto € | P6 Presupuesto del año siguiente | P6 total_prorroga_sin_ivpee | 393.530.804,9197993 | -0,000000298 |
| P6 Plantilla prórroga sin impuesto € | P6 Presupuesto del año siguiente | P6 plantilla_prorroga_sin_ivpee | 390.241.638,5799999 | -0,0000001788 |
| P6 Diferencia prórroga sin impuesto € | P6 Presupuesto del año siguiente | P6 diferencia_prorroga_sin_ivpee | 3.289.166,339799404 | -0,0000001192 |
| P6 Mantenimiento ordinario base € | P6 Presupuesto del año siguiente | P6 mantenimiento_ordinario_base | 38.760.327,4812 | 0 |
| P6 Mantenimiento ordinario plantilla € | P6 Presupuesto del año siguiente | P6 mantenimiento_ordinario_plantilla | 35.700.000 | 0 |
| P6 Celdas que no cuadran con Python | P6 Presupuesto del año siguiente | — | — | — |
| VALOR Volumen sin signo € | VALOR Cifra que mide valor | VALOR volumen | 5.200.070,154959992 | 0,0000200029 |
| VALOR Depende de la gestión € | VALOR Cifra que mide valor | VALOR depende | 5.082.375,960000001 | -0,0000000009 |
| VALOR Total sin signo € | VALOR Cifra que mide valor | VALOR total_sin_signo | 11.049.134,801519994 | -0,0000799987 |
| VALOR Porcentaje que depende de la gestión | VALOR Cifra que mide valor | VALOR pct_gestion | 45,997954150227535 | 0,0000000003 |
| VALOR Volumen de los días de más € | VALOR Cifra que mide valor | VALOR volumen_dias_de_mas | 4.069.472,4 | -0,0000000005 |
| VALOR Rango sin los fijos bajo el umbral | VALOR Cifra que mide valor | VALOR pct_gestion_rango | 39,21736819355508 | 0,0000000003 |
| Gasto real € | 07 Cuadro de mando | — | — | — |
| Presupuesto € | 07 Cuadro de mando | — | — | — |
| Gasto real con presupuesto € | 07 Cuadro de mando | — | — | — |
| Desviación € | 07 Cuadro de mando | — | — | — |
| Ejecución del presupuesto | 07 Cuadro de mando | — | — | — |
| Color de la desviación | 07 Cuadro de mando | — | — | — |
| Flexible € | 07 Cuadro de mando | — | — | — |
| Desviación frente al flexible € | 07 Cuadro de mando | — | — | — |
| Combinaciones revisadas | 07 Cuadro de mando | — | — | — |
| Sobre el umbral | 07 Cuadro de mando | — | — | — |
| Sobre el umbral, a sus responsables | 07 Cuadro de mando | — | — | — |
| Real sobre el umbral € | 07 Cuadro de mando | — | — | — |
| Flexible sobre el umbral € | 07 Cuadro de mando | — | — | — |
| Desviación sobre el umbral € | 07 Cuadro de mando | — | — | — |
| A quién se pide | 07 Cuadro de mando | — | — | — |
| Color del umbral | 07 Cuadro de mando | — | — | — |
| MWh producidos | 07 Cuadro de mando | — | — | — |
| MWh presupuestados | 07 Cuadro de mando | — | — | — |
| Días de parada | 07 Cuadro de mando | — | — | — |
| Factor de carga | 07 Cuadro de mando | — | — | — |
| Coste por MWh € | 07 Cuadro de mando | — | — | — |
| Coste de la recarga € | 07 Cuadro de mando | — | — | — |
| Presupuesto de la recarga € | 07 Cuadro de mando | — | — | — |
| Desviación de la recarga € | 07 Cuadro de mando | — | — | — |
| Coste por MWh acumulado del año € | 07 Cuadro de mando | — | — | — |
| Días de parada de la recarga | 07 Cuadro de mando | — | — | — |
| Color de la desviación de la recarga | 07 Cuadro de mando | — | — | — |
| Color de la desviación frente al flexible | 07 Cuadro de mando | — | — | — |
| Puente del presupuesto al real € | 07 Cuadro de mando | — | — | — |
| Color del paso del puente | 07 Cuadro de mando | — | — | — |

## Las fichas

## P1 Cierre del mes

### `P1 Meses`

- Carpeta: P1 Cierre del mes.
- Qué calcula: Meses cerrados del Calendario (R8).
- Regla: R8.
- Cuadre: la cifra P1 meses de Python, 24; su fila en `comprobaciones_indicadores`.
- Formato: `0`.
- Fórmula:

```
COUNTROWS(CALCULATETABLE(VALUES(Calendario[primer_dia_mes]), Calendario[mes_cerrado] = TRUE(), REMOVEFILTERS())) + 0
```

### `P1 Total del extracto €`

- Carpeta: P1 Cierre del mes.
- Qué calcula: Suma de todos los apuntes del extracto de SAP.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P1 total_extracto de Python, 975.891.010,7; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
CALCULATE(SUM(hechos_extracto[importe]), REMOVEFILTERS())
```

### `P1 Apuntes del extracto`

- Carpeta: P1 Cierre del mes.
- Qué calcula: Apuntes del extracto de SAP.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P1 apuntes_extracto de Python, 911; su fila en `comprobaciones_indicadores`.
- Formato: `0`.
- Fórmula:

```
CALCULATE(COUNTROWS(hechos_extracto), REMOVEFILTERS()) + 0
```

### `P1 Meses cerrados`

- Carpeta: P1 Cierre del mes.
- Qué calcula: Meses que pasan las seis comprobaciones del cierre de R8: fichero de SAP, devengos, gasto con un objeto, recargas e inversiones liquidadas por su porcentaje y baja de la revisión anterior el mes en que empieza la recarga.
- Regla: R8.
- Cuadre: la cifra P1 meses_cerrados de Python, 24; su fila en `comprobaciones_indicadores`.
- Formato: `0`.
- Fórmula:

```
VAR Ext = ADDCOLUMNS(CALCULATETABLE(hechos_extracto, REMOVEFILTERS()), "@m", EOMONTH(hechos_extracto[fecha_contabilizacion], -1) + 1)
VAR Oper = ADDCOLUMNS(CALCULATETABLE(hechos_operacion, REMOVEFILTERS()), "@m", EOMONTH(hechos_operacion[mes], -1) + 1)
VAR Elem = CALCULATETABLE(dim_elemento_pep, REMOVEFILTERS())
VAR Centros = CALCULATETABLE(VALUES(dim_centro_coste[centro_coste]), REMOVEFILTERS())
VAR Variables = CALCULATETABLE(VALUES(dim_clase_coste[clase_coste]), dim_clase_coste[grupo] = "variable", REMOVEFILTERS())
VAR Revisiones = CALCULATETABLE(dim_activo, dim_activo[clase] = "revision", REMOVEFILTERS())
VAR Meses = CALCULATETABLE(VALUES(Calendario[primer_dia_mes]), Calendario[mes_cerrado] = TRUE(), REMOVEFILTERS())
VAR PorMes =
    ADDCOLUMNS(Meses, "@cerrado",
        VAR M = Calendario[primer_dia_mes]
        VAR Fin = EOMONTH(M, 0)
        VAR E = FILTER(Ext, [@m] = M)
        // 1: el mes tiene su fichero de SAP y todos los apuntes del mes vienen de él
        VAR Fichero = "extracto_" & FORMAT(M, "yyyyMM") & ".csv"
        VAR NFichero = COUNTROWS(FILTER(Ext, hechos_extracto[fichero] = Fichero)) + 0
        VAR C1 = NFichero > 0 && COUNTROWS(E) = NFichero
        // 2: los devengos del mes; las variables solo si hubo MWh; ninguna si no los hubo
        VAR Mwh = SUMX(FILTER(Oper, [@m] = M), hechos_operacion[mwh_brutos])
        VAR ClasesMes = DISTINCT(SELECTCOLUMNS(FILTER(E, NOT ISBLANK(hechos_extracto[centro_coste])), "c", hechos_extracto[clase_coste]))
        VAR Exigidas = UNION({"CL05", "CL06", "CL12"}, FILTER(Variables, Mwh > 0))
        VAR Faltan = COUNTROWS(EXCEPT(Exigidas, ClasesMes)) + 0
        VAR Sobran = COUNTROWS(INTERSECT(FILTER(Variables, Mwh = 0), ClasesMes)) + 0
        VAR C2 = Faltan = 0 && Sobran = 0
        // 3: ningún apunte de gasto sin objeto (las activaciones no llevan) ni con dos objetos
        VAR SinObjeto = COUNTROWS(FILTER(E, ISBLANK(hechos_extracto[centro_coste]) && ISBLANK(hechos_extracto[elemento_pep]) && hechos_extracto[clase_coste] <> "CL30")) + 0
        VAR DosObjetos = COUNTROWS(FILTER(E, NOT ISBLANK(hechos_extracto[centro_coste]) && NOT ISBLANK(hechos_extracto[elemento_pep]))) + 0
        VAR C3 = SinObjeto = 0 && DosObjetos = 0
        // 4 y 6: cada proyecto terminado a fin de mes deja saldo cero, lo liquidado llega entero a su receptor y por su porcentaje
        VAR Hasta = FILTER(Ext, [@m] <= M)
        VAR Malos =
            COUNTROWS(
                FILTER(Elem,
                    VAR P = dim_elemento_pep[proyecto]
                    VAR Terminado = MAXX(FILTER(Elem, dim_elemento_pep[proyecto] = P), dim_elemento_pep[fecha_fin]) <= Fin
                    VAR ElemsP = SELECTCOLUMNS(FILTER(Elem, dim_elemento_pep[proyecto] = P), "e", dim_elemento_pep[elemento_pep])
                    VAR Total = - SUMX(FILTER(Hasta, hechos_extracto[elemento_pep] IN ElemsP && hechos_extracto[clase_coste] = "CL20"), hechos_extracto[importe])
                    VAR El = dim_elemento_pep[elemento_pep]
                    VAR Suyo = FILTER(Hasta, hechos_extracto[elemento_pep] = El)
                    VAR Saldo = ROUND(SUMX(Suyo, hechos_extracto[importe]) + 0, 2)
                    VAR Liq = FILTER(Suyo, hechos_extracto[clase_coste] = "CL20")
                    VAR Liquidado = - SUMX(Liq, hechos_extracto[importe]) + 0
                    VAR Docs = SELECTCOLUMNS(Liq, "d", hechos_extracto[documento])
                    VAR Receptor = dim_elemento_pep[receptor]
                    VAR Recibido =
                        IF(Receptor IN Centros,
                            SUMX(FILTER(Hasta, hechos_extracto[elemento_pep_liquidado] = El && hechos_extracto[centro_coste] = Receptor), hechos_extracto[importe]),
                            SUMX(FILTER(Hasta, hechos_extracto[clase_coste] = "CL30" && hechos_extracto[documento] IN Docs), hechos_extracto[importe])) + 0
                    RETURN
                        dim_elemento_pep[tipo_proyecto] IN {"recarga", "inversion"} && Terminado
                            && (Saldo <> 0 || ROUND(Recibido, 2) <> ROUND(Liquidado, 2) || ABS(Liquidado * 100 - Total * dim_elemento_pep[porcentaje]) > 1)
                )
            ) + 0
        VAR C46 = Malos = 0
        // 5: el mes en que empieza la recarga, la revisión anterior tiene su baja y no se amortiza después
        VAR DiasMes = SUMX(FILTER(Oper, [@m] = M), hechos_operacion[dias_parada])
        VAR MesPrevio = MAXX(FILTER(Oper, [@m] < M), [@m])
        VAR DiasPrevio = SUMX(FILTER(Oper, [@m] = MesPrevio), hechos_operacion[dias_parada])
        VAR Empieza = DiasMes > 0 && (ISBLANK(MesPrevio) || DiasPrevio = 0)
        VAR Previas = FILTER(Revisiones, dim_activo[fecha_alta] < M)
        VAR AltaAnterior = MAXX(Previas, dim_activo[fecha_alta])
        VAR Anterior = MAXX(FILTER(Previas, dim_activo[fecha_alta] = AltaAnterior), dim_activo[activo])
        VAR Baja = NOT ISEMPTY(FILTER(E, hechos_extracto[clase_coste] = "CL14" && hechos_extracto[activo] = Anterior))
        VAR Despues = NOT ISEMPTY(FILTER(Ext, [@m] > M && hechos_extracto[activo] = Anterior && hechos_extracto[clase_coste] IN {"CL13", "CL14"}))
        VAR C5 = IF(Empieza, NOT ISEMPTY(Previas) && Baja && NOT Despues, TRUE())
        RETURN C1 && C2 && C3 && C46 && C5
    )
RETURN COUNTROWS(FILTER(PorMes, [@cerrado])) + 0
```

## P2 Proyectos y amortización

### `P2 Elementos por mes`

- Carpeta: P2 Proyectos y amortización.
- Qué calcula: Elementos de proyecto por meses cerrados.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P2 elementos_mes de Python, 168; su fila en `comprobaciones_indicadores`.
- Formato: `0`.
- Fórmula:

```
CALCULATE(COUNTROWS(dim_elemento_pep), REMOVEFILTERS()) * [P1 Meses]
```

### `P2 Elementos y meses con saldo`

- Carpeta: P2 Proyectos y amortización.
- Qué calcula: Combinaciones de elemento y mes cerrado cuyo saldo acumulado a fin de mes no es cero, sumando solo los apuntes de meses cerrados (R8).
- Regla: R8.
- Cuadre: la cifra P2 elementos_mes_con_saldo de Python, 0; su fila en `comprobaciones_indicadores`.
- Formato: `0`.
- Fórmula:

```
VAR Meses = CALCULATETABLE(VALUES(Calendario[primer_dia_mes]), Calendario[mes_cerrado] = TRUE(), REMOVEFILTERS())
VAR Ext = FILTER(ADDCOLUMNS(CALCULATETABLE(hechos_extracto, REMOVEFILTERS()), "@m", EOMONTH(hechos_extracto[fecha_contabilizacion], -1) + 1), NOT ISBLANK(hechos_extracto[elemento_pep]) && [@m] IN Meses)
VAR Pares = CROSSJOIN(CALCULATETABLE(VALUES(dim_elemento_pep[elemento_pep]), REMOVEFILTERS()), Meses)
RETURN COUNTROWS(FILTER(Pares, VAR e = dim_elemento_pep[elemento_pep] VAR m = Calendario[primer_dia_mes] RETURN ROUND(SUMX(FILTER(Ext, hechos_extracto[elemento_pep] = e && [@m] <= m), hechos_extracto[importe]) + 0, 2) <> 0)) + 0
```

### `P2 Pares de activo y año`

- Carpeta: P2 Proyectos y amortización.
- Qué calcula: Filas de la tabla fiscal, una por activo y año.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P2 pares_activo_anio de Python, 11; su fila en `comprobaciones_indicadores`.
- Formato: `0`.
- Fórmula:

```
CALCULATE(COUNTROWS(hechos_amortizacion_fiscal), REMOVEFILTERS()) + 0
```

### `P2 Pares con contable distinta`

- Carpeta: P2 Proyectos y amortización.
- Qué calcula: Pares de activo y año cuya amortización del extracto (CL12 y CL13) difiere medio céntimo o más de la contable de la tabla fiscal.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P2 pares_contable_distinta de Python, 0; su fila en `comprobaciones_indicadores`.
- Formato: `0`.
- Fórmula:

```
COUNTROWS(FILTER(CALCULATETABLE(ajuste_fiscal_prorrateo, REMOVEFILTERS()), ABS(ajuste_fiscal_prorrateo[contable_extracto] - ajuste_fiscal_prorrateo[contable_tabla]) >= 0.005)) + 0
```

### `P2 Ajuste de la tabla €`

- Carpeta: P2 Proyectos y amortización.
- Qué calcula: Suma del ajuste de la tabla fiscal que llega.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P2 ajuste_tabla de Python, 30.662.455,539999995; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
CONVERT(CALCULATE(SUM(hechos_amortizacion_fiscal[ajuste]), REMOVEFILTERS()), DOUBLE)
```

### `P2 Ajuste con prorrateo €`

- Carpeta: P2 Proyectos y amortización.
- Qué calcula: Contable del extracto menos la fiscal con el 3 % prorrateado por los meses en servicio hasta la baja (R9). En blanco si un activo no tiene holgura: entonces el techo acumulado podría mandar y esta fórmula no vale.
- Regla: R9.
- Cuadre: la cifra P2 ajuste_prorrateo de Python, 31.361.843,039999995; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
VAR T = CALCULATETABLE(ajuste_fiscal_prorrateo, REMOVEFILTERS())
RETURN IF(ISEMPTY(FILTER(T, ajuste_fiscal_prorrateo[sin_holgura])), SUMX(T, ajuste_fiscal_prorrateo[ajuste_prorrateo]))
```

### `P2 Subida del ajuste con prorrateo €`

- Carpeta: P2 Proyectos y amortización.
- Qué calcula: Ajuste con prorrateo menos el de la tabla, par a par. En blanco si un activo no tiene holgura.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P2 subida_ajuste_prorrateo de Python, 699.387,5000000001; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
VAR T = CALCULATETABLE(ajuste_fiscal_prorrateo, REMOVEFILTERS())
RETURN IF(ISEMPTY(FILTER(T, ajuste_fiscal_prorrateo[sin_holgura])), SUMX(T, ajuste_fiscal_prorrateo[subida]))
```

## P3 Desviaciones del último año

### `P3 Combinaciones`

- Carpeta: P3 Desviaciones del último año.
- Qué calcula: Clase, centro y mes cerrado de 2025 con presupuesto base.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P3 combinaciones de Python, 156; su fila en `comprobaciones_indicadores`.
- Formato: `0`.
- Fórmula:

```
CALCULATE(COUNTROWS(desviaciones_ultimo_anio), REMOVEFILTERS()) + 0
```

### `P3 Real €`

- Carpeta: P3 Desviaciones del último año.
- Qué calcula: Real de 2025 de los apuntes a centros, en las combinaciones con presupuesto.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P3 real de Python, 457.343.219,49; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
CALCULATE(SUM(desviaciones_ultimo_anio[real]), REMOVEFILTERS())
```

### `P3 Presupuesto €`

- Carpeta: P3 Desviaciones del último año.
- Qué calcula: Presupuesto base de 2025 de los meses cerrados.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P3 presupuesto de Python, 455.456.018,1; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
CALCULATE(SUM(desviaciones_ultimo_anio[presupuesto]), REMOVEFILTERS())
```

### `P3 Pasan el umbral`

- Carpeta: P3 Desviaciones del último año.
- Qué calcula: Combinaciones cuya desviación frente al flexible pasa a la vez el 5 % y los 100.000 €, sin signo (R1).
- Regla: R1.
- Cuadre: la cifra P3 pasan_umbral de Python, 16; su fila en `comprobaciones_indicadores`.
- Formato: `0`.
- Fórmula:

```
CALCULATE(COUNTROWS(desviaciones_ultimo_anio), desviaciones_ultimo_anio[pasa_umbral] = TRUE(), REMOVEFILTERS()) + 0
```

### `P3 Pasan con la recarga`

- Carpeta: P3 Desviaciones del último año.
- Qué calcula: De las que pasan el umbral, las que van con la recarga (R6).
- Regla: R6.
- Cuadre: la cifra P3 con_la_recarga de Python, 3; su fila en `comprobaciones_indicadores`.
- Formato: `0`.
- Fórmula:

```
CALCULATE(COUNTROWS(desviaciones_ultimo_anio), desviaciones_ultimo_anio[pasa_umbral] = TRUE(), desviaciones_ultimo_anio[con_la_recarga] = TRUE(), REMOVEFILTERS()) + 0
```

### `P3 Pasan al centro`

- Carpeta: P3 Desviaciones del último año.
- Qué calcula: De las que pasan el umbral, las que se piden al responsable del centro (R11).
- Regla: R11.
- Cuadre: la cifra P3 al_centro de Python, 13; su fila en `comprobaciones_indicadores`.
- Formato: `0`.
- Fórmula:

```
CALCULATE(COUNTROWS(desviaciones_ultimo_anio), desviaciones_ultimo_anio[pasa_umbral] = TRUE(), desviaciones_ultimo_anio[con_la_recarga] = FALSE(), REMOVEFILTERS()) + 0
```

### `P3 Precio impuesto del 7 % €`

- Carpeta: P3 Desviaciones del último año.
- Qué calcula: Desviación de precio del impuesto del 7 % (CL03), con signo.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P3 precio_impuesto_7 de Python, 297.383,09384000086; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
CALCULATE(SUM(desviaciones_ultimo_anio[precio]), desviaciones_ultimo_anio[clase_coste] = "CL03", REMOVEFILTERS())
```

### `P3 Precio Enresa y ecotasa €`

- Carpeta: P3 Desviaciones del último año.
- Qué calcula: Desviación de precio de Enresa y la ecotasa (CL01 y CL02), con signo.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P3 precio_enresa_ecotasa de Python, -0,011599996476434171; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
CALCULATE(SUM(desviaciones_ultimo_anio[precio]), desviaciones_ultimo_anio[clase_coste] IN {"CL01", "CL02"}, REMOVEFILTERS())
```

### `P3 Precio combustible €`

- Carpeta: P3 Desviaciones del último año.
- Qué calcula: Desviación de precio del combustible (CL04), con signo.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P3 precio_combustible de Python, 0,0000000010477378964424133; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
CALCULATE(SUM(desviaciones_ultimo_anio[precio]), desviaciones_ultimo_anio[clase_coste] = "CL04", REMOVEFILTERS())
```

### `P3 Volumen €`

- Carpeta: P3 Desviaciones del último año.
- Qué calcula: Desviación de volumen de las clases variables, con signo (R4).
- Regla: R4.
- Cuadre: la cifra P3 volumen de Python, -3.682.684,1522400086; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
CALCULATE(SUM(desviaciones_ultimo_anio[volumen]), REMOVEFILTERS())
```

## P4 Recarga del último año

### `P4 Coste real del proyecto €`

- Carpeta: P4 Recarga del último año.
- Qué calcula: Cargos CL10 de los elementos del proyecto de la recarga que termina en el último año cerrado.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P4 coste_real_proyecto de Python, 23.730.000; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
VAR Anio = YEAR(CALCULATE(MAX(Calendario[primer_dia_mes]), Calendario[mes_cerrado] = TRUE(), REMOVEFILTERS()))
VAR Elem = CALCULATETABLE(dim_elemento_pep, REMOVEFILTERS())
VAR Proyecto = MAXX(FILTER(Elem, dim_elemento_pep[tipo_proyecto] = "recarga" && YEAR(dim_elemento_pep[fecha_fin]) = Anio), dim_elemento_pep[proyecto])
VAR Elementos = SELECTCOLUMNS(FILTER(Elem, dim_elemento_pep[proyecto] = Proyecto), "e", dim_elemento_pep[elemento_pep])
RETURN CALCULATE(SUM(hechos_extracto[importe]), hechos_extracto[clase_coste] = "CL10", TREATAS(Elementos, hechos_extracto[elemento_pep]), REMOVEFILTERS())
```

### `P4 Presupuesto del proyecto €`

- Carpeta: P4 Recarga del último año.
- Qué calcula: Presupuesto de vida del proyecto de la recarga del año, del maestro de elementos.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P4 presupuesto_proyecto de Python, 19.250.000; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
VAR Anio = YEAR(CALCULATE(MAX(Calendario[primer_dia_mes]), Calendario[mes_cerrado] = TRUE(), REMOVEFILTERS()))
VAR Elem = CALCULATETABLE(dim_elemento_pep, REMOVEFILTERS())
VAR Proyecto = MAXX(FILTER(Elem, dim_elemento_pep[tipo_proyecto] = "recarga" && YEAR(dim_elemento_pep[fecha_fin]) = Anio), dim_elemento_pep[proyecto])
VAR Vidas = DISTINCT(SELECTCOLUMNS(FILTER(Elem, dim_elemento_pep[proyecto] = Proyecto), "v", dim_elemento_pep[presupuesto_vida_proyecto]))
RETURN IF(COUNTROWS(Vidas) = 1, MAXX(Vidas, [v]) * 1.0)
```

### `P4 Días reales`

- Carpeta: P4 Recarga del último año.
- Qué calcula: Días de parada de la operación en el último año cerrado.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P4 dias_reales de Python, 42; su fila en `comprobaciones_indicadores`.
- Formato: `0`.
- Fórmula:

```
VAR Anio = YEAR(CALCULATE(MAX(Calendario[primer_dia_mes]), Calendario[mes_cerrado] = TRUE(), REMOVEFILTERS()))
RETURN SUMX(FILTER(CALCULATETABLE(hechos_operacion, REMOVEFILTERS()), YEAR(hechos_operacion[mes]) = Anio), hechos_operacion[dias_parada]) + 0
```

### `P4 Días presupuestados`

- Carpeta: P4 Recarga del último año.
- Qué calcula: Días de la parada presupuestada de R3 del último año cerrado, de su primer a su último día ambos incluidos, de data/parametros/paradas_presupuestadas.csv.
- Regla: R3.
- Cuadre: la cifra P4 dias_presupuestados de Python, 35; su fila en `comprobaciones_indicadores`.
- Formato: `0`.
- Fórmula:

```
VAR Anio = YEAR(CALCULATE(MAX(Calendario[primer_dia_mes]), Calendario[mes_cerrado] = TRUE(), REMOVEFILTERS()))
VAR ParPar = CALCULATETABLE(parametros_paradas, REMOVEFILTERS())
	VAR ParadaIni0 = MAXX(FILTER(ParPar, parametros_paradas[anio] = Anio), parametros_paradas[primer_dia])
	VAR ParadaFin0 = MAXX(FILTER(ParPar, parametros_paradas[anio] = Anio), parametros_paradas[ultimo_dia])
	VAR ParadaIni = ParadaIni0
	VAR ParadaFin = ParadaFin0
RETURN INT(ParadaFin - ParadaIni) + 1
```

### `P4 Coste por día presupuestado €`

- Carpeta: P4 Recarga del último año.
- Qué calcula: Presupuesto del proyecto entre los días presupuestados (R6).
- Regla: R6.
- Cuadre: la cifra P4 coste_dia_presupuestado de Python, 550.000; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
DIVIDE(CONVERT([P4 Presupuesto del proyecto €], DOUBLE), [P4 Días presupuestados])
```

### `P4 Coste por día real €`

- Carpeta: P4 Recarga del último año.
- Qué calcula: Coste real del proyecto entre los días reales (R6).
- Regla: R6.
- Cuadre: la cifra P4 coste_dia_real de Python, 565.000; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
DIVIDE(CONVERT([P4 Coste real del proyecto €], DOUBLE), [P4 Días reales])
```

### `P4 Eficiencia €`

- Carpeta: P4 Recarga del último año.
- Qué calcula: Días de más por el coste por día presupuestado (R6).
- Regla: R6.
- Cuadre: la cifra P4 eficiencia de Python, 3.850.000; su fila en `comprobaciones_indicadores`.
- Formato: `#,0`.
- Fórmula:

```
([P4 Días reales] - [P4 Días presupuestados]) * [P4 Coste por día presupuestado €]
```

### `P4 Coste por día €`

- Carpeta: P4 Recarga del último año.
- Qué calcula: Diferencia de coste por día por los días reales (R6).
- Regla: R6.
- Cuadre: la cifra P4 coste_por_dia de Python, 630.000; su fila en `comprobaciones_indicadores`.
- Formato: `#,0`.
- Fórmula:

```
([P4 Coste por día real €] - [P4 Coste por día presupuestado €]) * [P4 Días reales]
```

### `P4 Desviación de la recarga €`

- Carpeta: P4 Recarga del último año.
- Qué calcula: Eficiencia más coste por día (R6).
- Regla: R6.
- Cuadre: la cifra P4 desviacion_recarga de Python, 4.480.000; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
[P4 Eficiencia €] + [P4 Coste por día €]
```

### `P4 Energía no producida MWh`

- Carpeta: P4 Recarga del último año.
- Qué calcula: Días de más de cada mes del último año cerrado (la parada de la operación frente a la presupuestada de data/parametros), por 24 horas, 1.000 MW y el factor presupuestado del 0,90 (R7).
- Regla: R7.
- Cuadre: la cifra P4 energia_no_producida_mwh de Python, 151.200; su fila en `comprobaciones_indicadores`.
- Formato: `#,0`.
- Fórmula:

```
VAR Anio = YEAR(CALCULATE(MAX(Calendario[primer_dia_mes]), Calendario[mes_cerrado] = TRUE(), REMOVEFILTERS()))
VAR ParPar = CALCULATETABLE(parametros_paradas, REMOVEFILTERS())
	VAR ParadaIni0 = MAXX(FILTER(ParPar, parametros_paradas[anio] = Anio), parametros_paradas[primer_dia])
	VAR ParadaFin0 = MAXX(FILTER(ParPar, parametros_paradas[anio] = Anio), parametros_paradas[ultimo_dia])
	VAR ParadaIni = ParadaIni0
	VAR ParadaFin = ParadaFin0
VAR Oper = FILTER(ADDCOLUMNS(CALCULATETABLE(hechos_operacion, REMOVEFILTERS()), "@m", EOMONTH(hechos_operacion[mes], -1) + 1), YEAR([@m]) = Anio)
// Los días de más de cada mes: los de parada de la operación menos los de la parada presupuestada en ese mes (R7)
VAR PorMes = ADDCOLUMNS(Oper, "@de_mas", VAR m = [@m] VAR f = EOMONTH(m, 0) VAR Parados = MAX(0, INT(MIN(f, ParadaFin) - MAX(m, ParadaIni)) + 1) RETURN MAX(0, hechos_operacion[dias_parada] - Parados))
RETURN SUMX(PorMes, [@de_mas]) * 24 * 1000 * 0.9
```

### `P4 Valor de la energía no producida €`

- Carpeta: P4 Recarga del último año.
- Qué calcula: Cada día de más, por 24 horas, 1.000 MW y 0,90, al precio real de la energía de su mes (R7).
- Regla: R7.
- Cuadre: la cifra P4 valor_energia_no_producida de Python, 8.130.024,000000001; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
VAR Anio = YEAR(CALCULATE(MAX(Calendario[primer_dia_mes]), Calendario[mes_cerrado] = TRUE(), REMOVEFILTERS()))
VAR ParPar = CALCULATETABLE(parametros_paradas, REMOVEFILTERS())
	VAR ParadaIni0 = MAXX(FILTER(ParPar, parametros_paradas[anio] = Anio), parametros_paradas[primer_dia])
	VAR ParadaFin0 = MAXX(FILTER(ParPar, parametros_paradas[anio] = Anio), parametros_paradas[ultimo_dia])
	VAR ParadaIni = ParadaIni0
	VAR ParadaFin = ParadaFin0
VAR Oper = FILTER(ADDCOLUMNS(CALCULATETABLE(hechos_operacion, REMOVEFILTERS()), "@m", EOMONTH(hechos_operacion[mes], -1) + 1), YEAR([@m]) = Anio)
// Los días de más de cada mes: los de parada de la operación menos los de la parada presupuestada en ese mes (R7)
VAR PorMes = ADDCOLUMNS(Oper, "@de_mas", VAR m = [@m] VAR f = EOMONTH(m, 0) VAR Parados = MAX(0, INT(MIN(f, ParadaFin) - MAX(m, ParadaIni)) + 1) RETURN MAX(0, hechos_operacion[dias_parada] - Parados))
RETURN SUMX(PorMes, [@de_mas] * 24 * 1000 * 0.9 * hechos_operacion[precio_eur_mwh])
```

## P5 Coste por MWh

### `P5 Coste por MWh del primer año`

- Carpeta: P5 Coste por MWh.
- Qué calcula: Gasto de los centros entre los MWh brutos del primer año con meses cerrados.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P5 coste_mwh_2024 de Python, 61,35715795109042; su fila en `comprobaciones_indicadores`.
- Formato: `0.0000`.
- Fórmula:

```
VAR T = CALCULATETABLE(coste_mwh_por_anio, REMOVEFILTERS()) VAR Y = MINX(T, coste_mwh_por_anio[anio]) VAR F = FILTER(T, coste_mwh_por_anio[anio] = Y) RETURN DIVIDE(SUMX(F, coste_mwh_por_anio[gasto] * 1.0), SUMX(F, coste_mwh_por_anio[mwh]))
```

### `P5 Amortización por MWh del primer año`

- Carpeta: P5 Coste por MWh.
- Qué calcula: Componente de amortización entre los MWh del primer año.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P5 amortizacion_mwh_2024 de Python, 13,13811764693963; su fila en `comprobaciones_indicadores`.
- Formato: `0.0000`.
- Fórmula:

```
VAR T = CALCULATETABLE(coste_mwh_por_anio, REMOVEFILTERS()) VAR Y = MINX(T, coste_mwh_por_anio[anio]) VAR F = FILTER(T, coste_mwh_por_anio[anio] = Y) RETURN DIVIDE(SUMX(F, coste_mwh_por_anio[amortizacion] * 1.0), SUMX(F, coste_mwh_por_anio[mwh]))
```

### `P5 Combustible por MWh del primer año`

- Carpeta: P5 Coste por MWh.
- Qué calcula: Componente de combustible entre los MWh del primer año.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P5 combustible_mwh_2024 de Python, 6,1; su fila en `comprobaciones_indicadores`.
- Formato: `0.0000`.
- Fórmula:

```
VAR T = CALCULATETABLE(coste_mwh_por_anio, REMOVEFILTERS()) VAR Y = MINX(T, coste_mwh_por_anio[anio]) VAR F = FILTER(T, coste_mwh_por_anio[anio] = Y) RETURN DIVIDE(SUMX(F, coste_mwh_por_anio[combustible] * 1.0), SUMX(F, coste_mwh_por_anio[mwh]))
```

### `P5 Operación y mantenimiento por MWh del primer año`

- Carpeta: P5 Coste por MWh.
- Qué calcula: Componente de operación y mantenimiento entre los MWh del primer año.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P5 operacion_mantenimiento_mwh_2024 de Python, 16,66983329432752; su fila en `comprobaciones_indicadores`.
- Formato: `0.0000`.
- Fórmula:

```
VAR T = CALCULATETABLE(coste_mwh_por_anio, REMOVEFILTERS()) VAR Y = MINX(T, coste_mwh_por_anio[anio]) VAR F = FILTER(T, coste_mwh_por_anio[anio] = Y) RETURN DIVIDE(SUMX(F, coste_mwh_por_anio[operacion_mantenimiento] * 1.0), SUMX(F, coste_mwh_por_anio[mwh]))
```

### `P5 Tributos por MWh del primer año`

- Carpeta: P5 Coste por MWh.
- Qué calcula: Componente de tributos entre los MWh del primer año.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P5 tributos_mwh_2024 de Python, 25,449207009823276; su fila en `comprobaciones_indicadores`.
- Formato: `0.0000`.
- Fórmula:

```
VAR T = CALCULATETABLE(coste_mwh_por_anio, REMOVEFILTERS()) VAR Y = MINX(T, coste_mwh_por_anio[anio]) VAR F = FILTER(T, coste_mwh_por_anio[anio] = Y) RETURN DIVIDE(SUMX(F, coste_mwh_por_anio[tributos] * 1.0), SUMX(F, coste_mwh_por_anio[mwh]))
```

### `P5 Enresa por MWh del primer año`

- Carpeta: P5 Coste por MWh.
- Qué calcula: Prestación a Enresa (CL01) entre los MWh del primer año.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P5 enresa_mwh_2024 de Python, 9,219147367512784; su fila en `comprobaciones_indicadores`.
- Formato: `0.0000`.
- Fórmula:

```
VAR T = CALCULATETABLE(coste_mwh_por_anio, REMOVEFILTERS()) VAR Y = MINX(T, coste_mwh_por_anio[anio]) VAR F = FILTER(T, coste_mwh_por_anio[anio] = Y) RETURN DIVIDE(SUMX(F, coste_mwh_por_anio[enresa] * 1.0), SUMX(F, coste_mwh_por_anio[mwh]))
```

### `P5 Coste por MWh del último año`

- Carpeta: P5 Coste por MWh.
- Qué calcula: Gasto de los centros entre los MWh brutos del último año con meses cerrados.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P5 coste_mwh_2025 de Python, 65,42967475239791; su fila en `comprobaciones_indicadores`.
- Formato: `0.0000`.
- Fórmula:

```
VAR T = CALCULATETABLE(coste_mwh_por_anio, REMOVEFILTERS()) VAR Y = MAXX(T, coste_mwh_por_anio[anio]) VAR F = FILTER(T, coste_mwh_por_anio[anio] = Y) RETURN DIVIDE(SUMX(F, coste_mwh_por_anio[gasto] * 1.0), SUMX(F, coste_mwh_por_anio[mwh]))
```

### `P5 Amortización por MWh del último año`

- Carpeta: P5 Coste por MWh.
- Qué calcula: Componente de amortización entre los MWh del último año.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P5 amortizacion_mwh_2025 de Python, 14,267763981570978; su fila en `comprobaciones_indicadores`.
- Formato: `0.0000`.
- Fórmula:

```
VAR T = CALCULATETABLE(coste_mwh_por_anio, REMOVEFILTERS()) VAR Y = MAXX(T, coste_mwh_por_anio[anio]) VAR F = FILTER(T, coste_mwh_por_anio[anio] = Y) RETURN DIVIDE(SUMX(F, coste_mwh_por_anio[amortizacion] * 1.0), SUMX(F, coste_mwh_por_anio[mwh]))
```

### `P5 Combustible por MWh del último año`

- Carpeta: P5 Coste por MWh.
- Qué calcula: Componente de combustible entre los MWh del último año.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P5 combustible_mwh_2025 de Python, 6,1; su fila en `comprobaciones_indicadores`.
- Formato: `0.0000`.
- Fórmula:

```
VAR T = CALCULATETABLE(coste_mwh_por_anio, REMOVEFILTERS()) VAR Y = MAXX(T, coste_mwh_por_anio[anio]) VAR F = FILTER(T, coste_mwh_por_anio[anio] = Y) RETURN DIVIDE(SUMX(F, coste_mwh_por_anio[combustible] * 1.0), SUMX(F, coste_mwh_por_anio[mwh]))
```

### `P5 Operación y mantenimiento por MWh del último año`

- Carpeta: P5 Coste por MWh.
- Qué calcula: Componente de operación y mantenimiento entre los MWh del último año.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P5 operacion_mantenimiento_mwh_2025 de Python, 17,8328176651725; su fila en `comprobaciones_indicadores`.
- Formato: `0.0000`.
- Fórmula:

```
VAR T = CALCULATETABLE(coste_mwh_por_anio, REMOVEFILTERS()) VAR Y = MAXX(T, coste_mwh_por_anio[anio]) VAR F = FILTER(T, coste_mwh_por_anio[anio] = Y) RETURN DIVIDE(SUMX(F, coste_mwh_por_anio[operacion_mantenimiento] * 1.0), SUMX(F, coste_mwh_por_anio[mwh]))
```

### `P5 Tributos por MWh del último año`

- Carpeta: P5 Coste por MWh.
- Qué calcula: Componente de tributos entre los MWh del último año.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P5 tributos_mwh_2025 de Python, 27,229093105654435; su fila en `comprobaciones_indicadores`.
- Formato: `0.0000`.
- Fórmula:

```
VAR T = CALCULATETABLE(coste_mwh_por_anio, REMOVEFILTERS()) VAR Y = MAXX(T, coste_mwh_por_anio[anio]) VAR F = FILTER(T, coste_mwh_por_anio[anio] = Y) RETURN DIVIDE(SUMX(F, coste_mwh_por_anio[tributos] * 1.0), SUMX(F, coste_mwh_por_anio[mwh]))
```

### `P5 Enresa por MWh del último año`

- Carpeta: P5 Coste por MWh.
- Qué calcula: Prestación a Enresa (CL01) entre los MWh del último año.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P5 enresa_mwh_2025 de Python, 10,256399998340449; su fila en `comprobaciones_indicadores`.
- Formato: `0.0000`.
- Fórmula:

```
VAR T = CALCULATETABLE(coste_mwh_por_anio, REMOVEFILTERS()) VAR Y = MAXX(T, coste_mwh_por_anio[anio]) VAR F = FILTER(T, coste_mwh_por_anio[anio] = Y) RETURN DIVIDE(SUMX(F, coste_mwh_por_anio[enresa] * 1.0), SUMX(F, coste_mwh_por_anio[mwh]))
```

### `P5 Subida del coste por MWh`

- Carpeta: P5 Coste por MWh.
- Qué calcula: Coste por MWh del último año menos el del primero.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P5 subida_coste_mwh de Python, 4,0725168013074935; su fila en `comprobaciones_indicadores`.
- Formato: `0.0000`.
- Fórmula:

```
[P5 Coste por MWh del último año] - [P5 Coste por MWh del primer año]
```

### `P5 Subida, parte de Enresa`

- Carpeta: P5 Coste por MWh.
- Qué calcula: Enresa por MWh del último año menos la del primero.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P5 subida_parte_enresa de Python, 1,0372526308276644; su fila en `comprobaciones_indicadores`.
- Formato: `0.0000`.
- Fórmula:

```
[P5 Enresa por MWh del último año] - [P5 Enresa por MWh del primer año]
```

### `P5 Subida, el resto`

- Carpeta: P5 Coste por MWh.
- Qué calcula: La subida menos la parte de Enresa.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P5 subida_parte_resto de Python, 3,035264170479829; su fila en `comprobaciones_indicadores`.
- Formato: `0.0000`.
- Fórmula:

```
[P5 Subida del coste por MWh] - [P5 Subida, parte de Enresa]
```

### `P5 Meses con coste por MWh`

- Carpeta: P5 Coste por MWh.
- Qué calcula: Meses cerrados con MWh: sin MWh no hay coste por MWh.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P5 meses_con_coste de Python, 23; su fila en `comprobaciones_indicadores`.
- Formato: `0`.
- Fórmula:

```
VAR Cerrados = CALCULATETABLE(VALUES(Calendario[primer_dia_mes]), Calendario[mes_cerrado] = TRUE(), REMOVEFILTERS())
RETURN COUNTROWS(FILTER(CALCULATETABLE(hechos_operacion, REMOVEFILTERS()), hechos_operacion[mwh_brutos] > 0 && (EOMONTH(hechos_operacion[mes], -1) + 1) IN Cerrados)) + 0
```

### `P5 Subida por producir distinto`

- Carpeta: P5 Coste por MWh.
- Qué calcula: La parte de la subida que viene de producir distinto, en el orden de R4: el gasto del primer año entre los MWh del último menos el coste por MWh del primero (reglas 1.9, apartado 6).
- Regla: R4, reglas 1.9.
- Cuadre: la cifra P5 subida_por_producir de Python, 1,0251772211966852; su fila en `comprobaciones_indicadores`.
- Formato: `0.0000`.
- Fórmula:

```
VAR T = CALCULATETABLE(coste_mwh_por_anio, REMOVEFILTERS()) VAR Y0 = MINX(T, coste_mwh_por_anio[anio]) VAR Y1 = MAXX(T, coste_mwh_por_anio[anio]) VAR G0 = SUMX(FILTER(T, coste_mwh_por_anio[anio] = Y0), coste_mwh_por_anio[gasto] * 1.0) VAR Q0 = SUMX(FILTER(T, coste_mwh_por_anio[anio] = Y0), coste_mwh_por_anio[mwh]) VAR Q1 = SUMX(FILTER(T, coste_mwh_por_anio[anio] = Y1), coste_mwh_por_anio[mwh]) RETURN DIVIDE(G0, Q1) - DIVIDE(G0, Q0)
```

### `P5 Subida por gastar distinto`

- Carpeta: P5 Coste por MWh.
- Qué calcula: La parte de la subida que viene de gastar distinto, en el orden de R4: la diferencia de gasto entre los MWh del último año (reglas 1.9, apartado 6).
- Regla: R4, reglas 1.9.
- Cuadre: la cifra P5 subida_por_gastar de Python, 3,047339580110805; su fila en `comprobaciones_indicadores`.
- Formato: `0.0000`.
- Fórmula:

```
VAR T = CALCULATETABLE(coste_mwh_por_anio, REMOVEFILTERS()) VAR Y0 = MINX(T, coste_mwh_por_anio[anio]) VAR Y1 = MAXX(T, coste_mwh_por_anio[anio]) VAR G0 = SUMX(FILTER(T, coste_mwh_por_anio[anio] = Y0), coste_mwh_por_anio[gasto] * 1.0) VAR G1 = SUMX(FILTER(T, coste_mwh_por_anio[anio] = Y1), coste_mwh_por_anio[gasto] * 1.0) VAR Q1 = SUMX(FILTER(T, coste_mwh_por_anio[anio] = Y1), coste_mwh_por_anio[mwh]) RETURN DIVIDE(G1 - G0, Q1)
```

## P6 Presupuesto del año siguiente

### `P6 Factor de carga`

- Carpeta: P6 Presupuesto del año siguiente.
- Qué calcula: MWh brutos de la operación entre 1.000 MW por sus horas disponibles (R10).
- Regla: R10.
- Cuadre: la cifra P6 factor_carga de Python, 0,9022322580645161; su fila en `comprobaciones_indicadores`.
- Formato: `0.000000`.
- Fórmula:

```
VAR Oper = CALCULATETABLE(hechos_operacion, REMOVEFILTERS()) RETURN DIVIDE(SUMX(Oper, hechos_operacion[mwh_brutos]), 1000 * SUMX(Oper, hechos_operacion[horas_disponibles]))
```

### `P6 MWh del año`

- Carpeta: P6 Presupuesto del año siguiente.
- Qué calcula: Suma de los MWh de cada mes: 1.000 MW por las horas del mes por el factor de carga real.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P6 mwh_2026 de Python, 7.903.554,580645161; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
SUMX(CALCULATETABLE(SUMMARIZE(presupuesto_siguiente_anio, presupuesto_siguiente_anio[mes], presupuesto_siguiente_anio[mwh]), REMOVEFILTERS()), presupuesto_siguiente_anio[mwh])
```

### `P6 MWh de la plantilla`

- Carpeta: P6 Presupuesto del año siguiente.
- Qué calcula: Combustible de la plantilla base entre la tarifa del combustible vigente el 1 de enero del año del presupuesto (data/parametros/tarifas.csv).
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P6 mwh_plantilla de Python, 7.884.000; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
VAR AnioP = YEAR(CALCULATE(MAX(Calendario[primer_dia_mes]), Calendario[mes_cerrado] = TRUE(), REMOVEFILTERS())) + 1
VAR Tarifa = MAXX(TOPN(1, FILTER(CALCULATETABLE(parametros_tarifas, REMOVEFILTERS()), parametros_tarifas[clase_coste] = "CL04" && parametros_tarifas[desde] <= DATE(AnioP, 1, 1)), parametros_tarifas[desde], DESC), parametros_tarifas[eur_mwh])
RETURN DIVIDE(CALCULATE(SUM(presupuesto_siguiente_anio[plantilla]), presupuesto_siguiente_anio[escenario] = "base", presupuesto_siguiente_anio[clase_coste] = "CL04", REMOVEFILTERS()), Tarifa)
```

### `P6 Total base €`

- Carpeta: P6 Presupuesto del año siguiente.
- Qué calcula: Presupuesto del caso, escenario base.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P6 total_base de Python, 480.226.508,43668646; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
CALCULATE(SUM(presupuesto_siguiente_anio[importe]), presupuesto_siguiente_anio[escenario] = "base", REMOVEFILTERS())
```

### `P6 Plantilla base €`

- Carpeta: P6 Presupuesto del año siguiente.
- Qué calcula: Plantilla que llega, escenario base.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P6 plantilla_base de Python, 476.860.296,70000005; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
CALCULATE(SUM(presupuesto_siguiente_anio[plantilla]), presupuesto_siguiente_anio[escenario] = "base", REMOVEFILTERS())
```

### `P6 Diferencia base €`

- Carpeta: P6 Presupuesto del año siguiente.
- Qué calcula: Caso menos plantilla, escenario base.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P6 diferencia_base de Python, 3.366.211,7366864085; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
[P6 Total base €] - [P6 Plantilla base €]
```

### `P6 Total prórroga €`

- Carpeta: P6 Presupuesto del año siguiente.
- Qué calcula: Presupuesto del caso, escenario de prórroga.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P6 total_prorroga de Python, 424.670.952,88113093; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
CALCULATE(SUM(presupuesto_siguiente_anio[importe]), presupuesto_siguiente_anio[escenario] = "prorroga", REMOVEFILTERS())
```

### `P6 Plantilla prórroga €`

- Carpeta: P6 Presupuesto del año siguiente.
- Qué calcula: Plantilla que llega, escenario de prórroga.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P6 plantilla_prorroga de Python, 421.304.741,14; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
CALCULATE(SUM(presupuesto_siguiente_anio[plantilla]), presupuesto_siguiente_anio[escenario] = "prorroga", REMOVEFILTERS())
```

### `P6 Diferencia prórroga €`

- Carpeta: P6 Presupuesto del año siguiente.
- Qué calcula: Caso menos plantilla, escenario de prórroga.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P6 diferencia_prorroga de Python, 3.366.211,741130948; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
[P6 Total prórroga €] - [P6 Plantilla prórroga €]
```

### `P6 Total prórroga sin impuesto €`

- Carpeta: P6 Presupuesto del año siguiente.
- Qué calcula: Presupuesto del caso, prórroga sin el impuesto del 7 %.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P6 total_prorroga_sin_ivpee de Python, 393.530.804,9197993; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
CALCULATE(SUM(presupuesto_siguiente_anio[importe]), presupuesto_siguiente_anio[escenario] = "prorroga_sin_ivpee", REMOVEFILTERS())
```

### `P6 Plantilla prórroga sin impuesto €`

- Carpeta: P6 Presupuesto del año siguiente.
- Qué calcula: Plantilla que llega, prórroga sin el impuesto del 7 %.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P6 plantilla_prorroga_sin_ivpee de Python, 390.241.638,5799999; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
CALCULATE(SUM(presupuesto_siguiente_anio[plantilla]), presupuesto_siguiente_anio[escenario] = "prorroga_sin_ivpee", REMOVEFILTERS())
```

### `P6 Diferencia prórroga sin impuesto €`

- Carpeta: P6 Presupuesto del año siguiente.
- Qué calcula: Caso menos plantilla, prórroga sin el impuesto del 7 %.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P6 diferencia_prorroga_sin_ivpee de Python, 3.289.166,339799404; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
[P6 Total prórroga sin impuesto €] - [P6 Plantilla prórroga sin impuesto €]
```

### `P6 Mantenimiento ordinario base €`

- Carpeta: P6 Presupuesto del año siguiente.
- Qué calcula: Mantenimiento ordinario (CL08) del caso, escenario base.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P6 mantenimiento_ordinario_base de Python, 38.760.327,4812; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
CALCULATE(SUM(presupuesto_siguiente_anio[importe]), presupuesto_siguiente_anio[escenario] = "base", presupuesto_siguiente_anio[clase_coste] = "CL08", REMOVEFILTERS())
```

### `P6 Mantenimiento ordinario plantilla €`

- Carpeta: P6 Presupuesto del año siguiente.
- Qué calcula: Mantenimiento ordinario (CL08) de la plantilla, escenario base.
- Regla: no cita ninguna en su descripción.
- Cuadre: la cifra P6 mantenimiento_ordinario_plantilla de Python, 35.700.000; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
CALCULATE(SUM(presupuesto_siguiente_anio[plantilla]), presupuesto_siguiente_anio[escenario] = "base", presupuesto_siguiente_anio[clase_coste] = "CL08", REMOVEFILTERS())
```

### `P6 Celdas que no cuadran con Python`

- Carpeta: P6 Presupuesto del año siguiente.
- Qué calcula: Celdas del presupuesto de 2026 (escenario, clase, centro y mes) que no tienen pareja en Python o que se separan medio céntimo o más de su importe en presupuesto_2026.filas de indicadores.json, contadas en los dos sentidos. Tiene que dar 0.
- Regla: no cita ninguna en su descripción.
- Formato: `0`.
- Fórmula:

```
VAR Py = CALCULATETABLE(control_presupuesto, REMOVEFILTERS())
VAR Pbi = CALCULATETABLE(presupuesto_siguiente_anio, REMOVEFILTERS())
VAR Malas =
    COUNTROWS(FILTER(Pbi,
        VAR e = presupuesto_siguiente_anio[escenario] VAR c = presupuesto_siguiente_anio[clase_coste] VAR ce = presupuesto_siguiente_anio[centro_coste] VAR m = presupuesto_siguiente_anio[mes]
        VAR Y = FILTER(Py, control_presupuesto[escenario] = e && control_presupuesto[clase_coste] = c && control_presupuesto[centro_coste] = ce && control_presupuesto[mes] = m)
        RETURN COUNTROWS(Y) <> 1 || ABS(MAXX(Y, control_presupuesto[importe_python]) - presupuesto_siguiente_anio[importe]) >= 0.005)) + 0
VAR SinPareja =
    COUNTROWS(FILTER(Py,
        VAR e = control_presupuesto[escenario] VAR c = control_presupuesto[clase_coste] VAR ce = control_presupuesto[centro_coste] VAR m = control_presupuesto[mes]
        RETURN ISEMPTY(FILTER(Pbi, presupuesto_siguiente_anio[escenario] = e && presupuesto_siguiente_anio[clase_coste] = c && presupuesto_siguiente_anio[centro_coste] = ce && presupuesto_siguiente_anio[mes] = m)))) + 0
RETURN Malas + SinPareja
```

## VALOR Cifra que mide valor

### `VALOR Volumen sin signo €`

- Carpeta: VALOR Cifra que mide valor.
- Qué calcula: Desviación de volumen de las clases variables que no depende de la gestión, sin signo por clase, centro y mes: sin la de los días de más de la recarga (R5, reglas 1.8).
- Regla: R5, reglas 1.8.
- Cuadre: la cifra VALOR volumen de Python, 5.200.070,154959992; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
SUMX(FILTER(CALCULATETABLE(desviaciones_ultimo_anio, REMOVEFILTERS()), desviaciones_ultimo_anio[variable]), ABS(desviaciones_ultimo_anio[volumen_resto]))
```

### `VALOR Depende de la gestión €`

- Carpeta: VALOR Cifra que mide valor.
- Qué calcula: Sin signo por clase, centro y mes: el precio del combustible y los fijos que no van con la recarga salvo el impuesto del combustible y la tasa del CSN. De la recarga, el coste por día sin signo y sus días de más en neto: su coste menos el gasto que no se hizo al no producir, que tienen la misma causa y cuentan una vez (R5, reglas 1.11, y R6).
- Regla: R5, reglas 1.11, R6.
- Cuadre: la cifra VALOR depende de Python, 5.082.375,960000001; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
VAR T = CALCULATETABLE(desviaciones_ultimo_anio, REMOVEFILTERS())
VAR PrecioDepende = SUMX(FILTER(T, desviaciones_ultimo_anio[clase_coste] = "CL04"), ABS(desviaciones_ultimo_anio[precio]))
VAR FijosDepende = SUMX(FILTER(T, NOT desviaciones_ultimo_anio[variable] && NOT desviaciones_ultimo_anio[con_la_recarga] && NOT (desviaciones_ultimo_anio[clase_coste] IN {"CL05", "CL06"})), ABS(desviaciones_ultimo_anio[gasto_fijos]))
VAR VolDiasConSigno = SUMX(FILTER(T, desviaciones_ultimo_anio[variable]), desviaciones_ultimo_anio[volumen_dias_de_mas])
RETURN PrecioDepende + FijosDepende + ABS([P4 Eficiencia €] + VolDiasConSigno) + ABS([P4 Coste por día €])
```

### `VALOR Total sin signo €`

- Carpeta: VALOR Cifra que mide valor.
- Qué calcula: Lo que depende de la gestión más el volumen, el precio de Enresa, la ecotasa y el impuesto del 7 % y los fijos del impuesto del combustible y la tasa del CSN, todo sin signo (R5).
- Regla: R5.
- Cuadre: la cifra VALOR total_sin_signo de Python, 11.049.134,801519994; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
VAR T = CALCULATETABLE(desviaciones_ultimo_anio, REMOVEFILTERS())
VAR PrecioNoDepende = SUMX(FILTER(T, desviaciones_ultimo_anio[clase_coste] IN {"CL01", "CL02", "CL03"}), ABS(desviaciones_ultimo_anio[precio]))
VAR FijosNoDepende = SUMX(FILTER(T, NOT desviaciones_ultimo_anio[variable] && desviaciones_ultimo_anio[clase_coste] IN {"CL05", "CL06"}), ABS(desviaciones_ultimo_anio[gasto_fijos]))
RETURN [VALOR Depende de la gestión €] + [VALOR Volumen sin signo €] + PrecioNoDepende + FijosNoDepende
```

### `VALOR Porcentaje que depende de la gestión`

- Carpeta: VALOR Cifra que mide valor.
- Qué calcula: El porcentaje de la desviación del último año cerrado, sumada sin signo, que depende de la gestión de la central (R5): lo que depende entre el total sin signo, por 100.
- Regla: R5.
- Cuadre: la cifra VALOR pct_gestion de Python, 45,997954150227535; su fila en `comprobaciones_indicadores`.
- Formato: `0.0`.
- Fórmula:

```
100 * DIVIDE([VALOR Depende de la gestión €], [VALOR Total sin signo €])
```

### `VALOR Volumen de los días de más €`

- Carpeta: VALOR Cifra que mide valor.
- Qué calcula: Volumen de las clases variables que viene de los días de parada de más de la recarga, sin signo por clase, centro y mes. Depende de la gestión, con la definición del OIEA (R5, reglas 1.8).
- Regla: R5, reglas 1.8.
- Cuadre: la cifra VALOR volumen_dias_de_mas de Python, 4.069.472,4; su fila en `comprobaciones_indicadores`.
- Formato: `#,0.00`.
- Fórmula:

```
SUMX(FILTER(CALCULATETABLE(desviaciones_ultimo_anio, REMOVEFILTERS()), desviaciones_ultimo_anio[variable]), ABS(desviaciones_ultimo_anio[volumen_dias_de_mas]))
```

### `VALOR Rango sin los fijos bajo el umbral`

- Carpeta: VALOR Cifra que mide valor.
- Qué calcula: La cifra que mide valor sin las desviaciones de los fijos que dependen y no pasan el umbral de R1, quitadas de lo que depende y del total (R5, reglas 1.9).
- Regla: R1, R5, reglas 1.9.
- Cuadre: la cifra VALOR pct_gestion_rango de Python, 39,21736819355508; su fila en `comprobaciones_indicadores`.
- Formato: `0.0`.
- Fórmula:

```
VAR T = CALCULATETABLE(desviaciones_ultimo_anio, REMOVEFILTERS()) VAR Bajo = SUMX(FILTER(T, NOT desviaciones_ultimo_anio[variable] && NOT desviaciones_ultimo_anio[con_la_recarga] && NOT (desviaciones_ultimo_anio[clase_coste] IN {"CL05", "CL06"}) && NOT desviaciones_ultimo_anio[pasa_umbral]), ABS(desviaciones_ultimo_anio[gasto_fijos])) RETURN 100 * DIVIDE([VALOR Depende de la gestión €] - Bajo, [VALOR Total sin signo €] - Bajo)
```

## 07 Cuadro de mando

### `Gasto real €`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. Gasto de los meses cerrados: los apuntes a los tres centros; lo cargado a un proyecto no es gasto hasta que se liquida (reglas de negocio §5). Responde a los filtros de mes, centro y partida. Comprobada en comprobaciones_cuadro.
- Regla: §5.
- Comprobación del cuadro de mando: tiene fila en `comprobaciones_cuadro`.
- Formato: `#,0`.
- Fórmula:

```
CALCULATE(SUM(hechos_extracto[importe]), KEEPFILTERS(NOT ISBLANK(hechos_extracto[centro_coste])), KEEPFILTERS(Calendario[mes_cerrado] = TRUE()))
```

### `Presupuesto €`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. Presupuesto base de los meses cerrados; solo 2025 lo tiene. Responde a los filtros de mes, centro y partida.
- Regla: no cita ninguna en su descripción.
- Comprobación del cuadro de mando: tiene fila en `comprobaciones_cuadro`.
- Formato: `#,0`.
- Fórmula:

```
CALCULATE(SUM(hechos_presupuesto_gasto[importe]), KEEPFILTERS(hechos_presupuesto_gasto[escenario] = "base"), KEEPFILTERS(Calendario[mes_cerrado] = TRUE()))
```

### `Gasto real con presupuesto €`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. El gasto de los meses que tienen presupuesto: el de 2024 no se compara con nada (reglas de negocio §5).
- Regla: §5.
- Formato: `#,0`.
- Fórmula:

```
SUMX(VALUES(Calendario[primer_dia_mes]), IF(NOT ISBLANK([Presupuesto €]), [Gasto real €]))
```

### `Desviación €`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. Real menos presupuesto en los meses con presupuesto; positiva es gastar de más, desfavorable (reglas de negocio §6).
- Regla: §6.
- Comprobación del cuadro de mando: tiene fila en `comprobaciones_cuadro`.
- Formato: `#,0`.
- Fórmula:

```
VAR p = [Presupuesto €] RETURN IF(NOT ISBLANK(p), [Gasto real con presupuesto €] - p)
```

### `Ejecución del presupuesto`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. Real entre presupuesto de los mismos meses cerrados (reglas de negocio §6, ejecución).
- Regla: §6.
- Comprobación del cuadro de mando: tiene fila en `comprobaciones_cuadro`.
- Formato: `0.0 %`.
- Fórmula:

```
DIVIDE([Gasto real con presupuesto €], [Presupuesto €])
```

### `Color de la desviación`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. Naranja si el real pasa del presupuesto (desfavorable), verde si queda por debajo (favorable) y gris si no hay desviación.
- Regla: no cita ninguna en su descripción.
- Fórmula:

```
VAR d = [Desviación €] RETURN SWITCH(TRUE(), d > 0, "#eb6834", d < 0, "#1baf7a", "#52514e")
```

### `Flexible €`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. Presupuesto flexible de 2025 (R3) de las combinaciones que dejan los filtros de mes, centro y partida.
- Regla: R3.
- Formato: `#,0`.
- Fórmula:

```
CALCULATE(SUM(desviaciones_ultimo_anio[flexible]), TREATAS(VALUES(dim_clase_coste[clase_coste]), desviaciones_ultimo_anio[clase_coste]), TREATAS(VALUES(dim_centro_coste[centro_coste]), desviaciones_ultimo_anio[centro_coste]), TREATAS(VALUES(Calendario[primer_dia_mes]), desviaciones_ultimo_anio[mes]))
```

### `Desviación frente al flexible €`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. Real menos flexible de 2025 (R3 y R4), con los filtros de mes, centro y partida. Redondeada al céntimo porque solo se enseña: sin redondeo, las partidas sin desviación salían como 1E-9 por la coma flotante (revisión del 03/12).
- Regla: R3, R4.
- Comprobación del cuadro de mando: tiene fila en `comprobaciones_cuadro`.
- Formato: `#,0`.
- Fórmula:

```
ROUND(CALCULATE(SUM(desviaciones_ultimo_anio[desviacion_flexible]), TREATAS(VALUES(dim_clase_coste[clase_coste]), desviaciones_ultimo_anio[clase_coste]), TREATAS(VALUES(dim_centro_coste[centro_coste]), desviaciones_ultimo_anio[centro_coste]), TREATAS(VALUES(Calendario[primer_dia_mes]), desviaciones_ultimo_anio[mes])), 2)
```

### `Combinaciones revisadas`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. Combinaciones de partida, centro y mes de 2025 revisadas frente al flexible, con los filtros.
- Regla: no cita ninguna en su descripción.
- Comprobación del cuadro de mando: tiene fila en `comprobaciones_cuadro`.
- Formato: `0`.
- Fórmula:

```
CALCULATE(COUNTROWS(desviaciones_ultimo_anio), TREATAS(VALUES(dim_clase_coste[clase_coste]), desviaciones_ultimo_anio[clase_coste]), TREATAS(VALUES(dim_centro_coste[centro_coste]), desviaciones_ultimo_anio[centro_coste]), TREATAS(VALUES(Calendario[primer_dia_mes]), desviaciones_ultimo_anio[mes])) + 0
```

### `Sobre el umbral`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. Combinaciones que pasan el umbral de explicación (R1), con los filtros.
- Regla: R1.
- Comprobación del cuadro de mando: tiene fila en `comprobaciones_cuadro`.
- Formato: `0`.
- Fórmula:

```
CALCULATE(COUNTROWS(desviaciones_ultimo_anio), desviaciones_ultimo_anio[pasa_umbral] = TRUE(), TREATAS(VALUES(dim_clase_coste[clase_coste]), desviaciones_ultimo_anio[clase_coste]), TREATAS(VALUES(dim_centro_coste[centro_coste]), desviaciones_ultimo_anio[centro_coste]), TREATAS(VALUES(Calendario[primer_dia_mes]), desviaciones_ultimo_anio[mes])) + 0
```

### `Sobre el umbral, a sus responsables`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. De las que pasan el umbral, las que se piden al responsable del centro: las de la recarga se explican en su proyecto (R6 y R11).
- Regla: R6, R11.
- Comprobación del cuadro de mando: tiene fila en `comprobaciones_cuadro`.
- Formato: `0`.
- Fórmula:

```
CALCULATE(COUNTROWS(desviaciones_ultimo_anio), desviaciones_ultimo_anio[pasa_umbral] = TRUE(), desviaciones_ultimo_anio[con_la_recarga] = FALSE(), TREATAS(VALUES(dim_clase_coste[clase_coste]), desviaciones_ultimo_anio[clase_coste]), TREATAS(VALUES(dim_centro_coste[centro_coste]), desviaciones_ultimo_anio[centro_coste]), TREATAS(VALUES(Calendario[primer_dia_mes]), desviaciones_ultimo_anio[mes])) + 0
```

### `Real sobre el umbral €`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. Real de las combinaciones que pasan el umbral; en blanco en las demás, para que la tabla solo enseñe las que pasan.
- Regla: no cita ninguna en su descripción.
- Formato: `#,0`.
- Fórmula:

```
CALCULATE(SUM(desviaciones_ultimo_anio[real]), desviaciones_ultimo_anio[pasa_umbral] = TRUE(), TREATAS(VALUES(dim_clase_coste[clase_coste]), desviaciones_ultimo_anio[clase_coste]), TREATAS(VALUES(dim_centro_coste[centro_coste]), desviaciones_ultimo_anio[centro_coste]), TREATAS(VALUES(Calendario[primer_dia_mes]), desviaciones_ultimo_anio[mes]))
```

### `Flexible sobre el umbral €`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. Flexible de las combinaciones que pasan el umbral; en blanco en las demás.
- Regla: no cita ninguna en su descripción.
- Formato: `#,0`.
- Fórmula:

```
CALCULATE(SUM(desviaciones_ultimo_anio[flexible]), desviaciones_ultimo_anio[pasa_umbral] = TRUE(), TREATAS(VALUES(dim_clase_coste[clase_coste]), desviaciones_ultimo_anio[clase_coste]), TREATAS(VALUES(dim_centro_coste[centro_coste]), desviaciones_ultimo_anio[centro_coste]), TREATAS(VALUES(Calendario[primer_dia_mes]), desviaciones_ultimo_anio[mes]))
```

### `Desviación sobre el umbral €`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. Real menos flexible de las combinaciones que pasan el umbral; en blanco en las demás.
- Regla: no cita ninguna en su descripción.
- Formato: `#,0`.
- Fórmula:

```
CALCULATE(SUM(desviaciones_ultimo_anio[desviacion_flexible]), desviaciones_ultimo_anio[pasa_umbral] = TRUE(), TREATAS(VALUES(dim_clase_coste[clase_coste]), desviaciones_ultimo_anio[clase_coste]), TREATAS(VALUES(dim_centro_coste[centro_coste]), desviaciones_ultimo_anio[centro_coste]), TREATAS(VALUES(Calendario[primer_dia_mes]), desviaciones_ultimo_anio[mes]))
```

### `A quién se pide`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. A quién se pide la explicación de una combinación que pasa el umbral: al proyecto de la recarga o al responsable del centro de las combinaciones que pasan (R6 y R11). Sale en las 16 filas aunque la tabla no lleve el centro.
- Regla: R6, R11.
- Comprobación del cuadro de mando: tiene fila en `comprobaciones_cuadro`.
- Fórmula:

```
VAR Pasan = [Sobre el umbral]
VAR ConRecarga = Pasan - [Sobre el umbral, a sus responsables]
// El centro sale de las combinaciones que pasan, no de un filtro de centro: la tabla no lleva la columna del centro
VAR Centros = CALCULATETABLE(VALUES(desviaciones_ultimo_anio[centro_coste]), desviaciones_ultimo_anio[pasa_umbral] = TRUE(), desviaciones_ultimo_anio[con_la_recarga] = FALSE(), TREATAS(VALUES(dim_clase_coste[clase_coste]), desviaciones_ultimo_anio[clase_coste]), TREATAS(VALUES(dim_centro_coste[centro_coste]), desviaciones_ultimo_anio[centro_coste]), TREATAS(VALUES(Calendario[primer_dia_mes]), desviaciones_ultimo_anio[mes]))
VAR Responsables = CALCULATETABLE(VALUES(dim_centro_coste[responsable]), TREATAS(Centros, dim_centro_coste[centro_coste]), REMOVEFILTERS(dim_centro_coste))
RETURN IF(Pasan > 0, IF(ConRecarga > 0, "Proyecto de la recarga", CONCATENATEX(Responsables, dim_centro_coste[responsable], ", ")))
```

### `Color del umbral`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. En las partidas con alguna combinación que pasa el umbral, naranja si su desviación frente al flexible es desfavorable y verde si es favorable; gris en las que no pasan, que no piden explicación.
- Regla: no cita ninguna en su descripción.
- Fórmula:

```
VAR d = [Desviación frente al flexible €] RETURN IF([Sobre el umbral] > 0, IF(d > 0, "#eb6834", "#1baf7a"), "#52514e")
```

### `MWh producidos`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. MWh brutos de la operación en los meses cerrados. La producción es de toda la central: no cambia con el centro ni con la partida.
- Regla: no cita ninguna en su descripción.
- Comprobación del cuadro de mando: tiene fila en `comprobaciones_cuadro`.
- Formato: `#,0`.
- Fórmula:

```
CALCULATE(SUM(hechos_operacion[mwh_brutos]), KEEPFILTERS(Calendario[mes_cerrado] = TRUE()))
```

### `MWh presupuestados`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. MWh presupuestados de cada mes de 2025 (R3): 1.000 MW por las horas sin la parada presupuestada por 0,90, de la tabla de desviaciones.
- Regla: R3.
- Comprobación del cuadro de mando: tiene fila en `comprobaciones_cuadro`.
- Formato: `#,0`.
- Fórmula:

```
SUMX(VALUES(Calendario[primer_dia_mes]), VAR m = Calendario[primer_dia_mes] RETURN MAXX(FILTER(ALL(desviaciones_ultimo_anio), desviaciones_ultimo_anio[mes] = m), desviaciones_ultimo_anio[mwh_presupuestados]))
```

### `Días de parada`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. Días de parada de la central en los meses cerrados, de la operación.
- Regla: no cita ninguna en su descripción.
- Comprobación del cuadro de mando: tiene fila en `comprobaciones_cuadro`.
- Formato: `0`.
- Fórmula:

```
CALCULATE(SUM(hechos_operacion[dias_parada]), KEEPFILTERS(Calendario[mes_cerrado] = TRUE())) + 0
```

### `Factor de carga`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. MWh brutos entre 1.000 MW por las horas sin parada (reglas de negocio §6).
- Regla: §6.
- Comprobación del cuadro de mando: tiene fila en `comprobaciones_cuadro`.
- Formato: `0.0 %`.
- Fórmula:

```
DIVIDE([MWh producidos], 1000 * CALCULATE(SUM(hechos_operacion[horas_disponibles]), KEEPFILTERS(Calendario[mes_cerrado] = TRUE())))
```

### `Coste por MWh €`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. Gasto entre MWh brutos del mismo periodo (reglas de negocio §6); un mes sin MWh no tiene coste por MWh. El gasto pasa a número decimal antes de dividir: en tipo moneda el cociente se quedaba en cuatro decimales (comprobaciones_cuadro del 03/12).
- Regla: §6.
- Comprobación del cuadro de mando: tiene fila en `comprobaciones_cuadro`.
- Formato: `#,0.00`.
- Fórmula:

```
DIVIDE(CONVERT([Gasto real €], DOUBLE), [MWh producidos])
```

### `Coste de la recarga €`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. Cargos de los trabajos de la recarga (CL10) a los elementos de los proyectos de recarga, en los meses cerrados (R6). Responde a los filtros de proyecto y de mes.
- Regla: R6.
- Comprobación del cuadro de mando: tiene fila en `comprobaciones_cuadro`.
- Formato: `#,0`.
- Fórmula:

```
CALCULATE(SUM(hechos_extracto[importe]), KEEPFILTERS(hechos_extracto[clase_coste] = "CL10"), KEEPFILTERS(dim_elemento_pep[tipo_proyecto] = "recarga"), KEEPFILTERS(Calendario[mes_cerrado] = TRUE()))
```

### `Presupuesto de la recarga €`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. Presupuesto por mes de los elementos de los proyectos de recarga; en blanco donde es cero. La recarga anterior tiene presupuesto de proyecto, pero no repartido por meses.
- Regla: no cita ninguna en su descripción.
- Comprobación del cuadro de mando: tiene fila en `comprobaciones_cuadro`.
- Formato: `#,0`.
- Fórmula:

```
VAR s = CALCULATE(SUM(hechos_presupuesto_proyectos[importe]), KEEPFILTERS(dim_elemento_pep[tipo_proyecto] = "recarga")) RETURN IF(s <> 0, s)
```

### `Desviación de la recarga €`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. Coste menos presupuesto, solo en los elementos que tienen presupuesto por meses: la recarga anterior no lo tiene repartido y no se compara mes a mes (R6).
- Regla: R6.
- Comprobación del cuadro de mando: tiene fila en `comprobaciones_cuadro`.
- Formato: `#,0`.
- Fórmula:

```
SUMX(VALUES(dim_elemento_pep[elemento_pep]), VAR p = CALCULATE(SUM(hechos_presupuesto_proyectos[importe]), KEEPFILTERS(dim_elemento_pep[tipo_proyecto] = "recarga")) VAR c = [Coste de la recarga €] RETURN IF(ISBLANK(p) || (p = 0 && ISBLANK(c)), BLANK(), c - p))
```

### `Coste por MWh acumulado del año €`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. Gasto del año hasta el mes entre sus MWh (reglas de negocio §6: un mes sin MWh no tiene coste por MWh y se usa el acumulado).
- Regla: §6.
- Comprobación del cuadro de mando: tiene fila en `comprobaciones_cuadro`.
- Formato: `#,0.00`.
- Fórmula:

```
VAR m = MAX(Calendario[primer_dia_mes]) VAR y = YEAR(m) RETURN CALCULATE(DIVIDE(CONVERT([Gasto real €], DOUBLE), [MWh producidos]), REMOVEFILTERS(Calendario), Calendario[anio] = y, Calendario[primer_dia_mes] <= m)
```

### `Días de parada de la recarga`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. Los días de parada solo en los meses con coste de la recarga, para que la tabla de la recarga no traiga los meses sin ella.
- Regla: no cita ninguna en su descripción.
- Formato: `0`.
- Fórmula:

```
IF(NOT ISBLANK([Coste de la recarga €]), [Días de parada])
```

### `Color de la desviación de la recarga`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. Naranja si la recarga cuesta más de lo presupuestado (desfavorable), verde si cuesta menos (favorable) y gris si no hay desviación.
- Regla: no cita ninguna en su descripción.
- Fórmula:

```
VAR d = [Desviación de la recarga €] RETURN SWITCH(TRUE(), d > 0, "#eb6834", d < 0, "#1baf7a", "#52514e")
```

### `Color de la desviación frente al flexible`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. Naranja si la desviación frente al flexible es desfavorable, verde si es favorable y gris si es cero.
- Regla: no cita ninguna en su descripción.
- Fórmula:

```
VAR d = [Desviación frente al flexible €] RETURN SWITCH(TRUE(), d > 0, "#eb6834", d < 0, "#1baf7a", "#52514e")
```

### `Puente del presupuesto al real €`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. El importe de cada paso del puente del presupuesto al real del último año cerrado, con los filtros de mes, centro y partida: producir distinto de lo previsto (el flexible menos el presupuesto, R3 y R4) y lo que queda frente al flexible en las partidas variables, en las de la recarga (escalonadas) y en las fijas. Los cuatro pasos suman el real menos el presupuesto.
- Regla: R3, R4.
- Comprobación del cuadro de mando: tiene fila en `comprobaciones_cuadro`.
- Formato: `#,0`.
- Fórmula:

```
VAR Paso = SELECTEDVALUE(pasos_puente[orden])
VAR T = CALCULATETABLE(desviaciones_ultimo_anio, TREATAS(VALUES(dim_clase_coste[clase_coste]), desviaciones_ultimo_anio[clase_coste]), TREATAS(VALUES(dim_centro_coste[centro_coste]), desviaciones_ultimo_anio[centro_coste]), TREATAS(VALUES(Calendario[primer_dia_mes]), desviaciones_ultimo_anio[mes]))
VAR Grupo = SWITCH(Paso, 3, "variable", 4, "escalonado", 5, "fijo")
VAR Clases = CALCULATETABLE(VALUES(dim_clase_coste[clase_coste]), dim_clase_coste[grupo] = Grupo, REMOVEFILTERS())
RETURN
    SWITCH(Paso,
        2, SUMX(T, desviaciones_ultimo_anio[flexible] - desviaciones_ultimo_anio[presupuesto]),
        SUMX(FILTER(T, desviaciones_ultimo_anio[clase_coste] IN Clases), desviaciones_ultimo_anio[real] - desviaciones_ultimo_anio[flexible]))
```

### `Color del paso del puente`

- Carpeta: 07 Cuadro de mando.
- Qué calcula: Cuadro de mando. El color de cada paso del puente: naranja si sube el gasto (desfavorable), verde si lo baja (favorable) y gris si es cero.
- Regla: no cita ninguna en su descripción.
- Fórmula:

```
VAR d = [Puente del presupuesto al real €] RETURN SWITCH(TRUE(), d > 0, "#eb6834", d < 0, "#1baf7a", "#52514e")
```
