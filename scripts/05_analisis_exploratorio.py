"""Exploratorio del real y el presupuesto de 2025: una fila por clase de coste, centro y mes.

Método: analisis-exploratorio (versión 24/11/2026).
Especificación: reglas de negocio 1.6, apartados 3 a 7 (el gasto de un mes en §5,
favorable y desfavorable en §6, R3 para los MWh presupuestados); docs/metodo/04_planteamientos.md.

Entrada: cinco tablas de data/processed/, de solo lectura: hechos_extracto, hechos_presupuesto_gasto, hechos_operacion,
dim_clase_coste y dim_centro_coste. Las deja scripts/04_transformacion_datos.py; antes de leerlas, el script comprueba
en informes/transformacion-datos.json que su estado no es PARADO ni ERROR y que la huella de cada tabla es la de sus
salidas. Lee también informes/calidad-datos.json (sus problemas pasan a alertas) y, si existe, el JSON de la ejecución
anterior de este script, para conservar las observaciones de la persona.

La tabla de 156 filas no se guarda: se suma en memoria. El real de una fila son los apuntes de 2025 a un centro de
coste, por clase, centro y mes; el presupuesto, el escenario base de 2025. No calcula el umbral, el presupuesto
flexible, los tipos de desviación, la recarga, el coste por MWh ni el presupuesto de 2026: son del paso siguiente.

Salida: informes/analisis-exploratorio__real_presupuesto_2025.json y, generado solo desde él, el .html.
Sale con 0 si termina (OK o AVISO), con 1 si para por una de sus reglas (PARADO) y con 2 si falla (ERROR).
Uso:
    python -W error scripts/05_analisis_exploratorio.py
    (con --caso RUTA trabaja sobre otra carpeta con la misma estructura, como hace su prueba)
"""

import argparse
import hashlib
import html
import json
import math
import platform
import sys
import time
import traceback
from calendar import monthrange
from datetime import date, datetime
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import pyarrow

# Las piezas comunes del informe viven en assets/ del caso; se usan desde ahí, sin copiarlas
ASSETS = Path(__file__).resolve().parents[1] / "assets"
sys.path.insert(0, str(ASSETS))
import graficos as g  # noqa: E402

# =====================================================================================================================
# 1. Configuración
# =====================================================================================================================

# 1.1 Fechas, año y escenario (reglas de negocio §5, «Fechas»; §7, «Población del análisis»)
FECHA_DATOS = date(2025, 12, 31)
ANIO = 2025
ESCENARIO = "base"

# 1.2 La actividad que lleva dentro el presupuesto (reglas de negocio R3): 1.000 MW, factor 0,90 y la parada
# presupuestada, fechada de su primer a su último día parado (§5). La parada no se escribe aquí: la lee leer_tablas()
# de data/parametros/paradas_presupuestadas.csv, el mismo fichero que leen el 06 y el 11
POTENCIA_MW = 1000
FACTOR_PRESUPUESTADO = 0.90
PARADA_PRESUPUESTADA = None

# 1.3 Las clases cuyo real de cada mes esperan los pasos siguientes (R10)
CLASES_SERIE = ["CL07", "CL08", "CL09"]

# 1.4 Ficheros
TABLAS = ["hechos_extracto", "hechos_presupuesto_gasto", "hechos_operacion", "dim_clase_coste", "dim_centro_coste"]
NOMBRE = "analisis-exploratorio__real_presupuesto_2025"
SCRIPT = "scripts/05_analisis_exploratorio.py"
VERSION_METODO = "24/11/2026"

# 1.5 Parámetros del método y los que fija este script antes de calcular (un umbral que el método no fija se
# elige antes y se escribe en el informe y en el JSON)
PARAM_DISCRETA_MAX = 20                 # discreta: entera y con como mucho min(20, 5 % de las filas) valores
PARAM_DISCRETA_PCT = 0.05
PARAM_FILAS_MIN_OBJETIVO = 30
PARAM_ALTA_CARDINALIDAD = 50
PARAM_MAS_FRECUENTES = 10
PARAM_TEXTO_CORTO = 3
PARAM_CAJA_MAX_FILAS = 1000
PARAM_VENTANA_MOVIL = 3                 # meses de la media móvil (serie mensual)
PARAM_CORTE_A, PARAM_CORTE_B = 80.0, 95.0   # ABC
PARAM_GRUPO_PEQUENO = 20.0              # «un grupo pequeño acumula casi todo»: el 20 % de los elementos o menos da el 80 %
PARAM_MEDIA_MEDIANA = 0.5               # señal: media y mediana separadas más de media desviación típica
PARAM_ORDENES = 1000.0                  # señal: el máximo pasa de mil veces el mínimo positivo
PARAM_ASIMETRIA = 1.0                   # variable muy asimétrica: |coeficiente de asimetría| > 1

MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
MESES_LARGOS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
                "noviembre", "diciembre"]
PALABRAS = ["desfavorable", "favorable", "sin desviación"]


class Parada(Exception):
    """El script para a propósito por una de sus reglas."""


# =====================================================================================================================
# 2. Utilidades
# =====================================================================================================================

def huella(ruta):
    """Huella SHA-256 de un fichero."""
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def lleno(serie):
    """Cierto en las celdas con texto que no está vacío ni solo con espacios."""
    return serie.fillna("").astype(str).str.strip().ne("")


def centimos(serie):
    """Importes en euros a céntimos enteros, para sumar sin error de coma flotante."""
    return np.rint(serie.astype(float).to_numpy() * 100).astype(np.int64)


def euros(c):
    """Céntimos enteros a euros."""
    return int(c) / 100


def palabra(centimos_desviacion):
    """Favorable, desfavorable o sin desviación de un gasto (reglas de negocio §6): positiva es gastar de más."""
    if centimos_desviacion > 0:
        return "desfavorable"
    elif centimos_desviacion < 0:
        return "favorable"
    return "sin desviación"


def palabra_mwh(real, presupuestado):
    """MWh reales frente a los presupuestados (reglas de negocio §6): por debajo es desfavorable; se compara al MWh con 3
    decimales, que es la precisión del dato."""
    diferencia = round(real * 1000) - round(presupuestado * 1000)
    if diferencia < 0:
        return "desfavorable"
    if diferencia > 0:
        return "favorable"
    return "sin desviación"


def limpio(x):
    """Pasa a tipos de JSON: números de numpy a Python y NaN o infinito a null."""
    if isinstance(x, dict):
        return {str(k): limpio(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [limpio(v) for v in x]
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.floating, float)):
        return None if not math.isfinite(float(x)) else float(x)
    if isinstance(x, (np.bool_,)):
        return bool(x)
    if x is pd.NA:
        return None
    return x


def dias_parados_en_mes(anio, mes, desde, hasta):
    """Días de un mes que caen entre dos fechas, las dos incluidas."""
    inicio, fin = date(anio, mes, 1), date(anio, mes, monthrange(anio, mes)[1])
    a, b = max(inicio, desde), min(fin, hasta)
    return max(0, (b - a).days + 1)


def nivel_mensual(tabla, columna):
    """El valor de un mes de una magnitud que es un nivel del mes (MWh, factor, días): uno por mes, nunca la suma
    de las filas de sus clases. Para si un mes trae dos valores distintos."""
    por_mes = tabla.groupby("mes")[columna]
    if (por_mes.nunique(dropna=False) > 1).any():
        raise Parada(f"{columna} tiene más de un valor en un mes")
    return por_mes.first()


# =====================================================================================================================
# 3. Lectura
# =====================================================================================================================

def parada_presupuestada(anio, carpeta):
    """La parada presupuestada del año, de su primer a su último día, de data/parametros/paradas_presupuestadas.csv.

    Para si el año no tiene una sola fila o si su fila va vacía: este análisis es el de un año con recarga."""
    paradas = pd.read_csv(Path(carpeta) / "paradas_presupuestadas.csv", dtype=str, keep_default_na=False)
    fila = paradas[paradas["anio"] == str(anio)]
    if len(fila) != 1 or not fila.iloc[0]["primer_dia"]:
        raise Parada(f"data/parametros/paradas_presupuestadas.csv no trae la parada de {anio}")
    return date.fromisoformat(fila.iloc[0]["primer_dia"]), date.fromisoformat(fila.iloc[0]["ultimo_dia"])


def leer_tablas(caso):
    """Lee las cinco tablas de data/processed/ y devuelve las tablas y su ficha (ruta, huella, filas, columnas).

    Fija también la parada presupuestada del año, que no viene en las tablas sino en data/parametros/."""
    global PARADA_PRESUPUESTADA
    PARADA_PRESUPUESTADA = parada_presupuestada(ANIO, Path(caso) / "data" / "parametros")
    tablas, entradas = {}, []
    for t in TABLAS:
        ruta = Path(caso) / "data" / "processed" / f"{t}.parquet"
        df = pd.read_parquet(ruta)
        tablas[t] = df
        entradas.append({"ruta": f"data/processed/{t}.parquet", "sha256": huella(ruta), "bytes": ruta.stat().st_size,
                         "filas": int(len(df)), "columnas": int(df.shape[1])})
    return tablas, entradas


def leer_json(ruta):
    """Lee un JSON si existe; si no, None."""
    return json.loads(Path(ruta).read_text(encoding="utf-8")) if Path(ruta).exists() else None


# =====================================================================================================================
# 4. La población y la tabla de 156 filas
# =====================================================================================================================

def poblacion(ext):
    """Separa los apuntes de 2025: al real (a un centro), a un elemento de proyecto y sin objeto (activaciones).
    Cuenta también los de 2024 a centros, que no tienen presupuesto de gasto (reglas de negocio §5 y §7)."""
    # 4.1 Las máscaras: el gasto de un mes es la suma de los apuntes a los centros (reglas de negocio §5)
    anio = ext["ejercicio"] == ANIO
    anio = anio.fillna(False).astype(bool)
    centro, elemento = lleno(ext["centro_coste"]), lleno(ext["elemento_pep"])
    al_real = anio & lleno(ext["centro_coste"])
    a_proyecto = anio & elemento & ~centro
    sin_objeto = anio & ~centro & ~elemento
    activacion = sin_objeto & ext["origen"].eq("activacion").fillna(False).astype(bool)
    previo = (ext["ejercicio"] == ANIO - 1).fillna(False).astype(bool) & centro
    c = centimos(ext["importe"].fillna(0))

    # 4.2 Recuento e importe de cada parte
    def parte(m):
        return {"apuntes": int(m.sum()), "importe": euros(c[m.to_numpy()].sum())}

    p = {
        "apuntes_2025": parte(anio),
        "al_real": parte(al_real) | {"centros": sorted(ext.loc[al_real, "centro_coste"].dropna().unique().tolist())},
        "fuera": [
            {"id": "proyecto", "que": "apuntes a elementos de proyecto", "regla": "reglas de negocio §5: lo cargado a "
             "un proyecto no es gasto hasta que se liquida"} | parte(a_proyecto),
            {"id": "activacion", "que": "activaciones sin objeto", "regla": "reglas de negocio §3: una activación es "
             "un movimiento de balance, no un gasto"} | parte(activacion),
            {"id": "anio_anterior", "que": f"apuntes de {ANIO - 1} a centros", "regla": f"reglas de negocio §7: "
             f"{ANIO - 1} no tiene presupuesto de gasto"} | parte(previo)],
        "dos_objetos": int((anio & centro & elemento).sum()),
        "sin_objeto_que_no_es_activacion": int((sin_objeto & ~activacion).sum()),
        "sin_objeto": int(sin_objeto.sum()),
    }
    return p, ext.loc[al_real].assign(centimos=c[al_real.to_numpy()])


def operacion_del_anio(oper):
    """La operación de cada mes del año, con los MWh y los días de parada presupuestados (reglas R3)."""
    op = oper.copy()
    op["fecha"] = pd.to_datetime(op["mes"])
    op = op[op["fecha"].dt.year == ANIO].sort_values("fecha")
    filas = []
    for _, f in op.iterrows():
        mes = int(f["fecha"].month)
        dias_mes = monthrange(ANIO, mes)[1]
        dias_presupuestados = dias_parados_en_mes(ANIO, mes, *PARADA_PRESUPUESTADA)
        dias_reales = int(f["dias_parada"])
        # Los MWh presupuestados: 1.000 MW por las horas del mes sin la parada presupuestada por 0,90 (R3)
        horas_sin_parada = 24 * (dias_mes - dias_presupuestados)
        filas.append({"mes": mes, "mwh_brutos": float(f["mwh_brutos"]),
                      "mwh_presupuestados": round(POTENCIA_MW * horas_sin_parada * FACTOR_PRESUPUESTADO, 3),
                      "factor_carga": float(f["factor_carga"]), "dias_parada": dias_reales,
                      "dias_parada_presupuestados": dias_presupuestados})
    return pd.DataFrame(filas)


def construir_tabla(tablas):
    """Suma en memoria la tabla de una fila por clase, centro y mes de 2025, con sus validaciones."""
    ext, pres = tablas["hechos_extracto"], tablas["hechos_presupuesto_gasto"]
    clases = tablas["dim_clase_coste"]
    val = []
    p, al_real = poblacion(ext)

    # 4.3 La rejilla sale del presupuesto base de 2025
    fecha = pd.to_datetime(pres["fecha_mes"])
    p25 = pres[(pres["escenario"] == ESCENARIO) & (fecha.dt.year == ANIO)].copy()
    rejilla = pd.DataFrame({"clase_coste": p25["clase_coste"].astype(str).to_numpy(),
                            "centro_coste": p25["centro_coste"].astype(str).to_numpy(),
                            "mes": pd.to_datetime(p25["fecha_mes"]).dt.month.astype("int64").to_numpy(),
                            "presupuesto_c": centimos(p25["importe"])})
    repetidas = int(rejilla.duplicated(["clase_coste", "centro_coste", "mes"]).sum())
    meses_por_combo = rejilla.groupby(["clase_coste", "centro_coste"])["mes"].nunique()
    val.append({"validacion": f"la rejilla del presupuesto no repite clave ({repetidas} repetidas) y cada "
                              f"combinación tiene los 12 meses", "pasa": bool(repetidas == 0 and
                                                                             (meses_por_combo == 12).all())})

    # 4.4 El real por clase, centro y mes, en céntimos, con su número de apuntes
    real = (al_real.assign(mes=al_real["periodo"].astype("int64"), clase_coste=al_real["clase_coste"].astype(str),
                           centro_coste=al_real["centro_coste"].astype(str))
            .groupby(["clase_coste", "centro_coste", "mes"], as_index=False)
            .agg(real_c=("centimos", "sum"), n_apuntes=("centimos", "size")))
    cruce = real.merge(rejilla[["clase_coste", "centro_coste", "mes"]], how="left", indicator=True,
                       on=["clase_coste", "centro_coste", "mes"])
    fuera_rejilla = int((cruce["_merge"] == "left_only").sum())
    val.append({"validacion": f"ningún real cae fuera de la rejilla del presupuesto ({fuera_rejilla} combinaciones)",
                "pasa": bool(fuera_rejilla == 0)})

    # 4.5 La tabla: rejilla, real, desviación, atributos de la clase y operación del mes
    t = rejilla.merge(real, how="left", on=["clase_coste", "centro_coste", "mes"], validate="one_to_one")
    t["n_apuntes"] = t["n_apuntes"].fillna(0).astype("int64")
    t["real_c"] = t["real_c"].fillna(0).astype("int64")
    t["sin_apuntes"] = t["n_apuntes"] == 0
    t["desviacion_c"] = t["real_c"] - t["presupuesto_c"]
    t["palabra"] = [palabra(int(x)) for x in t["desviacion_c"]]
    atributos = clases[["clase_coste", "nombre", "grupo", "tributo", "componente_mwh"]].copy()
    atributos["clase_coste"] = atributos["clase_coste"].astype(str)
    t = t.merge(atributos, how="left", on="clase_coste", validate="many_to_one")
    sin_clase = int(t["grupo"].isna().sum())
    val.append({"validacion": f"cada clase de la tabla tiene su grupo en dim_clase_coste ({sin_clase} filas sin él)",
                "pasa": bool(sin_clase == 0)})
    op = operacion_del_anio(tablas["hechos_operacion"])
    val.append({"validacion": f"la operación trae los 12 meses de {ANIO} ({len(op)})",
                "pasa": bool(sorted(op["mes"].tolist()) == list(range(1, 13)))})
    t = t.merge(op[["mes", "mwh_brutos", "mwh_presupuestados", "factor_carga", "dias_parada"]], how="left", on="mes",
                validate="many_to_one")
    t = t.sort_values(["clase_coste", "centro_coste", "mes"]).reset_index(drop=True)

    # 4.6 Validaciones de la población: cada apunte de 2025 en una sola parte y la tabla con todo el real
    fuera = {x["id"]: x for x in p["fuera"]}
    repartidos = p["al_real"]["apuntes"] + fuera["proyecto"]["apuntes"] + p["sin_objeto"]
    val.append({"validacion": f"ningún apunte de {ANIO} va a la vez a un centro y a un elemento de proyecto, con dos "
                              f"objetos ({p['dos_objetos']})", "pasa": bool(p["dos_objetos"] == 0)})
    val.append({"validacion": f"todo apunte de {ANIO} sin objeto es una activación "
                              f"({p['sin_objeto_que_no_es_activacion']} que no lo son)",
                "pasa": bool(p["sin_objeto_que_no_es_activacion"] == 0)})
    val.append({"validacion": f"los apuntes de {ANIO} se reparten una sola vez entre el real, los proyectos y las "
                              f"activaciones ({repartidos} de {p['apuntes_2025']['apuntes']})",
                "pasa": bool(repartidos == p["apuntes_2025"]["apuntes"])})
    val.append({"validacion": "la tabla suma al céntimo el real de los apuntes a los centros",
                "pasa": bool(int(t["real_c"].sum()) == int(al_real["centimos"].sum()))})
    distintos = int(t.groupby("mes")[["mwh_brutos", "mwh_presupuestados", "factor_carga", "dias_parada"]]
                    .nunique(dropna=False).to_numpy().max()) if len(t) else 0
    val.append({"validacion": "cada mes tiene un solo valor de MWh, factor de carga y días en todas sus filas",
                "pasa": bool(distintos <= 1)})
    return t, op, p, val


# =====================================================================================================================
# 5. Los cuatro bloques
# =====================================================================================================================

def pareto(elementos, claves):
    """Pareto y ABC de una pareja: elementos ordenados de mayor a menor (empates por su clave), acumulado y clase.
    Una clase A llega hasta el elemento con el que el acumulado alcanza el 80 %, incluido; B, hasta el 95 %."""
    e = elementos.sort_values(["valor_c"] + claves, ascending=[False] + [True] * len(claves)).reset_index(drop=True)
    total = int(e["valor_c"].sum())
    negativos = e[e["valor_c"] < 0]
    filas, previo = [], 0.0
    for _, f in e.iterrows():
        parte_pct = int(f["valor_c"]) / total * 100 if total > 0 else None
        acumulado = previo + (parte_pct or 0.0)
        clase = "A" if previo < PARAM_CORTE_A else ("B" if previo < PARAM_CORTE_B else "C")
        filas.append({**{k: f[k] for k in claves}, "real": euros(f["valor_c"]), "parte_pct": parte_pct,
                      "acumulado_pct": acumulado, "clase_abc": clase})
        previo = acumulado
    n = len(filas)
    elementos_80 = sum(1 for x in filas if x["clase_abc"] == "A")
    abc = {k: {"elementos": sum(1 for x in filas if x["clase_abc"] == k),
               "parte_pct": sum(x["parte_pct"] or 0 for x in filas if x["clase_abc"] == k)} for k in "ABC"}
    return {"elementos": n, "elementos_80": elementos_80,
            "pct_elementos_80": elementos_80 / n * 100 if n else None, "abc": abc, "filas": filas,
            "negativos": {"elementos": int(len(negativos)), "importe": euros(negativos["valor_c"].sum())},
            "grupo_pequeno_casi_todo": bool(n and elementos_80 / n * 100 <= PARAM_GRUPO_PEQUENO)}


def bloque_reparto(t, centros):
    """Bloque 1: el real por grupo, por centro y por clase, con su parte del total, y el Pareto."""
    total = int(t["real_c"].sum())
    nombres_centro = dict(zip(centros["centro_coste"].astype(str), centros["nombre"].astype(str)))

    def por(columnas, campo):
        s = t.groupby(columnas, as_index=False)["real_c"].sum().sort_values(["real_c"] + columnas,
                                                                            ascending=[False] + [True] * len(columnas))
        return [{campo: f[columnas[0]], **({"nombre": f[columnas[1]]} if len(columnas) > 1 else {}),
                 "real": euros(f["real_c"]), "parte_pct": int(f["real_c"]) / total * 100 if total else None}
                for _, f in s.iterrows()]

    por_centro = por(["centro_coste"], "centro_coste")
    for x in por_centro:
        x["nombre"] = nombres_centro.get(x["centro_coste"])
    combos = (t.groupby(["clase_coste", "centro_coste"], as_index=False)["real_c"].sum()
              .rename(columns={"real_c": "valor_c"}))
    centros_sum = t.groupby(["centro_coste"], as_index=False)["real_c"].sum().rename(columns={"real_c": "valor_c"})
    p_combos = pareto(combos, ["clase_coste", "centro_coste"])
    p_centros = pareto(centros_sum, ["centro_coste"])
    return {"total_real": euros(total), "base": "real de los meses cerrados de 2025",
            "por_grupo": por(["grupo"], "grupo"), "por_centro": por_centro,
            "por_clase": por(["clase_coste", "nombre"], "clase_coste"),
            "pareto": p_combos,
            "parejas": [{"elemento": "combinación de clase y centro", "magnitud": "real de 2025",
                         "elementos": p_combos["elementos"], "elementos_80": p_combos["elementos_80"],
                         "pct_elementos_80": p_combos["pct_elementos_80"], "dibujada": True},
                        {"elemento": "centro de coste", "magnitud": "real de 2025",
                         "elementos": p_centros["elementos"], "elementos_80": p_centros["elementos_80"],
                         "pct_elementos_80": p_centros["pct_elementos_80"], "dibujada": False,
                         "motivo": "con tres elementos el Pareto no dice nada; va solo en la tabla"}]}


def tendencia(y, exponencial=False):
    """Recta de mínimos cuadrados sobre los meses 1 a n, con su R²; la exponencial, sobre el logaritmo."""
    x = np.arange(1, len(y) + 1, dtype=float)
    v = np.log(y) if exponencial else np.asarray(y, dtype=float)
    pendiente, origen = np.polyfit(x, v, 1)
    ajuste = pendiente * x + origen
    r2 = 1 - ((v - ajuste) ** 2).sum() / ((v - v.mean()) ** 2).sum()
    if exponencial:
        return {"crecimiento_mensual_pct": (math.exp(pendiente) - 1) * 100, "r2": float(r2)}
    return {"pendiente_eur_mes": float(pendiente), "r2": float(r2)}


def bloque_ritmo(t, op):
    """Bloque 2: el real y el presupuesto de cada mes y de cada trimestre, con la serie de CL07, CL08 y CL09."""
    m = t.groupby("mes", as_index=False)[["real_c", "presupuesto_c", "desviacion_c"]].sum().sort_values("mes")
    dias = dict(zip(op["mes"], op["dias_parada"]))
    real_eur = m["real_c"].to_numpy() / 100
    movil = pd.Series(real_eur).rolling(PARAM_VENTANA_MOVIL).mean().tolist()
    meses = [{"mes": int(f["mes"]), "nombre": MESES[int(f["mes"]) - 1], "real": euros(f["real_c"]),
              "presupuesto": euros(f["presupuesto_c"]), "desviacion": euros(f["desviacion_c"]),
              "palabra": palabra(int(f["desviacion_c"])), "dias_parada": int(dias.get(int(f["mes"]), 0)),
              "media_movil": movil[i]} for i, (_, f) in enumerate(m.iterrows())]
    tri = m.assign(trimestre=(m["mes"] - 1) // 3 + 1).groupby("trimestre", as_index=False)[
        ["real_c", "presupuesto_c", "desviacion_c"]].sum()
    trimestres = [{"trimestre": int(f["trimestre"]), "real": euros(f["real_c"]),
                   "presupuesto": euros(f["presupuesto_c"]), "desviacion": euros(f["desviacion_c"]),
                   "palabra": palabra(int(f["desviacion_c"]))} for _, f in tri.iterrows()]
    bajo = min(meses, key=lambda x: (x["real"], x["mes"]))
    alto = max(meses, key=lambda x: (x["real"], -x["mes"]))
    clases = {}
    for clase in CLASES_SERIE:
        c = t[t["clase_coste"] == clase].groupby("mes")["real_c"].sum()
        if len(c):
            clases[clase] = [{"mes": int(k), "real": euros(v)} for k, v in c.sort_index().items()]
    exponencial = tendencia(real_eur, exponencial=True) if (real_eur > 0).all() and len(real_eur) > 2 else None
    return {"meses": meses, "trimestres": trimestres, "mes_mas_bajo": {"mes": bajo["mes"], "real": bajo["real"]},
            "mes_mas_alto": {"mes": alto["mes"], "real": alto["real"]},
            "tendencia_lineal": tendencia(real_eur) if len(real_eur) > 2 else None,
            "tendencia_exponencial": exponencial,
            "clases": clases, "clases_sin_apuntes": [c for c in CLASES_SERIE if c not in clases],
            "no_calculado": [
                {"que": "variación contra el mes anterior", "motivo": "las reglas de negocio (§2) comparan cada mes con "
                 "su presupuesto; un mes de parada no se compara con el anterior"},
                {"que": "variación interanual", "motivo": f"solo hay un año con presupuesto ({ANIO}); hacen falta "
                 "trece meses"},
                {"que": "estacionalidad", "motivo": "hace falta un mínimo de dos ciclos completos; hay uno"},
                {"que": "CAGR", "motivo": "hacen falta dos años completos o más; hay uno"}]}


def bloque_desviaciones(t, op):
    """Bloque 3: la desviación total de cada fila con su palabra, recuentos por palabra y meses desfavorables."""
    cuenta = t["palabra"].value_counts()
    por_palabra = {k: int(cuenta.get(k, 0)) for k in PALABRAS}
    por_grupo = {}
    for grupo, s in t.groupby("grupo"):
        c = s["palabra"].value_counts()
        d = int(s["desviacion_c"].sum())
        por_grupo[grupo] = {"filas": int(len(s)), **{k: int(c.get(k, 0)) for k in PALABRAS},
                            "real": euros(s["real_c"].sum()), "presupuesto": euros(s["presupuesto_c"].sum()),
                            "desviacion": euros(d), "palabra": palabra(d)}
    combinaciones = []
    for (clase, centro), s in t.groupby(["clase_coste", "centro_coste"]):
        c = s["palabra"].value_counts()
        d, pr = int(s["desviacion_c"].sum()), int(s["presupuesto_c"].sum())
        combinaciones.append({"clase_coste": clase, "centro_coste": centro, "nombre": s["nombre"].iloc[0],
                              "grupo": s["grupo"].iloc[0], "meses_desfavorables": int(c.get("desfavorable", 0)),
                              "meses_favorables": int(c.get("favorable", 0)),
                              "meses_sin_desviacion": int(c.get("sin desviación", 0)),
                              "real": euros(s["real_c"].sum()), "presupuesto": euros(pr), "desviacion": euros(d),
                              "desviacion_pct": d / pr * 100 if pr else None, "palabra": palabra(d)})
    total_d = int(t["desviacion_c"].sum())
    variables = [c for c in combinaciones if c["grupo"] == "variable"]
    mwh_real, mwh_pres = float(op["mwh_brutos"].sum()), float(op["mwh_presupuestados"].sum())
    return {"total": {"real": euros(t["real_c"].sum()), "presupuesto": euros(t["presupuesto_c"].sum()),
                      "desviacion": euros(total_d), "palabra": palabra(total_d)},
            "filas_por_palabra": por_palabra, "por_grupo": por_grupo, "combinaciones": combinaciones,
            "variables_r3": {"combinaciones": len(variables),
                             "favorables_en_el_anio": sum(1 for c in variables if c["palabra"] == "favorable"),
                             "mwh_reales_por_debajo": bool(mwh_real < mwh_pres)}}


def bloque_mwh(t, op):
    """Bloque 4: los MWh reales frente a los presupuestados de cada mes, el factor de carga y los días de parada.
    Los niveles del mes se toman de la tabla, uno por mes, nunca sumados entre clases."""
    mwh = nivel_mensual(t, "mwh_brutos")
    pres = nivel_mensual(t, "mwh_presupuestados")
    factor = nivel_mensual(t, "factor_carga")
    dias = nivel_mensual(t, "dias_parada")
    dias_pres = dict(zip(op["mes"], op["dias_parada_presupuestados"]))
    meses = [{"mes": int(k), "nombre": MESES[int(k) - 1], "mwh_brutos": float(mwh[k]),
              "mwh_presupuestados": float(pres[k]),
              "real_sobre_presupuestado_pct": float(mwh[k]) / float(pres[k]) * 100 if pres[k] else None,
              "palabra": palabra_mwh(float(mwh[k]), float(pres[k])), "factor_carga": float(factor[k]),
              "dias_parada": int(dias[k]), "dias_parada_presupuestados": int(dias_pres.get(int(k), 0))}
             for k in sorted(mwh.index)]
    total_real, total_pres = sum(x["mwh_brutos"] for x in meses), sum(x["mwh_presupuestados"] for x in meses)
    bajo = min(meses, key=lambda x: (x["factor_carga"], x["mes"]))
    return {"meses": meses, "total_real": total_real, "total_presupuestado": total_pres,
            "real_sobre_presupuestado_pct": total_real / total_pres * 100 if total_pres else None,
            "palabra": palabra_mwh(total_real, total_pres),
            "factor_mas_bajo": {"mes": bajo["mes"], "factor_carga": bajo["factor_carga"]},
            "dias_parada": {"real": sum(x["dias_parada"] for x in meses),
                            "presupuestado": sum(x["dias_parada_presupuestados"] for x in meses)},
            "formula_presupuestados": f"{POTENCIA_MW} MW × horas del mes sin la parada presupuestada "
                                      f"({PARADA_PRESUPUESTADA[0].isoformat()} a {PARADA_PRESUPUESTADA[1].isoformat()})"
                                      f" × {FACTOR_PRESUPUESTADO} (reglas de negocio R3)"}


# =====================================================================================================================
# 6. Variables: tipificación, estadísticos y categóricas
# =====================================================================================================================

def tipo_numerica(valores):
    """Discreta o continua con la regla de la comprobación 13."""
    v = pd.Series(valores).dropna().astype(float)
    limite = min(PARAM_DISCRETA_MAX, PARAM_DISCRETA_PCT * len(v))
    entera = bool((v == v.round()).all())
    return "discreta" if entera and v.nunique() <= limite else "continua"


def estadisticos(nombre, valores, unidad, nivel):
    """Resumen de una magnitud con las cuatro señales de la comprobación 17."""
    v = pd.Series(valores, dtype=float)
    ok = v.dropna()
    st = {"columna": nombre, "unidad": unidad, "nivel": nivel, "n": int(len(ok)), "nulos": int(v.isna().sum()),
          "media": float(ok.mean()), "mediana": float(ok.median()), "desviacion_tipica": float(ok.std()),
          "minimo": float(ok.min()), "p05": float(ok.quantile(0.05)), "p25": float(ok.quantile(0.25)),
          "p75": float(ok.quantile(0.75)), "p95": float(ok.quantile(0.95)), "maximo": float(ok.max()),
          "asimetria": float(ok.skew()), "distintos": int(ok.nunique()), "tipo": tipo_numerica(ok)}
    senales = []
    if st["desviacion_tipica"] and abs(st["media"] - st["mediana"]) > PARAM_MEDIA_MEDIANA * st["desviacion_tipica"]:
        senales.append("media lejos de la mediana")
    if st["distintos"] > 1 and st["p25"] == st["mediana"] == st["p75"]:
        senales.append("cuartiles iguales a un mismo valor")
    positivos = ok[ok > 0]
    if len(positivos) and positivos.max() / positivos.min() >= PARAM_ORDENES:
        senales.append("mínimo y máximo de órdenes de magnitud distintos")
    if st["distintos"] == 2:
        senales.append("variable binaria entre las continuas")
    st["senales"] = senales
    st["muy_asimetrica"] = bool(abs(st["asimetria"]) > PARAM_ASIMETRIA)
    return st


def bloque_variables(t, op):
    """Estadísticos de las magnitudes, frecuencias de las categóricas y tipificación de las columnas."""
    numericas = [estadisticos("real", t["real_c"] / 100, "€", "fila (clase, centro y mes)"),
                 estadisticos("presupuesto", t["presupuesto_c"] / 100, "€", "fila (clase, centro y mes)"),
                 estadisticos("desviacion", t["desviacion_c"] / 100, "€", "fila (clase, centro y mes)"),
                 estadisticos("mwh_brutos", op["mwh_brutos"], "MWh", "mes"),
                 estadisticos("mwh_presupuestados", op["mwh_presupuestados"], "MWh", "mes"),
                 estadisticos("factor_carga", op["factor_carga"], "tanto por uno", "mes"),
                 estadisticos("dias_parada", op["dias_parada"], "días", "mes")]
    # Las medianas del real por grupo, para leer la variable asimétrica (comprobación 9)
    medianas = {k: float(v) for k, v in (t["real_c"] / 100).groupby(t["grupo"]).median().items()}
    clases = t.drop_duplicates("clase_coste")
    categoricas = []
    for col in ("grupo", "tributo", "componente_mwh"):
        c = clases[col].fillna("(vacío)").value_counts()
        categoricas.append({"columna": col, "nivel": "clase de coste", "base": int(len(clases)),
                            "cardinalidad": int(c.size), "dominante": str(c.index[0]),
                            "frecuencias": [{"valor": str(k), "clases": int(v), "pct": v / len(clases) * 100}
                                            for k, v in c.items()]})
    sa = int(t["sin_apuntes"].sum())
    categoricas.append({"columna": "sin_apuntes", "nivel": "fila", "base": int(len(t)), "cardinalidad": 2,
                        "dominante": "no" if sa < len(t) - sa else "sí",
                        "frecuencias": [{"valor": "sí", "filas": sa, "pct": sa / len(t) * 100},
                                        {"valor": "no", "filas": int(len(t) - sa), "pct": (len(t) - sa) / len(t) * 100}]})
    tip = [{"columna": "clase_coste", "grupo_columnas": "claves", "tipo": "identificador"},
           {"columna": "centro_coste", "grupo_columnas": "claves", "tipo": "identificador"},
           {"columna": "mes", "grupo_columnas": "claves", "tipo": "fecha"},
           {"columna": "grupo", "grupo_columnas": "atributos de la clase", "tipo": "categorica"},
           {"columna": "tributo", "grupo_columnas": "atributos de la clase", "tipo": "categorica"},
           {"columna": "componente_mwh", "grupo_columnas": "atributos de la clase", "tipo": "categorica"}]
    for st in numericas:
        tip.append({"columna": st["columna"], "grupo_columnas": "importes" if st["unidad"] == "€" else "operación",
                    "tipo": st["tipo"]})
    tip.append({"columna": "sin_apuntes", "grupo_columnas": "marca", "tipo": "categorica"})
    return numericas, categoricas, tip, medianas


# =====================================================================================================================
# 7. El cálculo entero, sin escribir nada
# =====================================================================================================================

def calcular(tablas, calidad=None):
    """Devuelve el diccionario con la población, la tabla, los cuatro bloques, las variables y las validaciones."""
    t, op, p, val = construir_tabla(tablas)
    sin = t[t["sin_apuntes"]]
    r = {"poblacion": p,
         "tabla": {"filas": int(len(t)), "columnas": 14,
                   "combinaciones": int(t[["clase_coste", "centro_coste"]].drop_duplicates().shape[0]),
                   "combinaciones_con_apuntes": int(t.loc[~t["sin_apuntes"], ["clase_coste", "centro_coste"]]
                                                    .drop_duplicates().shape[0]),
                   "sin_apuntes": {"filas": int(len(sin)),
                                   "con_presupuesto": int((sin["presupuesto_c"] != 0).sum()),
                                   "por_clase": {k: int(v) for k, v in sin.groupby("clase_coste").size().items()},
                                   "meses_por_clase": {k: [int(x) for x in s["mes"]]
                                                       for k, s in sin.groupby("clase_coste")}},
                   "real": euros(t["real_c"].sum()), "presupuesto": euros(t["presupuesto_c"].sum()),
                   "desviacion": euros(t["desviacion_c"].sum()), "palabra": palabra(int(t["desviacion_c"].sum())),
                   "grupos_de_columnas": {
                       "claves": ["clase_coste", "centro_coste", "mes"],
                       "atributos de la clase": ["grupo", "tributo", "componente_mwh"],
                       "importes (€)": ["real", "presupuesto", "desviacion"],
                       "operación, un nivel por mes que no se suma entre clases ni centros":
                           ["mwh_brutos", "mwh_presupuestados", "factor_carga", "dias_parada"],
                       "marca": ["sin_apuntes"]}},
         "filas": [{"clase_coste": f["clase_coste"], "centro_coste": f["centro_coste"], "mes": int(f["mes"]),
                    "grupo": f["grupo"], "tributo": f["tributo"],
                    "componente_mwh": None if pd.isna(f["componente_mwh"]) else f["componente_mwh"],
                    "real": euros(f["real_c"]), "presupuesto": euros(f["presupuesto_c"]),
                    "desviacion": euros(f["desviacion_c"]), "palabra": f["palabra"],
                    "sin_apuntes": bool(f["sin_apuntes"]), "n_apuntes": int(f["n_apuntes"]),
                    "mwh_brutos": float(f["mwh_brutos"]), "mwh_presupuestados": float(f["mwh_presupuestados"]),
                    "factor_carga": float(f["factor_carga"]), "dias_parada": int(f["dias_parada"])}
                   for _, f in t.iterrows()],
         "reparto": bloque_reparto(t, tablas["dim_centro_coste"]),
         "ritmo": bloque_ritmo(t, op),
         "desviaciones": bloque_desviaciones(t, op),
         "mwh": bloque_mwh(t, op),
         "validaciones": val}
    r["numericas"], r["categoricas"], r["tipificacion"], r["medianas_real_por_grupo"] = bloque_variables(t, op)
    r["problemas_calidad"] = [{"id": x.get("id"), "tabla": x.get("tabla"), "columna": x.get("columna"),
                               "texto": f"{x.get('resultado', '')}. {x.get('observacion', '')}".strip()}
                              for x in (calidad or {}).get("problemas", [])]
    return r


# =====================================================================================================================
# 8. Interpretación: hallazgos, alertas, hipótesis y comprobaciones
# =====================================================================================================================

def eur(x, d=2):
    """Euros a la española."""
    return g.numero(x, d, " €")


def pct(x, d=1):
    """Porcentaje a la española."""
    return g.numero(x, d, " %")


def interpretar(r, hay_lo_esperable, proteccion):
    """Escribe hallazgos, alertas, hipótesis, comprobaciones y parámetros a partir de las cifras calculadas."""
    t, rep, rit, des, mw = r["tabla"], r["reparto"], r["ritmo"], r["desviaciones"], r["mwh"]
    total = des["total"]
    hall, ale, hip = [], [], []

    # 8.1 La desviación total: hallazgo si ningún grupo cambia de palabra; si alguno la invierte, alerta (§5)
    contrarios = [k for k, v in des["por_grupo"].items() if v["palabra"] != total["palabra"]]
    texto_total = (f"El real de 2025 suma {eur(total['real'])} frente a un presupuesto de {eur(total['presupuesto'])}. "
                   f"La desviación es de {g.numero(total['desviacion'], 2, ' €', con_signo=True)}, "
                   f"{total['palabra']} ({t['filas']} filas; columnas real y presupuesto).")
    if contrarios:
        vista = "; ".join(f"{k}, {g.numero(v['desviacion'], 2, ' €', con_signo=True)} {v['palabra']}"
                          for k, v in des["por_grupo"].items())
        ale.append({"id": "A-01", "texto": texto_total + f" Al separar por grupo cambia de palabra en "
                    f"{', '.join(contrarios)}: {vista}. El total no se lee solo.", "origen": None})
    else:
        hall.append({"id": "H-01", "texto": texto_total, "dimensiones_comprobadas": ["grupo", "centro", "clase", "mes"]})

    # 8.2 El reparto
    g1, c1 = rep["por_grupo"][0], rep["por_centro"][0]
    hall.append({"id": f"H-{len(hall) + 1:02d}", "texto": f"El grupo {g1['grupo']} reúne el {pct(g1['parte_pct'])} "
                 f"del real de 2025 y el centro {c1['centro_coste']} ({c1['nombre']}), el {pct(c1['parte_pct'])} "
                 f"({t['filas']} filas; columna real, base el real del año).",
                 "dimensiones_comprobadas": ["grupo", "centro", "clase"]})
    pa = rep["pareto"]
    hall.append({"id": f"H-{len(hall) + 1:02d}", "texto": f"{pa['elementos_80']} de las {pa['elementos']} "
                 f"combinaciones de clase y centro suman el 80 % del real ({pct(pa['pct_elementos_80'])} de las "
                 f"combinaciones). La clase A tiene {pa['abc']['A']['elementos']}, la B {pa['abc']['B']['elementos']} "
                 f"y la C {pa['abc']['C']['elementos']}.", "dimensiones_comprobadas": ["clase", "centro"]})

    # 8.3 Las desviaciones
    fp = des["filas_por_palabra"]
    hall.append({"id": f"H-{len(hall) + 1:02d}", "texto": f"De las {t['filas']} filas, {fp['desfavorable']} son "
                 f"desfavorables, {fp['favorable']} favorables y {fp['sin desviación']} sin desviación (columna "
                 f"desviacion).", "dimensiones_comprobadas": ["grupo", "combinación", "mes"]})
    peor = max(des["combinaciones"], key=lambda c: (c["meses_desfavorables"], c["desviacion"]))
    hall.append({"id": f"H-{len(hall) + 1:02d}", "texto": f"{peor['clase_coste']} {peor['centro_coste']} "
                 f"({peor['nombre']}) es desfavorable en {peor['meses_desfavorables']} de 12 meses; en el año queda "
                 f"un {g.numero(peor['desviacion_pct'], 2, ' %')} por encima de su presupuesto (12 filas; columna "
                 f"desviacion).", "dimensiones_comprobadas": ["mes"]})

    # 8.4 Los MWh y el ritmo
    m10 = max(mw["meses"], key=lambda x: (x["dias_parada"] - x["dias_parada_presupuestados"], -x["mes"]))
    hall.append({"id": f"H-{len(hall) + 1:02d}", "texto": f"Los MWh reales de 2025 son el "
                 f"{g.numero(mw['real_sobre_presupuestado_pct'], 2, ' %')} de los presupuestados, "
                 f"{mw['palabra']}. El mes más alejado es {MESES_LARGOS[m10['mes'] - 1]}, con "
                 f"{g.numero(m10['dias_parada'])} días de parada frente a "
                 f"{g.numero(m10['dias_parada_presupuestados'])} presupuestados (12 meses; columnas mwh_brutos y "
                 f"dias_parada).", "dimensiones_comprobadas": ["mes"]})
    b, a = rit["mes_mas_bajo"], rit["mes_mas_alto"]
    mb = rit["meses"][b["mes"] - 1]
    hall.append({"id": f"H-{len(hall) + 1:02d}", "texto": f"El real más bajo es el de {MESES_LARGOS[b['mes'] - 1]}, "
                 f"{eur(b['real'], 0)}, con {g.numero(mb['dias_parada'])} días de parada; el más alto, el de "
                 f"{MESES_LARGOS[a['mes'] - 1]}, {eur(a['real'], 0)} (columna real por mes).",
                 "dimensiones_comprobadas": ["mes", "trimestre"]})
    hall.append({"id": f"H-{len(hall) + 1:02d}", "texto": f"Hay {t['sin_apuntes']['filas']} filas sin apuntes, con "
                 f"real 0,00 €. De ellas, {t['sin_apuntes']['con_presupuesto']} tienen presupuesto distinto de cero "
                 f"(columna sin_apuntes).", "dimensiones_comprobadas": ["clase", "mes"]})

    # 8.5 Alertas: lo heredado de calidad, la escala mezclada, la parada y un solo año
    # El texto heredado va tal cual; se dice a qué bloque va y si nombra el año de esta población
    bloques = {("extracto", "importe"): "al ritmo del real (bloque 2)",
               ("operacion_mensual", "factor_carga"): "a los MWh (bloque 4)"}
    for x in r["problemas_calidad"]:
        texto = x["texto"].rstrip(". ") + "."
        dentro = (f"Nombra {ANIO} y se lleva {bloques.get((x['tabla'], x['columna']), 'a su bloque')}."
                  if str(ANIO) in texto else f"No nombra {ANIO}: queda fuera de la población de este análisis.")
        ale.append({"id": f"A-{len(ale) + 1:02d}", "texto": f"Heredado de calidad: {texto} {dentro}",
                    "origen": f"calidad-datos {x['id']}"})
    # Una señal de cuartiles iguales en una magnitud con ceros: se dice cuántos ceros la causan
    for s in r["numericas"]:
        if "cuartiles iguales a un mismo valor" in s["senales"] and s["mediana"] == 0:
            ceros = sum(1 for f in r["mwh"]["meses"] if f.get(s["columna"]) == 0) if s["nivel"] == "mes" else None
            ale.append({"id": f"A-{len(ale) + 1:02d}", "texto": f"{s['columna']} da la señal de cuartiles iguales "
                        f"en 0" + (f": {ceros} de {s['n']} meses valen 0" if ceros is not None else "")
                        + ". Es un valor real de la magnitud, no un código de ausencia.", "origen": None})
    real_st = r["numericas"][0]
    if real_st["senales"]:
        ale.append({"id": f"A-{len(ale) + 1:02d}", "texto": f"El real por fila da estas señales: "
                    f"{', '.join(real_st['senales'])}. Cada fila es una clase distinta con su propia escala; se lee por "
                    f"clase o por grupo, no como una sola distribución.", "origen": None})
    parada = [x for x in mw["meses"] if x["dias_parada"] or x["dias_parada_presupuestados"]]
    if parada:
        ale.append({"id": f"A-{len(ale) + 1:02d}", "texto": "Los meses con parada ("
                    f"{', '.join(MESES_LARGOS[x['mes'] - 1] for x in parada)}) están cerrados y enteros. Su real se "
                    "lee con sus días de parada frente a su presupuesto, nunca frente al mes anterior.", "origen": None})
    ale.append({"id": f"A-{len(ale) + 1:02d}", "texto": "Solo 2025 tiene presupuesto de gasto: no hay variación "
                "interanual, estacionalidad ni CAGR.", "origen": None})

    # 8.6 Hipótesis, cada una con lo que haría falta (comprobación 8)
    if peor["meses_desfavorables"] == 12:
        hip.append({"id": "Hi-01", "texto": f"La partida «{peor['nombre']}» ({peor['clase_coste']} "
                    f"{peor['centro_coste']}) queda por encima de su presupuesto todos los meses. "
                    "Puede ser un presupuesto por debajo del gasto habitual o un gasto que creció. No es el tamaño del "
                    "grupo ni el calendario, porque pasa en los doce meses, con parada y sin ella.",
                    "que_haria_falta": "el criterio con que se hizo su presupuesto y el detalle de sus facturas"})
    fb = mw["factor_mas_bajo"]
    sin_parada = [x["factor_carga"] for x in mw["meses"] if x["mes"] != fb["mes"] and not x["dias_parada"]]
    if sin_parada and fb["factor_carga"] < min(sin_parada):
        hip.append({"id": f"Hi-{len(hip) + 1:02d}", "texto": f"El factor de carga de {MESES_LARGOS[fb['mes'] - 1]}, "
                    f"{g.numero(fb['factor_carga'], 4)}, queda por debajo del de todos los meses sin parada. Puede "
                    "ser un error del dato o una bajada real de producción.",
                    "que_haria_falta": "la confirmación del dato por operación de la planta"})

    # 8.7 Comprobaciones, con su estado
    c = []

    def comp(n, nombre, estado, detalle):
        c.append({"comprobacion": f"{n} {nombre}", "estado": estado, "detalle": detalle})

    comp(1, "Tiempo", "aplicada_con_resultado", "Meses ordenados; los doce cerrados y enteros, sin periodo incompleto. "
         "Septiembre y octubre llevan parada y se leen con sus días. Serie mirada por mes y por trimestre.")
    comp(2, "Pareto y ABC", "aplicada_con_resultado", f"Dos parejas. Combinación de clase y centro con el real: "
         f"{pa['elementos_80']} de {pa['elementos']} suman el 80 %; sin negativos ({pa['negativos']['elementos']}). "
         f"Centro con el real: tres elementos, solo en tabla.")
    comp(3, "Respaldo de cada cifra", "aplicada_con_resultado", "Cada hallazgo dice su cifra, sus filas y su columna.")
    comp(4, "Datos personales en el informe", "aplicada_sin_nada_relevante", "Ninguna columna de la tabla tiene "
         "nombres, correos, teléfonos, documentos ni cuentas; los centros van por su nombre.")
    comp(5, "Códigos sin etiqueta", "aplicada_sin_nada_relevante", "Cada clase y cada centro tienen su nombre en sus "
         "dimensiones; cada magnitud, su unidad.")
    comp(6, "Reproducibilidad", "aplicada_con_resultado", "Versiones, fecha de ejecución, tamaño y huella de las cinco "
         "tablas en Contexto.")
    comp(7, "Correlaciones", "no_aplica", "No hay variable objetivo y el análisis no las pide.")
    comp(8, "Forma de las hipótesis", "aplicada_con_resultado" if hip else "aplicada_sin_nada_relevante",
         f"{len(hip)} hipótesis, cada una con lo que haría falta y las explicaciones alternativas repasadas.")
    asim = [s["columna"] for s in r["numericas"] if s["muy_asimetrica"]]
    comp(9, "Variables asimétricas", "aplicada_con_resultado" if asim else "aplicada_sin_nada_relevante",
         f"Muy asimétricas (|asimetría| > {g.numero(PARAM_ASIMETRIA, 1)}): {', '.join(asim) or 'ninguna'}. El real por "
         f"grupo se compara con la mediana: " + "; ".join(f"{k} {eur(v, 0)}"
                                                         for k, v in r["medianas_real_por_grupo"].items()) + ".")
    comp(10, "Gráficos", "aplicada_con_resultado", "Un eje vertical por gráfico, meses con su nombre, títulos sacados "
         "del dato y cada porcentaje con su base.")
    comp(11, "Series de negocio", "aplicada_con_resultado", "Media móvil de tres meses y tendencias lineal y "
         "exponencial con su R². No se calcula: " + "; ".join(f"{x['que']}, porque {x['motivo']}"
                                                              for x in rit["no_calculado"]) + ".")
    comp(12, "Frente al objetivo", "no_aplica", "El caso no tiene modelo predictivo (ficha, apartado 1).")
    comp(13, "Discreta o continua", "aplicada_con_resultado", "Regla min(20, 5 % de las filas) sobre cada magnitud en "
         "su nivel: 156 filas para los importes y 12 meses para la operación.")
    comp(14, "Texto", "no_aplica", "La tabla no tiene columnas de texto libre.")
    maxcard = max(x["cardinalidad"] for x in r["categoricas"])
    comp(15, "Alta cardinalidad", "aplicada_sin_nada_relevante", f"La categórica con más valores tiene {maxcard}; el "
         f"límite es {PARAM_ALTA_CARDINALIDAD}. Las claves tienen {t['combinaciones']} combinaciones.")
    comp(16, "Observaciones de la persona", "aplicada_con_resultado", "El apartado se conserva entre ejecuciones; "
         "queda pendiente la revisión de la persona.")
    comp(17, "La tabla de estadísticos se lee", "aplicada_con_resultado", "; ".join(
        f"{s['columna']}: {', '.join(s['senales']) or 'sin señales'}" for s in r["numericas"]) + ".")
    comp(18, "Lo esperable", "aplicada_con_resultado" if hay_lo_esperable else "no_aplica",
         "Las reglas de negocio del caso no tienen la tabla «Lo esperable»." if not hay_lo_esperable else
         "Las reglas traen la tabla; está pendiente de medir fila a fila.")

    # 8.8 Parámetros, los del método y los que fija este script
    parametros = [
        {"nombre": "numérica discreta", "valor": f"entera y como mucho min({PARAM_DISCRETA_MAX}, "
         f"{g.numero(PARAM_DISCRETA_PCT * 100)} % de las filas) valores distintos", "origen": "por defecto"},
        {"nombre": "filas mínimas frente al objetivo", "valor": PARAM_FILAS_MIN_OBJETIVO,
         "origen": "por defecto; no se usa, el caso no tiene objetivo"},
        {"nombre": "alta cardinalidad", "valor": f"más de {PARAM_ALTA_CARDINALIDAD} valores", "origen": "por defecto"},
        {"nombre": "las más frecuentes en alta cardinalidad", "valor": PARAM_MAS_FRECUENTES, "origen": "por defecto"},
        {"nombre": "texto muy corto", "valor": f"menos de {PARAM_TEXTO_CORTO} caracteres",
         "origen": "por defecto; no se usa, no hay texto"},
        {"nombre": "diagrama de caja", "valor": f"solo si aporta y nunca con más de {PARAM_CAJA_MAX_FILAS} filas",
         "origen": "por defecto; no se dibuja ninguno"},
        {"nombre": "parte con que se cruza el objetivo", "valor": "entrenamiento",
         "origen": "por defecto; no se usa, el caso no tiene objetivo"},
        {"nombre": "ventana de la media móvil", "valor": f"{PARAM_VENTANA_MOVIL} meses", "origen": "este script"},
        {"nombre": "cortes ABC", "valor": f"A hasta el {g.numero(PARAM_CORTE_A)} % con el elemento que lo alcanza; "
         f"B hasta el {g.numero(PARAM_CORTE_B)} %; empates por clave", "origen": "comprobación 2; el corte, este script"},
        {"nombre": "grupo pequeño que acumula casi todo", "valor": f"el {g.numero(PARAM_GRUPO_PEQUENO)} % de los "
         f"elementos o menos suma el 80 %", "origen": "este script"},
        {"nombre": "señal media lejos de la mediana", "valor": f"más de {g.numero(PARAM_MEDIA_MEDIANA, 1)} "
         f"desviaciones típicas", "origen": "este script"},
        {"nombre": "señal de órdenes de magnitud", "valor": f"máximo de {g.numero(PARAM_ORDENES)} veces el mínimo "
         f"positivo o más", "origen": "este script"},
        {"nombre": "variable muy asimétrica", "valor": f"|asimetría| > {g.numero(PARAM_ASIMETRIA, 1)}",
         "origen": "este script"},
        {"nombre": "actividad presupuestada", "valor": f"{POTENCIA_MW} MW; factor {g.numero(FACTOR_PRESUPUESTADO, 2)}; "
         f"parada del {PARADA_PRESUPUESTADA[0].strftime('%d/%m/%Y')} al {PARADA_PRESUPUESTADA[1].strftime('%d/%m/%Y')}",
         "origen": "reglas de negocio R3 y §5"}]

    # 8.9 Lo que dicen los datos personales
    if proteccion is None:
        datos_personales = ("No existe docs/fuentes/proteccion-datos.json: los datos no pasaron por la "
                            "protección, porque el caso no tiene datos personales (reglas de negocio §9). Los "
                            "responsables de los centros van por su cargo. Este análisis no usa ni deja ninguna "
                            "columna con datos de personas.")
    else:
        datos_personales = ("docs/fuentes/proteccion-datos.json existe; su contenido: "
                            + json.dumps(proteccion, ensure_ascii=False)[:500])
    return hall, ale, hip, c, parametros, datos_personales


# =====================================================================================================================
# 9. El informe HTML, generado solo desde el JSON
# =====================================================================================================================

def esc(x):
    """Escapa un texto para el HTML."""
    return html.escape(str(x))


def grafico(titulo, subtitulo, svg, fuente="Fuente: extracto de SAP, presupuesto de gasto y operación de 2025."):
    """Bloque de un gráfico: título que dice la conclusión, subtítulo con la medida, dibujo y fuente."""
    return (f'<div class="grafico"><p class="g-titulo">{esc(titulo)}</p><p class="g-subtitulo">{esc(subtitulo)}</p>'
            f'{svg}<p class="g-fuente">{esc(fuente)}</p></div>')


def fila_graficos(*bloques):
    """Dos o más gráficos lado a lado."""
    return f'<div class="fila-bloque"><div class="fila">{"".join(bloques)}</div></div>'


def tabla_html(cabeceras, filas, numericas=(), fuente="Fuente: extracto de SAP, presupuesto de gasto y operación."):
    """Tabla con las columnas numéricas a la derecha y su fuente debajo."""
    cab = "".join(f'<th class="num">{esc(c)}</th>' if i in numericas else f"<th>{esc(c)}</th>"
                  for i, c in enumerate(cabeceras))
    cuerpo = "".join("<tr>" + "".join(f'<td class="num">{esc(v)}</td>' if i in numericas else f"<td>{esc(v)}</td>"
                                      for i, v in enumerate(f)) + "</tr>" for f in filas)
    return f'<table><thead><tr>{cab}</tr></thead><tbody>{cuerpo}</tbody></table><p class="fuente">{esc(fuente)}</p>'


def lista(textos):
    """Lista de viñetas."""
    return "<ul>" + "".join(f"<li>{esc(x)}</li>" for x in textos) + "</ul>"


def escalar(series, partes=5):
    """Pasa series de euros a la unidad del gráfico: millones si algún valor pasa del millón; y los decimales que
    hacen falta para que las marcas del eje no repitan números. La cifra exacta está en el JSON y en las tablas.
    Devuelve las series escaladas, el texto de la unidad, su sufijo y los decimales."""
    todos = [v for s in series.values() for v in s]
    mayor = max(abs(v) for v in todos) if todos else 0
    factor, unidad, sufijo = (1e6, "millones de euros", " M€") if mayor >= 1e6 else (1.0, "euros", " €")
    escaladas = {k: [v / factor for v in s] for k, s in series.items()}
    rango = (max(todos) - min(todos)) / factor if todos else 0
    paso = rango / partes
    decimales = 0 if paso >= 1 or paso == 0 else min(4, math.ceil(-math.log10(paso)) + 1)
    return escaladas, unidad, sufijo, decimales


def escala_importes(valores, intervalos):
    """Unidad del eje de un histograma de importes: millones si alguno pasa del millón; y los decimales que hacen
    falta para que el ancho de un tramo se pueda escribir sin repetir números."""
    mayor = max(abs(v) for v in valores) if valores else 0
    factor, unidad = (1e6, "millones de €") if mayor >= 1e6 else (1.0, "€")
    v = [x / factor for x in valores]
    paso = (max(v) - min(v)) / intervalos if v else 0
    decimales = 0 if paso >= 1 or paso == 0 else min(4, math.ceil(-math.log10(paso)) + 1)
    return v, unidad, decimales


def informe_html(d):
    """El informe entero, con la estructura del método, a partir solo del JSON."""
    css = (ASSETS / "estilo.css").read_text(encoding="utf-8")
    extra = ("nav a{display:block;color:#0b0b0b;text-decoration:none;font-size:15px;padding:3px 0}"
             "h3{font-size:16px;font-weight:700;margin:24px 0 8px}li{max-width:75ch}")
    secciones = []

    def seccion(titulo, cuerpo):
        ancla = f"s{len(secciones) + 1}"
        secciones.append((ancla, titulo, f'<h2 id="{ancla}">{esc(titulo)}</h2>{cuerpo}'))

    res = d["resultado"]
    if "tabla" not in d:
        seccion("Resumen ejecutivo", f"<p>{esc(res['estado'])}: {esc(res['resumen'])}</p>")
        seccion("Siguiente paso", f"<p>{esc(res['siguiente'])}</p>")
        return _pagina(d, css, extra, secciones)

    t, rep, rit, des, mw = d["tabla"], d["reparto"], d["ritmo"], d["desviaciones"], d["mwh"]
    p = d["poblacion"]
    fuera = {x["id"]: x for x in p["fuera"]}

    # 9.1 Resumen ejecutivo: tres a cinco conclusiones, sacadas de los hallazgos y alertas
    total = des["total"]
    peor = max(des["combinaciones"], key=lambda c: (c["meses_desfavorables"], c["desviacion"]))
    g1, c1 = rep["por_grupo"][0], rep["por_centro"][0]
    resumen = [
        f"El gasto de 2025 queda {g.numero(total['desviacion'], 0, ' €', con_signo=True)} frente a su presupuesto, "
        f"una desviación {total['palabra']} sobre {eur(total['presupuesto'], 0)}.",
        f"El gasto se concentra en el grupo {g1['grupo']}, con el {pct(g1['parte_pct'])} del real. Por centro, "
        f"{c1['nombre']} reúne el {pct(c1['parte_pct'])}.",
        f"{peor['nombre']} ({peor['centro_coste']}) se pasa de su presupuesto {peor['meses_desfavorables']} de 12 "
        f"meses; acaba el año un {g.numero(peor['desviacion_pct'], 2, ' %')} por encima.",
        f"La central produjo el {g.numero(mw['real_sobre_presupuestado_pct'], 2, ' %')} de los MWh presupuestados, "
        f"con {g.numero(mw['dias_parada']['real'])} días de parada frente a "
        f"{g.numero(mw['dias_parada']['presupuestado'])} presupuestados.",
        "Siguiente paso: con esta tabla se pueden calcular las seis preguntas del caso, después de que la persona "
        "responsable escriba sus observaciones."]
    seccion("Resumen ejecutivo", lista(resumen))

    # 9.2 Contexto
    ent = d["entorno"]
    filas_ent = [[e["ruta"], g.numero(e["filas"]), g.numero(e["columnas"]), g.numero(e["bytes"]), e["sha256"][:16]]
                 for e in d["entradas"]]
    seccion("Contexto",
            f"<p>La tabla no existe en disco: el script la suma en memoria a partir de cinco tablas de solo lectura. "
            f"Tiene {g.numero(t['filas'])} filas, una por clase de coste, centro y mes de 2025, con "
            f"{g.numero(t['columnas'])} columnas. El periodo va de enero a diciembre de 2025, los doce meses cerrados; "
            f"la fecha de los datos es el {esc(d['fecha_datos'])}.</p>"
            f"<p>El real de una fila es la suma de los apuntes de 2025 a un centro de coste de esa clase y ese mes. "
            f"El presupuesto es el del escenario base. Los MWh, el factor de carga y los días de parada son un nivel "
            f"del mes: se repiten en las filas del mes y no se suman entre clases ni entre centros.</p>"
            + tabla_html(["Tabla leída", "Filas", "Columnas", "Bytes", "Huella (inicio)"], filas_ent, (1, 2, 3),
                         "Fuente: data/processed, huellas SHA-256 completas en el JSON.")
            + f"<p>Ejecutado el {esc(d['fecha_ejecucion'])} con Python {esc(ent['python'])}, pandas "
            f"{esc(ent['pandas'])}, numpy {esc(ent['numpy'])}, pyarrow {esc(ent['pyarrow'])} y matplotlib "
            f"{esc(ent['matplotlib'])}. Teoría aplicada: {esc('; '.join(d['teoria_aplicada']))}.</p>")

    # 9.3 Visión general: los cinco grupos de columnas y la población
    grupos = [f"{k}: {', '.join(v)}" for k, v in t["grupos_de_columnas"].items()]
    pob = [[f"apuntes de 2025", g.numero(p["apuntes_2025"]["apuntes"]), eur(p["apuntes_2025"]["importe"]), "-"],
           ["al real, a los tres centros", g.numero(p["al_real"]["apuntes"]), eur(p["al_real"]["importe"]), "entra"]]
    for x in p["fuera"]:
        pob.append([x["que"], g.numero(x["apuntes"]), eur(x["importe"]), f"fuera: {x['regla']}"])
    sa = t["sin_apuntes"]
    seccion("Visión general",
            "<p>Las columnas van en cinco grupos. Las claves reconocen la fila y no son magnitudes.</p>"
            + lista(grupos)
            + tabla_html(["Apuntes", "Número", "Importe", "Tratamiento"], pob, (1, 2),
                         "Fuente: extracto de SAP de 2024 y 2025.")
            + f"<p>Las {g.numero(t['filas'])} filas salen del presupuesto: {g.numero(t['combinaciones'])} "
            f"combinaciones de clase y centro por doce meses. Tienen apuntes {g.numero(t['combinaciones_con_apuntes'])} "
            f"combinaciones. Hay {g.numero(sa['filas'])} filas sin apuntes, con real 0,00 €; "
            f"{g.numero(sa['con_presupuesto'])} de ellas tienen presupuesto distinto de cero. Por clase: "
            + esc("; ".join(f"{k} en {v} meses" for k, v in sa["por_clase"].items())) + ".</p>")

    # 9.4 Variables numéricas: estadísticos, histogramas y el bloque 3 de las desviaciones
    cab = ["Columna", "Nivel", "Tipo", "n", "Media", "Mediana", "Desv. típica", "Mínimo", "Máximo", "Asimetría",
           "Señales"]
    filas_num = []
    for s in d["numericas"]:
        dec = 4 if s["unidad"] == "tanto por uno" else (2 if s["unidad"] == "€" else 0)
        filas_num.append([f"{s['columna']} ({s['unidad']})", s["nivel"], s["tipo"], g.numero(s["n"]),
                          g.numero(s["media"], dec), g.numero(s["mediana"], dec), g.numero(s["desviacion_tipica"], dec),
                          g.numero(s["minimo"], dec), g.numero(s["maximo"], dec), g.numero(s["asimetria"], 2),
                          ", ".join(s["senales"]) or "ninguna"])
    histos = []
    for col, titulo in (("real", "El real por fila"), ("presupuesto", "El presupuesto por fila"),
                        ("desviacion", "La desviación por fila")):
        vals, unidad, dec = escala_importes([f[col] for f in d["filas"]], 10)
        histos.append(grafico(f"{titulo}: así se reparten sus {g.numero(len(vals))} filas",
                              f"Filas por tramo de importe, en {unidad}; base {g.numero(len(vals))} filas.",
                              g.histograma(vals, intervalos=10, decimales=dec, unidad="", etiqueta_x=unidad,
                                           ancho=g.ANCHO_FILA, medida="filas")))
    fp = des["filas_por_palabra"]
    palabras_grupo = [[k, g.numero(v["filas"]), g.numero(v["desfavorable"]), g.numero(v["favorable"]),
                       g.numero(v["sin desviación"]), g.numero(v["desviacion"], 2, " €", con_signo=True), v["palabra"]]
                      for k, v in des["por_grupo"].items()]
    palabras_grupo.append(["total", g.numero(t["filas"]), g.numero(fp["desfavorable"]), g.numero(fp["favorable"]),
                           g.numero(fp["sin desviación"]), g.numero(total["desviacion"], 2, " €", con_signo=True),
                           total["palabra"]])
    combos = sorted(des["combinaciones"], key=lambda c: (-c["meses_desfavorables"], c["clase_coste"]))
    etiquetas = [f"{c['clase_coste']} {c['centro_coste']}" for c in combos]
    div_series, div_unidad, div_sufijo, div_dec = escalar({"d": [c["desviacion"] for c in des["combinaciones"]]})
    v3 = des["variables_r3"]
    nota_r3 = ""
    if v3["combinaciones"]:
        if v3["favorables_en_el_anio"] == v3["combinaciones"] and v3["mwh_reales_por_debajo"]:
            nota_r3 = (f"<p>Las {g.numero(v3['combinaciones'])} partidas variables quedan por debajo de su "
                       "presupuesto en el año. Como se produjeron menos MWh de los presupuestados, es lo que esperan "
                       "sus tarifas (reglas de negocio R3): el presupuesto flexible lo separa en el paso siguiente.</p>")
        else:
            nota_r3 = (f"<p>De las {g.numero(v3['combinaciones'])} partidas variables, "
                       f"{g.numero(v3['favorables_en_el_anio'])} quedan por debajo de su presupuesto en el año. El "
                       "presupuesto flexible (reglas de negocio R3) lo separa en el paso siguiente.</p>")
    seccion("Variables numéricas",
            "<p>Los importes se describen por fila y la operación por mes, que es su nivel. Ninguna variable tiene "
            "vacíos.</p>"
            + tabla_html(cab, filas_num, (3, 4, 5, 6, 7, 8, 9), "Fuente: la tabla de 156 filas y la operación de 2025.")
            + fila_graficos(*histos)
            + "<h3>Las desviaciones totales</h3>"
            "<p>La desviación es el real menos el presupuesto. Es desfavorable si es positiva, favorable si es "
            "negativa y sin desviación si es cero al céntimo.</p>"
            + tabla_html(["Grupo", "Filas", "Desfavorables", "Favorables", "Sin desviación", "Desviación del año",
                          "Palabra"], palabras_grupo, (1, 2, 3, 4, 5), "Fuente: la tabla de 156 filas.")
            + grafico(f"{etiquetas[0]} es desfavorable en {combos[0]['meses_desfavorables']} de 12 meses",
                      "Meses desfavorables de cada combinación de clase y centro en 2025, de 12.",
                      g.barras_ordenadas(etiquetas, [c["meses_desfavorables"] for c in combos], medida="meses",
                                         destacar=[etiquetas[0]]))
            + grafico("La desviación del año de cada combinación",
                      f"Real menos presupuesto de 2025, en {div_unidad}; positivo es desfavorable.",
                      g.barra_divergente([f"{c['clase_coste']} {c['centro_coste']}" for c in des["combinaciones"]],
                                         div_series["d"], decimales=max(2, div_dec),
                                         unidad=div_sufijo, medida="desviación",
                                         destacar=[f"{c['clase_coste']} {c['centro_coste']}"
                                                   for c in des["combinaciones"] if c["palabra"] == "desfavorable"]))
            + tabla_html(["Clase", "Centro", "Nombre", "Meses D", "Meses F", "Meses sin", "Real", "Presupuesto",
                          "Desviación", "Desviación (%)"],
                         [[c["clase_coste"], c["centro_coste"], c["nombre"], g.numero(c["meses_desfavorables"]),
                           g.numero(c["meses_favorables"]), g.numero(c["meses_sin_desviacion"]), eur(c["real"]),
                           eur(c["presupuesto"]), g.numero(c["desviacion"], 2, " €", con_signo=True),
                           "-" if c["desviacion_pct"] is None else g.numero(c["desviacion_pct"], 2, " %",
                                                                           con_signo=True)]
                          for c in des["combinaciones"]], (3, 4, 5, 6, 7, 8, 9),
                         "Fuente: la tabla de 156 filas. D, desfavorable; F, favorable; el porcentaje, sobre el "
                         "presupuesto del año de la combinación.")
            + nota_r3)

    # 9.5 Variables categóricas: atributos de la clase y el bloque 1 del reparto
    barras_cat = []
    for c in d["categoricas"][:3]:
        barras_cat.append(grafico(f"{c['columna']}: domina «{c['dominante']}»",
                                  f"Clases de coste por valor, en % de las {g.numero(c['base'])} clases.",
                                  g.barras_ordenadas([x["valor"] for x in c["frecuencias"]],
                                                     [x["pct"] for x in c["frecuencias"]], decimales=1, unidad=" %",
                                                     ancho=g.ANCHO_FILA, medida="clases")))
    pa = rep["pareto"]
    parejas = [[x["elemento"], x["magnitud"], g.numero(x["elementos"]), g.numero(x["elementos_80"]),
                g.numero(x["pct_elementos_80"], 1, " %"), "sí" if x["dibujada"] else f"no: {x.get('motivo', '')}"]
               for x in rep["parejas"]]
    seccion("Variables categóricas",
            "<p>Los tres atributos de la clase se cuentan por clase, no por fila: cada clase sale doce veces.</p>"
            + fila_graficos(*barras_cat)
            + "<h3>El reparto del real</h3>"
            f"<p>Todos los porcentajes de este apartado son sobre el real de 2025, {eur(rep['total_real'])}.</p>"
            + fila_graficos(
                grafico(f"El grupo {g1['grupo']} reúne el {pct(g1['parte_pct'])}", "Parte del real de 2025 por "
                        "grupo de clase, en %.", g.barras_ordenadas([x["grupo"] for x in rep["por_grupo"]],
                                                                   [x["parte_pct"] for x in rep["por_grupo"]],
                                                                   decimales=1, unidad=" %", ancho=g.ANCHO_FILA,
                                                                   medida="parte del real")),
                grafico(f"{c1['nombre']} reúne el {pct(c1['parte_pct'])}", "Parte del real de 2025 por centro de "
                        "coste, en %.", g.barras_ordenadas([x["nombre"] for x in rep["por_centro"]],
                                                          [x["parte_pct"] for x in rep["por_centro"]], decimales=1,
                                                          unidad=" %", ancho=g.ANCHO_FILA,
                                                          medida="parte del real")))
            + grafico(f"{rep['por_clase'][0]['clase_coste']} es la clase con más real, el "
                      f"{pct(rep['por_clase'][0]['parte_pct'])}", "Parte del real de 2025 por clase de coste, en %.",
                      g.barras_ordenadas([f"{x['clase_coste']} {x['nombre'][:28]}" for x in rep["por_clase"]],
                                         [x["parte_pct"] for x in rep["por_clase"]], decimales=1, unidad=" %",
                                         medida="parte del real"))
            + grafico(f"{pa['elementos_80']} de {pa['elementos']} combinaciones suman el 80 % del real",
                      "Parte acumulada del real de 2025, con las combinaciones de clase y centro de mayor a menor.",
                      g.curva_acumulada([f["real"] for f in pa["filas"]], marcas=(20, 50),
                                        etiqueta_x="% de las combinaciones, de mayor a menor",
                                        etiqueta_y="% del real"))
            + tabla_html(["Elemento", "Magnitud", "Elementos", "Suman el 80 %", "% de elementos", "Dibujada"], parejas,
                         (2, 3, 4), "Fuente: la tabla de 156 filas.")
            + tabla_html(["Clase", "Centro", "Real", "Parte (%)", "Acumulado (%)", "ABC"],
                         [[f["clase_coste"], f["centro_coste"], eur(f["real"]), g.numero(f["parte_pct"], 1),
                           g.numero(f["acumulado_pct"], 1), f["clase_abc"]] for f in pa["filas"]], (2, 3, 4),
                         "Fuente: la tabla de 156 filas. Porcentajes sobre el real de 2025.")
            + f"<p>Clase A: {g.numero(pa['abc']['A']['elementos'])} combinaciones con el "
            f"{pct(pa['abc']['A']['parte_pct'])}. Clase B: {g.numero(pa['abc']['B']['elementos'])} con el "
            f"{pct(pa['abc']['B']['parte_pct'])}. Clase C: {g.numero(pa['abc']['C']['elementos'])} con el "
            f"{pct(pa['abc']['C']['parte_pct'])}. Ninguna combinación tiene real negativo "
            f"({g.numero(pa['negativos']['elementos'])}). " + ("Un grupo pequeño acumula casi todo." if
                                                                pa["grupo_pequeno_casi_todo"] else
                                                                "No hay un grupo pequeño que acumule casi todo: los "
                                                                "demás análisis no cambian sin la clase A.") + "</p>")

    # 9.6 Análisis temporal: el bloque 2 del ritmo y el bloque 4 de los MWh
    meses = rit["meses"]
    nombres = [m["nombre"] for m in meses]
    lt, le = rit["tendencia_lineal"], rit["tendencia_exponencial"]
    series_clases = {c: [x["real"] for x in v] for c, v in rit["clases"].items() if len(v) == len(nombres)}
    bloque_clases = ""
    if series_clases:
        sc, sc_unidad, sc_sufijo, sc_dec = escalar(series_clases)
        bloque_clases = grafico("El real de cada mes del personal, el mantenimiento ordinario y los servicios",
                                f"Real de cada mes de 2025, en {sc_unidad}.",
                                g.linea_tiempo(nombres, sc, decimales=sc_dec, unidad="",
                                               medida=f"real ({sc_sufijo.strip()})"))
        bloque_clases += tabla_html(["Clase"] + nombres, [[c] + [eur(x["real"], 0) for x in v]
                                                          for c, v in rit["clases"].items()],
                                    tuple(range(1, 13)), "Fuente: extracto de SAP de 2025, en euros sin decimales.")
    rp, rp_unidad, rp_sufijo, rp_dec = escalar({"real": [m["real"] for m in meses],
                                                "presupuesto": [m["presupuesto"] for m in meses]})
    mm = mw["meses"]
    seccion("Análisis temporal",
            "<p>Los doce meses de 2025 están cerrados y enteros. Septiembre y octubre no son periodos incompletos: "
            "son meses con parada y se leen con sus días de parada.</p>"
            + grafico(f"El real va de {eur(rit['mes_mas_bajo']['real'], 0)} en "
                      f"{MESES_LARGOS[rit['mes_mas_bajo']['mes'] - 1]} a {eur(rit['mes_mas_alto']['real'], 0)} en "
                      f"{MESES_LARGOS[rit['mes_mas_alto']['mes'] - 1]}",
                      f"Real y presupuesto de cada mes de 2025, en {rp_unidad}.",
                      g.linea_tiempo(nombres, rp, decimales=rp_dec, medida=rp_sufijo.strip()))
            + tabla_html(["Mes", "Real", "Presupuesto", "Desviación", "Palabra", "Días de parada",
                          f"Media móvil de {PARAM_VENTANA_MOVIL} meses"],
                         [[MESES_LARGOS[m["mes"] - 1], eur(m["real"]), eur(m["presupuesto"]),
                           g.numero(m["desviacion"], 2, " €", con_signo=True), m["palabra"], g.numero(m["dias_parada"]),
                           "-" if m["media_movil"] is None else eur(m["media_movil"])] for m in meses],
                         (1, 2, 3, 5, 6), "Fuente: la tabla de 156 filas y la operación de 2025.")
            + tabla_html(["Trimestre", "Real", "Presupuesto", "Desviación", "Palabra"],
                         [[f"{x['trimestre']}.º", eur(x["real"]), eur(x["presupuesto"]),
                           g.numero(x["desviacion"], 2, " €", con_signo=True), x["palabra"]]
                          for x in rit["trimestres"]], (1, 2, 3), "Fuente: la tabla de 156 filas.")
            + (f"<p>La tendencia lineal del real sube {eur(lt['pendiente_eur_mes'], 0)} al mes, con un R² de "
               f"{g.numero(lt['r2'], 2)}. La exponencial da "
               f"{g.numero(le['crecimiento_mensual_pct'], 2, ' %') if le else 'sin cálculo'} al mes, con un R² de "
               f"{g.numero(le['r2'], 2) if le else '-'}. Describen el año; no son una previsión.</p>" if lt else "")
            + "<p>No se calcula: " + esc("; ".join(f"{x['que']}, porque {x['motivo']}"
                                                  for x in rit["no_calculado"])) + ".</p>"
            + bloque_clases
            + "<h3>Los MWh reales frente a los presupuestados</h3>"
            f"<p>Los MWh presupuestados son {esc(mw['formula_presupuestados'])}. Los reales suman "
            f"{g.numero(mw['total_real'])} MWh frente a {g.numero(mw['total_presupuestado'])}; son el "
            f"{g.numero(mw['real_sobre_presupuestado_pct'], 2, ' %')}, {esc(mw['palabra'])}.</p>"
            + grafico(f"{MESES_LARGOS[min(mm, key=lambda x: x['real_sobre_presupuestado_pct'])['mes'] - 1].capitalize()}"
                      " es el mes más alejado de sus MWh presupuestados",
                      "MWh brutos reales y presupuestados de cada mes de 2025.",
                      g.linea_tiempo(nombres, {"reales": [x["mwh_brutos"] for x in mm],
                                               "presupuestados": [x["mwh_presupuestados"] for x in mm]},
                                     medida="MWh"))
            + tabla_html(["Mes", "MWh reales", "MWh presupuestados", "Reales sobre presupuestados", "Palabra",
                          "Factor de carga", "Días de parada", "Días presupuestados"],
                         [[MESES_LARGOS[x["mes"] - 1], g.numero(x["mwh_brutos"]), g.numero(x["mwh_presupuestados"]),
                           g.numero(x["real_sobre_presupuestado_pct"], 2, " %"), x["palabra"],
                           g.numero(x["factor_carga"], 4), g.numero(x["dias_parada"]),
                           g.numero(x["dias_parada_presupuestados"])] for x in mm],
                         (1, 2, 3, 5, 6, 7), "Fuente: operación de la planta de 2025 y reglas de negocio R3.")
            + f"<p>El factor de carga más bajo es el de {MESES_LARGOS[mw['factor_mas_bajo']['mes'] - 1]}, "
            f"{g.numero(mw['factor_mas_bajo']['factor_carga'], 4)}: es un valor posible y se queda. Los días de "
            f"parada suman {g.numero(mw['dias_parada']['real'])} reales y {g.numero(mw['dias_parada']['presupuestado'])}"
            " presupuestados.</p>")

    # 9.7 Frente al objetivo, hallazgos, alertas, hipótesis, observaciones y lo demás
    seccion("Frente al objetivo", "<p>No aplica: el caso no tiene modelo predictivo (ficha del caso, apartado 1).</p>")
    seccion("Hallazgos principales", "<p>Cada hallazgo se enseña en el gráfico de su apartado, que no se repite "
            "aquí.</p>" + lista(f"{h['texto']} Dimensiones comprobadas: {', '.join(h['dimensiones_comprobadas'])}."
                                for h in d["hallazgos"]))
    seccion("Alertas y limitaciones", lista(f"{a['texto']}" + (f" Origen: {a['origen']}." if a["origen"] else "")
                                            for a in d["alertas"]))
    seccion("Hipótesis y preguntas abiertas", lista(f"{h['texto']} Haría falta: {h['que_haria_falta']}."
                                                    for h in d["hipotesis"]) if d["hipotesis"] else
            "<p>No hay hipótesis abiertas.</p>")
    obs = d["observaciones"]
    seccion("Observaciones de la persona", lista(f"{o['fecha']} · {o['bloque']} · {o['tipo']}: {o['texto']}"
                                                 for o in obs) if obs else
            "<p>No hay observaciones todavía. La persona responsable las escribe en el JSON y se vuelve a ejecutar "
            "el script.</p>")
    seccion("Comprobaciones aplicadas", tabla_html(
        ["Comprobación", "Estado", "Detalle"], [[c["comprobacion"], c["estado"].replace("_", " "), c["detalle"]]
                                                for c in d["comprobaciones"]], (),
        "Fuente: comprobaciones del análisis exploratorio."))
    seccion("Parámetros usados", tabla_html(["Parámetro", "Valor", "De dónde sale"],
                                            [[x["nombre"], x["valor"], x["origen"]] for x in d["parametros"]], (),
                                            "Fuente: parámetros del método y reglas de negocio."))
    seccion("Datos personales", f"<p>{esc(d['datos_personales'])}</p>")
    seccion("Siguiente paso", f"<p>Con esto basta para seguir: {esc(res['siguiente'])}.</p>")
    return _pagina(d, css, extra, secciones)


def _pagina(d, css, extra, secciones):
    """Junta las secciones en un solo HTML con su panel de enlaces."""
    nav = "".join(f'<a href="#{a}">{esc(ti)}</a>' for a, ti, _ in secciones)
    cuerpo = "".join(c for _, _, c in secciones)
    return (f'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Análisis exploratorio · real y '
            f'presupuesto de 2025</title><style>{css}{extra}</style></head><body>'
            f'<nav><p class="informe-titulo">Análisis exploratorio</p><p class="informe-fecha">Datos al '
            f'{esc(d["fecha_datos"])} · estado {esc(d["resultado"]["estado"])}</p>{nav}</nav>'
            f'<main><div class="pagina"><h1>Análisis exploratorio de datos</h1>'
            f'<p class="pregunta">Real y presupuesto de 2025 por clase de coste, centro y mes.</p>{cuerpo}</div></main>'
            f"</body></html>")


# =====================================================================================================================
# 10. Ejecución: comprobaciones de entrada, cálculo, JSON y HTML
# =====================================================================================================================

def ejecutar(caso):
    """Lee, calcula y escribe el JSON y el HTML; también cuando para o falla. Devuelve el código de salida."""
    inicio = time.perf_counter()
    caso = Path(caso)
    informes = caso / "informes"
    ruta_json, ruta_html = informes / f"{NOMBRE}.json", informes / f"{NOMBRE}.html"
    anterior = leer_json(ruta_json) or {}
    observaciones = anterior.get("observaciones", [])
    r = {"metodo": "analisis-exploratorio", "version_metodo": VERSION_METODO, "script": SCRIPT,
         "fecha_datos": FECHA_DATOS.isoformat(), "fecha_ejecucion": datetime.now().isoformat(timespec="seconds"),
         "entorno": {"python": platform.python_version(), "pandas": pd.__version__,
                     "numpy": np.__version__, "pyarrow": pyarrow.__version__, "matplotlib": matplotlib.__version__},
         "entradas": [], "resultado": {}, "pendientes": []}
    codigo = 0
    try:
        # 10.1 La fase anterior: su estado y la huella de cada tabla que se lee
        trans = leer_json(informes / "transformacion-datos.json")
        if trans is None:
            raise Parada("falta informes/transformacion-datos.json")
        if trans.get("resultado", {}).get("estado") in ("PARADO", "ERROR"):
            raise Parada(f"la transformación está en {trans['resultado']['estado']}")
        tablas, entradas = leer_tablas(caso)
        r["entradas"] = entradas
        suyas = {s["tabla"]: s["sha256"] for s in trans.get("salidas", [])}
        distintas = [e["ruta"] for e in entradas if suyas.get(Path(e["ruta"]).stem) != e["sha256"]]
        if distintas:
            raise Parada(f"huella distinta de la de transformacion-datos.json: {', '.join(distintas)}")

        # 10.2 El cálculo y su interpretación
        calidad = leer_json(informes / "calidad-datos.json")
        reglas = caso / "docs" / "negocio" / "reglas-negocio.md"
        hay_lo_esperable = reglas.exists() and "lo esperable" in reglas.read_text(encoding="utf-8").lower()
        proteccion = leer_json(caso / "docs" / "fuentes" / "proteccion-datos.json")
        c = calcular(tablas, calidad)
        hall, ale, hip, comp, param, datos_personales = interpretar(c, hay_lo_esperable, proteccion)
        fallidas = [v["validacion"] for v in c["validaciones"] if not v["pasa"]]

        # 10.3 Los pendientes: la revisión de la persona (comprobación 16), con su respuesta si ya la escribió
        respuesta = next(({"texto": o["texto"], "fecha": o["fecha"]} for o in observaciones
                          if o.get("responde_a") == "P-01"), None)
        r["pendientes"] = [{"id": "P-01", "tabla": "real y presupuesto de 2025", "columna": "",
                            "pregunta": "Revisión de la persona responsable: escribir sus observaciones en este JSON "
                                        "y volver a ejecutar el script", "opciones": ["sin observaciones",
                                                                                      "con observaciones"],
                            "respuesta": respuesta}]
        r |= {"dataset": {"ruta": None, "sha256": None, "que_es": "tabla sumada en memoria; no se guarda",
                          "filas": c["tabla"]["filas"], "columnas": c["tabla"]["columnas"],
                          "que_es_una_fila": "una clase de coste, un centro y un mes de 2025"},
              "premisa": {"afirmacion": None, "la_sostienen_los_datos": None},
              **{k: c[k] for k in ("poblacion", "tabla", "reparto", "ritmo", "desviaciones", "mwh", "numericas",
                                   "categoricas", "tipificacion", "medianas_real_por_grupo", "validaciones",
                                   "filas")},
              "hallazgos": hall, "alertas": ale, "hipotesis": hip, "comprobaciones": comp,
              "frente_al_objetivo": None, "observaciones": observaciones, "parametros": param,
              "lo_esperable": {"tabla_en_las_reglas": bool(hay_lo_esperable)},
              "datos_personales": datos_personales,
              "teoria_aplicada": ["tipificar por papel antes de calcular (claves, atributos, importes, "
                                  "operación y marca)", "describir con mediana y las cuatro señales",
                                  "histogramas para las continuas; sin cajas", "hallazgo, alerta, "
                                  "anomalía e hipótesis", "Pareto, ABC y series de negocio",
                                  "todo es descriptivo, sin inferencia"],
              "siguiente_paso": "con_esto_basta"}
        if fallidas:
            raise Parada("validaciones en rojo: " + "; ".join(fallidas))
        # El estado es AVISO mientras quede algún pendiente sin contestar (comprobación 16)
        abiertos = [x for x in r["pendientes"] if not x["respuesta"]]
        estado = "AVISO" if abiertos else "OK"
        t = c["tabla"]
        r["resultado"] = {
            "estado": estado, "riesgo": "bajo" if estado == "OK" else "medio",
            "resumen": f"{t['filas']} filas de 2025 con {eur(t['real'])} de real y {eur(t['presupuesto'])} de "
                       f"presupuesto: desviación {t['palabra']}. "
                       + ("Falta la revisión de la persona." if abiertos else "Revisión de la persona hecha."),
            "siguiente": "indicadores-y-analisis, las seis preguntas, tras las observaciones de la persona"}
    except Parada as motivo:
        codigo = 1
        r["resultado"] = {"estado": "PARADO", "riesgo": "alto", "resumen": f"El script paró: {motivo}",
                          "siguiente": "resolver el motivo de la parada antes de seguir"}
        r["observaciones"] = observaciones
    except Exception as error:      # fallo técnico: el JSON se escribe igual, en ERROR, y el error sale por la consola
        codigo = 2
        r["resultado"] = {"estado": "ERROR", "riesgo": "alto", "resumen": f"Fallo técnico: {type(error).__name__}: "
                                                                          f"{error}",
                          "siguiente": "revisar el script; nada de esta ejecución vale"}
        r["observaciones"] = observaciones
        traceback.print_exc()
    r["resultado"]["artefactos"] = [f"informes/{NOMBRE}.json", f"informes/{NOMBRE}.html"]
    r["resultado"] = {k: r["resultado"][k] for k in ("estado", "riesgo", "resumen", "artefactos", "siguiente")}
    r["segundos"] = round(time.perf_counter() - inicio, 3)
    d = limpio(r)

    # 10.4 El JSON y, solo desde él, el HTML
    informes.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(d, ensure_ascii=False, indent=2, allow_nan=False)
    ruta_json.write_text(texto, encoding="utf-8")
    try:
        ruta_html.write_text(informe_html(json.loads(texto)), encoding="utf-8")
    except Exception:
        traceback.print_exc()
        codigo = max(codigo, 2)
    print(f"{d['resultado']['estado']}: {d['resultado']['resumen']}")
    print(f"Intérprete: {sys.executable}; segundos: {d['segundos']}")
    return codigo


if __name__ == "__main__":
    argumentos = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    argumentos.add_argument("--caso", default=str(Path(__file__).resolve().parents[1]),
                            help="carpeta del caso (por defecto, la de este script)")
    sys.exit(ejecutar(Path(argumentos.parse_args().caso)))
