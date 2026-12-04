# Registro de transformaciones

Cada ficha cuenta un cambio en los datos: qué tabla y columna, cómo estaba, por qué se cambió, quién lo aprobó, cómo se comprobó y cómo se deshace. El registro solo acumula: una ficha no se borra ni se reescribe. Si una transformación cambia o se retira, se añade otra ficha que lo dice. Lo escribe scripts/04_transformacion_datos.py la primera vez que aplica cada transformación.

## R-001 · Las cuatro dimensiones del modelo

<!-- transformacion: dimensiones · huella de la regla: a34b360deb27db5a -->

Fecha: 2026-12-01. Transformación T-01 del informe; regla: reglas de transformación §1; diseño D1, D2 y §7.1, paso 7; cruces 1 a 3.

1. **Tabla y columna.** dim_clase_coste.componente_mwh (nueva); dim_centro_coste.nodo (antes nodo_padre), nombre_nodo, raiz y nombre_raiz (nuevas); dim_elemento_pep.nombre_elemento (antes nombre), nombre_proyecto, tipo_proyecto, estado, fecha_liberacion, fecha_fin y presupuesto_vida_proyecto (del proyecto); dim_activo, solo con sus tipos.
2. **Cómo estaba.** Cinco maestros de SAP en CSV, leídos como texto: clases_coste, centros_coste, jerarquia_centros, elementos_pep con proyectos aparte y activos_fijos.
3. **Finalidad.** Dejar las cuatro dimensiones del modelo con las mismas columnas que tendrán en Power BI. El árbol de centros y el proyecto van dentro de su dimensión; componente_mwh dice a cuál de los cuatro componentes del coste por MWh va cada clase.
4. **Decisión.** Reglas de transformación §1, aprobadas por la persona responsable el 01/12/2026; diseño D1 y D2. El componente sale de un diccionario escrito una vez en el script (reglas de negocio §6 («Coste por MWh») y §4; reglas de transformación §1); las clases CL10, CL15, CL20, CL30 quedan sin componente.
5. **Qué se hizo.** Lo hace scripts/04_transformacion_datos.py con este código:

```python
def construir_dimensiones(r, t):
    """Las cuatro dimensiones (reglas de transformación §1): componente_mwh, el árbol aplanado y el proyecto dentro.

    Cruces 1 y 2: centros_coste con jerarquia_centros, por el nodo padre y por el padre del nodo (D1).
    Cruce 3: elementos_pep con proyectos (D2). presupuesto_vida_proyecto es del proyecto entero y no se suma por
    elementos.
    """
    # dim_clase_coste: el componente sale del diccionario de las reglas; una clase sin regla queda vacía y se cuenta
    clases = t["clases_coste"].copy()
    clases["componente_mwh"] = clases["clase_coste"].map(COMPONENTE_MWH)
    r["clases_sin_regla"] = sorted(set(clases["clase_coste"]) - set(COMPONENTE_MWH) - set(CLASES_SIN_COMPONENTE))

    # dim_centro_coste: nodo_padre pasa a nodo; el nodo da su nombre y su padre (la raíz) en dos cruces
    centros = t["centros_coste"].rename(columns={"nodo_padre": "nodo"})
    jer = t["jerarquia_centros"]
    nodos = jer.rename(columns={"nombre": "nombre_nodo", "nodo_padre": "padre_del_nodo", "tipo": "tipo_nodo"})
    centros = cruzar(r, 1, centros, nodos[["nodo", "nombre_nodo", "padre_del_nodo", "tipo_nodo"]])
    raices = jer.rename(columns={"nodo": "raiz", "nombre": "nombre_raiz", "tipo": "tipo_raiz"})
    centros = cruzar(r, 2, centros, raices[["raiz", "nombre_raiz", "tipo_raiz"]])
    r["arbol"] = {"nodos_que_no_son_nodo": int((centros["tipo_nodo"] != "nodo").sum()),
                  "raices_que_no_son_raiz": int((centros["tipo_raiz"] != "raiz").sum())}

    # dim_elemento_pep: el proyecto entra en cada elemento
    elementos = t["elementos_pep"].rename(columns={"nombre": "nombre_elemento"})
    proyectos = t["proyectos"].rename(columns={"nombre": "nombre_proyecto", "tipo": "tipo_proyecto",
                                               "presupuesto": "presupuesto_vida_proyecto"})
    elementos = cruzar(r, 3, elementos, proyectos)

    return {"dim_clase_coste": clases, "dim_centro_coste": centros, "dim_elemento_pep": elementos,
            "dim_activo": t["activos_fijos"].copy()}
```

6. **Quién y con qué permiso.** El script, escrito por el equipo de análisis de datos; las reglas que aplica las aprobó la persona responsable el 01/12/2026.
7. **Comprobación.** 17 clases, 4 sin componente; 3 centros; 7 elementos, 0 sin proyecto; 7 activos con 2.792.130.000,00 € de coste. Cruces 1, 2 y 3 sin filas de más: 3 → 3; 3 → 3; 7 → 7.
8. **Cómo quedó.** data/processed/dim_clase_coste.parquet, dim_centro_coste.parquet, dim_elemento_pep.parquet y dim_activo.parquet.
9. **Cómo deshacer.** Borrar esos cuatro Parquet; data/raw/ no se tocó.

## R-002 · El extracto de los 24 meses en una tabla

<!-- transformacion: extracto · huella de la regla: 04492be8928252af -->

Fecha: 2026-12-01. Transformación T-02 del informe; regla: reglas de transformación §2; diseño D4, D5 y §7.1, pasos 1 a 4; cruce 5.

1. **Tabla y columna.** hechos_extracto: fichero (nueva), elemento_pep_liquidado (nueva), los tipos de cada columna, la columna proyecto quitada.
2. **Cómo estaba.** 24 ficheros extracto_AAAAMM.csv, cada uno con sus apuntes, leídos como texto.
3. **Finalidad.** Juntar el real de SAP en una sola tabla con el nombre de su fichero, para cuadrar cada mes con su fichero. Además, llevar cada apunte de mantenimiento en parada a su recarga.
4. **Decisión.** Reglas de transformación §2, aprobadas el 01/12/2026; diseño D4 (proyecto no entra) y D5 (elemento_pep_liquidado por el documento, cruce 5). Las celdas vacías quedan vacías.
5. **Qué se hizo.** Lo hace scripts/04_transformacion_datos.py con este código:

```python
def construir_extracto(r, t):
    """El extracto (reglas de transformación §2): sin proyecto (D4) y con elemento_pep_liquidado (D5, cruce 5).

    El fichero de cada apunte ya viene de la lectura. Cada CL11 recibe el elemento de la liquidación (CL20) de su
    mismo documento; el resto de apuntes queda vacío.
    """
    df = t["extracto"]
    r["proyecto_vacios_antes_de_quitarlo"] = int(df["proyecto"].isna().sum())
    df = df.drop(columns="proyecto")

    # Las liquidaciones de los documentos que tienen un apunte de mantenimiento en parada, con su elemento
    docs_cl11 = set(df.loc[df["clase_coste"] == CLASE_MANT_PARADA, "documento"])
    liq = df.loc[(df["clase_coste"] == CLASE_LIQUIDACION) & df["documento"].isin(docs_cl11), ["documento", "elemento_pep"]]
    liq = liq.rename(columns={"elemento_pep": "elemento_pep_liquidado"})
    df = cruzar(r, 5, df, liq)
    df["elemento_pep_liquidado"] = df["elemento_pep_liquidado"].where(df["clase_coste"] == CLASE_MANT_PARADA)
    es_cl11 = df["clase_coste"] == CLASE_MANT_PARADA
    r["cl11"] = {"apuntes": int(es_cl11.sum()),
                 "con_liquidacion": int((es_cl11 & df["elemento_pep_liquidado"].notna()).sum()),
                 "sin_liquidacion": sorted(int(x) for x in df.loc[es_cl11 & df["elemento_pep_liquidado"].isna(),
                                                                  "id_apunte"])}
    return df
```

6. **Quién y con qué permiso.** El script, escrito por el equipo de análisis de datos; las reglas que aplica las aprobó la persona responsable el 01/12/2026.
7. **Comprobación.** 911 apuntes y 980.311.169,17 €, los mismos antes y después del cruce 5 (911 → 911 filas). Vacíos: centro_coste 110, elemento_pep 829, activo 801; proyecto traía 829 antes de quitarlo. elemento_pep_liquidado lleno en 4 apuntes.
8. **Cómo quedó.** data/processed/hechos_extracto.parquet, un apunte por fila.
9. **Cómo deshacer.** Borrar ese Parquet; data/raw/ no se tocó.

## R-003 · Los presupuestos pasan a un mes por fila

<!-- transformacion: presupuestos · huella de la regla: e1b56c624ae10f3b -->

Fecha: 2026-12-01. Transformación T-03 del informe; regla: reglas de transformación §3; diseño D3, D7, D10 y §7.1, paso 5; cruce 4.

1. **Tabla y columna.** hechos_presupuesto_gasto y hechos_presupuesto_proyectos: fecha_mes e importe (nuevas), las doce columnas de mes pasadas a filas.
2. **Cómo estaba.** Tres plantillas de Excel en CSV, con un mes en cada columna: el presupuesto de gasto de 2025, el de 2026 y el de proyectos.
3. **Finalidad.** Poder comparar el presupuesto con el real mes a mes, por las mismas dimensiones.
4. **Decisión.** Reglas de transformación §3, aprobadas el 01/12/2026; diseño D3 (los dos de gasto juntos), D7 (año de la liberación del proyecto, cruce 4) y D10 (todo lo que no es clave pasa a filas). Si llega una columna que no es un mes, el script para.
5. **Qué se hizo.** Lo hace scripts/04_transformacion_datos.py con este código:

```python
def a_filas(df, claves, nombre):
    """Pasa un presupuesto de un mes por columna a un mes por fila, con todo lo que no es clave (D10).

    Para si una columna que pasa a filas no está en la lista de los doce meses: no puede formar su fecha.
    """
    otras = [c for c in df.columns if c not in claves]
    fuera = [c for c in otras if c not in MESES]
    if fuera:
        raise Parada(f"{nombre}: la columna {fuera} pasaría a filas y no es un mes de la lista ene a dic; no puede "
                     f"formar su fecha")
    largo = df.melt(id_vars=claves, var_name="mes", value_name="importe")
    largo["num_mes"] = largo["mes"].map({m: i + 1 for i, m in enumerate(MESES)}).astype("int64")
    return largo, otras

def construir_presupuestos(r, t, proyectos):
    """Los presupuestos pasados a filas (reglas de transformación §3), con su fecha_mes.

    Gasto: el año sale del nombre del fichero (2025 o 2026) y los dos se juntan (D3). Proyectos: el año es el de la
    fecha de liberación de su proyecto, que llega por el cruce 4 (D7).
    """
    cambios, salida, controles = [], {}, []
    gasto = []
    for nombre in sorted(k for k in t if k.startswith("presupuesto_gasto_")):
        anio = int(re.search(r"_(\d{4})$", nombre).group(1))
        claves = CLAVES_PRESUPUESTO["presupuesto_gasto"]
        largo, columnas = a_filas(t[nombre], claves, nombre)
        largo, control = tipar(largo, {"importe": "decimal2"}, nombre)
        controles += control
        largo["fecha_mes"] = primer_dia(anio, largo["num_mes"])
        cambios.append(cambio_granularidad(nombre, t[nombre], columnas, largo, claves, control[0]))
        gasto.append(largo)
    df = pd.concat(gasto, ignore_index=True)
    salida["hechos_presupuesto_gasto"] = df.sort_values(CLAVE_SALIDA["hechos_presupuesto_gasto"], kind="stable")

    claves = CLAVES_PRESUPUESTO["presupuesto_proyectos"]
    largo, columnas = a_filas(t["presupuesto_proyectos"], claves, "presupuesto_proyectos")
    largo, control = tipar(largo, {"importe": "decimal2"}, "presupuesto_proyectos")
    controles += control
    cambios.append(cambio_granularidad("presupuesto_proyectos", t["presupuesto_proyectos"], columnas, largo, claves,
                                       control[0]))
    df = cruzar(r, 4, largo, proyectos[["proyecto", "fecha_liberacion"]])
    df["fecha_mes"] = primer_dia(df["fecha_liberacion"].dt.year, df["num_mes"])
    salida["hechos_presupuesto_proyectos"] = df.sort_values(CLAVE_SALIDA["hechos_presupuesto_proyectos"], kind="stable")
    r["cambios_granularidad"] = cambios
    r["controles_presupuestos"] = controles
    return salida
```

6. **Quién y con qué permiso.** El script, escrito por el equipo de análisis de datos; las reglas que aplica las aprobó la persona responsable el 01/12/2026.
7. **Comprobación.** presupuesto_gasto_2025: 13 → 156 filas y 455.456.018,10 €; presupuesto_gasto_2026: 39 → 468 filas y 1.288.406.676,42 €; presupuesto_proyectos: 4 → 48 filas y 79.250.000,00 €. hechos_presupuesto_gasto tiene 624 filas; ninguna fecha_mes vacía.
8. **Cómo quedó.** data/processed/hechos_presupuesto_gasto.parquet y hechos_presupuesto_proyectos.parquet.
9. **Cómo deshacer.** Borrar esos dos Parquet; data/raw/ no se tocó.

## R-004 · La operación y la tabla fiscal junto al Calendario

<!-- transformacion: operacion_fiscal_calendario · huella de la regla: 693a4badf020fd49 -->

Fecha: 2026-12-01. Transformación T-04 del informe; regla: reglas de transformación §4 y §5; diseño D6, §6 y §7.1, pasos 6 y 8.

1. **Tabla y columna.** hechos_operacion (tipos; mes como fecha), hechos_amortizacion_fiscal.fecha_ejercicio (nueva) y calendario (nueva tabla: fecha, anio, mes, primer_dia_mes y mes_cerrado).
2. **Cómo estaba.** operacion_mensual y amortizacion_fiscal en CSV, leídas como texto; el Calendario no existía.
3. **Finalidad.** Dejar la producción y la tabla fiscal con sus tipos, unir la tabla fiscal con el Calendario por el 31 de diciembre de su ejercicio y tener un día por fila para todos los hechos.
4. **Decisión.** Reglas de transformación §4 y §5, aprobadas el 01/12/2026; diseño D6 y §6. Un mes está cerrado si acaba el 31/12/2025 o antes (reglas de negocio §5).
5. **Qué se hizo.** Lo hace scripts/04_transformacion_datos.py con este código:

```python
def construir_calendario(desde, hasta):
    """El Calendario, un día por fila (reglas de transformación §5; diseño §6).

    mes_cerrado es verdadero si el último día del mes es la fecha de referencia o anterior (reglas de negocio §5).
    """
    fecha = pd.Series(pd.date_range(desde, hasta, freq="D"), name="fecha")
    cal = pd.DataFrame({"fecha": fecha, "anio": fecha.dt.year.astype("int64"), "mes": fecha.dt.month.astype("int64")})
    cal["primer_dia_mes"] = primer_dia(cal["anio"], cal["mes"])
    ultimo = cal["primer_dia_mes"] + pd.to_timedelta(fecha.dt.days_in_month - 1, unit="D")
    cal["mes_cerrado"] = ultimo <= pd.Timestamp(FECHA_DATOS)
    return cal
```

6. **Quién y con qué permiso.** El script, escrito por el equipo de análisis de datos; las reglas que aplica las aprobó la persona responsable el 01/12/2026.
7. **Comprobación.** operación: 24 meses, 14.096.476,800 MWh, 802.908.041,23 € de valor de la energía y 80 días de parada. Fiscal: 11 filas, 190.845.555,54 € de contable. Calendario: 1096 días, 36 meses, 731 días de meses cerrados.
8. **Cómo quedó.** data/processed/hechos_operacion.parquet, hechos_amortizacion_fiscal.parquet y calendario.parquet.
9. **Cómo deshacer.** Borrar esos tres Parquet; data/raw/ no se tocó.

## R-005 · El mes cerrado sigue a la fecha de referencia que traen los datos

Fecha: 2026-12-04. Cambia la transformación T-04 (ficha R-004); regla: reglas de negocio 1.10, §5, «Fechas»; reglas de transformación 1.1, §5. Ficha escrita a mano: la huella de la regla no cambia, porque con los datos de hoy la fecha sigue siendo el 31/12/2025.

1. **Tabla y columna.** calendario.mes_cerrado; también la fecha_datos de los JSON de los scripts 01, 02, 03, 04 y 06.
2. **Cómo estaba.** La fecha de referencia estaba escrita en cada script: el 31/12/2025. Un mes estaba cerrado si acababa ese día o antes.
3. **Finalidad.** Que el cierre de cada mes se haga sin tocar el código: la fecha la dan los extractos que llegan.
4. **Decisión.** Reglas de negocio 1.10, §5, aprobadas por la persona responsable el 04/12/2026: la fecha de referencia es el último día del mes del último extracto de SAP, contrastada con el corte del manifiesto; un mes está cerrado si es el de la fecha de referencia o anterior.
5. **Qué se hizo.** scripts/fecha_cierre.py saca la fecha del último extracto_AAAAMM.csv y para si el manifiesto declara otro corte. scripts/04_transformacion_datos.py la pasa a construir_calendario(desde, hasta, referencia), que marca mes_cerrado con ella.
6. **Quién y con qué permiso.** El equipo de análisis de datos, con el permiso de la persona responsable del 04/12/2026 para el cierre de cada mes.
7. **Comprobación.** Con los datos de hoy, las diez tablas de data/processed/ tienen la misma huella que antes del cambio y el Calendario sigue con 731 días de meses cerrados. En una copia del caso con la entrega de noviembre, el Calendario cierra 23 meses (tests/probar_cierre_simulado.py).
8. **Cómo quedó.** data/processed/calendario.parquet, igual que antes con los datos de hoy.
9. **Cómo deshacer.** Volver a escribir la fecha en los scripts desde git; data/raw/ no se tocó.


## R-006 · El impuesto del 7 % de 2024 con la base reducida por la norma

Fecha: 2026-12-04. Cambian los datos de entrada, no una transformación; regla: reglas de negocio 1.11, §6, «El impuesto del 7 % en 2024». Ficha escrita a mano: la huella de las reglas de transformación no cambia.

1. **Tabla y columna.** data/raw/extracto_202401.csv, extracto_202402.csv, extracto_202404.csv, extracto_202405.csv y extracto_202406.csv, columna importe de los apuntes de la clase CL03; su copia en Excel y data/raw/manifest.json. De ahí, hechos_extracto.importe en data/processed/.
2. **Cómo estaba.** El impuesto del 7 % se aplicaba sobre el valor entero de la energía los 24 meses: 4.420.158,47 € de más en los cinco meses con producción del primer semestre de 2024. Marzo de 2024 no tuvo producción.
3. **Finalidad.** Que el gasto de 2024 siga la norma: el Real Decreto-ley 8/2023 reduce la base a la mitad de enero a marzo de 2024 y en una cuarta parte de abril a junio.
4. **Decisión.** La persona responsable, el 04/12/2026, al aprobar los cambios de la versión 1.1. Lo señaló una revisión externa.
5. **Qué se hizo.** Los datos se generaron de nuevo con la base reducida en esos seis meses, con su prueba en rojo antes. La entrega nueva sustituye a los cinco extractos y al manifiesto. Los ficheros anteriores quedan en la versión 1.0 del repositorio. Después se ejecutaron los scripts 01 a 06.
6. **Quién y con qué permiso.** El equipo de análisis de datos, con el permiso de la persona responsable del 04/12/2026.
7. **Comprobación.** Comparada fichero a fichero, la entrega nueva solo cambia las cinco filas del impuesto. El total del extracto, 975.891.010,70 €, se rehízo con el módulo csv y Decimal sobre data/raw/: 4.420.158,47 € menos que antes, la misma cifra calculada a mano desde el valor de la energía de cada mes. De las 70 cifras de los indicadores cambian siete por esta entrega: el total del extracto y las del coste del MWh de 2024 y su subida.
8. **Cómo quedó.** data/processed/hechos_extracto.parquet y los informes de cada paso, regenerados.
9. **Cómo deshacer.** Devolver a data/raw/ los ficheros de la versión 1.0 del repositorio y ejecutar los scripts 01 a 06.
