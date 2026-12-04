"""Rehace en Python las diez tablas del modelo de Power BI, la segunda vía contra la que se cuadra Power BI.

Método: transformacion-datos, con los controles de integracion-datos en los cruces 1 a 5 del plan aprobado.
Especificación: docs/negocio/reglas-transformacion.md (versión 1.0, aprobada el 01/12/2026), con el diseño
de docs/modelo/modelo-datos.md (§3 las tablas, §6 el Calendario, §7.1 los pasos de Power Query, §8 el plan
de cruces y §9 las decisiones D1 a D10).

Entrada: los CSV de data/raw/, leídos como texto en UTF-8 (el extracto son los ficheros extracto_AAAAMM.csv; la carpeta
excel/ no se lee). Antes lee informes/calidad-datos.json (las huellas de entrada; lo deja scripts/02_calidad_datos.py) e
informes/modelado-datos.json (el plan de cruces, el Calendario y las exclusiones; lo deja scripts/03_modelado_datos.py).
Los dos tienen que ser posteriores a su script.
Salida: diez Parquet en data/processed/, informes/transformacion-datos.json, generado de él
informes/transformacion-datos.md, y las fichas nuevas de docs/modelo/registro-transformaciones.md.

No calcula desviaciones, presupuesto flexible, coste por MWh ni cuadres: son del análisis de cada pregunta.
Sale con 0 si termina (OK o AVISO), con 1 si para por una de sus reglas (PARADO) y con 2 si falla (ERROR).
Uso:
    python -W error scripts/04_transformacion_datos.py
    (con --caso RUTA trabaja sobre otra carpeta con la misma estructura, como hace su prueba)
"""

import argparse
import hashlib
import inspect
import json
import platform
import re
import sys
import time
import traceback
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

# La fecha de cierre sale de los extractos que han llegado (reglas de negocio 1.10, §5); el módulo vive junto a este
# script
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fecha_cierre  # noqa: E402

# =====================================================================================================================
# 1. Configuración, copiada de las reglas de transformación, las reglas de negocio y el diseño
# =====================================================================================================================

# Versión del método con que se escribió el script
VERSION_METODO = "20/11/2026"

# 1.1 Meses de las plantillas. La fecha de referencia no se escribe aquí: es la del último extracto de data/raw/,
# contrastada con el corte del manifiesto (reglas de negocio §5); la fija ejecutar()
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]   # diseño §7.1, paso 5

# 1.2 El componente del coste por MWh de cada clase (reglas de negocio §6, «Coste por MWh», y §4; reglas de
# transformación §1). Las cuatro clases de proyecto o de balance no llegan a un centro y quedan sin componente.
COMPONENTE_MWH = {
    "CL04": "combustible",
    "CL01": "tributos", "CL02": "tributos", "CL03": "tributos", "CL05": "tributos", "CL06": "tributos",
    "CL07": "operacion_mantenimiento", "CL08": "operacion_mantenimiento", "CL09": "operacion_mantenimiento",
    "CL11": "operacion_mantenimiento",
    "CL12": "amortizacion", "CL13": "amortizacion", "CL14": "amortizacion",
}
CLASES_SIN_COMPONENTE = ["CL10", "CL15", "CL20", "CL30"]
FUENTE_COMPONENTE = "reglas de negocio §6 («Coste por MWh») y §4; reglas de transformación §1"

# 1.3 Las clases que nombran las reglas (reglas de negocio §3, §5 y §6)
CLASE_MANT_PARADA = "CL11"
CLASE_LIQUIDACION = "CL20"
CLASES_AMORTIZACION = ["CL12", "CL13"]

# 1.4 Los tipos de cada columna, los del diccionario del origen (tipo_declarado de
# docs/fuentes/diccionario-datos-origen.json; diseño §7.1, paso 2)
TEXTO, ENTERO, FECHA = "texto", "entero", "fecha"
TIPOS = {
    "jerarquia_centros": {"nodo": TEXTO, "nodo_padre": TEXTO, "nombre": TEXTO, "tipo": TEXTO},
    "centros_coste": {"centro_coste": TEXTO, "nombre": TEXTO, "nodo_padre": TEXTO, "responsable": TEXTO,
                      "valido_desde": FECHA, "valido_hasta": FECHA, "centro_beneficio": TEXTO},
    "clases_coste": {"clase_coste": TEXTO, "nombre": TEXTO, "grupo": TEXTO, "tributo": TEXTO, "inductor": TEXTO},
    "proyectos": {"proyecto": TEXTO, "nombre": TEXTO, "tipo": TEXTO, "estado": TEXTO, "fecha_liberacion": FECHA,
                  "fecha_fin": FECHA, "presupuesto": "decimal2"},
    "elementos_pep": {"elemento_pep": TEXTO, "proyecto": TEXTO, "nombre": TEXTO, "receptor": TEXTO,
                      "porcentaje": ENTERO},
    "activos_fijos": {"activo": TEXTO, "nombre": TEXTO, "clase": TEXTO, "fecha_alta": FECHA, "coste": "decimal2",
                      "pendiente_1_1_2024": "decimal2", "fecha_fin_amortizacion": FECHA,
                      "fiscal_acumulada_1_1_2024": "decimal2"},
    "amortizacion_fiscal": {"activo": TEXTO, "ejercicio": ENTERO, "contable": "decimal2", "fiscal_maxima": "decimal2",
                            "fiscal": "decimal2", "ajuste": "decimal2"},
    "operacion_mensual": {"mes": FECHA, "dias_parada": ENTERO, "horas_disponibles": ENTERO, "factor_carga": "decimal4",
                          "mwh_brutos": "decimal3", "precio_eur_mwh": "decimal2", "valor_energia": "decimal2"},
    "extracto": {"id_apunte": ENTERO, "sociedad": TEXTO, "area_costes": TEXTO, "ejercicio": ENTERO, "periodo": ENTERO,
                 "documento": TEXTO, "posicion": ENTERO, "fecha_contabilizacion": FECHA, "clase_coste": TEXTO,
                 "centro_coste": TEXTO, "elemento_pep": TEXTO, "proyecto": TEXTO, "activo": TEXTO, "texto": TEXTO,
                 "importe": "decimal2", "moneda": TEXTO, "origen": TEXTO},
}
CLAVES_PRESUPUESTO = {"presupuesto_gasto": ["escenario", "clase_coste", "centro_coste"],   # diseño D10
                      "presupuesto_proyectos": ["proyecto", "elemento_pep"]}

# 1.5 Las diez tablas de salida: qué es una fila y sus columnas, con el nombre y el orden del diseño §3.2
SALIDAS = {
    "dim_clase_coste": {"fila": "una clase de coste",
                        "columnas": ["clase_coste", "nombre", "grupo", "tributo", "inductor", "componente_mwh"]},
    "dim_centro_coste": {"fila": "un centro de coste, con su nodo y su raíz del árbol",
                         "columnas": ["centro_coste", "nombre", "responsable", "valido_desde", "valido_hasta",
                                      "centro_beneficio", "nodo", "nombre_nodo", "raiz", "nombre_raiz"]},
    "dim_elemento_pep": {"fila": "un elemento de proyecto, con los datos de su proyecto",
                         "columnas": ["elemento_pep", "nombre_elemento", "receptor", "porcentaje", "proyecto",
                                      "nombre_proyecto", "tipo_proyecto", "estado", "fecha_liberacion", "fecha_fin",
                                      "presupuesto_vida_proyecto"]},
    "dim_activo": {"fila": "un activo",
                   "columnas": ["activo", "nombre", "clase", "fecha_alta", "coste", "pendiente_1_1_2024",
                                "fecha_fin_amortizacion", "fiscal_acumulada_1_1_2024"]},
    "hechos_extracto": {"fila": "un apunte del extracto de SAP",
                        "columnas": ["id_apunte", "sociedad", "area_costes", "ejercicio", "periodo", "documento",
                                     "posicion", "fecha_contabilizacion", "clase_coste", "centro_coste", "elemento_pep",
                                     "activo", "texto", "importe", "moneda", "origen", "fichero",
                                     "elemento_pep_liquidado"]},
    "hechos_presupuesto_gasto": {"fila": "un escenario, una clase de coste y un centro en un mes",
                                 "columnas": ["escenario", "clase_coste", "centro_coste", "fecha_mes", "importe"]},
    "hechos_presupuesto_proyectos": {"fila": "un elemento de proyecto en un mes",
                                     "columnas": ["proyecto", "elemento_pep", "fecha_mes", "importe"]},
    "hechos_operacion": {"fila": "un mes de operación de la planta",
                         "columnas": ["mes", "dias_parada", "horas_disponibles", "factor_carga", "mwh_brutos",
                                      "precio_eur_mwh", "valor_energia"]},
    "hechos_amortizacion_fiscal": {"fila": "un activo en un ejercicio fiscal",
                                   "columnas": ["activo", "ejercicio", "contable", "fiscal_maxima", "fiscal", "ajuste",
                                                "fecha_ejercicio"]},
    "calendario": {"fila": "un día", "columnas": ["fecha", "anio", "mes", "primer_dia_mes", "mes_cerrado"]},
}
CLAVE_SALIDA = {"dim_clase_coste": ["clase_coste"], "dim_centro_coste": ["centro_coste"],
                "dim_elemento_pep": ["elemento_pep"], "dim_activo": ["activo"], "hechos_extracto": ["id_apunte"],
                "hechos_presupuesto_gasto": ["escenario", "clase_coste", "centro_coste", "fecha_mes"],
                "hechos_presupuesto_proyectos": ["proyecto", "elemento_pep", "fecha_mes"],
                "hechos_operacion": ["mes"], "hechos_amortizacion_fiscal": ["activo", "ejercicio"],
                "calendario": ["fecha"]}

# 1.6 Los cruces 1 a 5 del plan (diseño §8). El script comprueba que son los del plan_cruces aprobado de
# informes/modelado-datos.json; `columnas` dice con qué columnas los hace este script.
CRUCES = {
    1: {"fase": "transformacion", "partida": "centros_coste", "se_une": "jerarquia_centros",
        "clave_partida": ["nodo_padre"], "clave_une": ["nodo"], "cardinalidad": "N:1", "tipo_cruce": "left",
        "columnas": ("nodo", "nodo"), "magnitudes": [], "sin_pareja": "pendiente"},
    2: {"fase": "transformacion", "partida": "resultado del cruce 1", "se_une": "jerarquia_centros",
        "clave_partida": ["nodo_padre del nodo"], "clave_une": ["nodo"], "cardinalidad": "N:1", "tipo_cruce": "left",
        "columnas": ("padre_del_nodo", "raiz"), "magnitudes": [], "sin_pareja": "pendiente"},
    3: {"fase": "transformacion", "partida": "elementos_pep", "se_une": "proyectos", "clave_partida": ["proyecto"],
        "clave_une": ["proyecto"], "cardinalidad": "N:1", "tipo_cruce": "left", "columnas": ("proyecto", "proyecto"),
        "magnitudes": ["porcentaje"], "sin_pareja": "pendiente"},
    4: {"fase": "transformacion", "partida": "presupuesto_proyectos pasado a filas", "se_une": "proyectos",
        "clave_partida": ["proyecto"], "clave_une": ["proyecto"], "cardinalidad": "N:1", "tipo_cruce": "left",
        "columnas": ("proyecto", "proyecto"), "magnitudes": ["importe"], "sin_pareja": "pendiente"},
    5: {"fase": "transformacion", "partida": "extracto",
        "se_une": "liquidaciones de los documentos con mantenimiento en parada", "clave_partida": ["documento"],
        "clave_une": ["documento"], "cardinalidad": "N:1", "tipo_cruce": "left", "columnas": ("documento", "documento"),
        "magnitudes": ["importe"], "sin_pareja": "esperada: solo los documentos con mantenimiento en parada tienen pareja"},
}
CAMPOS_DEL_PLAN = ["fase", "partida", "se_une", "clave_partida", "clave_une", "cardinalidad", "tipo_cruce"]

# 1.7 Lo que dice cada transformación, para su ficha del registro y su huella de regla
TRANSFORMACIONES = {
    "dimensiones": {"id": "T-01", "titulo": "Las cuatro dimensiones del modelo",
                    "regla": "reglas de transformación §1; diseño D1, D2 y §7.1, paso 7; cruces 1 a 3",
                    "tablas": ["dim_clase_coste", "dim_centro_coste", "dim_elemento_pep", "dim_activo"]},
    "extracto": {"id": "T-02", "titulo": "El extracto de los 24 meses en una tabla",
                 "regla": "reglas de transformación §2; diseño D4, D5 y §7.1, pasos 1 a 4; cruce 5",
                 "tablas": ["hechos_extracto"]},
    "presupuestos": {"id": "T-03", "titulo": "Los presupuestos, de un mes por columna a un mes por fila",
                     "regla": "reglas de transformación §3; diseño D3, D7, D10 y §7.1, paso 5; cruce 4",
                     "tablas": ["hechos_presupuesto_gasto", "hechos_presupuesto_proyectos"]},
    "operacion_fiscal_calendario": {"id": "T-04", "titulo": "La operación, la tabla fiscal y el Calendario",
                                    "regla": "reglas de transformación §4 y §5; diseño D6, §6 y §7.1, pasos 6 y 8",
                                    "tablas": ["hechos_operacion", "hechos_amortizacion_fiscal", "calendario"]},
}
REGLAS_DE_CADA_TRANSFORMACION = {
    "dimensiones": {"componente": COMPONENTE_MWH, "sin_componente": CLASES_SIN_COMPONENTE,
                    "salidas": {k: SALIDAS[k] for k in TRANSFORMACIONES["dimensiones"]["tablas"]},
                    "cruces": {k: CRUCES[k] for k in (1, 2, 3)}},
    "extracto": {"tipos": TIPOS["extracto"], "salidas": SALIDAS["hechos_extracto"], "cruce": CRUCES[5],
                 "clases": [CLASE_MANT_PARADA, CLASE_LIQUIDACION]},
    "presupuestos": {"meses": MESES, "claves": CLAVES_PRESUPUESTO, "cruce": CRUCES[4],
                     "salidas": {k: SALIDAS[k] for k in TRANSFORMACIONES["presupuestos"]["tablas"]}},
    "operacion_fiscal_calendario": {"tipos": {k: TIPOS[k] for k in ("operacion_mensual", "amortizacion_fiscal")},
                                    "fecha_datos": None,     # la fecha de cierre; la pone ejecutar()
                                    "salidas": {k: SALIDAS[k] for k in
                                                TRANSFORMACIONES["operacion_fiscal_calendario"]["tablas"]}},
}

TEORIA = [
    {"apartado": "de ancho a largo: melt",
     "para": "pasar los presupuestos a filas con id_vars igual a las claves, sin value_vars: todo lo que no es clave "
             "pasa a filas, como «Anular dinamización de otras columnas» (D10)"},
    {"apartado": "cambiar el nivel y reglas comunes",
     "para": "cuadrar filas y sumas antes y después del paso a filas y de cada cruce; los niveles (factor de carga, "
             "precio, saldos de activo) se guardan sin sumarlos entre fechas"},
    {"apartado": "granularidad, auditoría y controles del cruce",
     "para": "declarar clave y cardinalidad del plan; auditar repetidas, nulos, formato y huérfanas; cruzar con "
             "validate e indicator"},
    {"apartado": "crear y cargar fechas",
     "para": "leer las fechas con su formato ISO (%Y-%m-%d) y formar el primer día del mes con el año y el número del mes"},
    {"apartado": "escalas de medida y tipos de variable",
     "para": "componente_mwh es una categórica sin orden; mes_cerrado, una marca de verdadero o falso; los importes, "
             "magnitudes en euros con dos decimales"},
]


class Parada(Exception):
    """El script para a propósito por una de sus reglas; el JSON queda en PARADO."""


# =====================================================================================================================
# 2. Lectura, huellas y tipos
# =====================================================================================================================

def huella(ruta):
    """Huella SHA-256 de un fichero."""
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def huellas_raw(raw):
    """Huellas de los CSV de data/raw/ (sin la carpeta excel/), con la ruta relativa al caso."""
    return {f"data/raw/{p.name}": huella(p) for p in sorted(raw.glob("*.csv"))}


def leer(ruta):
    """Lee un CSV como texto en UTF-8: los códigos quedan como texto y las celdas vacías como texto vacío."""
    return pd.read_csv(ruta, dtype=str, keep_default_na=False, encoding="utf-8")


def unidades(texto, decimales):
    """Un importe de texto en unidades enteras (céntimos, milésimas), redondeando la mitad hacia arriba."""
    return int(Decimal(texto).scaleb(decimales).to_integral_value(rounding=ROUND_HALF_UP))


def importe_texto(total, decimales):
    """Unas unidades enteras escritas como importe de texto con sus decimales, para el JSON."""
    return str(Decimal(total).scaleb(-decimales).quantize(Decimal(1).scaleb(-decimales)))


def suma_unidades(serie, decimales):
    """Suma exacta en unidades enteras de una columna guardada en euros (o MWh) como número; los vacíos no cuentan."""
    llenos = serie.dropna().to_numpy(dtype="float64")
    return int(np.rint(llenos * 10 ** decimales).astype("int64").sum())


def tipar(df, tipos, tabla):
    """Pone a cada columna el tipo del diccionario y deja las celdas vacías como nulo.

    Devuelve la tabla tipada y un control por columna: celdas vacías antes y nulos después; en las magnitudes, la suma
    del texto con Decimal y la suma de lo guardado en unidades enteras.
    """
    df = df.copy()
    controles = []
    for col, tipo in tipos.items():
        s = df[col]
        vacias = int((s == "").sum())
        control = {"tabla": tabla, "columna": col, "tipo": tipo, "vacias_antes": vacias}
        if tipo == TEXTO:
            df[col] = s.mask(s == "")
        elif tipo == ENTERO:
            df[col] = pd.array([int(v) if v != "" else None for v in s], dtype="Int64")
        elif tipo == FECHA:
            df[col] = pd.to_datetime(s.mask(s == ""), format="%Y-%m-%d")
        else:
            n = int(tipo.removeprefix("decimal"))
            enteros = [unidades(v, n) if v != "" else None for v in s]
            df[col] = pd.Series([np.nan if u is None else u / 10 ** n for u in enteros], index=df.index,
                                dtype="float64")
            suma_texto = sum((Decimal(v) for v in s if v != ""), Decimal(0))
            suma_guardada = Decimal(sum(u for u in enteros if u is not None)).scaleb(-n)
            control |= {"decimales": n, "suma_texto": str(suma_texto),
                        "suma_guardada": importe_texto(suma_unidades(df[col], n), n),
                        "suma_igual": suma_texto == suma_guardada}
        control["nulos_despues"] = int(df[col].isna().sum())
        controles.append(control)
    return df, controles


def leer_tablas(raw):
    """Las tablas de texto: las maestras, los presupuestos y el extracto apilado con el nombre de su fichero."""
    t = {n: leer(raw / f"{n}.csv") for n in TIPOS if n != "extracto"}
    for p in sorted(raw.glob("presupuesto_*.csv")):
        t[p.stem] = leer(p)
    partes = []
    for p in sorted(raw.glob("extracto_*.csv")):
        df = leer(p)
        df["fichero"] = p.name
        partes.append(df)
    t["extracto"] = pd.concat(partes, ignore_index=True)
    return t


# =====================================================================================================================
# 3. El cruce con los controles de integracion-datos
# =====================================================================================================================

def formato_clave(serie):
    """Tipo y espacios de los valores llenos de una clave, para comparar el formato de los dos lados."""
    llenos = serie.dropna().astype(str)
    return {"tipo": str(serie.dtype), "con_espacios": int((llenos != llenos.str.strip()).sum())}


def parar(entrada, motivo):
    """Apunta en el cruce por qué para, marca que no se hizo y para el script."""
    entrada["motivo_parada"] = motivo
    entrada["hecho"] = entrada["motivo_parada"] is None
    raise Parada(f"cruce {entrada['orden']}: {motivo}") from None


def cruzar(r, orden, df, maestro):
    """Cruza `df` (la partida) con `maestro` por la izquierda, N:1, con la auditoría previa y el control posterior.

    Registra el cruce en r["cruces"]. Para si el maestro trae claves repetidas, si el formato de la clave no es igual a
    los dos lados, si validate falla o si cambian las filas o una magnitud de control. Si validate falla, rehace el
    cruce sin validar solo para medir cuántas filas crecen y no lo guarda.
    """
    c = CRUCES[orden]
    izq, der = c["columnas"]
    claves_izq, claves_der = df[izq], maestro[der]
    repetidas = maestro[maestro[der].duplicated(keep=False)]
    huerfanas = df[claves_izq.notna() & ~claves_izq.isin(claves_der)]
    fmt_izq, fmt_der = formato_clave(claves_izq), formato_clave(claves_der)
    formato_igual = (fmt_izq["tipo"] == fmt_der["tipo"]) and fmt_izq["con_espacios"] == 0 and fmt_der["con_espacios"] == 0
    peso = []
    for m in c["magnitudes"]:
        total = df[m].sum()
        peso.append({"magnitud": m, "pct": round(float(huerfanas[m].sum() / total * 100), 2) if total else None})
    entrada = {
        "orden": orden, "partida": c["partida"], "se_une": c["se_une"], "clave": [c["clave_partida"][0], c["clave_une"][0]],
        "columnas_del_script": [izq, der], "tipo_cruce": c["tipo_cruce"], "cardinalidad_esperada": c["cardinalidad"],
        "cardinalidad_observada": None, "maestro_unico_sin_nulos": None,
        "repetidas_maestro": {"claves": int(repetidas[der].nunique()), "filas": len(repetidas),
                              "ejemplos": sorted(repetidas[der].astype(str).unique())[:10]},
        "claves_nulas": {"partida": int(claves_izq.isna().sum()), "se_une": int(claves_der.isna().sum())},
        "formato": {"partida": fmt_izq, "se_une": fmt_der}, "formato_igual": formato_igual,
        "huerfanas_partida": {"claves": int(huerfanas[izq].nunique()), "filas": len(huerfanas), "peso": peso,
                              "ejemplos": sorted(huerfanas[izq].astype(str).unique())[:10]},
        "huerfanas_maestro": {"claves": int((~claves_der.isin(claves_izq)).sum())},
        "sin_pareja": c["sin_pareja"], "filas_antes": len(df), "filas_despues": None, "indicador": None,
        "sumas_control": [], "error_validate": None, "hecho": None, "motivo_parada": None}
    entrada["maestro_unico_sin_nulos"] = entrada["repetidas_maestro"]["filas"] == 0 and entrada["claves_nulas"]["se_une"] == 0
    r["cruces"].append(entrada)

    # Auditoría previa: el formato distinto para antes de cruzar (integracion-datos §3)
    if not formato_igual:
        parar(entrada, f"la clave no tiene el mismo formato a los dos lados: {fmt_izq} frente a {fmt_der}")

    # El cruce, validando la cardinalidad; si validate falla, se mide sin validar y no se guarda nada
    try:
        res = df.merge(maestro, how="left", left_on=izq, right_on=der, validate="many_to_one", indicator=True,
                       suffixes=("", "_maestro"))
    except pd.errors.MergeError as error:
        medida = df.merge(maestro, how="left", left_on=izq, right_on=der, suffixes=("", "_maestro"))
        entrada |= {"error_validate": str(error), "filas_despues": len(medida), "cardinalidad_observada": "N:N"}
        parar(entrada, f"validate falla: {error}. Sin validar, las filas pasan de {len(df)} a {len(medida)} por "
                       f"las claves repetidas del maestro {entrada['repetidas_maestro']['ejemplos']}")

    # Control posterior: filas y magnitudes de la partida antes y después
    indicador = res["_merge"].value_counts()
    entrada["indicador"] = {k: int(indicador.get(k, 0)) for k in ("both", "left_only", "right_only")}
    entrada["filas_despues"] = len(res)
    entrada["cardinalidad_observada"] = "N:1"
    for m in c["magnitudes"]:
        antes, despues = df[m].sum(), res[m].sum()
        entrada["sumas_control"].append({"magnitud": m, "antes": float(antes), "despues": float(despues),
                                         "coincide": bool(np.isclose(antes, despues, rtol=0, atol=1e-6))})
    cambia = len(res) != len(df) or not all(s["coincide"] for s in entrada["sumas_control"])
    if cambia:
        parar(entrada, f"las filas pasan de {len(df)} a {len(res)} o cambia una magnitud de control")
    entrada["hecho"] = entrada["motivo_parada"] is None
    return res.drop(columns="_merge")


# =====================================================================================================================
# 4. Las transformaciones
# =====================================================================================================================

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


def primer_dia(anios, meses):
    """El primer día de cada mes, a partir de dos columnas con el año y el número del mes."""
    return pd.to_datetime(pd.DataFrame({"year": anios, "month": meses, "day": 1}))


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


def cambio_granularidad(nombre, ancho, columnas, largo, claves, control):
    """Filas y suma de un presupuesto antes (texto de las celdas, con Decimal) y después (lo guardado)."""
    antes = sum((Decimal(v) for c in columnas for v in ancho[c] if v != ""), Decimal(0))
    despues = Decimal(suma_unidades(largo["importe"], 2)).scaleb(-2)
    return {"tabla": nombre, "antes": "una fila por " + ", ".join(claves) + ", con los meses en columnas",
            "despues": "una fila por " + ", ".join(claves) + " y mes", "filas_antes": len(ancho), "filas_despues": len(largo),
            "columnas_a_filas": len(columnas), "celdas_de_mes_vacias": control["vacias_antes"],
            "sumas_control": [{"magnitud": "importe", "antes": str(antes), "despues": importe_texto(suma_unidades(
                largo["importe"], 2), 2), "coincide": antes == despues}]}


def construir_calendario(desde, hasta, referencia):
    """El Calendario, un día por fila (reglas de transformación §5; diseño §6).

    mes_cerrado es verdadero si el último día del mes es la fecha de referencia o anterior (reglas de negocio §5).
    """
    fecha = pd.Series(pd.date_range(desde, hasta, freq="D"), name="fecha")
    cal = pd.DataFrame({"fecha": fecha, "anio": fecha.dt.year.astype("int64"), "mes": fecha.dt.month.astype("int64")})
    cal["primer_dia_mes"] = primer_dia(cal["anio"], cal["mes"])
    ultimo = cal["primer_dia_mes"] + pd.to_timedelta(fecha.dt.days_in_month - 1, unit="D")
    cal["mes_cerrado"] = ultimo <= pd.Timestamp(referencia)
    return cal


# =====================================================================================================================
# 5. Cifras, exclusiones y validaciones
# =====================================================================================================================

def cifras(sal, n_ficheros):
    """Las cifras de control de las diez tablas, sumadas en unidades enteras."""
    ext, clases = sal["hechos_extracto"], sal["dim_clase_coste"]
    centros = ext[ext["centro_coste"].notna()]
    comp = centros["clase_coste"].map(dict(zip(clases["clase_coste"], clases["componente_mwh"])))
    por_comp = {}
    for k in sorted(comp.fillna("sin_componente").unique()):
        filas = centros[comp.fillna("sin_componente") == k]
        por_comp[k] = {"apuntes": len(filas), "importe": importe_texto(suma_unidades(filas["importe"], 2), 2)}
    pg, pp = sal["hechos_presupuesto_gasto"], sal["hechos_presupuesto_proyectos"]
    anio_pg = pg["fecha_mes"].dt.year.astype(str)
    liq = ext[ext["elemento_pep_liquidado"].notna()]
    anios_pp = {k: sorted({int(a) for a in g.dt.year}) for k, g in pp.groupby("proyecto")["fecha_mes"]}
    op, af, cal = sal["hechos_operacion"], sal["hechos_amortizacion_fiscal"], sal["calendario"]
    dc = sal["dim_centro_coste"]
    return {
        "dimensiones": {
            "dim_clase_coste": {"filas": len(clases),
                                "componente_vacio": sorted(clases.loc[clases["componente_mwh"].isna(), "clase_coste"])},
            "dim_centro_coste": {"filas": len(dc), "arbol": {c: [n, rz] for c, n, rz in
                                                             zip(dc["centro_coste"], dc["nodo"], dc["raiz"])}},
            "dim_elemento_pep": {"filas": len(sal["dim_elemento_pep"]),
                                 "sin_proyecto": int(sal["dim_elemento_pep"]["nombre_proyecto"].isna().sum())},
            "dim_activo": {"filas": len(sal["dim_activo"]),
                           "coste": importe_texto(suma_unidades(sal["dim_activo"]["coste"], 2), 2)}},
        "hechos_extracto": {"ficheros": n_ficheros, "filas": len(ext),
                            "importe": importe_texto(suma_unidades(ext["importe"], 2), 2),
                            "vacios": {c: int(ext[c].isna().sum()) for c in ("centro_coste", "elemento_pep", "activo")},
                            "elemento_pep_liquidado": dict(sorted(zip(liq["documento"], liq["elemento_pep_liquidado"])))},
        "apuntes_a_centros": {"apuntes": len(centros), "importe": importe_texto(suma_unidades(centros["importe"], 2), 2)},
        "componente_mwh": por_comp,
        "hechos_presupuesto_gasto": {
            "filas": len(pg),
            "por_anio": {a: {"filas": int((anio_pg == a).sum()),
                             "importe": importe_texto(suma_unidades(pg.loc[anio_pg == a, "importe"], 2), 2)}
                         for a in sorted(anio_pg.unique())},
            "escenarios_por_anio": {a: {e: importe_texto(suma_unidades(pg.loc[(anio_pg == a) & (pg["escenario"] == e),
                                                                             "importe"], 2), 2)
                                        for e in sorted(pg.loc[anio_pg == a, "escenario"].unique())}
                                    for a in sorted(anio_pg.unique())}},
        "hechos_presupuesto_proyectos": {
            "filas": len(pp), "importe": importe_texto(suma_unidades(pp["importe"], 2), 2),
            "anio_por_proyecto": {k: (v[0] if len(v) == 1 else v) for k, v in anios_pp.items()}},
        "hechos_operacion": {"filas": len(op), "mwh_brutos": importe_texto(suma_unidades(op["mwh_brutos"], 3), 3),
                             "valor_energia": importe_texto(suma_unidades(op["valor_energia"], 2), 2),
                             "dias_parada": int(op["dias_parada"].sum())},
        "hechos_amortizacion_fiscal": {"filas": len(af), **{c: importe_texto(suma_unidades(af[c], 2), 2)
                                                            for c in ("contable", "fiscal", "ajuste")}},
        "calendario": {"dias": len(cal), "meses": int(cal["primer_dia_mes"].nunique()),
                       "dias_meses_cerrados": int(cal["mes_cerrado"].sum()),
                       "desde": cal["fecha"].min().date().isoformat(), "hasta": cal["fecha"].max().date().isoformat()},
    }


def contar_exclusiones(sal, suyas, proyectos):
    """El registro de exclusiones (reglas de transformación §6), contado en las tablas de esta fase.

    Ninguna quita filas. Cada clase se compara con su cifra de informes/modelado-datos.json.
    """
    ext, cal = sal["hechos_extracto"], sal["calendario"]
    pg, pp, op = sal["hechos_presupuesto_gasto"], sal["hechos_presupuesto_proyectos"], sal["hechos_operacion"]
    mes_apunte = ext["fecha_contabilizacion"].dt.to_period("M")
    centros = ext["centro_coste"].notna()
    cerrados = cal.loc[cal["mes_cerrado"], "primer_dia_mes"].dt.to_period("M").unique()
    abiertos = cal.loc[~cal["mes_cerrado"], "primer_dia_mes"].dt.to_period("M").unique()

    # EX-01: el presupuesto de los meses sin real; EX-02: los apuntes a centros de años sin presupuesto de gasto
    p_abierto = pg["fecha_mes"].dt.to_period("M").isin(abiertos)
    anios_con_presupuesto = set(pg["fecha_mes"].dt.year)
    ex02 = centros & ~ext["fecha_contabilizacion"].dt.year.isin(anios_con_presupuesto)
    # EX-03: los apuntes a centros de los meses sin MWh; EX-04: los apuntes que no van a un centro
    sin_mwh = op.loc[op["mwh_brutos"] == 0, "mes"].dt.to_period("M")
    ex03 = centros & mes_apunte.isin(sin_mwh)
    ex04 = ~centros
    # EX-05: los pares de activo y mes cerrado sin apunte de amortización
    amort = ext[ext["clase_coste"].isin(CLASES_AMORTIZACION)]
    meses_amort = amort.assign(m=amort["fecha_contabilizacion"].dt.to_period("M")).groupby("activo")["m"].agg(set)
    por_activo = {a: sum(1 for m in cerrados if m not in meses_amort.get(a, set())) for a in sal["dim_activo"]["activo"]}
    # EX-06: los proyectos sin ningún apunte en sus elementos
    con_apuntes = set(sal["dim_elemento_pep"].loc[sal["dim_elemento_pep"]["elemento_pep"].isin(ext["elemento_pep"]),
                                                  "proyecto"])
    sin_apuntes = sorted(set(proyectos["proyecto"]) - con_apuntes)
    pp_sin = pp["proyecto"].isin(sin_apuntes)

    cuentas = {
        "EX-01": {"registros": int(p_abierto.sum()), "importe": importe_texto(suma_unidades(pg.loc[p_abierto, "importe"], 2), 2),
                  "meses": len(abiertos), "apuntes_reales_en_esos_meses": int(mes_apunte.isin(abiertos).sum())},
        "EX-02": {"registros": int(ex02.sum()), "importe": importe_texto(suma_unidades(ext.loc[ex02, "importe"], 2), 2),
                  "meses": int(mes_apunte[ex02].nunique())},
        "EX-03": {"registros": int(ex03.sum()), "importe": importe_texto(suma_unidades(ext.loc[ex03, "importe"], 2), 2),
                  "meses": sorted(str(m) for m in sin_mwh)},
        "EX-04": {"registros": int(ex04.sum()), "importe": importe_texto(suma_unidades(ext.loc[ex04, "importe"], 2), 2),
                  "por_origen": {o: int(n) for o, n in ext.loc[ex04, "origen"].value_counts().sort_index().items()}},
        "EX-05": {"registros": sum(por_activo.values()), "importe": None, "por_activo": por_activo,
                  "meses_cerrados": len(cerrados)},
        "EX-06": {"registros": len(sin_apuntes), "importe": importe_texto(suma_unidades(pp.loc[pp_sin, "importe"], 2), 2),
                  "proyectos": sin_apuntes, "filas_de_presupuesto": int(pp_sin.sum())},
    }
    salida = []
    for ex in suyas:
        mia = cuentas[ex["id"]]
        salida.append({"id": ex["id"], "que_sale": ex.get("que_sale"), "de_que_calculo": ex.get("de_que_calculo"),
                       "como": ex.get("como"), "recuperable": ex.get("recuperable"), "unidad": ex.get("unidad"),
                       **mia, "registros_modelado": ex.get("registros"), "importe_modelado": ex.get("importe"),
                       "coincide": mia["registros"] == ex.get("registros") and mia["importe"] == ex.get("importe")})
    return salida


def validar(r, sal, controles, n_ficheros, filas_ficheros):
    """Cada comprobación, calculada con lo que se ejecutó; ninguna con su resultado puesto."""
    ext, cal = sal["hechos_extracto"], sal["calendario"]
    comp = ext.loc[ext["centro_coste"].notna(), "clase_coste"].map(
        dict(zip(sal["dim_clase_coste"]["clase_coste"], sal["dim_clase_coste"]["componente_mwh"])))
    dias_cal = set(cal["fecha"])
    fechas_hechos = pd.concat([ext["fecha_contabilizacion"], sal["hechos_operacion"]["mes"],
                               sal["hechos_presupuesto_gasto"]["fecha_mes"], sal["hechos_presupuesto_proyectos"]["fecha_mes"],
                               sal["hechos_amortizacion_fiscal"]["fecha_ejercicio"]])
    fiscal = sal["hechos_amortizacion_fiscal"]
    origen = {"dim_clase_coste": "clases_coste", "dim_centro_coste": "centros_coste",
              "dim_elemento_pep": "elementos_pep", "dim_activo": "activos_fijos"}
    lista = []
    for dim, tabla in origen.items():
        lista.append((f"{dim} tiene las filas de {tabla} ({len(sal[dim])} y {r['filas_origen'][tabla]})",
                      len(sal[dim]) == r["filas_origen"][tabla]))
    for nombre, clave in CLAVE_SALIDA.items():
        repetidas = int(sal[nombre].duplicated(clave, keep=False).sum())
        lista.append((f"clave de {nombre} ({', '.join(clave)}) sin repetidas ({repetidas} filas repetidas)",
                      repetidas == 0))
    lista += [
        ("el árbol de cada centro tiene un nodo de tipo nodo y una raíz de tipo raíz",
         r["arbol"]["nodos_que_no_son_nodo"] == 0 and r["arbol"]["raices_que_no_son_raiz"] == 0),
        (f"ningún apunte a un centro cae en una clase sin componente ({int(comp.isna().sum())} apuntes)",
         int(comp.isna().sum()) == 0),
        (f"el extracto tiene las filas de sus {n_ficheros} ficheros ({len(ext)} y {filas_ficheros})",
         len(ext) == filas_ficheros),
        ("ningún importe ni magnitud cambia al ponerle su tipo",
         all(c["suma_igual"] for c in controles if "suma_igual" in c)),
        ("las celdas vacías quedan vacías: cada columna tiene tantos nulos como celdas vacías traía",
         all(c["vacias_antes"] == c["nulos_despues"] for c in controles)),
    ]
    for cg in r["cambios_granularidad"]:
        s = cg["sumas_control"][0]
        lista.append((f"{cg['tabla']} pasado a filas: {cg['filas_antes']} × {cg['columnas_a_filas']} = "
                      f"{cg['filas_despues']} filas y la suma de {es(s['antes'])} € sin cambiar",
                      cg["filas_despues"] == cg["filas_antes"] * cg["columnas_a_filas"] and s["coincide"]))
    vacias_fecha = {k: int(sal[k]["fecha_mes"].isna().sum()) for k in ("hechos_presupuesto_gasto",
                                                                        "hechos_presupuesto_proyectos")}
    lista += [
        (f"ninguna fecha_mes vacía ({vacias_fecha})", sum(vacias_fecha.values()) == 0),
        ("fecha_ejercicio es el 31 de diciembre de su ejercicio",
         bool(((fiscal["fecha_ejercicio"].dt.year == fiscal["ejercicio"]) & (fiscal["fecha_ejercicio"].dt.month == 12)
               & (fiscal["fecha_ejercicio"].dt.day == 31)).all())),
        ("el Calendario no tiene huecos ni días repetidos",
         len(cal) == (cal["fecha"].max() - cal["fecha"].min()).days + 1 and cal["fecha"].is_unique),
        (f"cada fecha de los hechos está en el Calendario ({int((~fechas_hechos.isin(dias_cal)).sum())} fuera)",
         bool(fechas_hechos.isin(dias_cal).all())),
        ("las huellas de data/raw/ son iguales antes y después", r["huellas"]["iguales"]),
    ]
    if r["tipos_diccionario"]["iguales"] is not None:
        lista.append(("los tipos del script son los del diccionario del origen", r["tipos_diccionario"]["iguales"]))
    return [{"validacion": v, "resultado": "pasa" if ok else "falla"} for v, ok in lista]


# =====================================================================================================================
# 6. Escritura: Parquet, registro de transformaciones, JSON e informe
# =====================================================================================================================

def guardar_parquet(df, ruta):
    """Guarda una tabla en Parquet; las fechas, como fecha sin hora (date32), que es su tipo en el diseño."""
    tabla = pa.Table.from_pandas(df, preserve_index=False)
    campos = [pa.field(f.name, pa.date32()) if pa.types.is_timestamp(f.type) else f for f in tabla.schema]
    tabla = tabla.cast(pa.schema(campos, metadata=tabla.schema.metadata))
    pq.write_table(tabla, ruta)


def huella_regla(clave):
    """Huella de la regla de una transformación: cambia solo si cambia su configuración."""
    texto = json.dumps(REGLAS_DE_CADA_TRANSFORMACION[clave], ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:16]


CODIGO_DE_CADA_TRANSFORMACION = {"dimensiones": [construir_dimensiones], "extracto": [construir_extracto],
                                 "presupuestos": [a_filas, construir_presupuestos],
                                 "operacion_fiscal_calendario": [construir_calendario]}


def es(valor):
    """Un número o un importe en texto, escrito a la española."""
    if valor is None:
        return "sin dato"
    if isinstance(valor, bool):
        return "sí" if valor else "no"
    if isinstance(valor, str) and re.fullmatch(r"-?\d+(\.\d+)?", valor):
        entero, _, dec = valor.partition(".")
        signo = "-" if entero.startswith("-") else ""
        entero = f"{int(entero.lstrip('-')):,}".replace(",", ".")
        return f"{signo}{entero},{dec}" if dec else f"{signo}{entero}"
    if isinstance(valor, int):
        return f"{valor:,}".replace(",", ".")
    return str(valor)


def texto_ficha(numero, clave, r):
    """Una ficha del registro de transformaciones, con sus nueve campos."""
    c, tr = r["cifras"], TRANSFORMACIONES[clave]
    d, e = c["dimensiones"], c["hechos_extracto"]
    cruces = {x["orden"]: x for x in r["cruces"]}
    textos = {
        "dimensiones": {
            "tabla": "dim_clase_coste.componente_mwh (nueva); dim_centro_coste.nodo (antes nodo_padre), nombre_nodo, "
                     "raiz y nombre_raiz (nuevas); dim_elemento_pep.nombre_elemento (antes nombre), nombre_proyecto, "
                     "tipo_proyecto, estado, fecha_liberacion, fecha_fin y presupuesto_vida_proyecto (del proyecto); "
                     "dim_activo, solo con sus tipos.",
            "estaba": "Cinco maestros de SAP en CSV, leídos como texto: clases_coste, centros_coste, "
                      "jerarquia_centros, elementos_pep con proyectos aparte y activos_fijos.",
            "finalidad": "Dejar las cuatro dimensiones del modelo con las mismas columnas que tendrán en Power BI. El "
                         "árbol de centros y el proyecto van dentro de su dimensión; componente_mwh dice a cuál de los "
                         "cuatro componentes del coste por MWh va cada clase.",
            "decision": f"Reglas de transformación §1, aprobadas por la persona responsable el 01/12/2026; diseño D1 y "
                        f"D2. El componente sale de un diccionario escrito una vez en el script ({FUENTE_COMPONENTE}); "
                        f"las clases {', '.join(CLASES_SIN_COMPONENTE)} quedan sin componente.",
            "comprobacion": f"{d['dim_clase_coste']['filas']} clases, {len(d['dim_clase_coste']['componente_vacio'])} "
                            f"sin componente; {d['dim_centro_coste']['filas']} centros; "
                            f"{d['dim_elemento_pep']['filas']} elementos, {d['dim_elemento_pep']['sin_proyecto']} sin "
                            f"proyecto; {d['dim_activo']['filas']} activos con {es(d['dim_activo']['coste'])} € de coste. "
                            f"Cruces 1, 2 y 3 sin filas de más: "
                            + "; ".join(f"{cruces[k]['filas_antes']} → {cruces[k]['filas_despues']}" for k in (1, 2, 3)
                                        if k in cruces) + ".",
            "quedo": "data/processed/dim_clase_coste.parquet, dim_centro_coste.parquet, dim_elemento_pep.parquet y "
                     "dim_activo.parquet.",
            "deshacer": "Borrar esos cuatro Parquet; data/raw/ no se tocó."},
        "extracto": {
            "tabla": "hechos_extracto: fichero (nueva), elemento_pep_liquidado (nueva), los tipos de cada columna, "
                     "la columna proyecto quitada.",
            "estaba": f"{e['ficheros']} ficheros extracto_AAAAMM.csv, cada uno con sus apuntes, leídos como texto.",
            "finalidad": "Juntar el real de SAP en una sola tabla con el nombre de su fichero, para cuadrar cada mes "
                         "con su fichero. Además, llevar cada apunte de mantenimiento en parada a su recarga.",
            "decision": "Reglas de transformación §2, aprobadas el 01/12/2026; diseño D4 (proyecto no entra) y D5 "
                        "(elemento_pep_liquidado por el documento, cruce 5). Las celdas vacías quedan vacías.",
            "comprobacion": f"{e['filas']} apuntes y {es(e['importe'])} €, los mismos antes y después del cruce 5 "
                            f"({cruces[5]['filas_antes']} → {cruces[5]['filas_despues']} filas). Vacíos: "
                            + ", ".join(f"{k} {v}" for k, v in e["vacios"].items())
                            + f"; proyecto traía {r['proyecto_vacios_antes_de_quitarlo']} antes de quitarlo. "
                            f"elemento_pep_liquidado lleno en {len(e['elemento_pep_liquidado'])} apuntes.",
            "quedo": "data/processed/hechos_extracto.parquet, un apunte por fila.",
            "deshacer": "Borrar ese Parquet; data/raw/ no se tocó."},
        "presupuestos": {
            "tabla": "hechos_presupuesto_gasto y hechos_presupuesto_proyectos: fecha_mes e importe (nuevas), las "
                     "doce columnas de mes pasadas a filas.",
            "estaba": "Tres plantillas de Excel en CSV, con un mes en cada columna: el presupuesto de gasto de 2025, "
                      "el de 2026 y el de proyectos.",
            "finalidad": "Poder comparar el presupuesto con el real mes a mes, por las mismas dimensiones.",
            "decision": "Reglas de transformación §3, aprobadas el 01/12/2026; diseño D3 (los dos de gasto juntos), "
                        "D7 (año de la liberación del proyecto, cruce 4) y D10 (todo lo que no es clave pasa a filas). "
                        "Si llega una columna que no es un mes, el script para.",
            "comprobacion": "; ".join(f"{x['tabla']}: {x['filas_antes']} → {x['filas_despues']} filas y "
                                      f"{es(x['sumas_control'][0]['despues'])} €" for x in r["cambios_granularidad"])
                            + f". hechos_presupuesto_gasto tiene {c['hechos_presupuesto_gasto']['filas']} filas; "
                            "ninguna fecha_mes vacía.",
            "quedo": "data/processed/hechos_presupuesto_gasto.parquet y hechos_presupuesto_proyectos.parquet.",
            "deshacer": "Borrar esos dos Parquet; data/raw/ no se tocó."},
        "operacion_fiscal_calendario": {
            "tabla": "hechos_operacion (tipos; mes como fecha), hechos_amortizacion_fiscal.fecha_ejercicio (nueva) y "
                     "calendario (nueva tabla: fecha, anio, mes, primer_dia_mes y mes_cerrado).",
            "estaba": "operacion_mensual y amortizacion_fiscal en CSV, leídas como texto; el Calendario no existía.",
            "finalidad": "Dejar la producción y la tabla fiscal con sus tipos, unir la tabla fiscal con el Calendario "
                         "por el 31 de diciembre de su ejercicio y tener un día por fila para todos los hechos.",
            "decision": "Reglas de transformación §4 y §5, aprobadas el 01/12/2026; diseño D6 y §6. Un mes está "
                        f"cerrado si acaba el {r['fecha_datos'][8:]}/{r['fecha_datos'][5:7]}/{r['fecha_datos'][:4]} o "
                        "antes: la fecha de referencia, la del último extracto (reglas de negocio §5).",
            "comprobacion": f"operación: {c['hechos_operacion']['filas']} meses, "
                            f"{es(c['hechos_operacion']['mwh_brutos'])} MWh, {es(c['hechos_operacion']['valor_energia'])} "
                            f"€ de valor de la energía y {c['hechos_operacion']['dias_parada']} días de parada. Fiscal: "
                            f"{c['hechos_amortizacion_fiscal']['filas']} filas, {es(c['hechos_amortizacion_fiscal']['contable'])} "
                            f"€ de contable. Calendario: {c['calendario']['dias']} días, {c['calendario']['meses']} "
                            f"meses, {c['calendario']['dias_meses_cerrados']} días de meses cerrados.",
            "quedo": "data/processed/hechos_operacion.parquet, hechos_amortizacion_fiscal.parquet y calendario.parquet.",
            "deshacer": "Borrar esos tres Parquet; data/raw/ no se tocó."},
    }[clave]
    codigo = "\n\n".join(inspect.getsource(f).rstrip() for f in CODIGO_DE_CADA_TRANSFORMACION[clave])
    return "\n".join([
        f"## {numero} · {tr['titulo']}", "",
        f"<!-- transformacion: {clave} · huella de la regla: {huella_regla(clave)} -->", "",
        f"Fecha: {r['fecha_ejecucion'][:10]}. Transformación {tr['id']} del informe; regla: {tr['regla']}.", "",
        f"1. **Tabla y columna.** {textos['tabla']}",
        f"2. **Cómo estaba.** {textos['estaba']}",
        f"3. **Finalidad.** {textos['finalidad']}",
        f"4. **Decisión.** {textos['decision']}",
        "5. **Qué se hizo.** Lo hace scripts/04_transformacion_datos.py con este código:", "",
        "```python", codigo, "```", "",
        "6. **Quién y con qué permiso.** El script, escrito por el equipo de análisis de datos; las reglas que aplica "
        "las aprobó la persona responsable el 01/12/2026.",
        f"7. **Comprobación.** {textos['comprobacion']}",
        f"8. **Cómo quedó.** {textos['quedo']}",
        f"9. **Cómo deshacer.** {textos['deshacer']}", "", ""])


def escribir_registro(ruta, r):
    """Añade una ficha por transformación nueva o cambiada; si la regla no cambió, no añade nada. Nunca reescribe."""
    previo = ruta.read_text(encoding="utf-8") if ruta.exists() else ""
    numeros = [int(n) for n in re.findall(r"^## R-(\d{3})", previo, re.M)]
    vistas = {}
    for numero, clave, h in re.findall(r"^## (R-\d{3}) [^\n]*\n\n<!-- transformacion: (\S+) · huella de la regla: (\w+) -->",
                                       previo, re.M):
        vistas[clave] = (numero, h)
    nuevas, fichas = [], {}
    siguiente = max(numeros, default=0) + 1
    for clave in TRANSFORMACIONES:
        if clave in vistas and vistas[clave][1] == huella_regla(clave):
            fichas[clave] = {"ficha": vistas[clave][0], "nueva": False}
            continue
        numero = f"R-{siguiente:03d}"
        siguiente += 1
        nuevas.append(texto_ficha(numero, clave, r))
        fichas[clave] = {"ficha": numero, "nueva": True}
    if nuevas:
        cabecera = "" if previo else (
            "# Registro de transformaciones\n\n"
            "Cada ficha cuenta un cambio en los datos: qué tabla y columna, cómo estaba, por qué se cambió, quién lo "
            "aprobó, cómo se comprobó y cómo se deshace. El registro solo acumula: una ficha no se borra ni se "
            "reescribe. Si una transformación cambia o se retira, se añade otra ficha que lo dice. Lo escribe "
            "scripts/04_transformacion_datos.py la primera vez que aplica cada transformación.\n\n")
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(previo + cabecera + "".join(nuevas), encoding="utf-8")
    return fichas


def datos_personales(caso):
    """El apartado de datos personales, según exista o no proteccion-datos.json (regla 6 del bloque común)."""
    if (caso / "docs" / "fuentes" / "proteccion-datos.json").exists():
        return ("Existe docs/fuentes/proteccion-datos.json; esta transformación no usa ni deja columnas de "
                "datos personales.")
    return ("No existe docs/fuentes/proteccion-datos.json: los datos no pasaron por la protección, porque "
            "no hay datos personales (reglas de negocio §9). Los responsables de los centros van por su cargo, en la "
            "columna responsable de dim_centro_coste. Esta transformación no usa ni deja ninguna columna con datos de "
            "personas.")


def informe(r):
    """El informe para la persona, generado solo con lo que trae el JSON."""
    res, c = r["resultado"], r.get("cifras")
    s = ["# Informe de transformación de datos", "",
         f"**Estado: {res['estado']}** (riesgo {res['riesgo']}). {res['resumen']}", "",
         "## Fuente", "",
         f"- Entrada: los {len(r['entradas'])} ficheros CSV de data/raw/, leídos como texto en UTF-8, sin la carpeta "
         f"excel/. Sus huellas son las de informes/calidad-datos.json: {es(r['huellas']['iguales_que_calidad'])}.",
         f"- Salida: {len(r['salidas'])} tablas en Parquet en data/processed/.",
         "- Contexto: reglas de transformación 1.0, diseño del modelo aprobado (informes/modelado-datos.json), reglas "
         "de negocio 1.4 y diagnóstico de calidad.",
         f"- Ejecución: {r['fecha_ejecucion']}, Python {r['entorno']['python']} y pandas {r['entorno']['pandas']}.", f"- Fecha de los datos: {r['fecha_datos']}.", "",
         "## Objetivo", "",
         "Rehacer en Python las tablas del modelo de Power BI con las mismas columnas y los mismos pasos que Power Query, "
         "para que cada tabla de Power BI se cuadre con la suya en filas y en importe, al céntimo. No se calcula ninguna "
         "desviación, presupuesto flexible, coste por MWh ni cuadre.", "",
         "## Transformaciones aplicadas", ""]
    for x in r["transformaciones"]:
        s.append(f"- **{x['id']} · {x['transformacion']}** ({x['regla']}; ficha {x['ficha']}). {x['resultado']}")
    s += ["", "## Variables generadas", "",
          "Ninguna usa información de la variable objetivo ni es suma o resta de otras. La única que depende de algo "
          "posterior a la fila es mes_cerrado, que sale de la fecha de referencia.", "",
          "| Tabla | Columna | Fórmula | Sale de |", "|---|---|---|---|"]
    s += [f"| {v['tabla']} | {v['columna']} | {v['formula']} | {', '.join(v['columnas_origen'])} |"
          for v in r["variables_generadas"]]
    s += ["", "## Transformaciones pendientes", ""]
    s += [f"- {p['id']}, {p['tabla']}.{p['columna']}: {p['pregunta']} Opciones: {'; '.join(p['opciones'])}."
          for p in r["pendientes"]] or ["- Ninguna: cada columna se llenó con las reglas de transformación."]
    if r.get("avisos"):
        s += ["", "Avisos para el paso siguiente:", "", *[f"- {a}" for a in r["avisos"]]]
    s += ["", "## Cambios estructurales", "", "Los presupuestos pasan de un mes por columna a un mes por fila:", "",
          "| Presupuesto | Filas antes | Filas después | Suma antes | Suma después | Igual |", "|---|---:|---:|---:|---:|---|"]
    s += [f"| {x['tabla']} | {x['filas_antes']} | {x['filas_despues']} | {es(x['sumas_control'][0]['antes'])} € | "
          f"{es(x['sumas_control'][0]['despues'])} € | {es(x['sumas_control'][0]['coincide'])} |"
          for x in r["cambios_granularidad"]]
    s += ["", "Los cinco cruces del plan, todos por la izquierda y de muchos a uno:", "",
          "| Cruce | Partida | Se une | Filas antes → después | Con pareja | Sin pareja en la partida | Hecho |",
          "|---|---|---|---|---:|---:|---|"]
    for x in r["cruces"]:
        ind = x["indicador"] or {}
        s.append(f"| {x['orden']} | {x['partida']} | {x['se_une']} | {x['filas_antes']} → {x['filas_despues']} | "
                 f"{ind.get('both', 'sin dato')} | {x['huerfanas_partida']['filas']} | {es(x['hecho'])} |")
    s += ["", "En el cruce 5 lo normal es no tener pareja: solo los documentos con mantenimiento en parada tienen "
          "liquidación que buscar. La columna proyecto del extracto sale de la tabla, como dice el diseño.", ""]
    if c:
        s += ["## Registro de exclusiones", "",
              "Ninguna exclusión quita filas de estas tablas; cada pregunta las aparta en su cálculo. Las cifras salen "
              "del código y se comparan con las de informes/modelado-datos.json.", "",
              "| Clase | Qué sale | Registros | Importe | En el diseño | ¿Igual? | ¿Se puede recuperar? |",
              "|---|---|---:|---:|---|---|---|"]
        for x in r["exclusiones"]:
            imp = f"{es(x['importe'])} €" if x["importe"] is not None else "sin importe"
            dis = f"{es(x['registros_modelado'])} y " + (f"{es(x['importe_modelado'])} €" if x["importe_modelado"] else
                                                          "sin importe")
            s.append(f"| {x['id']} | {x['que_sale']} | {es(x['registros'])} | {imp} | {dis} | {es(x['coincide'])} | "
                     f"{x['recuperable']} |")
        s += ["", "## Cifras de control", "",
              f"- Extracto: {c['hechos_extracto']['ficheros']} ficheros, {es(c['hechos_extracto']['filas'])} apuntes y "
              f"{es(c['hechos_extracto']['importe'])} €.",
              f"- Apuntes a centros: {es(c['apuntes_a_centros']['apuntes'])} y {es(c['apuntes_a_centros']['importe'])} €.",
              *[f"- Componente {k}: {v['apuntes']} apuntes y {es(v['importe'])} €." for k, v in c["componente_mwh"].items()],
              *[f"- Presupuesto de gasto de {a}: {v['filas']} filas y {es(v['importe'])} €." for a, v in
                c["hechos_presupuesto_gasto"]["por_anio"].items()],
              *[f"- Escenario {e} de {a}: {es(v)} €." for a, es_ in c["hechos_presupuesto_gasto"]["escenarios_por_anio"].items()
                for e, v in es_.items()],
              f"- Presupuesto de proyectos: {c['hechos_presupuesto_proyectos']['filas']} filas y "
              f"{es(c['hechos_presupuesto_proyectos']['importe'])} €.",
              f"- Operación: {es(c['hechos_operacion']['mwh_brutos'])} MWh, {es(c['hechos_operacion']['valor_energia'])} "
              f"€ de valor de la energía y {c['hechos_operacion']['dias_parada']} días de parada.",
              f"- Tabla fiscal: {es(c['hechos_amortizacion_fiscal']['contable'])} € de contable, "
              f"{es(c['hechos_amortizacion_fiscal']['fiscal'])} € de fiscal y {es(c['hechos_amortizacion_fiscal']['ajuste'])} € "
              f"de ajuste.",
              f"- Calendario: {es(c['calendario']['dias'])} días, {c['calendario']['meses']} meses y "
              f"{c['calendario']['dias_meses_cerrados']} días de meses cerrados, del {c['calendario']['desde']} al "
              f"{c['calendario']['hasta']}.", ""]
    s += ["## Validación", ""]
    s += [f"- {v['validacion']}: {v['resultado']}." for v in r["validaciones"]] or ["- No se llegó a validar."]
    s += ["", "## Dataset generado", ""]
    s += [f"- {x['ruta']}: {es(x['filas'])} filas y {x['columnas']} columnas; una fila es {x['que_es_una_fila']}."
          for x in r["salidas"]] or ["- Ninguno: el script paró antes de guardar."]
    s += ["", "## Datos personales", "", r["datos_personales"], "",
          "## Teoría aplicada", "", *[f"- {x['apartado']}: {x['para']}." for x in r["teoria_aplicada"]], "",
          "## Límites", "", *[f"- {x}" for x in r["limites"]], ""]
    return "\n".join(s)


# =====================================================================================================================
# 7. Ejecución
# =====================================================================================================================

def comprobar_entrada(caso, calidad, modelado, huellas):
    """Las condiciones para empezar: diseño en OK y aprobado, calidad sin parar, huellas iguales, JSON al día y plan."""
    if modelado is None or calidad is None:
        raise Parada("falta informes/modelado-datos.json o informes/calidad-datos.json")
    if modelado.get("resultado", {}).get("estado") != "OK" or not modelado.get("aprobado", {}).get("aprobado"):
        raise Parada(f"el diseño no está en OK y aprobado: estado {modelado.get('resultado', {}).get('estado')}, "
                     f"aprobado {modelado.get('aprobado', {}).get('aprobado')}")
    if calidad.get("resultado", {}).get("estado") in ("PARADO", "ERROR"):
        raise Parada(f"el diagnóstico de calidad está en {calidad['resultado']['estado']}")
    suyas = {e["ruta"]: e["sha256"] for e in calidad.get("entradas", [])}
    distintas = sorted(k for k in set(suyas) | set(huellas) if suyas.get(k) != huellas.get(k))
    if distintas:
        raise Parada(f"la huella de {distintas} no es la de las entradas de calidad-datos.json: hay que repetir la "
                     f"cadena desde el diccionario")
    for json_, script in (("calidad-datos.json", "02_calidad_datos.py"), ("modelado-datos.json", "03_modelado_datos.py")):
        ruta_s = caso / "scripts" / script
        if ruta_s.exists() and (caso / "informes" / json_).stat().st_mtime < ruta_s.stat().st_mtime:
            raise Parada(f"informes/{json_} es anterior a scripts/{script}: hay que volver a ejecutarlo")
    plan = {p["orden"]: p for p in modelado.get("plan_cruces", [])}
    distintos = [k for k, c in CRUCES.items() if k not in plan or any(plan[k].get(f) != c[f] for f in CAMPOS_DEL_PLAN)]
    if distintos:
        raise Parada(f"los cruces {distintos} del script no son los del plan aprobado de modelado-datos.json")


def tipos_del_diccionario(caso):
    """Compara los tipos del script con los del diccionario del origen, si existe."""
    ruta = caso / "docs" / "fuentes" / "diccionario-datos-origen.json"
    if not ruta.exists():
        return {"iguales": None, "distintos": [], "motivo_si_null": "no existe el diccionario del origen"}
    dic = json.loads(ruta.read_text(encoding="utf-8"))
    suyos = {(t["tabla"], c["columna"]): c["tipo_declarado"] for t in dic["tablas"] for c in t["campos"]}
    distintos = [f"{t}.{col}: {tipo} frente a {suyos.get((t, col))}" for t, cols in TIPOS.items()
                 for col, tipo in cols.items() if suyos.get((t, col)) != tipo]
    return {"iguales": not distintos, "distintos": distintos, "motivo_si_null": None}


def variables_generadas():
    """Las columnas nuevas con su fórmula y sus tres marcas."""
    filas = [
        ("dim_clase_coste", "componente_mwh", "diccionario de clase a componente del script (reglas de negocio §6)",
         ["clase_coste"], None, False),
        ("dim_centro_coste", "nombre_nodo", "nombre del nodo padre del centro (cruce 1)", ["nodo"], None, False),
        ("dim_centro_coste", "raiz", "padre del nodo del centro (cruce 2)", ["nodo"], None, False),
        ("dim_centro_coste", "nombre_raiz", "nombre de la raíz (cruce 2)", ["nodo"], None, False),
        ("dim_elemento_pep", "nombre_proyecto, tipo_proyecto, estado, fecha_liberacion, fecha_fin",
         "datos del proyecto del elemento (cruce 3)", ["proyecto"], None, False),
        ("dim_elemento_pep", "presupuesto_vida_proyecto", "presupuesto del proyecto entero; no se suma por elementos (D2)",
         ["proyecto"], "EUR", False),
        ("hechos_extracto", "fichero", "nombre del fichero del que sale el apunte", ["fichero de origen"], None, False),
        ("hechos_extracto", "elemento_pep_liquidado", "en un CL11, elemento de la CL20 de su documento (cruce 5); "
                                                      "vacío en el resto", ["clase_coste", "documento", "elemento_pep"],
         None, False),
        ("hechos_presupuesto_gasto", "fecha_mes", "primer día del mes, con el año del fichero", ["mes", "fichero"],
         None, False),
        ("hechos_presupuesto_gasto", "importe", "celda del mes", ["ene … dic"], "EUR", False),
        ("hechos_presupuesto_proyectos", "fecha_mes", "primer día del mes, con el año de la liberación del proyecto "
                                                      "(cruce 4)", ["mes", "proyecto"], None, False),
        ("hechos_presupuesto_proyectos", "importe", "celda del mes", ["ene … dic"], "EUR", False),
        ("hechos_amortizacion_fiscal", "fecha_ejercicio", "31 de diciembre del ejercicio (D6)", ["ejercicio"], None,
         False),
        ("calendario", "fecha, anio, mes, primer_dia_mes", "un día por fila y sus partes", ["desde y hasta del diseño"],
         None, False),
        ("calendario", "mes_cerrado", "el mes acaba en la fecha de referencia o antes", ["primer_dia_mes"], None, True),
    ]
    return [{"tabla": t, "columna": c, "formula": f, "columnas_origen": o, "unidad": u, "informacion_posterior": p,
             "sale_del_objetivo": False, "suma_de_otras": False} for t, c, f, o, u, p in filas]


def ejecutar(caso):
    """Hace la transformación, escribe el JSON y el informe y devuelve el código de salida."""
    inicio = time.perf_counter()
    raw, informes, processed = caso / "data" / "raw", caso / "informes", caso / "data" / "processed"
    segundos = {}

    def marcar(parte, desde):
        """Apunta los segundos de una parte."""
        segundos[parte] = round(time.perf_counter() - desde, 3)
        return time.perf_counter()

    r = {"metodo": "transformacion-datos", "version_metodo": VERSION_METODO,
         "script": "scripts/04_transformacion_datos.py", "fecha_datos": None,
         "fecha_ejecucion": datetime.now().isoformat(timespec="seconds"),
         "entorno": {"python": platform.python_version(), "pandas": pd.__version__,
                     "numpy": np.__version__, "pyarrow": pa.__version__},
         "entradas": [], "resultado": {}, "pendientes": [], "salidas": [], "transformaciones": [],
         "variables_generadas": variables_generadas(), "cambios_granularidad": [], "cruces": [], "validaciones": [],
         "pendiente_modelo": [], "particion": None, "exclusiones": [], "avisos": [],
         "contexto": ["informes/calidad-datos.json", "informes/modelado-datos.json",
                      "docs/negocio/reglas-transformacion.md"],
         "huellas": {}, "teoria_aplicada": TEORIA, "datos_personales": datos_personales(caso),
         "limites": ["el cruce compara claves exactas; una clave que existe pero apunta a otra entidad no se detecta",
                     "los maestros se usan en la versión que hay, no en la vigente en la fecha de cada hecho",
                     "las sumas de control cubren las magnitudes declaradas: importe, porcentaje y las de cada tabla",
                     "Power Query no se ejecuta aquí: estas tablas son las cifras que Power BI tiene que repetir",
                     "los importes se guardan en euros como número decimal; sus sumas se hacen en céntimos enteros"],
         "segundos": segundos}
    estado, codigo = "OK", 0
    try:
        # Al empezar: los dos JSON de la cadena, las huellas y el plan
        t0 = time.perf_counter()
        ruta_cal, ruta_mod = informes / "calidad-datos.json", informes / "modelado-datos.json"
        calidad = json.loads(ruta_cal.read_text(encoding="utf-8")) if ruta_cal.exists() else None
        modelado = json.loads(ruta_mod.read_text(encoding="utf-8")) if ruta_mod.exists() else None
        huellas_antes = huellas_raw(raw)
        r["huellas"] = {"ficheros": len(huellas_antes), "iguales_que_calidad": None, "iguales": None}
        # La fecha de cierre, del último extracto contrastado con el manifiesto (reglas de negocio §5). Entra en la
        # regla del Calendario: si cambia, cambia mes_cerrado y su ficha del registro se añade otra vez
        try:
            fecha = fecha_cierre.fecha_de_cierre(raw)
        except fecha_cierre.FechaDeCierreMal as error:
            raise Parada(f"no se puede fijar la fecha de cierre: {error}") from None
        r["fecha_datos"] = fecha.isoformat()
        REGLAS_DE_CADA_TRANSFORMACION["operacion_fiscal_calendario"]["fecha_datos"] = fecha.isoformat()
        comprobar_entrada(caso, calidad, modelado, huellas_antes)
        r["huellas"]["iguales_que_calidad"] = huellas_antes == {e["ruta"]: e["sha256"] for e in calidad["entradas"]}
        r["tipos_diccionario"] = tipos_del_diccionario(caso)

        # Lectura de las tablas como texto
        t = leer_tablas(raw)
        n_ficheros = len(list(raw.glob("extracto_*.csv")))
        r["entradas"] = [{"ruta": ruta, "sha256": h, "filas": len(leer(caso / ruta)), "columnas": len(leer(caso / ruta).columns)}
                         for ruta, h in huellas_antes.items()]
        filas_ficheros = sum(e["filas"] for e in r["entradas"] if Path(e["ruta"]).name.startswith("extracto_"))
        r["filas_origen"] = {k: len(v) for k, v in t.items()}
        t0 = marcar("lectura", t0)

        # Tipos: las maestras, la operación, la tabla fiscal y el extracto, antes de cruzar
        controles = []
        for nombre, tipos in TIPOS.items():
            t[nombre], ctl = tipar(t[nombre], tipos, nombre)
            controles += ctl
        t0 = marcar("tipos", t0)

        # Las transformaciones, en el orden del plan de cruces
        sal = construir_dimensiones(r, t)
        t0 = marcar("dimensiones", t0)
        sal |= construir_presupuestos(r, t, t["proyectos"])
        controles += r.pop("controles_presupuestos")
        t0 = marcar("presupuestos", t0)
        sal["hechos_extracto"] = construir_extracto(r, t)
        t0 = marcar("extracto", t0)
        fiscal = t["amortizacion_fiscal"].copy()
        fiscal["fecha_ejercicio"] = pd.to_datetime(pd.DataFrame({"year": fiscal["ejercicio"].astype("int64"),
                                                                 "month": 12, "day": 31}))
        sal["hechos_operacion"] = t["operacion_mensual"].copy()
        sal["hechos_amortizacion_fiscal"] = fiscal
        sal["calendario"] = construir_calendario(modelado["calendario"]["desde"], modelado["calendario"]["hasta"],
                                                 fecha)
        t0 = marcar("operacion_fiscal_calendario", t0)

        # Cada tabla con sus columnas del diseño, en su orden
        sal = {k: sal[k][SALIDAS[k]["columnas"]].reset_index(drop=True) for k in SALIDAS}

        # Cifras, exclusiones y validaciones, calculadas con lo que se ejecutó
        r["cifras"] = cifras(sal, n_ficheros)
        r["exclusiones"] = contar_exclusiones(sal, modelado.get("exclusiones", []), t["proyectos"])
        r["huellas"]["iguales"] = huellas_raw(raw) == huellas_antes
        r["validaciones"] = validar(r, sal, controles, n_ficheros, filas_ficheros)
        r["controles_de_tipo"] = controles
        t0 = marcar("cifras_y_validaciones", t0)
        fallos = [v["validacion"] for v in r["validaciones"] if v["resultado"] == "falla"]
        if fallos:
            raise Parada(f"{len(fallos)} validaciones fallan: " + "; ".join(fallos))

        # Pendientes y avisos: huérfanas de los cruces 1 a 4, clases sin regla, CL11 sin liquidación, exclusiones
        for x in r["cruces"]:
            if x["sin_pareja"] == "pendiente" and x["huerfanas_partida"]["filas"]:
                r["pendientes"].append({
                    "id": f"P-{len(r['pendientes']) + 1:02d}", "tabla": x["partida"], "columna": x["clave"][0],
                    "pregunta": f"El cruce {x['orden']} deja {x['huerfanas_partida']['filas']} filas sin pareja en "
                                f"{x['se_une']} (claves {x['huerfanas_partida']['ejemplos']}); quedan con las columnas "
                                f"del maestro vacías.",
                    "opciones": ["conservarlas con nulos", "excluirlas", "buscar el maestro que falta",
                                 "corregir la clave en origen"]})
        if r["clases_sin_regla"]:
            r["pendientes"].append({
                "id": f"P-{len(r['pendientes']) + 1:02d}", "tabla": "dim_clase_coste", "columna": "componente_mwh",
                "pregunta": f"Las clases {r['clases_sin_regla']} no tienen componente en las reglas de negocio §6; "
                            f"quedan vacías.",
                "opciones": ["asignarles un componente en las reglas", "dejarlas sin componente"]})
        if r["cl11"]["sin_liquidacion"]:
            r["pendientes"].append({
                "id": f"P-{len(r['pendientes']) + 1:02d}", "tabla": "hechos_extracto", "columna": "elemento_pep_liquidado",
                "pregunta": f"Los apuntes de mantenimiento en parada {r['cl11']['sin_liquidacion']} no comparten "
                            f"documento con una liquidación (reglas de negocio §5, regla 5); quedan vacíos.",
                "opciones": ["preguntar a administración por el documento", "dejarlos sin recarga"]})
        r["avisos"] = [f"{x['id']}: el código da {x['registros']} registros y {es(x['importe'])} €; el diseño, "
                       f"{x['registros_modelado']} y {es(x['importe_modelado'])} €." for x in r["exclusiones"]
                       if not x["coincide"]]

        # Guardar las diez tablas, solo después de pasar las validaciones
        processed.mkdir(parents=True, exist_ok=True)
        for nombre, df in sal.items():
            ruta = processed / f"{nombre}.parquet"
            guardar_parquet(df, ruta)
            r["salidas"].append({"tabla": nombre, "ruta": f"data/processed/{nombre}.parquet", "sha256": huella(ruta),
                                 "filas": len(df), "columnas": len(df.columns), "que_es_una_fila": SALIDAS[nombre]["fila"],
                                 "clave": CLAVE_SALIDA[nombre]})
        r["huellas"]["iguales"] = huellas_raw(raw) == huellas_antes
        t0 = marcar("guardar", t0)

        # El registro: una ficha por transformación nueva o cambiada
        fichas = escribir_registro(caso / "docs" / "modelo" / "registro-transformaciones.md", r)
        resultados = {
            "dimensiones": f"4 dimensiones; cruces 1 a 3 sin filas de más; {len(r['cifras']['dimensiones']['dim_clase_coste']['componente_vacio'])} clases sin componente.",
            "extracto": f"{r['cifras']['hechos_extracto']['filas']} apuntes de {n_ficheros} ficheros; "
                        f"elemento_pep_liquidado en {len(r['cifras']['hechos_extracto']['elemento_pep_liquidado'])}.",
            "presupuestos": "; ".join(f"{x['tabla']} {x['filas_antes']} → {x['filas_despues']} filas"
                                      for x in r["cambios_granularidad"]) + ".",
            "operacion_fiscal_calendario": f"{r['cifras']['hechos_operacion']['filas']} meses de operación, "
                                           f"{r['cifras']['hechos_amortizacion_fiscal']['filas']} filas fiscales y "
                                           f"{es(r['cifras']['calendario']['dias'])} días de Calendario."}
        r["transformaciones"] = [{"id": TRANSFORMACIONES[k]["id"], "transformacion": TRANSFORMACIONES[k]["titulo"],
                                  "columnas": TRANSFORMACIONES[k]["tablas"], "regla": TRANSFORMACIONES[k]["regla"],
                                  "ficha": fichas[k]["ficha"], "ficha_nueva": fichas[k]["nueva"],
                                  "huella_regla": huella_regla(k), "resultado": resultados[k]} for k in TRANSFORMACIONES]
        marcar("registro", t0)

        estado = "AVISO" if r["pendientes"] or r["avisos"] else "OK"
        resumen = (f"Las diez tablas del modelo quedan en data/processed/ con {len(r['validaciones'])} validaciones "
                   f"en verde y los cinco cruces sin filas de más.")
        if r["pendientes"] or r["avisos"]:
            resumen += f" Quedan {len(r['pendientes'])} pendientes y {len(r['avisos'])} avisos."
        r["resultado"] = {"estado": estado, "riesgo": "bajo" if estado == "OK" else "medio", "resumen": resumen,
                          "siguiente": "el modelo en Power BI, que se cuadra contra estas tablas"}
    except Parada as motivo:
        estado, codigo = "PARADO", 1
        r["salidas"] = []
        r["resultado"] = {"estado": estado, "riesgo": "alto", "resumen": f"El script paró: {motivo}",
                          "siguiente": "resolver el motivo de la parada antes de seguir"}
    except Exception as error:     # fallo técnico: el JSON se escribe igual, en ERROR, y el error sale por la consola
        estado, codigo = "ERROR", 2
        r["salidas"] = []
        r["resultado"] = {"estado": estado, "riesgo": "alto", "resumen": f"Fallo técnico: {type(error).__name__}: {error}",
                          "siguiente": "revisar el script; nada de esta ejecución vale"}
        traceback.print_exc()
    r["resultado"]["artefactos"] = ["informes/transformacion-datos.json", "informes/transformacion-datos.md"] + [
        x["ruta"] for x in r["salidas"]]
    r["resultado"] = {k: r["resultado"][k] for k in ("estado", "riesgo", "resumen", "artefactos", "siguiente")}
    segundos["total"] = round(time.perf_counter() - inicio, 3)
    orden = ["metodo", "version_metodo", "script", "fecha_datos", "fecha_ejecucion", "entorno", "entradas", "resultado",
             "pendientes"]
    r = {k: r[k] for k in orden} | {k: v for k, v in r.items() if k not in orden}

    # Escribir el JSON y, de él, el informe, también cuando para o falla
    informes.mkdir(parents=True, exist_ok=True)
    (informes / "transformacion-datos.json").write_text(json.dumps(r, ensure_ascii=False, indent=2, allow_nan=False),
                                                         encoding="utf-8")
    (informes / "transformacion-datos.md").write_text(informe(r), encoding="utf-8")
    print(f"{estado}: {r['resultado']['resumen']}")
    print(f"Intérprete: {sys.executable}; segundos por parte: {segundos}")
    return codigo


if __name__ == "__main__":
    argumentos = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    argumentos.add_argument("--caso", default=str(Path(__file__).resolve().parents[1]),
                            help="carpeta del caso (por defecto, la de este script)")
    sys.exit(ejecutar(Path(argumentos.parse_args().caso)))
