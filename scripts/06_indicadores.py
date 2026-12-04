"""Indicadores de la Central Nuclear Meridiana: las seis preguntas de la ficha y la cifra que mide valor, con los planteamientos aprobados.

Método: indicadores-y-analisis (versión 27/11/2026).
Especificación: docs/metodo/04_planteamientos.md, aprobado el
02/12/2026; reglas de negocio 1.9 (§5 fechas y valores especiales, §6 métricas, reparto de la subida y redondeo, R1 a
R11); ficha del caso 1.11, apartados 1 y 6.

Entradas, de solo lectura:
- las diez tablas de data/processed/ que deja scripts/04_transformacion_datos.py. Antes de leerlas se comprueba en
  informes/transformacion-datos.json que su estado no es PARADO ni ERROR y que la huella de cada tabla es la de sus
  salidas;
- los ficheros extracto_AAAAMM.csv de data/raw/, solo para cuadrar cada mes con su fichero de SAP (R8, comprobación 1);
- informes/analisis-exploratorio__real_presupuesto_2025.json, que no puede estar PARADO ni en ERROR (el cálculo no
  empieza sin el exploratorio).

Salida: informes/indicadores.json, con las cifras sin redondear, y, generado solo desde él, informes/indicadores.md.
El JSON lleva también el presupuesto de 2026 del caso por escenario, clase, centro y mes, del que lee el script 07.
Sale con 0 si termina (OK o AVISO), con 1 si para por una de sus reglas (PARADO) y con 2 si falla (ERROR).
Uso:
    python -W error scripts/06_indicadores.py
    (con --caso RUTA trabaja sobre otra carpeta con la misma estructura, como hace su prueba)
"""

import argparse
import csv
import hashlib
import json
import math
import platform
import re
import sys
import time
import traceback
from calendar import monthrange
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow

# Las piezas comunes viven en assets/ del caso; se usan desde ahí, sin copiarlas (solo `numero`, para el informe)
ASSETS = Path(__file__).resolve().parents[1] / "assets"
sys.path.insert(0, str(ASSETS))
import graficos as g  # noqa: E402

# La fecha de cierre sale de los extractos que han llegado (reglas 1.10, §5); el módulo vive junto a este script
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fecha_cierre  # noqa: E402

# =====================================================================================================================
# 1. Configuración
# =====================================================================================================================

# 1.1 Versión del método y años. La fecha de referencia no se escribe aquí: es la del último extracto de data/raw/
# (reglas de negocio §5, «Fechas»). El año de las desviaciones es el de esa fecha: lo fija fijar_anio() al calcular
VERSION_METODO = "27/11/2026"
SCRIPT = "scripts/06_indicadores.py"
ANIO = None                              # el año de la fecha de cierre: el de las desviaciones
ANIO_PRESUPUESTO = None                  # el presupuesto que se construye (R10): el año siguiente
ESCENARIO_REAL = "base"                  # el escenario con el que se compara el real

# 1.2 La actividad que lleva dentro el presupuesto (R3) y las paradas del año, fechadas de su primer a su último día
# parado (reglas de negocio §5). La presupuestada la mantiene control de gestión en data/parametros/; la real sale de los días
# de parada de la operación. Un año sin recarga no tiene ninguna de las dos
POTENCIA_MW = 1000
FACTOR_PRESUPUESTADO = 0.90
PARAMETROS = Path(__file__).resolve().parents[1] / "data" / "parametros"
PARADA_PRESUPUESTADA = None
PARADA_REAL = None
CAMBIO_TARIFA_ENRESA = date(2024, 7, 1)  # reglas de negocio §5: la tarifa de Enresa cambia el 01/07/2024

# 1.3 Las clases de coste que nombran las reglas (§4 y R3 a R10). La tarifa presupuestada de cada variable, la vigente
# el 1 de enero del año, sale de data/parametros/tarifas.csv
TARIFAS = {}
NOMBRE_TARIFA = {"CL01": "Enresa", "CL02": "ecotasa", "CL04": "combustible"}     # cómo se nombran en los textos
CL_IMPUESTO_7, TIPO_IMPUESTO_7 = "CL03", 0.07
CL_IMPUESTO_COMBUSTIBLE, CL_CSN = "CL05", "CL06"
CLASES_OM = ("CL07", "CL08", "CL09")
CL_TRABAJOS, CL_MANT_PARADA, CL_AMORT, CL_AMORT_REV, CL_BAJA = "CL10", "CL11", "CL12", "CL13", "CL14"
CL_LIQUIDACION, CL_ACTIVACION = "CL20", "CL30"
CL_ENRESA = "CL01"
DEVENGOS_SIEMPRE = (CL_IMPUESTO_COMBUSTIBLE, CL_CSN, CL_AMORT)   # R8, comprobación 2

# 1.4 Umbral de explicación (R1), amortización fiscal (R9) y presupuesto de 2026 (R10)
UMBRAL_PCT, UMBRAL_EUR = 0.05, 100000.0
COEFICIENTE_FISCAL = 0.03
SUBIDA_OM = 1.02
CSN_2026 = 5299683.90
# El impuesto sobre el combustible gastado de cada mes del presupuesto es el último del extracto: el ciclo de la última
# recarga repartido en 18 meses. El Excel del script 07 lo calcula desde los kilos; los dos caminos se cuadran
CIERRE = {"base": date(2029, 12, 31), "prorroga": date(2034, 12, 31), "prorroga_sin_ivpee": date(2034, 12, 31)}
SIN_IMPUESTO_7 = {"prorroga_sin_ivpee"}

# 1.5 La cifra que mide valor (R5): qué desviación depende de la gestión y en qué nivel se quita el signo
PRECIO_DEPENDE = {"CL04"}
PRECIO_NO_DEPENDE = {"CL01", "CL02", "CL03"}
FIJOS_NO_DEPENDEN = {CL_IMPUESTO_COMBUSTIBLE, CL_CSN}
NIVEL_SIN_SIGNO = ("clase_coste", "centro_coste", "mes")

# 1.6 Tolerancias: medio céntimo en euros; los recuentos, exactos; los cocientes, sin redondeo
CENTIMO = 0.005
EXACTO = 1e-9

TABLAS = ["calendario", "dim_activo", "dim_centro_coste", "dim_clase_coste", "dim_elemento_pep",
          "hechos_amortizacion_fiscal", "hechos_extracto", "hechos_operacion", "hechos_presupuesto_gasto",
          "hechos_presupuesto_proyectos"]
NOMBRE = "indicadores"
EXPLORATORIO = "analisis-exploratorio__real_presupuesto_2025.json"
# Patrón de una comprobación con su resultado escrito a mano: una clave entre comillas seguida de un booleano
ESCRITA_A_MANO = r'"[^"\n]+"\s*:\s*(?:True|False)\b|\[\s*"[^"\n]+"\s*\]\s*=\s*(?:True|False)\b'


# =====================================================================================================================
# 2. Utilidades
# =====================================================================================================================

class Parada(Exception):
    """El script para a propósito por una de sus reglas: falta algo o algo choca con las reglas."""


def huella(ruta):
    """Huella SHA-256 de un fichero."""
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def huellas_carpeta(carpeta):
    """Huella de cada fichero de una carpeta y sus subcarpetas, por ruta relativa."""
    carpeta = Path(carpeta)
    return {str(r.relative_to(carpeta)): huella(r) for r in sorted(carpeta.rglob("*")) if r.is_file()}


def a_mes(serie):
    """Una columna de fechas (date o texto ISO) como periodo mensual."""
    return pd.to_datetime(serie.astype(str), format="%Y-%m-%d").dt.to_period("M")


def a_fecha(valor):
    """Una fecha del maestro (date o texto ISO) como date."""
    return date.fromisoformat(str(valor)[:10])


def centimos(serie):
    """Importes de dos decimales como céntimos enteros, para sumar sin error de coma flotante."""
    return np.rint(serie.to_numpy(dtype=float) * 100).astype("int64")


def palabra(desviacion):
    """Favorable o desfavorable por su efecto en el gasto (reglas de negocio §6); por debajo de medio céntimo, sin desviación."""
    if abs(desviacion) < CENTIMO:
        return "sin desviación"
    return "desfavorable" if desviacion > 0 else "favorable"


def palabra_mwh(real, presupuestado):
    """MWh reales frente a los presupuestados (reglas de negocio §6): por debajo es desfavorable."""
    if abs(real - presupuestado) < EXACTO:
        return "sin desviación"
    return "favorable" if real > presupuestado else "desfavorable"


def cifra(nombre, valor, segunda, unidad, filas, vias, tolerancia=CENTIMO):
    """Una cifra con su segunda vía; `coinciden` se calcula con la tolerancia de su unidad."""
    coinciden = None if segunda is None or valor is None else abs(float(valor) - float(segunda)) < tolerancia
    return {"nombre": nombre, "valor": valor, "unidad": unidad, "filas": filas, "segunda_via": segunda,
            "coinciden": coinciden, "vias": vias}



def limpio(x):
    """Pasa a tipos de JSON: numpy a Python, periodos y fechas a texto, NaN e infinito a null."""
    if isinstance(x, dict):
        return {str(k): limpio(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [limpio(v) for v in x]
    if isinstance(x, np.bool_):
        return bool(x)
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, (float, np.floating)):
        return float(x) if math.isfinite(float(x)) else None
    if isinstance(x, Decimal):
        return float(x)
    if isinstance(x, pd.Period):
        return str(x)
    if isinstance(x, (date, datetime)):
        return x.isoformat()
    return x


def nombre_mes(mes):
    """«2024-03» como «marzo de 2024»."""
    nombres = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
               "noviembre", "diciembre"]
    return f"{nombres[int(str(mes)[5:7]) - 1]} de {str(mes)[:4]}"


def leer_json(ruta):
    """Lee un JSON si existe; si no, None."""
    ruta = Path(ruta)
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None


# =====================================================================================================================
# 3. Lectura y preparación
# =====================================================================================================================

def leer_sumas_sap(caso):
    """Apuntes y suma en céntimos de cada fichero del extracto de SAP, con csv y Decimal sobre data/raw/."""
    sumas = {}
    for ruta in sorted((Path(caso) / "data" / "raw").glob("extracto_*.csv")):
        with open(ruta, encoding="utf-8", newline="") as f:
            filas = list(csv.DictReader(f))
        sumas[ruta.name] = {"apuntes": len(filas), "centimos": int(sum(Decimal(x["importe"]) for x in filas) * 100)}
    return sumas


def leer_entradas(caso):
    """Las diez tablas de data/processed/, las sumas de los ficheros de SAP y la descripción de cada entrada."""
    caso = Path(caso)
    tablas, entradas = {}, []
    for t in TABLAS:
        ruta = caso / "data" / "processed" / f"{t}.parquet"
        if not ruta.exists():
            raise Parada(f"falta data/processed/{t}.parquet")
        tablas[t] = pd.read_parquet(ruta)
        entradas.append({"ruta": f"data/processed/{t}.parquet", "sha256": huella(ruta), "filas": len(tablas[t]),
                         "columnas": tablas[t].shape[1]})
    sumas = leer_sumas_sap(caso)
    entradas.append({"ruta": "data/raw/extracto_*.csv", "sha256": None, "filas": sum(s["apuntes"] for s in
                                                                                       sumas.values()),
                     "columnas": None, "ficheros": len(sumas)})
    return tablas, sumas, entradas


def leer_parametros(anio, carpeta=None):
    """La parada presupuestada del año y la tarifa de cada variable vigente el 1 de enero, de data/parametros/.

    Un año sin fila en paradas_presupuestadas.csv para: no se supone que no tiene recarga. Un año con la fila vacía es
    un año sin recarga presupuestada."""
    carpeta = carpeta or PARAMETROS
    paradas = pd.read_csv(carpeta / "paradas_presupuestadas.csv", dtype=str, keep_default_na=False)
    fila = paradas[paradas["anio"] == str(anio)]
    if len(fila) != 1:
        raise Parada(f"data/parametros/paradas_presupuestadas.csv no trae una sola fila de {anio}")
    fila = fila.iloc[0]
    parada = None if not fila["primer_dia"] else (date.fromisoformat(fila["primer_dia"]),
                                                  date.fromisoformat(fila["ultimo_dia"]))
    tarifas = pd.read_csv(carpeta / "tarifas.csv", dtype={"clase_coste": str, "desde": str})
    tarifas = tarifas[tarifas["desde"] <= date(anio, 1, 1).isoformat()].sort_values("desde")
    return parada, {c: float(g["eur_mwh"].iloc[-1]) for c, g in tarifas.groupby("clase_coste")}


def parada_de_la_operacion(oper, anio):
    """La parada real del año, de su primer a su último día, desde los días de parada de cada mes de la operación.

    La parada es seguida: el primer mes con días parados acaba parado y el último empieza parado. Sin días parados en
    el año, no hay parada."""
    del_anio = oper[(oper["mes"].dt.year == anio) & (oper["dias_parada"].fillna(0).astype(int) > 0)]
    if del_anio.empty:
        return None
    primero, ultimo = del_anio.iloc[0], del_anio.iloc[-1]
    fin_primero = primero["mes"].to_timestamp(how="end").date()
    inicio = fin_primero - timedelta(days=int(primero["dias_parada"]) - 1)
    fin = ultimo["mes"].to_timestamp().date() + timedelta(days=int(ultimo["dias_parada"]) - 1)
    return inicio, fin


def fijar_anio(fecha, oper):
    """El año de las desviaciones es el de la fecha de cierre; con él, su parada presupuestada, su parada real y las
    tarifas presupuestadas (reglas de negocio §5 y R3)."""
    global ANIO, ANIO_PRESUPUESTO, PARADA_PRESUPUESTADA, PARADA_REAL, TARIFAS
    ANIO, ANIO_PRESUPUESTO = fecha.year, fecha.year + 1
    PARADA_PRESUPUESTADA, TARIFAS = leer_parametros(ANIO)
    PARADA_REAL = parada_de_la_operacion(oper, ANIO)


def dias_presupuestados_parados(mes):
    """Días de un mes dentro de la parada presupuestada del año; cero si el año no tiene."""
    return dias_parados_en_mes(mes.year, mes.month, *PARADA_PRESUPUESTADA) if PARADA_PRESUPUESTADA else 0


def preparar(tablas, fecha):
    """Tipos de trabajo: meses como periodos, importes en céntimos y las dimensiones indexadas por su clave; la fecha de
    cierre y los años cerrados enteros a esa fecha, los únicos que se concilian con la tabla fiscal (reglas de negocio §5)."""
    ext = tablas["hechos_extracto"].copy()
    if ext["id_apunte"].duplicated().any():
        raise Parada("hay apuntes con el id repetido en el extracto")
    ext["mes"] = a_mes(ext["fecha_contabilizacion"])
    ext["centimos"] = centimos(ext["importe"])
    oper = tablas["hechos_operacion"].copy()
    oper["mes"] = a_mes(oper["mes"])
    oper = oper.sort_values("mes").reset_index(drop=True)
    fijar_anio(fecha, oper)
    pres = tablas["hechos_presupuesto_gasto"].copy()
    pres["mes"] = a_mes(pres["fecha_mes"])
    pproy = tablas["hechos_presupuesto_proyectos"].copy()
    pproy["mes"] = a_mes(pproy["fecha_mes"])
    cal = tablas["calendario"]
    meses = sorted(set(a_mes(cal.loc[cal["mes_cerrado"], "primer_dia_mes"])))
    clases = tablas["dim_clase_coste"].set_index("clase_coste")
    centros = tablas["dim_centro_coste"].set_index("centro_coste")
    elem = tablas["dim_elemento_pep"].copy()
    for c in ("fecha_liberacion", "fecha_fin"):
        elem[c] = [a_fecha(x) for x in elem[c]]
    activos = tablas["dim_activo"].copy()
    for c in ("fecha_alta", "fecha_fin_amortizacion"):
        activos[c] = [a_fecha(x) for x in activos[c]]
    activos = activos.set_index("activo")
    variables = sorted(clases.index[clases["grupo"] == "variable"])
    # Cada clase variable tiene que tener su regla de presupuesto flexible (R3); si llega otra, no se inventa
    if set(variables) != set(TARIFAS) | {CL_IMPUESTO_7}:
        raise Parada(f"las clases variables {variables} no son las de R3")
    if set(variables) != PRECIO_DEPENDE | PRECIO_NO_DEPENDE:
        raise Parada("una clase variable no está en R5 como precio que depende o que no depende de la gestión")
    if any(m.to_timestamp().date() > fecha for m in meses):
        raise Parada("el calendario da por cerrado un mes posterior a la fecha de referencia")
    if not meses or meses[-1] != pd.Period(fecha, "M"):
        raise Parada(f"el último mes cerrado del calendario no es el de la fecha de referencia, {fecha.isoformat()}")
    # Lo anual, al cerrar el año (reglas de negocio §5): la tabla fiscal se concilia solo en los años cerrados enteros
    cerrados = [y for y in sorted({m.year for m in meses}) if fecha_cierre.anio_cerrado(fecha, y)]
    fiscal = tablas["hechos_amortizacion_fiscal"]
    fiscal = fiscal[fiscal["ejercicio"].astype(int).isin(cerrados)]
    return {"ext": ext, "oper": oper, "pres": pres, "pproy": pproy, "meses": meses, "clases": clases,
            "centros": centros, "elem": elem, "activos": activos, "fiscal": fiscal, "variables": variables,
            "fecha": fecha, "anios_cerrados": cerrados}


def mwh_del_mes(d, mes):
    """MWh brutos de un mes de la operación; si el mes no está, para."""
    fila = d["oper"][d["oper"]["mes"] == mes]
    if len(fila) != 1:
        raise Parada(f"la operación no trae una sola fila de {mes}")
    return float(fila["mwh_brutos"].iloc[0])


def dias_parados_en_mes(anio, mes, desde, hasta):
    """Días de un mes que caen dentro de una parada fechada de su primer a su último día."""
    inicio, fin = date(anio, mes, 1), date(anio, mes, monthrange(anio, mes)[1])
    return max(0, (min(fin, hasta) - max(inicio, desde)).days + 1)


def proyecto_de_recarga(d, anio):
    """El proyecto de la recarga que termina ese año; tiene que haber uno solo."""
    e = d["elem"]
    proyectos = sorted(set(e.loc[(e["tipo_proyecto"] == "recarga") & np.array([f.year == anio for f in e["fecha_fin"]]),
                                 "proyecto"]))
    if len(proyectos) != 1:
        raise Parada(f"hay {len(proyectos)} proyectos de recarga que terminan en {anio}")
    return proyectos[0]


def hay_recarga(d, anio):
    """Si el año tiene recarga. Sin parada presupuestada ni real y sin proyecto de recarga que termine en el año, no
    tiene; si solo falta una de las tres cosas, para: los datos se contradicen."""
    e = d["elem"]
    proyectos = (e["tipo_proyecto"] == "recarga") & np.array([f.year == anio for f in e["fecha_fin"]])
    if not proyectos.any() and PARADA_PRESUPUESTADA is None and PARADA_REAL is None:
        return False
    if PARADA_PRESUPUESTADA is None or PARADA_REAL is None:
        raise Parada(f"{anio} tiene proyecto de recarga o días de parada, pero le falta la parada presupuestada en "
                     "data/parametros/ o los días parados en la operación")
    return True


def activos_de_la_recarga(d, proyecto):
    """Los activos que recibieron la activación de la parte de revisión de una recarga, por el documento."""
    ext, e = d["ext"], d["elem"]
    elementos = e.loc[(e["proyecto"] == proyecto) & ~e["receptor"].isin(d["centros"].index), "elemento_pep"]
    documentos = ext.loc[ext["elemento_pep"].isin(elementos) & (ext["clase_coste"] == CL_LIQUIDACION), "documento"]
    return sorted(set(ext.loc[(ext["clase_coste"] == CL_ACTIVACION) & ext["documento"].isin(documentos), "activo"]))


def comprobaciones_metodo(**calculadas):
    """Las nueve comprobaciones del método: las que tocan a la pregunta, calculadas; las demás, null con motivo."""
    motivos = {"minimo": "no compara grupos: los planteamientos no fijan mínimo de casos",
               "empates": "no hay ranking ni tramos", "azar_en_grupos": "no compara grupos con el total",
               "pesos": "no hay puntuación con pesos",
               "hacia_adelante": "no predice: es un cálculo con reglas sobre meses cerrados"}
    valores = {k: calculadas.get(k) for k in ("unidad", "minimo", "empates", "referencia", "azar_en_grupos", "pesos",
                                              "hacia_adelante", "cobertura", "periodos")}
    return valores, {k: m for k, m in motivos.items() if valores[k] is None}


# =====================================================================================================================
# 4. Pregunta 1 · el cierre de cada mes (R8)
# =====================================================================================================================

def inicios_de_parada(oper):
    """Meses en que empieza una parada: tienen días de parada y el mes anterior no."""
    dias = oper["dias_parada"].fillna(0).astype(int).to_list()
    return {m for i, m in enumerate(oper["mes"]) if dias[i] > 0 and (i == 0 or dias[i - 1] == 0)}


def proyectos_bien_liquidados(d, hasta, tipo, fin):
    """R8, comprobaciones 4 y 6: cada proyecto de ese tipo terminado a esa fecha deja saldo cero en cada elemento, lo
    liquidado llega entero a su receptor (el centro o el activo) y se reparte por el porcentaje del elemento. None si
    aún no ha terminado ninguno."""
    e = d["elem"]
    terminados = sorted(set(e.loc[(e["tipo_proyecto"] == tipo) & np.array([f <= fin for f in e["fecha_fin"]]), "proyecto"]))
    if not terminados:
        return None
    for proyecto in terminados:
        elementos = e[e["proyecto"] == proyecto]
        del_proyecto = hasta[hasta["elemento_pep"].isin(elementos["elemento_pep"])]
        total = -int(del_proyecto.loc[del_proyecto["clase_coste"] == CL_LIQUIDACION, "centimos"].sum())
        for _, el in elementos.iterrows():
            suyo = hasta[hasta["elemento_pep"] == el["elemento_pep"]]
            if int(suyo["centimos"].sum()) != 0:
                return False
            liquidaciones = suyo[suyo["clase_coste"] == CL_LIQUIDACION]
            liquidado = -int(liquidaciones["centimos"].sum())
            if el["receptor"] in d["centros"].index:
                recibido = hasta.loc[(hasta["elemento_pep_liquidado"] == el["elemento_pep"])
                                     & (hasta["centro_coste"] == el["receptor"]), "centimos"].sum()
            else:
                recibido = hasta.loc[(hasta["clase_coste"] == CL_ACTIVACION)
                                     & hasta["documento"].isin(liquidaciones["documento"]), "centimos"].sum()
            if int(recibido) != liquidado or abs(liquidado * 100 - total * int(el["porcentaje"])) > 100:
                return False
    return True


def revision_anterior_de_baja(d, mes):
    """R8, comprobación 5: el mes en que empieza la recarga, la revisión anterior tiene su baja y no se amortiza
    después."""
    a, ext = d["activos"], d["ext"]
    previas = a[(a["clase"] == "revision") & np.array([f < mes.to_timestamp().date() for f in a["fecha_alta"]])]
    if previas.empty:
        return False
    anterior = previas.sort_values("fecha_alta").index[-1]
    baja = ((ext["mes"] == mes) & (ext["clase_coste"] == CL_BAJA) & (ext["activo"] == anterior)).any()
    despues = ((ext["mes"] > mes) & (ext["activo"] == anterior)
               & ext["clase_coste"].isin([CL_AMORT_REV, CL_BAJA])).any()
    return bool(baja and not despues)


def pregunta_1(d, sumas_sap):
    """Las seis comprobaciones del cierre en cada mes cerrado y el total del extracto frente a los ficheros de SAP."""
    ext, meses = d["ext"], d["meses"]
    inicios = inicios_de_parada(d["oper"])
    filas = []
    for mes in meses:
        e = ext[ext["mes"] == mes]
        fichero = f"extracto_{mes.year}{mes.month:02d}.csv"
        del_fichero = ext[ext["fichero"] == fichero]
        sap = sumas_sap.get(fichero)
        # 1: el extracto del mes está y cuadra al céntimo, en apuntes y en suma, con su fichero de SAP
        c1 = bool(sap is not None and len(del_fichero) == sap["apuntes"] and len(e) == len(del_fichero)
                  and int(del_fichero["centimos"].sum()) == sap["centimos"])
        # 2: los devengos del mes; las variables solo si hubo MWh; ninguna si no los hubo (reglas de negocio §5)
        mwh = mwh_del_mes(d, mes)
        clases_mes = set(e.loc[e["centro_coste"].notna(), "clase_coste"])
        exigidas = set(DEVENGOS_SIEMPRE) | (set(d["variables"]) if mwh > 0 else set())
        faltan = sorted(exigidas - clases_mes)
        sobran = sorted(set(d["variables"]) & clases_mes) if mwh == 0 else []
        c2 = not faltan and not sobran
        # 3: ningún apunte de gasto sin objeto (las activaciones no llevan) ni con dos objetos
        sin_objeto = e["centro_coste"].isna() & e["elemento_pep"].isna()
        dos_objetos = e["centro_coste"].notna() & e["elemento_pep"].notna()
        c3 = bool((e.loc[sin_objeto, "clase_coste"] != CL_ACTIVACION).sum() == 0 and dos_objetos.sum() == 0)
        # 4 y 6: los proyectos terminados, liquidados; 5: la baja de la revisión anterior el mes de la recarga
        hasta, fin = ext[ext["mes"] <= mes], mes.to_timestamp(how="end").date()
        c4 = proyectos_bien_liquidados(d, hasta, "recarga", fin)
        c5 = revision_anterior_de_baja(d, mes) if mes in inicios else None
        c6 = proyectos_bien_liquidados(d, hasta, "inversion", fin)
        comprobado = {"c1_extracto_cuadra_con_sap": c1, "c2_devengos_del_mes": c2, "c3_gasto_con_objeto": c3,
                      "c4_recargas_liquidadas": c4, "c5_baja_de_la_revision_anterior": c5,
                      "c6_inversiones_activadas": c6}
        filas.append({"mes": str(mes), "fichero": fichero, "apuntes": int(len(e)),
                      "suma": int(e["centimos"].sum()) / 100, "apuntes_sap": sap["apuntes"] if sap else None,
                      "suma_sap": sap["centimos"] / 100 if sap else None, **comprobado, "devengos_que_faltan": faltan,
                      "variables_sin_mwh": sobran, "empieza_recarga": mes in inicios,
                      "cerrado": all(v is not False for v in comprobado.values())})
    t = pd.DataFrame(filas)
    cerrados = int(t["cerrado"].sum())
    recuento = sum(1 for f in filas if all(f[k] is not False for k in f if k.startswith("c") and k[1].isdigit()))
    total, total_sap = int(ext["centimos"].sum()) / 100, sum(s["centimos"] for s in sumas_sap.values()) / 100
    claves = ("c1_extracto_cuadra_con_sap", "c2_devengos_del_mes", "c3_gasto_con_objeto", "c4_recargas_liquidadas",
              "c5_baja_de_la_revision_anterior", "c6_inversiones_activadas")
    por_comprobacion = {k: {"pasan": int((t[k] == 1).sum()), "fallan": int((t[k] == 0).sum()),
                            "no_aplica": int(t[k].isna().sum())} for k in claves}
    comprobaciones, motivos = comprobaciones_metodo(
        unidad=bool(ext["id_apunte"].is_unique), referencia=len(sumas_sap) > 0,
        cobertura=len(filas) == len(meses) and all(f["apuntes_sap"] is not None for f in filas),
        periodos=all(pd.Period(f["mes"], "M").to_timestamp().date() <= d["fecha"] for f in filas))
    return {
        "id": "P1", "pregunta": "¿Cuadra el real de cada mes con el fichero de SAP y están todos sus gastos?",
        "decision": "si cada mes se da por cerrado", "planteamiento": "metodo/04_planteamientos.md, fila 1",
        "funcion": "otra", "funcion_adaptada": "las seis comprobaciones del cierre de R8, sin función estándar",
        "poblacion": {"regla": "el extracto de los meses cerrados, la operación y los maestros (R8)",
                      "periodo": f"{meses[0]} a {meses[-1]}", "filas": int(len(ext)), "unidad": "apunte",
                      "entidades": len(meses)},
        "cifras": [
            cifra("meses", len(meses), len(sumas_sap), "meses", len(meses),
                  "meses cerrados del calendario · ficheros de SAP en data/raw/", 0.5),
            cifra("meses_cerrados", cerrados, recuento, "meses", len(meses),
                  "suma de la columna cerrado con pandas · recuento con un bucle de las seis comprobaciones", 0.5),
            cifra("total_extracto", total, total_sap, "EUR", int(len(ext)),
                  "suma en céntimos de data/processed/ · Decimal sobre los CSV de SAP de data/raw/"),
            cifra("apuntes_extracto", int(len(ext)), sum(s["apuntes"] for s in sumas_sap.values()), "apuntes",
                  int(len(ext)), "filas de data/processed/ · filas de los CSV de SAP", 0.5)],
        "referencia": {"que_es": "la suma de cada fichero de SAP", "valor": total_sap, "filas": len(sumas_sap)},
        "comprobaciones": comprobaciones, "motivos_null": motivos,
        "comprobaciones_propias": {
            "todos_los_meses_cerrados": cerrados == len(meses),
            "ningun_apunte_de_gasto_sin_objeto": bool(t["c3_gasto_con_objeto"].all())},
        "sin_conclusion": [{"grupo": f["mes"], "casos": f["apuntes"]} for f in filas if not f["cerrado"]],
        "limites": ["la segunda vía de los recuentos de meses recuenta las comprobaciones con otro bucle; no rehace "
                    "cada comprobación por otro camino"],
        "detalle": {"meses": filas, "por_comprobacion": por_comprobacion}}


# =====================================================================================================================
# 5. Pregunta 2 · proyectos liquidados y amortización contable y fiscal (R8 y R9)
# =====================================================================================================================

def amortizacion_fiscal_prorrateada(coste, alta, fin_servicio, contable, coeficiente_maximo, contable_previa=0.0,
                                    fiscal_previa=0.0):
    """Amortización fiscal por año con el máximo prorrateado por los meses en servicio (R9).

    Adaptada de la función estándar `amortizacion_contable_y_fiscal`. Cambios y por qué:
    1. los meses en servicio empiezan el mes siguiente al del alta, no el mismo mes (R9);
    2. acaban en el mes de la baja, incluido; la función estándar no tiene baja (R9);
    3. la contable no se recalcula en línea recta: llega del extracto por año, que es lo contabilizado (R9);
    4. además del techo acumulado, la fiscal del año no pasa de la contable del año (R9, «lo menor entre la contable y
       el 3 %»);
    5. los acumulados parten de lo amortizado antes del primer año, que da el maestro de activos;
    6. no redondea: se redondea solo al enseñar (reglas de negocio §6).
    """
    desde, hasta = pd.Period(alta, "M") + 1, pd.Period(fin_servicio, "M")
    filas, contable_acum, fiscal_acum = [], float(contable_previa), float(fiscal_previa)
    for anio in sorted(contable):
        primero = max(desde, pd.Period(f"{anio}-01", "M"))
        ultimo = min(hasta, pd.Period(f"{anio}-12", "M"))
        meses = max(0, ultimo.ordinal - primero.ordinal + 1)
        contable_anio = float(contable[anio])
        contable_acum += contable_anio
        maxima = coste * coeficiente_maximo * meses / 12
        fiscal = max(0.0, min(contable_anio, maxima, contable_acum - fiscal_acum))
        fiscal_acum += fiscal
        filas.append({"anio": anio, "meses_en_servicio": meses, "contable": contable_anio, "fiscal_maxima": maxima,
                      "fiscal": fiscal, "ajuste": contable_anio - fiscal})
    return pd.DataFrame(filas).set_index("anio")


def fiscal_mes_a_mes(coste, alta, fin_servicio, contable, coeficiente, contable_previa, fiscal_previa):
    """Segunda vía de la fiscal: con Decimal, sumando la dozava parte del 3 % mes a mes en servicio."""
    cuota = Decimal(repr(float(coste))) * Decimal(repr(coeficiente)) / 12
    c_acum, f_acum, fiscal = Decimal(repr(float(contable_previa))), Decimal(repr(float(fiscal_previa))), {}
    for anio in sorted(contable):
        maxima = sum((cuota for m in range(1, 13) if (alta.year, alta.month) < (anio, m)
                      <= (fin_servicio.year, fin_servicio.month)), Decimal(0))
        c = Decimal(repr(float(contable[anio])))
        c_acum += c
        fiscal[anio] = max(Decimal(0), min(c, maxima, c_acum - f_acum))
        f_acum += fiscal[anio]
    return fiscal


def fin_de_servicio(d, activo, usar_baja=True):
    """Último mes en servicio: el de su baja (reglas de negocio §5: la baja es el mes de la recarga siguiente) o, si no la tiene,
    el de su fin de amortización. Con usar_baja falso, siempre el fin de amortización del maestro."""
    ext = d["ext"]
    bajas = ext.loc[(ext["clase_coste"] == CL_BAJA) & (ext["activo"] == activo), "mes"]
    if usar_baja and len(bajas):
        return bajas.min()
    return pd.Period(d["activos"].loc[activo, "fecha_fin_amortizacion"], "M")


def acumulados_previos(d, activo, primer_anio):
    """Contable y fiscal acumuladas antes del primer año, del maestro; cero si el activo es de ese año o posterior."""
    a = d["activos"].loc[activo]
    if pd.isna(a["pendiente_1_1_2024"]) or pd.isna(a["fiscal_acumulada_1_1_2024"]):
        if a["fecha_alta"] >= date(primer_anio, 1, 1):
            return 0.0, 0.0
        raise Parada(f"el activo {activo} es anterior a {primer_anio} y no trae lo pendiente ni lo fiscal acumulado")
    return float(a["coste"]) - float(a["pendiente_1_1_2024"]), float(a["fiscal_acumulada_1_1_2024"])


def ajuste_con_prorrateo(d, contable, usar_baja=True):
    """La fiscal prorrateada de cada par de activo y año de la tabla fiscal, con su ajuste frente al de la tabla."""
    fiscal_tabla = d["fiscal"].sort_values(["activo", "ejercicio"])
    primer_anio = min(m.year for m in d["meses"])
    filas, segunda = [], Decimal(0)
    for activo, tabla in fiscal_tabla.groupby("activo", sort=True):
        a = d["activos"].loc[activo]
        anios = [int(x) for x in tabla["ejercicio"]]
        suya = {anio: contable.get((activo, anio), 0.0) for anio in anios}
        previa_c, previa_f = acumulados_previos(d, activo, primer_anio)
        fin = fin_de_servicio(d, activo, usar_baja)
        calculo = amortizacion_fiscal_prorrateada(float(a["coste"]), a["fecha_alta"], fin, suya, COEFICIENTE_FISCAL,
                                                  previa_c, previa_f)
        otra = fiscal_mes_a_mes(float(a["coste"]), a["fecha_alta"], fin, suya, COEFICIENTE_FISCAL, previa_c, previa_f)
        for _, fila in tabla.iterrows():
            anio = int(fila["ejercicio"])
            p = calculo.loc[anio]
            ajuste_tabla = float(fila["ajuste"])
            filas.append({"activo": activo, "clase": a["clase"], "anio": anio, "fin_servicio": str(fin),
                          "meses_en_servicio": int(p["meses_en_servicio"]), "contable_extracto": suya[anio],
                          "contable_tabla": float(fila["contable"]), "fiscal_tabla": float(fila["fiscal"]),
                          "fiscal_prorrateo": float(p["fiscal"]), "ajuste_tabla": ajuste_tabla,
                          "ajuste_prorrateo": float(p["ajuste"]), "subida": float(p["ajuste"]) - ajuste_tabla})
            segunda += (Decimal(repr(suya[anio])) - otra[anio]) - Decimal(repr(ajuste_tabla))
    return filas, float(segunda)


def pregunta_2(d, p1):
    """Saldo de cada elemento de proyecto a fin de mes, amortización del extracto frente a la tabla fiscal y el ajuste
    fiscal con el prorrateo por meses en servicio, como hallazgo al lado de la tabla."""
    ext, meses = d["ext"], d["meses"]
    elementos = sorted(d["elem"]["elemento_pep"])
    # 5.1 Saldo acumulado de cada elemento a fin de cada mes cerrado: con pandas y, como segunda vía, con numpy
    a_proyecto = ext[ext["elemento_pep"].notna() & ext["mes"].isin(meses)]
    por_mes = a_proyecto.groupby(["elemento_pep", "mes"])["centimos"].sum().unstack("mes")
    saldo = por_mes.reindex(index=elementos, columns=meses).fillna(0).astype("int64").cumsum(axis=1)
    con_saldo = int((saldo != 0).to_numpy().sum())
    matriz = np.zeros((len(elementos), len(meses)), dtype="int64")
    fila_de = {e: i for i, e in enumerate(elementos)}
    col_de = {m: j for j, m in enumerate(meses)}
    np.add.at(matriz, (np.array([fila_de[e] for e in a_proyecto["elemento_pep"]], dtype=int),
                       np.array([col_de[m] for m in a_proyecto["mes"]], dtype=int)), a_proyecto["centimos"].to_numpy())
    con_saldo_np = int((np.cumsum(matriz, axis=1) != 0).sum())
    # 5.2 La amortización del extracto (CL12 y CL13) por activo y año frente a la contable de la tabla fiscal, en los
    # años cerrados enteros: la tabla fiscal es anual (reglas de negocio §5)
    amort = ext[ext["clase_coste"].isin([CL_AMORT, CL_AMORT_REV]) & ext["mes"].dt.year.isin(d["anios_cerrados"])]
    contable = {(a, int(y)): float(v) / 100 for (a, y), v in
                amort.groupby(["activo", amort["mes"].dt.year])["centimos"].sum().items()}
    contable_py = {}
    for a, m, c in zip(amort["activo"], amort["mes"], amort["centimos"]):
        contable_py[(a, m.year)] = contable_py.get((a, m.year), 0) + int(c)
    fiscal = d["fiscal"]
    pares = list(zip(fiscal["activo"], fiscal["ejercicio"].astype(int)))
    distintas = int(sum(abs(contable.get(p, 0.0) - float(c)) >= CENTIMO for p, c in zip(pares, fiscal["contable"])))
    distintas_py = sum(1 for p, c in zip(pares, fiscal["contable"]) if contable_py.get(p, 0) != round(float(c) * 100))
    sin_tabla = sorted(f"{a} {y}" for a, y in contable if (a, y) not in set(pares))
    # 5.3 El ajuste con prorrateo hasta el mes de la baja y, al lado, hasta el fin de amortización del maestro
    filas, segunda = ajuste_con_prorrateo(d, contable)
    otra_lectura, _ = ajuste_con_prorrateo(d, contable, usar_baja=False)
    t = pd.DataFrame(filas)
    subida = float(t["subida"].sum())
    subida_otra = float(sum(x["subida"] for x in otra_lectura))
    ajuste_tabla, ajuste_prorrateo = float(t["ajuste_tabla"].sum()), float(t["ajuste_prorrateo"].sum())
    ajuste_tabla_2 = float((fiscal["contable"] - fiscal["fiscal"]).sum())
    por_anio = {int(k): float(v) for k, v in t.groupby("anio")["subida"].sum().items()}
    revisiones = t[t["clase"] == "revision"]
    # 5.4 Las comprobaciones de liquidación del cierre (R8, 4 a 6), leídas de la pregunta 1
    meses_p1 = p1["detalle"]["meses"]
    liquidados = all(m[k] is not False for m in meses_p1 for k in ("c4_recargas_liquidadas",
                                                                    "c6_inversiones_activadas"))
    con_recarga = [m for m in meses_p1 if m["empieza_recarga"]]
    bajas = bool(con_recarga) and all(m["c5_baja_de_la_revision_anterior"] for m in con_recarga)
    comprobaciones, motivos = comprobaciones_metodo(
        unidad=not fiscal.duplicated(["activo", "ejercicio"]).any(), referencia=len(pares) > 0,
        cobertura=con_saldo == con_saldo_np and saldo.shape == (len(elementos), len(meses)),
        periodos=all(y <= ANIO for _, y in pares))
    abiertos = sorted({m.year for m in meses} - set(d["anios_cerrados"]))
    limite_abiertos = ([f"la amortización de {', '.join(map(str, abiertos))} se concilia con la tabla fiscal al cerrar "
                        "diciembre: la tabla es anual (reglas de negocio §5)"] if abiertos else [])
    return {
        "id": "P2", "pregunta": "¿Están liquidados los proyectos y es correcta la amortización?",
        "decision": "si los proyectos quedan liquidados; el ajuste fiscal",
        "planteamiento": "metodo/04_planteamientos.md, fila 2 y «Lo que añade cada pregunta»",
        "funcion": "amortizacion_contable_y_fiscal",
        "funcion_adaptada": "función estándar adaptada: meses desde el siguiente al alta hasta el de la baja; contable del extracto; techo "
                            "de la contable del año además del acumulado; acumulados desde el maestro; sin redondeo",
        "poblacion": {"regla": "los elementos de proyecto en cada mes cerrado; los activos de la tabla fiscal (R8, R9)",
                      "periodo": f"{meses[0]} a {meses[-1]}", "filas": int(len(a_proyecto) + len(amort)),
                      "unidad": "elemento y mes; activo y año", "entidades": len(elementos) * len(meses)},
        "cifras": [
            cifra("elementos_mes", len(elementos) * len(meses), int(matriz.size), "combinaciones",
                  int(len(a_proyecto)), "elementos por meses · tamaño de la matriz de numpy", 0.5),
            cifra("elementos_mes_con_saldo", con_saldo, con_saldo_np, "combinaciones", int(len(a_proyecto)),
                  "groupby y cumsum de pandas · np.add.at y np.cumsum", 0.5),
            cifra("pares_activo_anio", len(pares), int(len(set(pares))), "pares", len(pares),
                  "filas de la tabla fiscal · pares distintos", 0.5),
            cifra("pares_contable_distinta", distintas, distintas_py, "pares", int(len(amort)),
                  "groupby de pandas · bucle en céntimos", 0.5),
            cifra("ajuste_tabla", ajuste_tabla, ajuste_tabla_2, "EUR", len(pares),
                  "columna ajuste de la tabla fiscal · contable menos fiscal de la misma tabla"),
            cifra("ajuste_prorrateo", ajuste_prorrateo, ajuste_tabla + segunda, "EUR", len(pares),
                  "función estándar adaptada · Decimal mes a mes"),
            cifra("subida_ajuste_prorrateo", subida, segunda, "EUR", len(pares),
                  "función estándar adaptada · Decimal mes a mes")],
        "referencia": {"que_es": "el ajuste de la tabla fiscal que llega, en los mismos pares de activo y año",
                       "valor": ajuste_tabla, "filas": len(pares)},
        "comprobaciones": comprobaciones, "motivos_null": motivos,
        "comprobaciones_propias": {"proyectos_liquidados_y_activados": liquidados,
                                   "revision_anterior_de_baja_en_su_recarga": bajas,
                                   "amortizacion_del_extracto_igual_a_la_tabla": distintas == 0 and not sin_tabla},
        "sin_conclusion": [],
        "limites": ["la amortización fiscal acumulada antes de 2024 pasa del 3 % anual; cómo se deduce lo que queda de "
                    "una revisión al darla de baja no está resuelto: afecta solo al ajuste fiscal (reglas de negocio §13)",
                    "la función estándar no modela el periodo máximo de la tabla, la libertad de amortización ni otros métodos"]
        + limite_abiertos,
        "detalle": {"por_activo_anio": filas, "subida_por_anio": por_anio,
                    "subida_por_revision_y_anio": [{k: x[k] for k in ("activo", "anio", "meses_en_servicio",
                                                                      "fiscal_tabla", "fiscal_prorrateo", "subida")}
                                                   for x in revisiones.to_dict("records")],
                    "pares_del_extracto_sin_tabla": sin_tabla,
                    "lectura_hasta_el_fin_de_amortizacion": {
                        "que_es": "los meses en servicio contados hasta el mes de fecha_fin_amortizacion del maestro, "
                                  "no hasta el de la baja",
                        "subida_ajuste_prorrateo": subida_otra,
                        "subida_por_revision_y_anio": [{k: x[k] for k in ("activo", "anio", "meses_en_servicio",
                                                                          "subida")}
                                                       for x in otra_lectura if x["clase"] == "revision"]}}}


# =====================================================================================================================
# 6. Pregunta 3 · las desviaciones de 2025 frente al presupuesto flexible (R1, R3, R4, R6 y R11)
# =====================================================================================================================

def mwh_presupuestados(mes):
    """MWh presupuestados del mes (R3): 1.000 MW por las horas sin la parada presupuestada por 0,90."""
    parados = dias_presupuestados_parados(mes)
    return POTENCIA_MW * (mes.days_in_month - parados) * 24 * FACTOR_PRESUPUESTADO


def dias_de_mas_por_mes():
    """Días de parada de más de la recarga del año en cada mes: de la parada presupuestada a la real (R5 y R7)."""
    if not PARADA_PRESUPUESTADA or not PARADA_REAL:
        return {}
    dias, dia = {}, PARADA_PRESUPUESTADA[1] + timedelta(days=1)
    while dia <= PARADA_REAL[1]:
        clave = pd.Period(dia, "M")
        dias[clave] = dias.get(clave, 0) + 1
        dia += timedelta(days=1)
    return dias


def meses_de_la_revision_de_la_recarga(d):
    """Meses del año en que la amortización de la revisión es la de la recarga de ese año (va con la recarga, R6)."""
    if not hay_recarga(d, ANIO):
        return []
    activos = activos_de_la_recarga(d, proyecto_de_recarga(d, ANIO))
    ext = d["ext"]
    sel = (ext["clase_coste"] == CL_AMORT_REV) & ext["activo"].isin(activos) & (ext["mes"].dt.year == ANIO)
    return sorted(set(ext.loc[sel, "mes"]))


def tabla_desviaciones(d, meses_validos):
    """Real, presupuesto, flexible y los tipos de desviación por clase, centro y mes cerrado del año (cruce 6 y 7)."""
    pres, ext = d["pres"], d["ext"]
    base = pres[(pres["escenario"] == ESCENARIO_REAL) & (pres["mes"].dt.year == ANIO) & pres["mes"].isin(meses_validos)]
    t = base[["clase_coste", "centro_coste", "mes", "importe"]].rename(columns={"importe": "presupuesto"})
    a_centro = ext[ext["centro_coste"].notna() & (ext["mes"].dt.year == ANIO) & ext["mes"].isin(meses_validos)]
    real = a_centro.groupby(["clase_coste", "centro_coste", "mes"], as_index=False)["importe"].sum()
    real = real.rename(columns={"importe": "real"})
    fuera = real.merge(t, on=["clase_coste", "centro_coste", "mes"], how="left", indicator=True)
    if (fuera["_merge"] == "left_only").any():
        raise Parada("hay real de una clase y un centro sin presupuesto en ese mes")
    t = t.merge(real, on=["clase_coste", "centro_coste", "mes"], how="left", validate="1:1")
    # Una combinación sin apuntes tiene real cero: no hubo gasto ese mes (exploratorio, 23 filas sin apuntes)
    t["real"] = t["real"].fillna(0.0)
    t = t.merge(d["clases"][["nombre", "grupo"]], left_on="clase_coste", right_index=True, how="left")
    t["mwh_real"] = [mwh_del_mes(d, m) for m in t["mes"]]
    t["mwh_presupuestados"] = [mwh_presupuestados(m) for m in t["mes"]]
    t["variable"] = t["grupo"] == "variable"
    tarifa = t["clase_coste"].map(TARIFAS)
    impuesto = t["clase_coste"] == CL_IMPUESTO_7
    if (impuesto & (t["mwh_presupuestados"] <= 0) & (t["presupuesto"] != 0)).any():
        raise Parada("presupuesto del impuesto del 7 % en un mes sin MWh presupuestados: no hay precio presupuestado")
    precio = np.divide(t["presupuesto"].to_numpy(), TIPO_IMPUESTO_7 * t["mwh_presupuestados"].to_numpy(),
                       out=np.zeros(len(t)), where=t["mwh_presupuestados"].to_numpy() > 0)
    t["precio_presupuestado"] = np.where(impuesto, precio, np.nan)
    # El flexible (R3): la tarifa por los MWh reales; el impuesto del 7 %, con el precio presupuestado del mes
    t["flexible"] = np.where(tarifa.notna(), tarifa.fillna(0.0) * t["mwh_real"],
                             np.where(impuesto, TIPO_IMPUESTO_7 * t["mwh_real"] * np.nan_to_num(
                                 t["precio_presupuestado"].to_numpy()), t["presupuesto"]))
    # Los tipos de desviación (R4): todas restan lo real menos lo presupuestado o lo flexible
    t["desviacion"] = t["real"] - t["presupuesto"]
    t["desviacion_flexible"] = t["real"] - t["flexible"]
    t["volumen"] = np.where(t["variable"], t["flexible"] - t["presupuesto"], 0.0)
    t["precio"] = np.where(t["variable"], t["desviacion_flexible"], 0.0)
    t["gasto_fijos"] = np.where(t["variable"], 0.0, t["desviacion"])
    # El volumen de los días de parada de más de la recarga (R5, reglas 1.8): los MWh de esos días al factor
    # presupuestado, por la tarifa o, en el impuesto del 7 %, por el 7 % y el precio presupuestado del mes. Depende de
    # la gestión; el resto del volumen, no
    por_mwh = np.where(tarifa.notna(), tarifa.fillna(0.0), np.where(
        impuesto, TIPO_IMPUESTO_7 * np.nan_to_num(t["precio_presupuestado"].to_numpy()), 0.0))
    mwh_de_mas = t["mes"].map(dias_de_mas_por_mes()).fillna(0).to_numpy(dtype=float) * 24 * POTENCIA_MW \
        * FACTOR_PRESUPUESTADO
    t["volumen_dias_de_mas"] = np.where(t["variable"], -por_mwh * mwh_de_mas, 0.0)
    t["volumen_resto"] = t["volumen"] - t["volumen_dias_de_mas"]
    # El umbral (R1): a la vez el 5 % del flexible y 100.000 €, sin signo
    sobre_pct = t["desviacion_flexible"].abs() > UMBRAL_PCT * t["flexible"].abs()
    sobre_eur = t["desviacion_flexible"].abs() > UMBRAL_EUR
    t["pasa_umbral"] = sobre_pct & sobre_eur
    # Lo que va con la recarga (R6): el mantenimiento en parada y la amortización de la revisión de la recarga del año
    revision_de_la_recarga = (t["clase_coste"] == CL_AMORT_REV) & t["mes"].isin(meses_de_la_revision_de_la_recarga(d))
    t["con_la_recarga"] = (t["clase_coste"] == CL_MANT_PARADA) | revision_de_la_recarga
    return t.sort_values(["clase_coste", "centro_coste", "mes"]).reset_index(drop=True)


def tabla_con_numpy(d, meses_validos):
    """Segunda vía de la tabla: el real sumado con np.add.at sobre los apuntes y el flexible con arrays."""
    pres, ext = d["pres"], d["ext"]
    base = pres[(pres["escenario"] == ESCENARIO_REAL) & (pres["mes"].dt.year == ANIO) & pres["mes"].isin(meses_validos)]
    claves = list(zip(base["clase_coste"], base["centro_coste"], base["mes"].astype(str)))
    indice = {k: i for i, k in enumerate(claves)}
    sel = ext["centro_coste"].notna() & (ext["mes"].dt.year == ANIO) & ext["mes"].isin(meses_validos)
    pos = np.array([indice[k] for k in zip(ext.loc[sel, "clase_coste"], ext.loc[sel, "centro_coste"],
                                           ext.loc[sel, "mes"].astype(str))], dtype=int)
    real = np.zeros(len(claves))
    np.add.at(real, pos, ext.loc[sel, "importe"].to_numpy(dtype=float))
    clase = np.array([k[0] for k in claves])
    presupuesto = base["importe"].to_numpy(dtype=float)
    mwh = np.array([mwh_del_mes(d, m) for m in base["mes"]])
    mwh_pres = np.array([mwh_presupuestados(m) for m in base["mes"]])
    tarifa = np.array([TARIFAS.get(c, 0.0) for c in clase])
    es_impuesto = clase == CL_IMPUESTO_7
    flexible = np.where(tarifa > 0, tarifa * mwh, np.where(es_impuesto, presupuesto / np.where(
        mwh_pres > 0, mwh_pres, 1.0) * mwh, presupuesto))
    variable = (tarifa > 0) | es_impuesto
    return {"clase": clase, "mes": np.array([k[2] for k in claves]), "centro": np.array([k[1] for k in claves]),
            "real": real, "presupuesto": presupuesto, "flexible": flexible, "variable": variable}


def pregunta_3(d, meses_validos):
    """Qué desviaciones de 2025 pasan el umbral, de qué tipo son y a quién se piden."""
    t = tabla_desviaciones(d, meses_validos)
    n = tabla_con_numpy(d, meses_validos)
    proyecto = proyecto_de_recarga(d, ANIO) if hay_recarga(d, ANIO) else None
    nombre_proyecto = (d["elem"].loc[d["elem"]["proyecto"] == proyecto, "nombre_proyecto"].iloc[0] if proyecto
                       else None)
    responsable = d["centros"]["responsable"]
    # 6.1 A quién (R11): al responsable del centro por su cargo; lo de la recarga, a su proyecto
    t["a_quien"] = np.where(~t["pasa_umbral"], None, np.where(
        t["con_la_recarga"], f"proyecto {proyecto} ({nombre_proyecto})", t["centro_coste"].map(responsable)))
    t["palabra"] = [palabra(x) for x in t["desviacion_flexible"]]
    pasan = t[t["pasa_umbral"]]
    al_centro = pasan[~pasan["con_la_recarga"]]
    por_responsable = {str(k): int(v) for k, v in al_centro.groupby("a_quien").size().items()}
    # 6.2 Segunda vía con numpy: el mismo umbral, la recarga por su clase y sus meses; los precios por clase
    desv_n = n["real"] - n["flexible"]
    pasan_n = (np.abs(desv_n) > UMBRAL_PCT * np.abs(n["flexible"])) & (np.abs(desv_n) > UMBRAL_EUR)
    meses_rev = {str(m) for m in meses_de_la_revision_de_la_recarga(d)}
    recarga_n = (n["clase"] == CL_MANT_PARADA) | ((n["clase"] == CL_AMORT_REV) & np.isin(n["mes"], list(meses_rev)))

    def precio_de(clases_sel, origen="tabla"):
        """Suma con signo de la desviación de precio de unas clases."""
        if origen == "tabla":
            return float(t.loc[t["clase_coste"].isin(clases_sel), "precio"].sum())
        return float(desv_n[np.isin(n["clase"], list(clases_sel))].sum())

    impuesto_mwh = sum(mwh_del_mes(d, m) / mwh_presupuestados(m) * float(
        t.loc[(t["clase_coste"] == CL_IMPUESTO_7) & (t["mes"] == m), "presupuesto"].sum()) for m in meses_validos
        if m.year == ANIO and mwh_presupuestados(m) > 0)
    precio_impuesto_2 = float(t.loc[t["clase_coste"] == CL_IMPUESTO_7, "real"].sum()) - impuesto_mwh
    estatico = int(((t["desviacion"].abs() > UMBRAL_PCT * t["presupuesto"].abs())
                    & (t["desviacion"].abs() > UMBRAL_EUR)).sum())
    suma_ok = bool((t.loc[t["variable"], "volumen"] + t.loc[t["variable"], "precio"]
                    - t.loc[t["variable"], "desviacion"]).abs().max() < CENTIMO)
    filas_p = int(len(t))
    comprobaciones, motivos = comprobaciones_metodo(
        unidad=not t.duplicated(["clase_coste", "centro_coste", "mes"]).any(), referencia=filas_p > 0,
        cobertura=bool(t["flexible"].notna().all()), periodos=bool(t["mes"].isin(meses_validos).all()))
    cifras = [
        cifra("combinaciones", filas_p, int(len(n["real"])), "combinaciones", filas_p,
              "filas de la tabla de pandas · claves del array de numpy", 0.5),
        cifra("real", float(t["real"].sum()), float(n["real"].sum()), "EUR", filas_p,
              "groupby de pandas · np.add.at sobre los apuntes"),
        cifra("presupuesto", float(t["presupuesto"].sum()), float(n["presupuesto"].sum()), "EUR", filas_p,
              "tabla de pandas · array de numpy"),
        cifra("pasan_umbral", int(t["pasa_umbral"].sum()), int(pasan_n.sum()), "combinaciones", filas_p,
              "tabla de pandas · arrays de numpy", 0.5),
        cifra("con_la_recarga", int(pasan["con_la_recarga"].sum()), int((pasan_n & recarga_n).sum()), "combinaciones",
              filas_p, "tabla de pandas · arrays de numpy", 0.5),
        cifra("al_centro", int(len(al_centro)), int((pasan_n & ~recarga_n).sum()), "combinaciones", filas_p,
              "tabla de pandas · arrays de numpy", 0.5),
        cifra("precio_impuesto_7", precio_de({CL_IMPUESTO_7}), precio_impuesto_2, "EUR", 12,
              "suma de la desviación de precio por mes · real del año menos el 7 % de los MWh reales al precio "
              "presupuestado de cada mes"),
        cifra("precio_enresa_ecotasa", precio_de({"CL01", "CL02"}), precio_de({"CL01", "CL02"}, "numpy"), "EUR", 24,
              "tabla de pandas · arrays de numpy"),
        cifra("precio_combustible", precio_de({"CL04"}), precio_de({"CL04"}, "numpy"), "EUR", 12,
              "tabla de pandas · arrays de numpy"),
        cifra("volumen", float(t["volumen"].sum()), float(np.where(n["variable"], n["flexible"] - n["presupuesto"],
                                                                   0).sum()), "EUR", 48,
              "tabla de pandas · arrays de numpy")]
    columnas = ["clase_coste", "nombre", "centro_coste", "mes", "grupo", "real", "presupuesto", "flexible",
                "desviacion", "desviacion_flexible", "volumen", "precio", "gasto_fijos", "pasa_umbral",
                "con_la_recarga", "a_quien", "palabra"]
    filas = t[columnas].assign(mes=t["mes"].astype(str)).to_dict("records")
    del_anio = [m for m in meses_validos if m.year == ANIO]
    mwh_real = sum(mwh_del_mes(d, m) for m in del_anio)
    mwh_pres = sum(mwh_presupuestados(m) for m in del_anio)
    mwh_del_anio = {"real": mwh_real, "presupuestado": mwh_pres, "palabra": palabra_mwh(mwh_real, mwh_pres)}
    precios = {c: {"precio": float(t.loc[t["clase_coste"] == c, "precio"].sum()),
                   "palabra": palabra(float(t.loc[t["clase_coste"] == c, "precio"].sum())),
                   "volumen": float(t.loc[t["clase_coste"] == c, "volumen"].sum()),
                   "palabra_volumen": palabra(float(t.loc[t["clase_coste"] == c, "volumen"].sum()))}
               for c in d["variables"]}
    return {
        "id": "P3", "pregunta": "¿Qué desviaciones de 2025 pasan del umbral? ¿Cuántos euros de cada una vienen de "
                                "producir distinto y cuántos de pagar o consumir distinto?",
        "decision": "qué desviación se explica y a quién", "planteamiento": "metodo/04_planteamientos.md, fila 3",
        "funcion": "desviacion_precio_cantidad",
        "funcion_adaptada": "no se usa la función estándar de precio y cantidad: el presupuesto no trae cantidades. Se aplican R3 y R4, que "
                            "son su misma partición con la tarifa como precio estándar y los MWh como actividad",
        "poblacion": {"regla": "clase, centro y mes cerrado de 2025 con presupuesto base; real de los apuntes a centros",
                      "periodo": f"{ANIO}", "filas": filas_p, "unidad": "clase, centro y mes",
                      "entidades": filas_p},
        "cifras": cifras,
        "referencia": {"que_es": "el umbral de R1 frente al flexible: 5 % y 100.000 € a la vez, sin signo",
                       "valor": UMBRAL_EUR, "filas": filas_p},
        "comprobaciones": comprobaciones, "motivos_null": motivos,
        "comprobaciones_propias": {"volumen_mas_precio_da_la_total": suma_ok,
                                   "solo_meses_cerrados": bool(t["mes"].isin(meses_validos).all())},
        "sin_conclusion": [],
        "limites": ["precio y cantidad: favorable no siempre es bueno; un gasto de menos puede ser trabajo que no se hizo",
                    "precio y cantidad: un ahorro en un centro puede ser gasto en otro; el cálculo va partida a partida",
                    "la desviación de volumen no se imputa a nadie, salvo la de los días de más de la recarga, que va "
                    "a su proyecto (R11)"],
        "detalle": {"filas": filas, "pasan": [x for x in filas if x["pasa_umbral"]], "mwh": mwh_del_anio,
                    "al_centro_por_responsable": por_responsable, "por_clase_variable": precios,
                    "contraste_frente_al_estatico": {"que_es": "las que pasarían con el umbral frente al presupuesto "
                                                               "estático, que el planteamiento descarta",
                                                     "pasan": estatico}}}, t


# =====================================================================================================================
# 7. Pregunta 4 · la recarga de 2025 (R6) y la energía que no se produjo (R7)
# =====================================================================================================================

def recarga_del_anio(d, anio):
    """Coste, presupuesto y días de la recarga que termina ese año, con la segunda vía de cada uno."""
    ext, pproy = d["ext"], d["pproy"]
    proyecto = proyecto_de_recarga(d, anio)
    elementos = d["elem"].loc[d["elem"]["proyecto"] == proyecto]
    del_proyecto = ext[ext["elemento_pep"].isin(elementos["elemento_pep"])]
    vida = set(elementos["presupuesto_vida_proyecto"])
    if len(vida) != 1:
        raise Parada(f"el proyecto {proyecto} trae más de un presupuesto de vida")
    op = d["oper"][d["oper"]["mes"].dt.year == anio]
    return {"proyecto": proyecto, "nombre": elementos["nombre_proyecto"].iloc[0],
            "coste": float(del_proyecto.loc[del_proyecto["clase_coste"] == CL_TRABAJOS, "importe"].sum()),
            "coste_2": -float(del_proyecto.loc[del_proyecto["clase_coste"] == CL_LIQUIDACION, "importe"].sum()),
            "presupuesto": float(vida.pop()),
            "presupuesto_2": float(pproy.loc[pproy["proyecto"] == proyecto, "importe"].sum()) if (
                pproy["proyecto"] == proyecto).any() else None,
            "dias": int(op["dias_parada"].sum()), "op": op}


def pregunta_4_sin_recarga(d):
    """La pregunta 4 en un año sin recarga: sin cifras y con su motivo."""
    return {
        "id": "P4", "pregunta": f"¿Cuántos euros se desvió la recarga de {ANIO}? ¿Qué parte viene de los días de más y "
                                "qué parte del coste por día?",
        "decision": f"cuánto se desvió la recarga de {ANIO} y por qué",
        "planteamiento": "metodo/04_planteamientos.md, fila 4", "funcion": "otra", "funcion_adaptada": "R6",
        "poblacion": {"regla": "el proyecto de la recarga del año", "periodo": f"{ANIO}", "filas": 0,
                      "unidad": "proyecto", "entidades": 0},
        "cifras": [], "referencia": {"que_es": "la recarga del año anterior", "valor": None, "filas": 0},
        "comprobaciones": {}, "motivos_null": {}, "comprobaciones_propias": {}, "estado": "SIN CALCULAR",
        "sin_calcular": f"{ANIO} no tiene recarga: no hay parada presupuestada en data/parametros/, ni días parados "
                        "en la operación, ni proyecto de recarga que termine en el año",
        "sin_conclusion": [], "limites": [], "detalle": {}}


def pregunta_4(d):
    """La desviación de la recarga de 2025 en días y en coste por día; al lado, la energía que no se produjo."""
    if not hay_recarga(d, ANIO):
        return pregunta_4_sin_recarga(d), {"eficiencia": 0.0, "coste_por_dia": 0.0}
    r = recarga_del_anio(d, ANIO)
    coste_real, presupuesto, dias_reales = r["coste"], r["presupuesto"], r["dias"]
    dias_reales_2 = (PARADA_REAL[1] - PARADA_REAL[0]).days + 1
    dias_pres = (PARADA_PRESUPUESTADA[1] - PARADA_PRESUPUESTADA[0]).days + 1
    # Segunda vía de los días presupuestados: los que faltan a cada mes en los MWh presupuestados del combustible
    pres = d["pres"]
    combustible = pres[(pres["escenario"] == ESCENARIO_REAL) & (pres["clase_coste"] == "CL04")
                       & (pres["mes"].dt.year == ANIO)]
    dias_pres_2 = sum(m.days_in_month - v / TARIFAS["CL04"] / (POTENCIA_MW * FACTOR_PRESUPUESTADO * 24)
                      for m, v in zip(combustible["mes"], combustible["importe"]))
    # 7.1 Las dos partes de R6
    coste_dia_pres = presupuesto / dias_pres
    coste_dia_real = coste_real / dias_reales
    eficiencia = (dias_reales - dias_pres) * coste_dia_pres
    coste_dia = (coste_dia_real - coste_dia_pres) * dias_reales
    # 7.2 La energía que no se produjo (R7): los días de más, de la parada presupuestada a la real, mes a mes
    dias_de_mas, dia = {}, PARADA_PRESUPUESTADA[1] + timedelta(days=1)
    while dia <= PARADA_REAL[1]:
        clave = pd.Period(dia, "M")
        dias_de_mas[clave] = dias_de_mas.get(clave, 0) + 1
        dia += timedelta(days=1)
    precio_de = dict(zip(d["oper"]["mes"], d["oper"]["precio_eur_mwh"]))
    energia = sum(n * 24 * POTENCIA_MW * FACTOR_PRESUPUESTADO for n in dias_de_mas.values())
    valor_energia = sum(n * 24 * POTENCIA_MW * FACTOR_PRESUPUESTADO * float(precio_de[m])
                        for m, n in dias_de_mas.items())
    # Segunda vía de la energía: los días de más de cada mes en la operación frente a los presupuestados
    de_mas_op = {m: max(0, int(x) - dias_presupuestados_parados(m))
                 for m, x in zip(r["op"]["mes"], r["op"]["dias_parada"])}
    energia_2 = sum(n * 24 * POTENCIA_MW * FACTOR_PRESUPUESTADO for n in de_mas_op.values())
    valor_energia_2 = sum(n * 24 * POTENCIA_MW * FACTOR_PRESUPUESTADO * float(precio_de[m])
                          for m, n in de_mas_op.items())
    desviacion = eficiencia + coste_dia
    # Segunda vía de las partes: con el coste por las liquidaciones y el presupuesto por sus meses
    presupuesto_2 = r["presupuesto_2"]
    eficiencia_2 = (dias_reales_2 - dias_pres_2) * presupuesto_2 / dias_pres_2
    # 7.3 La recarga de 2024, como referencia (R6): sin días presupuestados no se parte
    r24 = recarga_del_anio(d, ANIO - 1)
    comprobaciones, motivos = comprobaciones_metodo(
        unidad=bool(r["proyecto"]), referencia=presupuesto > 0,
        cobertura=r["coste"] > 0 and dias_reales > 0, periodos=all(m.year == ANIO for m in r["op"]["mes"]))
    filas = int(len(d["ext"][d["ext"]["elemento_pep"].isin(d["elem"].loc[d["elem"]["proyecto"] == r["proyecto"],
                                                                        "elemento_pep"])]))
    mes_precio = [str(m) for m in dias_de_mas]
    return {
        "id": "P4", "pregunta": "¿Cuántos euros se desvió la recarga de 2025? ¿Qué parte viene de los días de más y qué "
                                "parte del coste por día?",
        "decision": "cuánto se desvió la recarga de 2025 y por qué", "planteamiento": "metodo/04_planteamientos.md, "
                                                                                      "fila 4",
        "funcion": "otra", "funcion_adaptada": "R6: la partición en cantidad (días) y precio (coste por día), "
                                               "escrita con las fórmulas de las reglas",
        "poblacion": {"regla": "el proyecto de la recarga de 2025 con todos sus apuntes; los días de la operación",
                      "periodo": f"{ANIO}", "filas": filas, "unidad": "proyecto", "entidades": 1},
        "cifras": [
            cifra("coste_real_proyecto", coste_real, r["coste_2"], "EUR", filas,
                  "cargos CL10 del proyecto · lo liquidado CL20 del proyecto"),
            cifra("presupuesto_proyecto", presupuesto, presupuesto_2, "EUR", 1,
                  "presupuesto de vida del maestro · suma de sus meses en hechos_presupuesto_proyectos"),
            cifra("dias_reales", dias_reales, dias_reales_2, "días", 12,
                  "días de parada de la operación · la parada fechada en las reglas", 0.5),
            cifra("dias_presupuestados", dias_pres, dias_pres_2, "días", 12,
                  "la parada presupuestada fechada en R3 · días que faltan en los MWh del presupuesto del combustible",
                  1e-6),
            cifra("coste_dia_presupuestado", coste_dia_pres, presupuesto_2 / dias_pres_2, "EUR/día", 1,
                  "presupuesto entre días · segundas vías de los dos"),
            cifra("coste_dia_real", coste_dia_real, r["coste_2"] / dias_reales_2, "EUR/día", filas,
                  "coste entre días · segundas vías de los dos"),
            cifra("eficiencia", eficiencia, eficiencia_2, "EUR", filas, "R6 · R6 con las segundas vías"),
            cifra("coste_por_dia", coste_dia, (r["coste_2"] - presupuesto_2) - eficiencia_2, "EUR", filas,
                  "R6 · desviación total menos eficiencia, con las segundas vías"),
            cifra("desviacion_recarga", desviacion, r["coste_2"] - presupuesto_2, "EUR", filas,
                  "eficiencia más coste por día · liquidado menos presupuesto por meses"),
            cifra("energia_no_producida_mwh", energia, energia_2, "MWh", len(dias_de_mas),
                  "días de más fechados · días de más de la operación frente a la parada presupuestada", 1e-6),
            cifra("valor_energia_no_producida", valor_energia, valor_energia_2, "EUR", len(dias_de_mas),
                  "días fechados por el precio real de su mes · días de la operación por el precio de su mes")],
        "referencia": {"que_es": "el presupuesto del proyecto y sus días", "valor": presupuesto, "filas": 1},
        "comprobaciones": comprobaciones, "motivos_null": motivos,
        "comprobaciones_propias": {
            "las_dos_partes_suman_la_desviacion": abs(desviacion - (coste_real - presupuesto)) < CENTIMO,
            "dias_de_la_parada_fechada_igual_a_la_operacion": dias_reales_2 == dias_reales,
            "energia_fuera_de_la_desviacion": abs(desviacion - (coste_real - presupuesto)) < CENTIMO},
        "sin_conclusion": [{"grupo": f"recarga de {ANIO - 1}, partida en días y coste por día", "casos": 1}],
        "limites": ["la energía que no se produjo usa el factor presupuestado del 0,90 y el precio real del mes, como "
                    "supuestos aprobados (R7); no es un gasto de la central",
                    f"la recarga de {ANIO - 1} no se parte en días y coste por día: los datos no traen sus días "
                    "presupuestados"],
        "detalle": {"proyecto": r["proyecto"], "nombre": r["nombre"],
                    "palabras": {"desviacion": palabra(desviacion), "eficiencia": palabra(eficiencia),
                                 "coste_por_dia": palabra(coste_dia)},
                    "dias_de_mas": dias_reales - dias_pres,
                    "dias_de_mas_por_mes": {str(m): n for m, n in dias_de_mas.items()},
                    "precio_de_los_dias_de_mas": {m: float(precio_de[pd.Period(m, "M")]) for m in mes_precio},
                    "recarga_anterior": {"proyecto": r24["proyecto"], "coste": r24["coste"],
                                         "presupuesto": r24["presupuesto"], "dias": r24["dias"],
                                         "coste_por_dia": r24["coste"] / r24["dias"] if r24["dias"] else None,
                                         "desviacion": r24["coste"] - r24["presupuesto"],
                                         "palabra": palabra(r24["coste"] - r24["presupuesto"]),
                                         "dias_presupuestados": None,
                                         "motivo": "los datos no traen los días presupuestados de esa recarga"}}}, {
        "eficiencia": eficiencia, "coste_por_dia": coste_dia}


# =====================================================================================================================
# 8. Pregunta 5 · el coste por MWh y sus cuatro componentes (reglas de negocio §6)
# =====================================================================================================================

def pregunta_5(d):
    """Coste por MWh de cada mes y de cada año, por componente, con el cambio de tarifa de Enresa al lado."""
    ext, meses = d["ext"], d["meses"]
    del_centro = ext[ext["centro_coste"].notna() & ext["mes"].isin(meses)].merge(
        d["clases"][["componente_mwh"]], left_on="clase_coste", right_index=True, how="left")
    if del_centro["componente_mwh"].isna().any():
        raise Parada("hay gasto de un centro en una clase sin componente del coste por MWh")
    componentes = sorted(set(del_centro["componente_mwh"]))
    por_mes = del_centro.groupby(["mes", "componente_mwh"])["importe"].sum().unstack("componente_mwh").reindex(
        index=meses, columns=componentes).fillna(0.0)
    enresa_mes = del_centro[del_centro["clase_coste"] == CL_ENRESA].groupby("mes")["importe"].sum().reindex(meses).fillna(0.0)
    oper = d["oper"].set_index("mes")
    # 8.1 Cada mes: sin MWh no hay coste por MWh (se dice y su gasto entra en el acumulado)
    filas = []
    for mes in meses:
        gasto, mwh = float(por_mes.loc[mes].sum()), float(oper.loc[mes, "mwh_brutos"])
        filas.append({"mes": str(mes), "gasto": gasto, "mwh": mwh, "dias_parada": int(oper.loc[mes, "dias_parada"]),
                      "coste_mwh": gasto / mwh if mwh > 0 else None,
                      "componentes": {c: float(por_mes.loc[mes, c]) / mwh if mwh > 0 else None for c in componentes},
                      "nota": "sin MWh: entero en parada; su gasto entra en el acumulado" if mwh == 0 else (
                          "mes con parada: no se compara con un mes sin ella" if oper.loc[mes, "dias_parada"] > 0
                          else None)})
    # 8.2 Cada año, con los totales: nunca la media de los meses
    anios = sorted({m.year for m in meses})
    por_anio, cifras = {}, []
    a_gasto = del_centro["importe"].to_numpy(dtype=float)
    a_anio = np.array([m.year for m in del_centro["mes"]])
    a_componente = del_centro["componente_mwh"].to_numpy()
    a_clase = del_centro["clase_coste"].to_numpy()
    for anio in anios:
        meses_anio = [x for x in filas if x["mes"].startswith(str(anio))]
        gasto_anio = sum(x["gasto"] for x in meses_anio)
        mwh_anio = sum(x["mwh"] for x in meses_anio)
        coste_anio = gasto_anio / mwh_anio
        mwh_np = float(oper.loc[[m for m in meses if m.year == anio], "mwh_brutos"].to_numpy().sum())
        media = float(np.mean([x["coste_mwh"] for x in meses_anio if x["coste_mwh"] is not None]))
        comp = {c: float(por_mes.loc[[m for m in meses if m.year == anio], c].sum()) / mwh_anio for c in componentes}
        enresa = float(enresa_mes[[m for m in meses if m.year == anio]].sum()) / mwh_anio
        por_anio[anio] = {"gasto": gasto_anio, "mwh": mwh_anio, "coste_mwh": coste_anio, "componentes": comp,
                          "enresa_mwh": enresa, "media_de_los_meses": media,
                          "meses_sin_coste": [x["mes"] for x in meses_anio if x["coste_mwh"] is None],
                          "meses_con_parada": [x["mes"] for x in meses_anio if x["dias_parada"] > 0]}
        cifras.append(cifra(f"coste_mwh_{anio}", coste_anio, float(a_gasto[a_anio == anio].sum()) / mwh_np, "EUR/MWh",
                            int((a_anio == anio).sum()), "suma de los meses · numpy sobre los apuntes del año", EXACTO))
        for c in componentes:
            cifras.append(cifra(f"{c}_mwh_{anio}", comp[c], float(a_gasto[(a_anio == anio) & (a_componente == c)]
                                                                  .sum()) / mwh_np, "EUR/MWh",
                                int(((a_anio == anio) & (a_componente == c)).sum()),
                                "groupby de pandas · numpy sobre los apuntes", EXACTO))
        cifras.append(cifra(f"enresa_mwh_{anio}", enresa, float(a_gasto[(a_anio == anio) & (a_clase == CL_ENRESA)]
                                                                .sum()) / mwh_np, "EUR/MWh",
                            int(((a_anio == anio) & (a_clase == CL_ENRESA)).sum()),
                            "groupby de pandas · numpy sobre los apuntes", EXACTO))
    # 8.3 La subida de un año al siguiente, con los mismos meses de los dos años (reglas de negocio §5, lo anual al cerrar el
    # año): con el año cerrado son los doce y se usa el año entero tal cual; a mitad de año, los que lleva el último.
    # La parte de Enresa (su coste por MWh de un año frente al otro) y el resto
    # La subida compara el año de cierre con el anterior, no el primero y el último que traen los datos
    anterior, actual = ANIO - 1, ANIO
    if anterior not in por_anio or actual not in por_anio:
        raise Parada(f"la subida del coste por MWh necesita {anterior} y {actual} en los datos")
    comunes = sorted({m.month for m in meses if m.year == actual} & {m.month for m in meses if m.year == anterior})

    def mismos_meses(anio):
        """El año con solo los meses comunes a los dos años; si los tiene todos, el año entero ya calculado."""
        suyos = [m for m in meses if m.year == anio and m.month in comunes]
        if len(suyos) == sum(1 for m in meses if m.year == anio):
            return por_anio[anio]
        de_ellos = [x for x in filas if pd.Period(x["mes"], "M") in suyos]
        gasto, mwh_suyo = sum(x["gasto"] for x in de_ellos), sum(x["mwh"] for x in de_ellos)
        return {"gasto": gasto, "mwh": mwh_suyo, "coste_mwh": gasto / mwh_suyo,
                "componentes": {c: float(por_mes.loc[suyos, c].sum()) / mwh_suyo for c in componentes},
                "enresa_mwh": float(enresa_mes[suyos].sum()) / mwh_suyo}

    primero, ultimo = mismos_meses(anterior), mismos_meses(actual)
    subida = ultimo["coste_mwh"] - primero["coste_mwh"]
    parte_enresa = ultimo["enresa_mwh"] - primero["enresa_mwh"]
    suma_comp = sum(ultimo["componentes"].values()) - sum(primero["componentes"].values())
    # 8.3 bis La subida en producir distinto y gastar distinto, en el orden de R4 (reglas 1.9, apartado 6): producir,
    # con el gasto del primer año, como el volumen va a la tarifa presupuestada; gastar, con los MWh del último año,
    # como el precio va a la actividad real. Segunda vía: con los apuntes y los MWh sumados con numpy
    subida_por_producir = primero["gasto"] / ultimo["mwh"] - primero["coste_mwh"]
    subida_por_gastar = (ultimo["gasto"] - primero["gasto"]) / ultimo["mwh"]
    en_comunes = np.isin(np.array([m.month for m in del_centro["mes"]]), comunes)
    g0_np = float(a_gasto[(a_anio == anterior) & en_comunes].sum())
    g1_np = float(a_gasto[(a_anio == actual) & en_comunes].sum())
    q0_np = float(oper.loc[[m for m in meses if m.year == anterior and m.month in comunes], "mwh_brutos"]
                  .to_numpy().sum())
    q1_np = float(oper.loc[[m for m in meses if m.year == actual and m.month in comunes], "mwh_brutos"]
                  .to_numpy().sum())
    enresa_np = {a: float(a_gasto[(a_anio == a) & en_comunes & (a_clase == CL_ENRESA)].sum()) / q
                 for a, q in ((anterior, q0_np), (actual, q1_np))}
    gastar_np = (g1_np - g0_np) / q1_np
    cifras += [cifra("subida_por_producir", subida_por_producir, (g1_np / q1_np - g0_np / q0_np) - gastar_np,
                     "EUR/MWh", len(meses), "gasto del primer año entre los MWh de cada año · subida menos la parte de "
                     "gastar, con numpy", EXACTO),
               cifra("subida_por_gastar", subida_por_gastar, gastar_np, "EUR/MWh", len(meses),
                     "diferencia de gasto entre los MWh del último año · lo mismo con numpy sobre los apuntes",
                     EXACTO)]
    cifras += [cifra("subida_coste_mwh", subida, suma_comp, "EUR/MWh", len(meses),
                     "coste de un año menos el otro · suma de los componentes", EXACTO),
               cifra("subida_parte_enresa", parte_enresa, enresa_np[actual] - enresa_np[anterior], "EUR/MWh",
                     len(meses), "Enresa por MWh de un año menos el otro · numpy sobre los apuntes de los mismos meses",
                     EXACTO),
               cifra("subida_parte_resto", subida - parte_enresa, suma_comp - parte_enresa, "EUR/MWh", len(meses),
                     "subida menos Enresa · componentes menos Enresa", EXACTO),
               cifra("meses_con_coste", sum(1 for x in filas if x["coste_mwh"] is not None),
                     int((oper.loc[meses, "mwh_brutos"].to_numpy() > 0).sum()), "meses", len(meses),
                     "meses con cifra · meses con MWh en la operación", 0.5)]
    # 8.4 El cambio de tarifa de Enresa dentro de su año, antes y después de la fecha legal
    corte = pd.Period(CAMBIO_TARIFA_ENRESA, "M")
    del_anio = [m for m in meses if m.year == corte.year]
    antes = [m for m in del_anio if m < corte and float(oper.loc[m, "mwh_brutos"]) > 0]
    despues = [m for m in del_anio if m >= corte]
    tarifa = {"antes": float(enresa_mes[antes].sum()) / float(oper.loc[antes, "mwh_brutos"].sum()),
              "despues": float(enresa_mes[despues].sum()) / float(oper.loc[despues, "mwh_brutos"].sum()),
              "desde": CAMBIO_TARIFA_ENRESA.isoformat()}
    comprobaciones, motivos = comprobaciones_metodo(
        unidad=not d["oper"]["mes"].duplicated().any(), referencia={anterior, actual} <= set(anios),
        cobertura=all(x["coste_mwh"] is not None for x in filas if x["mwh"] > 0),
        periodos=all(pd.Period(x["mes"], "M") in meses for x in filas))
    return {
        "id": "P5", "pregunta": "¿Cuántos euros cuesta el MWh cada mes? ¿Qué parte es combustible, tributos, operación y "
                                "mantenimiento y amortización?",
        "decision": "cuánto cuesta el MWh y qué lo mueve", "planteamiento": "metodo/04_planteamientos.md, fila 5",
        "funcion": "otra", "funcion_adaptada": "coste por MWh de las reglas (§6), cociente de totales",
        "poblacion": {"regla": "el gasto de los tres centros por clase y mes; los MWh de los meses que los tienen",
                      "periodo": f"{meses[0]} a {meses[-1]}", "filas": int(len(del_centro)), "unidad": "mes",
                      "entidades": len(meses)},
        "cifras": cifras,
        "referencia": {"que_es": "el mismo componente en el otro año; el cambio de tarifa de Enresa del 01/07/2024",
                       "valor": primero["coste_mwh"], "filas": len(meses)},
        "comprobaciones": comprobaciones, "motivos_null": motivos,
        "comprobaciones_propias": {
            "componentes_suman_el_coste": all(abs(sum(v["componentes"].values()) - v["coste_mwh"]) < EXACTO
                                              for v in por_anio.values()),
            "meses_sin_mwh_sin_coste": all(x["coste_mwh"] is None for x in filas if x["mwh"] == 0),
            "producir_mas_gastar_da_la_subida": abs(subida_por_producir + subida_por_gastar - subida) < EXACTO},
        "sin_conclusion": [{"grupo": f"{nombre_mes(x['mes'])}, sin coste por MWh: no produjo", "casos": 0}
                           for x in filas if x["coste_mwh"] is None],
        "limites": ["septiembre y octubre de 2025 producen poco por la recarga: su coste por MWh sale alto y no se "
                    "compara con un mes sin parada"],
        "detalle": {"meses": filas, "por_anio": {str(k): v for k, v in por_anio.items()},
                    "tarifa_enresa_en_su_anio": tarifa,
                    "comparacion": {"que_es": "la subida compara los mismos meses de los dos años (reglas de negocio §5)",
                                    "meses": comunes, str(anterior): primero["coste_mwh"],
                                    str(actual): ultimo["coste_mwh"]}}}


# =====================================================================================================================
# 9. Pregunta 6 · el presupuesto de 2026 por escenario, clase, centro y mes (R10)
# =====================================================================================================================

def amortizacion_2026(d):
    """Lo pendiente al 1 de enero de cada activo de instalación o inversión y su cuota anual en cada escenario."""
    ext, a = d["ext"], d["activos"]
    primer_anio = min(m.year for m in d["meses"])
    amortizado = ext[ext["clase_coste"] == CL_AMORT].groupby("activo")["importe"].sum()
    filas = []
    for activo, x in a[a["clase"].isin(["instalacion", "inversion"])].iterrows():
        if x["fecha_alta"] > d["fecha"]:
            continue
        if pd.isna(x["pendiente_1_1_2024"]):
            if x["fecha_alta"] < date(primer_anio, 1, 1):
                raise Parada(f"el activo {activo} no trae lo pendiente al 1 de enero de {primer_anio}")
            inicio = float(x["coste"])          # un activo dado de alta después tiene pendiente todo su coste
        else:
            inicio = float(x["pendiente_1_1_2024"])
        pendiente = inicio - float(amortizado.get(activo, 0.0))
        if pendiente < -CENTIMO:
            raise Parada(f"el activo {activo} sale con lo pendiente negativo")
        filas.append({"activo": activo, "pendiente_1_1": pendiente,
                      **{f"cuota_{e}": pendiente / (c.year - ANIO_PRESUPUESTO + 1) for e, c in CIERRE.items()}})
    return filas


def pregunta_6_sin_calcular(d):
    """La pregunta 6 antes de cerrar diciembre: el presupuesto del año siguiente se prepara al cerrar el año (reglas
    §5), porque sale del real del año entero. Sin cifras, con su motivo y sin filas."""
    motivo = (f"el presupuesto de {ANIO_PRESUPUESTO} se calcula al cerrar diciembre de {ANIO}: sale del real del año "
              f"entero y la fecha de referencia es el {d['fecha'].strftime('%d/%m/%Y')} (reglas de negocio §5)")
    return {
        "id": "P6", "pregunta": "¿Cuántos euros hay que presupuestar en 2026 por partida y mes, en cada escenario?",
        "decision": "cuánto presupuestar en 2026 por partida, mes y escenario",
        "planteamiento": "metodo/04_planteamientos.md, fila 6 y «Lo que añade cada pregunta»",
        "funcion": "otra", "funcion_adaptada": "R10 con las cifras de CN-06, sin función estándar",
        "poblacion": {"regla": "el real de 2024 y 2025, la operación, los activos y el precio de la energía de la "
                               "plantilla", "periodo": f"{ANIO_PRESUPUESTO}", "filas": 0,
                      "unidad": "escenario, clase, centro y mes", "entidades": 0},
        "cifras": [], "referencia": {"que_es": "la plantilla de 2026 que llega, por escenario, clase, centro y mes",
                                     "valor": None, "filas": 0},
        "comprobaciones": {}, "motivos_null": {}, "comprobaciones_propias": {}, "estado": "SIN CALCULAR",
        "sin_calcular": motivo, "sin_conclusion": [], "limites": [],
        "detalle": {}}, pd.DataFrame(columns=["escenario", "clase_coste", "centro_coste", "mes", "importe",
                                               "plantilla", "diferencia"])


def pregunta_6(d):
    """El presupuesto de 2026 del caso en los tres escenarios, al lado de la plantilla que llega."""
    if not fecha_cierre.anio_cerrado(d["fecha"], ANIO):
        return pregunta_6_sin_calcular(d)
    ext, pres, oper = d["ext"], d["pres"], d["oper"]
    meses_p = [pd.Period(f"{ANIO_PRESUPUESTO}-{m:02d}", "M") for m in range(1, 13)]
    horas = np.array([m.days_in_month * 24 for m in meses_p], dtype=float)
    # 9.1 Los MWh de cada mes: 1.000 MW por las horas del mes por el factor de carga real de los 24 meses, sin parada
    factor = float(oper["mwh_brutos"].sum()) / (POTENCIA_MW * float(oper["horas_disponibles"].sum()))
    factor_2 = float(np.sum(oper["mwh_brutos"].to_numpy(dtype=float))) / float(
        np.sum(POTENCIA_MW * oper["horas_disponibles"].to_numpy(dtype=float)))
    mwh = POTENCIA_MW * horas * factor
    plantilla = pres[pres["mes"].dt.year == ANIO_PRESUPUESTO]
    escenarios = sorted(set(plantilla["escenario"]))
    if set(escenarios) != set(CIERRE):
        raise Parada(f"los escenarios de la plantilla {escenarios} no son los de R10")
    # 9.2 El precio de la energía de cada mes: el del impuesto del 7 % del escenario base de la plantilla
    base_imp = plantilla[(plantilla["escenario"] == "base") & (plantilla["clase_coste"] == CL_IMPUESTO_7)]
    imp = base_imp.set_index("mes").reindex(meses_p)["importe"].to_numpy(dtype=float)
    precio = imp / TIPO_IMPUESTO_7 / (POTENCIA_MW * horas * FACTOR_PRESUPUESTADO)
    # 9.3 La operación y el mantenimiento: el real de cada mes del año anterior (y su presupuesto, para contrastar)
    real_om, pres_om = {}, {}
    for clase in CLASES_OM:
        for mes in range(1, 13):
            sel = ext["centro_coste"].notna() & (ext["clase_coste"] == clase) & (ext["mes"] == pd.Period(
                f"{ANIO}-{mes:02d}", "M"))
            real_om[(clase, mes)] = float(ext.loc[sel, "importe"].sum())
            psel = (pres["escenario"] == ESCENARIO_REAL) & (pres["clase_coste"] == clase) & (
                pres["mes"] == pd.Period(f"{ANIO}-{mes:02d}", "M"))
            pres_om[(clase, mes)] = float(pres.loc[psel, "importe"].sum())
    # 9.3b El impuesto sobre el combustible gastado: el del último mes del extracto
    comb = ext[ext["clase_coste"] == CL_IMPUESTO_COMBUSTIBLE].sort_values("fecha_contabilizacion")
    if comb.empty:
        raise Parada("el extracto no trae el impuesto sobre el combustible gastado")
    impuesto_combustible_mes = float(comb["importe"].iloc[-1])
    # 9.4 La amortización: la de la instalación y las inversiones por escenario; la de la revisión de la recarga del año
    amort = amortizacion_2026(d)
    cuota_amort = {e: sum(x[f"cuota_{e}"] for x in amort) for e in CIERRE}
    rev = activos_de_la_recarga(d, proyecto_de_recarga(d, ANIO))
    cuotas_rev = ext[(ext["clase_coste"] == CL_AMORT_REV) & ext["activo"].isin(rev)].sort_values("fecha_contabilizacion")
    if cuotas_rev.empty:
        raise Parada("la revisión de la recarga del año no tiene cuota en el extracto")
    cuota_rev = float(cuotas_rev["importe"].iloc[0])
    fin_rev = pd.Period(d["activos"].loc[rev[0], "fecha_fin_amortizacion"], "M")
    # 9.5 El centro de cada clase, el de 2025
    base_25 = pres[(pres["escenario"] == ESCENARIO_REAL) & (pres["mes"].dt.year == ANIO)]
    centro_de = {c: sorted(set(s)) for c, s in base_25.groupby("clase_coste")["centro_coste"]}
    if any(len(v) != 1 for v in centro_de.values()):
        raise Parada("una clase va a más de un centro en 2025")
    clases_p = sorted(set(plantilla["clase_coste"]))
    filas = []
    for escenario in escenarios:
        for clase in clases_p:
            if clase not in centro_de:
                raise Parada(f"la clase {clase} de la plantilla no tiene centro en {ANIO}")
            for i, mes in enumerate(range(1, 13)):
                if clase in TARIFAS:
                    importe = TARIFAS[clase] * mwh[i]
                elif clase == CL_IMPUESTO_7:
                    importe = 0.0 if escenario in SIN_IMPUESTO_7 else TIPO_IMPUESTO_7 * mwh[i] * precio[i]
                elif clase == CL_IMPUESTO_COMBUSTIBLE:
                    importe = impuesto_combustible_mes
                elif clase == CL_CSN:
                    importe = CSN_2026 / 12
                elif clase in CLASES_OM:
                    importe = real_om[(clase, mes)] * SUBIDA_OM
                elif clase == CL_AMORT:
                    importe = cuota_amort[escenario] / 12
                elif clase == CL_AMORT_REV:
                    importe = cuota_rev if meses_p[i] <= fin_rev else 0.0
                elif clase in (CL_MANT_PARADA, CL_BAJA):
                    importe = 0.0               # 2026 no tiene parada: ni mantenimiento en parada ni baja (R10)
                else:
                    raise Parada(f"la clase {clase} de la plantilla no tiene regla en R10")
                filas.append({"escenario": escenario, "clase_coste": clase, "centro_coste": centro_de[clase][0],
                              "mes": str(meses_p[i]), "importe": float(importe)})
    t = pd.DataFrame(filas)
    # 9.6 Al lado, la plantilla que llega, por escenario, clase, centro y mes
    llega = plantilla[["escenario", "clase_coste", "centro_coste", "mes", "importe"]].assign(
        mes=plantilla["mes"].astype(str)).rename(columns={"importe": "plantilla"})
    t = t.merge(llega, on=["escenario", "clase_coste", "centro_coste", "mes"], how="outer", indicator=True,
                validate="1:1")
    sin_pareja = int((t["_merge"] != "both").sum())
    t = t.drop(columns="_merge")
    t["diferencia"] = t["importe"] - t["plantilla"]
    # 9.7 Las comprobaciones de los planteamientos: reparto por horas, O y M sobre el real y la misma fórmula siempre
    variables = t[t["clase_coste"].isin(list(TARIFAS))]
    por_hora = variables.assign(h=[pd.Period(m, "M").days_in_month * 24 for m in variables["mes"]])
    ratio = por_hora["importe"] / por_hora["h"]
    amplitud = ratio.groupby([por_hora["escenario"], por_hora["clase_coste"]]).agg(lambda s: s.max() - s.min())
    reparto = bool((amplitud < 1e-6).all())
    om = t[t["clase_coste"].isin(CLASES_OM)]
    om_ok = all(abs(x["importe"] - real_om[(x["clase_coste"], pd.Period(x["mes"], "M").month)] * SUBIDA_OM) < 1e-6
                for x in om.to_dict("records"))
    ancha = t.pivot_table(index=["clase_coste", "mes"], columns="escenario", values="importe", aggfunc="sum")
    cambian = ancha[(ancha.max(axis=1) - ancha.min(axis=1)) > 1e-9].reset_index()
    permitidas = {CL_AMORT, CL_IMPUESTO_7}
    misma_formula = bool(set(cambian["clase_coste"]) <= permitidas) and all(
        abs(ancha.loc[(CL_IMPUESTO_7, m), e] - ancha.loc[(CL_IMPUESTO_7, m), "base"]) < 1e-9
        for m in ancha.loc[CL_IMPUESTO_7].index for e in escenarios if e not in SIN_IMPUESTO_7)
    # 9.8 Totales por escenario y su segunda vía: la fórmula del año en lugar de mes a mes
    cifras = [cifra("factor_carga", factor, factor_2, "tanto por uno", len(oper), "pandas · numpy", 1e-12),
              cifra("mwh_2026", float(mwh.sum()), POTENCIA_MW * factor * float(horas.sum()), "MWh", 12,
                    "suma de los meses · factor por las horas del año", 1e-6)]
    mwh_plantilla = float(plantilla[(plantilla["escenario"] == "base") & (plantilla["clase_coste"] == "CL04")][
                              "importe"].sum()) / TARIFAS["CL04"]
    cifras.append(cifra("mwh_plantilla", mwh_plantilla, POTENCIA_MW * FACTOR_PRESUPUESTADO * float(horas.sum()), "MWh",
                        12, "combustible de la plantilla entre su tarifa · 1.000 MW por horas por 0,90", 1e-6))
    om_anual = SUBIDA_OM * sum(real_om.values())
    impuesto_anual = TIPO_IMPUESTO_7 * float(np.dot(mwh, precio))
    rev_anual = cuota_rev * sum(1 for m in meses_p if m <= fin_rev)
    comun = sum(TARIFAS.values()) * float(mwh.sum()) + om_anual + CSN_2026 + 12 * impuesto_combustible_mes + rev_anual
    totales = {}
    for e in escenarios:
        suyo = t[t["escenario"] == e]
        total, llega_e = float(suyo["importe"].sum()), float(suyo["plantilla"].sum())
        segunda = comun + cuota_amort[e] + (0.0 if e in SIN_IMPUESTO_7 else impuesto_anual)
        llega_2 = float(sum(v for v, x in zip(plantilla["importe"], plantilla["escenario"]) if x == e))
        totales[e] = {"caso": total, "plantilla": llega_e, "diferencia": total - llega_e}
        cifras += [cifra(f"total_{e}", total, segunda, "EUR", int(len(suyo)), "suma de las filas mes a mes · fórmula "
                                                                                "del año"),
                   cifra(f"plantilla_{e}", llega_e, llega_2, "EUR", int(len(suyo)),
                         "suma de la plantilla cruzada · suma con un bucle de la plantilla"),
                   cifra(f"diferencia_{e}", total - llega_e, segunda - llega_2, "EUR", int(len(suyo)),
                         "caso menos plantilla · con las segundas vías")]
    cl08 = t[(t["escenario"] == "base") & (t["clase_coste"] == "CL08")]
    cifras += [cifra("mantenimiento_ordinario_base", float(cl08["importe"].sum()),
                     SUBIDA_OM * sum(v for (c, _), v in real_om.items() if c == "CL08"), "EUR", 12,
                     "suma de las filas · real del año anterior por 1,02"),
               cifra("mantenimiento_ordinario_plantilla", float(cl08["plantilla"].sum()), float(
                   plantilla.loc[(plantilla["escenario"] == "base") & (plantilla["clase_coste"] == "CL08"),
                                 "importe"].to_numpy().sum()), "EUR", 12, "filas cruzadas · plantilla con numpy")]
    por_clase = t.groupby(["escenario", "clase_coste", "centro_coste"], as_index=False)[
        ["importe", "plantilla", "diferencia"]].sum()
    por_clase = por_clase.assign(nombre=por_clase["clase_coste"].map(d["clases"]["nombre"])).to_dict("records")
    comprobaciones, motivos = comprobaciones_metodo(
        unidad=not t.duplicated(["escenario", "clase_coste", "centro_coste", "mes"]).any(), referencia=sin_pareja == 0,
        cobertura=sin_pareja == 0 and bool(t["importe"].notna().all()),
        periodos=all(m.year == ANIO_PRESUPUESTO for m in meses_p))
    return {
        "id": "P6", "pregunta": "¿Cuántos euros hay que presupuestar en 2026 por partida y mes, en cada escenario?",
        "decision": "cuánto presupuestar en 2026 por partida, mes y escenario",
        "planteamiento": "metodo/04_planteamientos.md, fila 6 y «Lo que añade cada pregunta»",
        "funcion": "otra", "funcion_adaptada": "R10 con las cifras de CN-06, sin función estándar",
        "poblacion": {"regla": "el real de 2024 y 2025, la operación, los activos y el precio de la energía de la "
                               "plantilla", "periodo": f"{ANIO_PRESUPUESTO}", "filas": int(len(t)),
                      "unidad": "escenario, clase, centro y mes", "entidades": int(len(t))},
        "cifras": cifras,
        "referencia": {"que_es": "la plantilla de 2026 que llega, por escenario, clase, centro y mes",
                       "valor": totales["base"]["plantilla"], "filas": int(len(llega))},
        "comprobaciones": comprobaciones, "motivos_null": motivos,
        "comprobaciones_propias": {"reparto_por_horas_del_mes": reparto, "om_sobre_el_real_de_2025": om_ok,
                                   "solo_cambian_las_entradas_del_escenario": misma_formula,
                                   "cruza_con_la_plantilla_fila_a_fila": sin_pareja == 0},
        "sin_conclusion": [],
        "limites": ["el precio de la energía de 2026 es el de la plantilla, porque no hay otra previsión (R10); si la "
                    "empresa da otra, cambia el impuesto del 7 %",
                    "el impuesto del 7 % es el que fijaba la ley a 31/12/2025, la fecha del caso; el Real Decreto-ley "
                    "18/2026, de 29 de junio, lo cambió después y no se usa",
                    "la tabla de favorable y desfavorable de las reglas (§6) no tiene fila para un presupuesto frente a "
                    "otro: la diferencia con la plantilla se dice por encima o por debajo"],
        "detalle": {"totales": totales, "precio_energia": [float(x) for x in precio],
                    "mwh_por_mes": [float(x) for x in mwh], "amortizacion_por_activo": amort,
                    "cuota_revision": cuota_rev, "por_clase": por_clase,
                    "contraste_om_sobre_presupuesto": SUBIDA_OM * sum(pres_om.values())}}, t


# =====================================================================================================================
# 10. La cifra que mide valor (R5)
# =====================================================================================================================

def tipos_sin_signo(t, recarga, nivel=NIVEL_SIN_SIGNO):
    """Cada tipo de desviación sin signo en el nivel dado; la recarga, por proyecto en sus dos partes (R6)."""
    def sin_signo(columna, mascara):
        return float(t[mascara].groupby(list(nivel))[columna].sum().abs().sum())

    variable, fuera = t["variable"], t["con_la_recarga"]
    return {"volumen": sin_signo("volumen_resto", variable),
            "volumen_dias_de_mas": sin_signo("volumen_dias_de_mas", variable),
            "precio_depende": sin_signo("precio", t["clase_coste"].isin(PRECIO_DEPENDE)),
            "precio_no_depende": sin_signo("precio", t["clase_coste"].isin(PRECIO_NO_DEPENDE)),
            "fijos_depende": sin_signo("gasto_fijos", ~variable & ~fuera & ~t["clase_coste"].isin(FIJOS_NO_DEPENDEN)),
            "fijos_no_depende": sin_signo("gasto_fijos", ~variable & t["clase_coste"].isin(FIJOS_NO_DEPENDEN)),
            "recarga_eficiencia": abs(recarga["eficiencia"]), "recarga_coste_por_dia": abs(recarga["coste_por_dia"]),
            # Con su signo, para sumar en neto los dos efectos de los días de más (R5, reglas 1.11)
            "recarga_eficiencia_con_signo": float(recarga["eficiencia"]),
            "volumen_dias_de_mas_con_signo": float(t.loc[variable, "volumen_dias_de_mas"].sum())}


def porcentaje_gestion(tipos):
    """De cada 100 € de desviación, los que dependen de la gestión (R5).

    La eficiencia de la recarga y el volumen de sus días de más tienen la misma causa, los días de parada de más: se
    suman con su signo y la suma entra sin signo, para no contar dos veces el mismo hecho (reglas 1.11)."""
    dias_neto = abs(tipos["recarga_eficiencia_con_signo"] + tipos["volumen_dias_de_mas_con_signo"])
    depende = tipos["precio_depende"] + tipos["fijos_depende"] + dias_neto + tipos["recarga_coste_por_dia"]
    total = depende + tipos["volumen"] + tipos["precio_no_depende"] + tipos["fijos_no_depende"]
    return 100 * depende / total, depende, total


def cifra_que_mide_valor(d, t, recarga, meses_validos):
    """La cifra que mide valor con el signo quitado por clase, centro y mes; al lado, su contraste por año."""
    tipos = tipos_sin_signo(t, recarga)
    pct, depende, total = porcentaje_gestion(tipos)
    por_anio = tipos_sin_signo(t, recarga, nivel=("clase_coste", "centro_coste"))
    pct_anio, _, _ = porcentaje_gestion(por_anio)
    # Segunda vía con numpy: cada fila es ya una clase, un centro y un mes; el valor absoluto, fila a fila
    n = tabla_con_numpy(d, meses_validos)
    meses_rev = {str(m) for m in meses_de_la_revision_de_la_recarga(d)}
    fuera = (n["clase"] == CL_MANT_PARADA) | ((n["clase"] == CL_AMORT_REV) & np.isin(n["mes"], list(meses_rev)))
    v = n["variable"]
    # Los días de más de la segunda vía salen de los días de parada de la operación frente a la parada presupuestada
    de_mas_op = {str(m): max(0, int(x) - dias_presupuestados_parados(m))
                 for m, x in zip(d["oper"]["mes"], d["oper"]["dias_parada"])}
    mwh_pres_n = np.array([mwh_presupuestados(pd.Period(m, "M")) for m in n["mes"]])
    por_mwh_n = np.array([TARIFAS.get(c, 0.0) for c in n["clase"]])
    por_mwh_n = np.where(n["clase"] == CL_IMPUESTO_7, n["presupuesto"] / np.where(mwh_pres_n > 0, mwh_pres_n, 1.0),
                         por_mwh_n)
    parte_n = np.where(v, -por_mwh_n * np.array([de_mas_op.get(m, 0) for m in n["mes"]]) * 24 * POTENCIA_MW
                       * FACTOR_PRESUPUESTADO, 0.0)
    dias_de_mas = float(np.abs(parte_n).sum())
    vol = float(np.abs(np.where(v, n["flexible"] - n["presupuesto"] - parte_n, 0.0)).sum())
    dep = float(np.abs(np.where(np.isin(n["clase"], list(PRECIO_DEPENDE)), n["real"] - n["flexible"], 0.0)).sum())
    dep += float(np.abs(np.where(~v & ~fuera & ~np.isin(n["clase"], list(FIJOS_NO_DEPENDEN)),
                                 n["real"] - n["presupuesto"], 0.0)).sum())
    # Los días de más en neto (reglas 1.11): la eficiencia con su signo más el volumen de esos días con el suyo
    dep += abs(recarga["eficiencia"] + float(parte_n.sum())) + abs(recarga["coste_por_dia"])
    nodep = float(np.abs(np.where(np.isin(n["clase"], list(PRECIO_NO_DEPENDE)), n["real"] - n["flexible"], 0.0)).sum())
    nodep += float(np.abs(np.where(np.isin(n["clase"], list(FIJOS_NO_DEPENDEN)), n["real"] - n["presupuesto"],
                                   0.0)).sum())
    pct_2 = 100 * dep / (dep + nodep + vol)
    # El rango (R5, reglas 1.9): la misma cifra sin los fijos que dependen y no pasan el umbral de R1, quitados de lo
    # que depende y del total. En pandas, por nivel; en numpy, fila a fila con el umbral rehecho
    fijos_dep = ~t["variable"] & ~t["con_la_recarga"] & ~t["clase_coste"].isin(FIJOS_NO_DEPENDEN)
    bajo_umbral = float(t[fijos_dep & ~t["pasa_umbral"]].groupby(list(NIVEL_SIN_SIGNO))["gasto_fijos"].sum().abs()
                        .sum())
    rango = 100 * (depende - bajo_umbral) / (total - bajo_umbral)
    desv_n = n["real"] - n["flexible"]
    pasa_n = (np.abs(desv_n) > UMBRAL_PCT * np.abs(n["flexible"])) & (np.abs(desv_n) > UMBRAL_EUR)
    bajo_n = float(np.abs(np.where(~v & ~fuera & ~np.isin(n["clase"], list(FIJOS_NO_DEPENDEN)) & ~pasa_n,
                                   n["real"] - n["presupuesto"], 0.0)).sum())
    rango_2 = 100 * (dep - bajo_n) / (dep + nodep + vol - bajo_n)
    # La recarga no se cuenta dos veces (R6): los fijos que dependen, los que no y los que van con la recarga suman
    # todos los fijos, sin signo, una sola vez. Si la recarga entrara también en los que dependen, sobraría
    sin_var = ~t["variable"]
    todos_los_fijos = float(t.loc[sin_var, "gasto_fijos"].abs().sum())
    fijos_de_la_recarga = float(t.loc[sin_var & t["con_la_recarga"], "gasto_fijos"].abs().sum())
    una_sola_vez = abs(tipos["fijos_depende"] + tipos["fijos_no_depende"] + fijos_de_la_recarga
                       - todos_los_fijos) < CENTIMO
    filas = int(len(t))
    comprobaciones, motivos = comprobaciones_metodo(
        unidad=not t.duplicated(["clase_coste", "centro_coste", "mes"]).any(), referencia=pct_anio is not None,
        cobertura=bool(t["clase_coste"].isin(set(PRECIO_DEPENDE | PRECIO_NO_DEPENDE)).sum() == t["variable"].sum()),
        periodos=bool(t["mes"].isin(meses_validos).all()))
    return {
        "id": "VALOR", "pregunta": "De cada 100 € de desviación de 2025, ¿cuántos dependen de la gestión de la central?",
        "decision": "pedir explicaciones solo por lo que la central puede cambiar",
        "planteamiento": "metodo/04_planteamientos.md, «La cifra que mide valor»; ficha, apartado 6; R5",
        "funcion": "otra", "funcion_adaptada": "R5: suma de valores absolutos por tipo (absoluto frente a relativo)",
        "poblacion": {"regla": "las combinaciones de clase, centro y mes cerrado de 2025; la recarga por proyecto",
                      "periodo": f"{ANIO}", "filas": filas, "unidad": "clase, centro y mes", "entidades": filas},
        "cifras": [cifra("pct_gestion", pct, pct_2, "porcentaje", filas, "pandas por nivel · numpy fila a fila",
                         EXACTO),
                   cifra("depende", depende, dep, "EUR", filas, "pandas por nivel · numpy fila a fila"),
                   cifra("total_sin_signo", total, dep + nodep + vol, "EUR", filas,
                         "pandas por nivel · numpy fila a fila"),
                   cifra("volumen", tipos["volumen"], vol, "EUR", filas, "pandas por nivel · numpy fila a fila"),
                   cifra("volumen_dias_de_mas", tipos["volumen_dias_de_mas"], dias_de_mas, "EUR", filas,
                         "días de más de la parada fechada · días de parada de la operación frente a la presupuestada"),
                   cifra("pct_gestion_rango", rango, rango_2, "porcentaje", filas,
                         "pandas por nivel con el umbral de la tabla · numpy fila a fila con el umbral rehecho", EXACTO)],
        "referencia": {"que_es": "la misma cifra con el signo quitado por año, que deja a un mes favorable tapar uno "
                                 "desfavorable (caso en rojo del planteamiento)", "valor": pct_anio, "filas": filas},
        "comprobaciones": comprobaciones, "motivos_null": motivos,
        "comprobaciones_propias": {"la_recarga_no_se_cuenta_dos_veces": bool(una_sola_vez)},
        "sin_conclusion": [],
        "limites": ["puede subir sin que nada mejore: si la central produce lo presupuestado, toda la desviación pasa "
                    "a ser de gestión; por eso va con la desviación de volumen al lado (ficha, apartado 6)"],
        "detalle": {"por_tipo": tipos, "no_depende_sin_volumen": tipos["precio_no_depende"] + tipos["fijos_no_depende"],
                    "fijos_bajo_el_umbral": bajo_umbral,
                    "por_anio": {"por_tipo": por_anio, "pct_gestion": pct_anio},
                    "excluidas_de_los_fijos": "el mantenimiento en parada y la amortización de la revisión de la "
                                              "recarga del año: van con la recarga (R6)",
                    "meses_de_la_revision_con_la_recarga": sorted(meses_rev)}}


# =====================================================================================================================
# 11. El cálculo entero y sus validaciones
# =====================================================================================================================

def validaciones_del_calculo(preguntas):
    """Las validaciones 1 a 6 del método, calculadas sobre lo que se calculó."""
    cifras = [c for p in preguntas for c in p["cifras"]]
    return {
        "planteamiento_completo": all(p["decision"] and p["planteamiento"] and p["poblacion"]["regla"]
                                      and p["cifras"] and p["referencia"]["que_es"] for p in preguntas),
        "cifras_con_poblacion": all(p["poblacion"]["periodo"] and p["poblacion"]["filas"] > 0 for p in preguntas)
        and all(c["filas"] is not None for c in cifras),
        "segunda_via": all(c["segunda_via"] is not None and c["coinciden"] for c in cifras),
        "minimo_respetado": None,
        "con_referencia": all(p["referencia"]["valor"] is not None for p in preguntas),
        "comprobaciones_calculadas": all(
            (v is None and k in p["motivos_null"]) or isinstance(v, (bool, np.bool_))
            for p in preguntas for k, v in p["comprobaciones"].items())}


def calcular(tablas, sumas_sap, fecha):
    """Las seis preguntas y la cifra que mide valor a la fecha de cierre, sin escribir nada. Devuelve el diccionario del
    JSON."""
    d = preparar(tablas, fecha)
    p1 = pregunta_1(d, sumas_sap)
    # Solo los meses que pasan el cierre entran en la comparación con el presupuesto (R8)
    meses_validos = [pd.Period(m["mes"], "M") for m in p1["detalle"]["meses"] if m["cerrado"]]
    p2 = pregunta_2(d, p1)
    p3, t = pregunta_3(d, meses_validos)
    p4, recarga = pregunta_4(d)
    p5 = pregunta_5(d)
    p6, presupuesto = pregunta_6(d)
    valor = cifra_que_mide_valor(d, t, recarga, meses_validos)
    preguntas = [p1, p2, p3, p4, p5, p6, valor]
    fuera = [str(m) for m in d["meses"] if m not in meses_validos and m.year == ANIO]
    if fuera:
        p3["sin_conclusion"] += [{"grupo": m, "casos": 0} for m in fuera]
        p3["limites"].append(f"meses de {ANIO} sin cerrar fuera de la comparación (R8): {', '.join(fuera)}")
    # Ninguna pregunta queda para la persona: R9 (reglas 1.7) cierra el servicio de una revisión en el mes de su baja.
    # La lectura hasta el fin de amortización del maestro sigue en el detalle de la pregunta 2, solo como dato
    pendientes = []
    for p in preguntas:
        p.setdefault("estado", "OK")
    # Las validaciones miran lo calculado: una pregunta que espera al cierre del año no tiene cifras que validar
    calculadas = [p for p in preguntas if not p.get("sin_calcular")]
    return {"preguntas": preguntas, "pendientes": pendientes, "validaciones_calculo": validaciones_del_calculo(
        calculadas), "presupuesto_2026": {"que_es": "el presupuesto de 2026 del caso, con la plantilla al lado; lo lee "
                                                   "el script 07", "filas": presupuesto.to_dict("records")}}


# =====================================================================================================================
# 12. El informe para la persona, generado solo desde el JSON
# =====================================================================================================================

def eur(x, decimales=2):
    """Euros a la española, redondeados la mitad hacia arriba."""
    return "sin dato" if x is None else g.numero(x, decimales, " €")


def num(x, decimales=0, unidad=""):
    """Número a la española."""
    return "sin dato" if x is None else g.numero(x, decimales, unidad)


def valor(d, pid, nombre):
    """Una cifra del JSON por pregunta y nombre."""
    p = next(x for x in d["preguntas"] if x["id"] == pid)
    return next(c["valor"] for c in p["cifras"] if c["nombre"] == nombre)



def si_no(v):
    """Sí, no o sin calcular."""
    return "sin calcular" if v is None else ("sí" if v else "no")


def aviso_repartos_iguales(enresa, resto, producir, gastar):
    """El aviso de la pregunta 5 cuando la subida partida por partidas (Enresa y el resto) y partida por causa (producir
    y gastar) dan las mismas cifras con dos decimales; vacío si no. Con tres decimales se ve que son cuentas distintas. Como resto y gastar son la subida menos las otras dos, basta con comparar Enresa y producir."""
    if num(enresa, 2) != num(producir, 2):
        return ""
    return (f"Las dos formas de partir la subida dan cifras casi iguales por casualidad: Enresa no es lo de producir "
            f"menos ({num(enresa, 3, ' €')} frente a {num(producir, 3, ' €')}).")


def informe_md(d):
    """El informe en Markdown, con los apartados de la plantilla del método, desde el JSON."""
    nombres_mes = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
                   "noviembre", "diciembre"]

    def mes_texto(m):
        return f"{nombres_mes[int(m[5:7]) - 1]} de {m[:4]}"

    r = d["resultado"]
    fd = d["fecha_datos"]
    lineas = ["# Indicadores · Central Nuclear Meridiana", "",
              (f"Datos al {fd[8:]}/{fd[5:7]}/{fd[:4]}." if fd else "Sin fecha de cierre.")
              + f" Generado por `{d['script']}` el {d['fecha_ejecucion']}. Estado: {r['estado']}.", "", r["resumen"],
              ""]
    if not d.get("preguntas"):
        return "\n".join(lineas + ["El script no llegó a calcular las preguntas.", ""])
    p = {x["id"]: x for x in d["preguntas"]}

    lineas += ["## Las preguntas y su planteamiento", "",
               "Cada pregunta se calcula con una regla aprobada, sobre las filas que fija su planteamiento. Cada "
               "cifra se rehace por una segunda vía que tiene que coincidir.", "",
               "| Pregunta | Qué decide | Filas | Se compara con |", "|---|---|---|---|"]
    for x in d["preguntas"]:
        lineas.append(f"| {x['pregunta']} | {x['decision']} | {x['poblacion']['regla']} | "
                      f"{x['referencia']['que_es']} |")

    # Pregunta 1
    p1 = p["P1"]
    lineas += ["", "## Pregunta 1 · El cierre de cada mes", "",
               f"{valor(d, 'P1', 'meses_cerrados')} de los {valor(d, 'P1', 'meses')} meses pasan las seis "
               f"comprobaciones del cierre y quedan cerrados. Los {num(valor(d, 'P1', 'apuntes_extracto'))} apuntes de "
               f"los extractos suman {eur(valor(d, 'P1', 'total_extracto'))}, lo mismo que los ficheros de SAP.", "",
               "| Comprobación del cierre | Meses que pasan | Meses que fallan | Meses en que no aplica |",
               "|---|---:|---:|---:|"]
    textos = {"c1_extracto_cuadra_con_sap": "el extracto cuadra con su fichero de SAP",
              "c2_devengos_del_mes": "están los devengos del mes",
              "c3_gasto_con_objeto": "ningún apunte de gasto va sin objeto",
              "c4_recargas_liquidadas": "las recargas terminadas están liquidadas",
              "c5_baja_de_la_revision_anterior": "la revisión anterior se da de baja en su recarga",
              "c6_inversiones_activadas": "las inversiones terminadas están activadas"}
    for k, texto in textos.items():
        c = p1["detalle"]["por_comprobacion"][k]
        lineas.append(f"| {texto} | {c['pasan']} | {c['fallan']} | {c['no_aplica']} |")
    no_cerrados = [m for m in p1["detalle"]["meses"] if not m["cerrado"]]
    if no_cerrados:
        lineas += ["", "Meses sin cerrar: " + "; ".join(mes_texto(m["mes"]) for m in no_cerrados) + "."]

    # Pregunta 2
    p2 = p["P2"]
    lineas += ["", "## Pregunta 2 · Proyectos liquidados y amortización", "",
               f"Ningún elemento de proyecto queda con saldo a fin de mes: "
               f"{valor(d, 'P2', 'elementos_mes_con_saldo')} de {valor(d, 'P2', 'elementos_mes')} combinaciones de "
               f"elemento y mes. La amortización del extracto coincide con la contable de la tabla fiscal en "
               f"{valor(d, 'P2', 'pares_activo_anio') - valor(d, 'P2', 'pares_contable_distinta')} de los "
               f"{valor(d, 'P2', 'pares_activo_anio')} pares de activo y año.", "",
               f"Con el máximo fiscal prorrateado por los meses en servicio (R9), el ajuste fiscal sube "
               f"{eur(valor(d, 'P2', 'subida_ajuste_prorrateo'))} sobre el de la tabla fiscal que llega, que es de "
               f"{eur(valor(d, 'P2', 'ajuste_tabla'))}. Es un hallazgo: la tabla no se toca. La subida está toda en "
               "las revisiones, porque la tabla les aplica el 3 % del año entero:", "",
               "| Revisión | Año | Meses en servicio | Fiscal de la tabla | Fiscal con prorrateo | Subida del ajuste |",
               "|---|---:|---:|---:|---:|---:|"]
    for x in p2["detalle"]["subida_por_revision_y_anio"]:
        lineas.append(f"| {x['activo']} | {x['anio']} | {x['meses_en_servicio']} | {eur(x['fiscal_tabla'])} | "
                      f"{eur(x['fiscal_prorrateo'])} | {eur(x['subida'])} |")
    otra = p2["detalle"]["lectura_hasta_el_fin_de_amortizacion"]
    lineas += ["", f"Cada revisión cuenta sus meses en servicio hasta el de su baja, que las reglas fechan el mes de la "
                   f"recarga siguiente (R9). Contados hasta el mes de fin de amortización del maestro de activos, la "
                   f"subida sería de {eur(otra['subida_ajuste_prorrateo'])}; esa lectura no es la de la regla y se da "
                   "solo como dato."]
    lineas += ["", "La cifra vale mientras sigan sin resolver tres puntos abiertos de las reglas (apartado 13): si el "
                   "3 % de la tabla vale para las revisiones, si cabe otro método del artículo 12.1 de la ley y cómo "
                   "se deduce lo que queda de una revisión al darla de baja. Si cambia uno, cambia la cifra."]
    lineas += ["", f"Proyectos liquidados y activados en todos los meses: "
                   f"{si_no(p2['comprobaciones_propias']['proyectos_liquidados_y_activados'])}. Revisión anterior "
                   f"dada de baja el mes de su recarga: "
                   f"{si_no(p2['comprobaciones_propias']['revision_anterior_de_baja_en_su_recarga'])}."]

    # Pregunta 3
    p3 = p["P3"]
    por_resp = p3["detalle"]["al_centro_por_responsable"]
    lineas += ["", "## Pregunta 3 · Las desviaciones de 2025 que se explican", "",
               f"{valor(d, 'P3', 'pasan_umbral')} de las {valor(d, 'P3', 'combinaciones')} combinaciones de clase, "
               f"centro y mes de 2025 pasan el umbral frente al presupuesto flexible. Al centro se le piden "
               f"{valor(d, 'P3', 'al_centro')}: "
               + "; ".join(f"{v} al {k.lower()}" for k, v in sorted(por_resp.items(), key=lambda kv: -kv[1]))
               + f". Las otras {valor(d, 'P3', 'con_la_recarga')} se explican en el proyecto de la recarga (R6).", "",
               "| Clase | Centro | Mes | Real | Flexible | Desviación | | A quién se pide |",
               "|---|---|---|---:|---:|---:|---|---|"]
    for x in p3["detalle"]["pasan"]:
        lineas.append(f"| {x['nombre']} | {x['centro_coste']} | {mes_texto(x['mes'])} | {eur(x['real'])} | "
                      f"{eur(x['flexible'])} | {eur(x['desviacion_flexible'])} | {x['palabra'][0].upper()} | "
                      f"{x['a_quien']} |")
    imp = valor(d, "P3", "precio_impuesto_7")
    vol = valor(d, "P3", "volumen")
    lineas += ["", "F es favorable y D, desfavorable, por su efecto en el gasto de la central.", "",
               f"La desviación de precio del impuesto del 7 % es de {eur(imp)}, {palabra(imp)}: sigue al precio de "
               f"mercado de la energía. La de Enresa y la ecotasa suma {eur(valor(d, 'P3', 'precio_enresa_ecotasa'))} "
               f"entre las dos; la del combustible, {eur(valor(d, 'P3', 'precio_combustible'))}. Su desviación es "
               "toda de volumen.", "",
               f"La desviación de volumen de las cuatro partidas variables suma {eur(vol)}, {palabra(vol)} para el "
               f"gasto. Viene de producir {num(p3['detalle']['mwh']['real'], 0, ' MWh')} frente a "
               f"{num(p3['detalle']['mwh']['presupuestado'], 0, ' MWh')} presupuestados, que en producción es "
               f"{p3['detalle']['mwh']['palabra']}. No se imputa a nadie, salvo la parte de los días de parada de "
               "más de la recarga, que va a su proyecto (R11)."]

    # Pregunta 4
    p4 = p["P4"]
    if p4.get("sin_calcular"):
        lineas += ["", f"## Pregunta 4 · La recarga de {d['fecha_datos'][:4]}", "", f"Sin cifras: {p4['sin_calcular']}."]
    else:
        dt = p4["detalle"]
        precio_txt = "; ".join(f"{mes_texto(m)}, {num(v, 2, ' €/MWh')}" for m, v in dt["precio_de_los_dias_de_mas"].items())
        lineas += ["", f"## Pregunta 4 · La desviación de la recarga de {d['fecha_datos'][:4]}", "",
                   f"La recarga de {d['fecha_datos'][:4]} costó {eur(valor(d, 'P4', 'coste_real_proyecto'))} frente a los "
                   f"{eur(valor(d, 'P4', 'presupuesto_proyecto'))} de su proyecto: se desvió "
                   f"{eur(valor(d, 'P4', 'desviacion_recarga'))}, {dt['palabras']['desviacion']}.", "",
                   f"- **Días de más:** {num(valor(d, 'P4', 'dias_reales'))} días de parada frente a "
                   f"{num(valor(d, 'P4', 'dias_presupuestados'))} presupuestados. Los {dt['dias_de_mas']} días de más "
                   f"cuestan {eur(valor(d, 'P4', 'eficiencia'))} al coste por día presupuestado "
                   f"({dt['palabras']['eficiencia']}).",
                   f"- **Coste por día:** pasó de {eur(valor(d, 'P4', 'coste_dia_presupuestado'))} a "
                   f"{eur(valor(d, 'P4', 'coste_dia_real'))}. Por los días reales son "
                   f"{eur(valor(d, 'P4', 'coste_por_dia'))} ({dt['palabras']['coste_por_dia']}).", "",
                   f"Aparte, sin sumarla a la desviación porque no es un gasto de la central: los días de más dejaron de "
                   f"producir {num(valor(d, 'P4', 'energia_no_producida_mwh'), 0, ' MWh')}. Valen "
                   f"{eur(valor(d, 'P4', 'valor_energia_no_producida'))} al precio medio real del mes en que cayeron "
                   f"({precio_txt})."]
        ra = dt["recarga_anterior"]
        lineas += ["", f"Como referencia, la recarga de {int(d['fecha_datos'][:4]) - 1} costó {eur(ra['coste'])} frente a "
                       f"{eur(ra['presupuesto'])} de su proyecto, en {ra['dias']} días ({eur(ra['coste_por_dia'])} por "
                       f"día)."]

    # Pregunta 5
    p5 = p["P5"]
    # Los dos años que compara la subida: el anterior al de cierre y el de cierre
    a0, a1 = sorted(k for k in p5["detalle"]["comparacion"] if k.isdigit())
    pa = p5["detalle"]["por_anio"]
    tarifa = p5["detalle"]["tarifa_enresa_en_su_anio"]
    nombres_comp = {"combustible": "Combustible", "tributos": "Tributos",
                    "operacion_mantenimiento": "Operación y mantenimiento", "amortizacion": "Amortización"}
    comp = p5["detalle"]["comparacion"]
    if len(comp["meses"]) == 12:
        apertura = (f"El MWh costó {num(valor(d, 'P5', f'coste_mwh_{a0}'), 2, ' €')} en {a0} y "
                    f"{num(valor(d, 'P5', f'coste_mwh_{a1}'), 2, ' €')} en {a1}, con el gasto y los MWh de todo el "
                    "año. ")
    else:
        # A mitad de año, la subida compara los mismos meses de los dos años (reglas de negocio §5)
        hasta = nombres_mes[comp["meses"][-1] - 1]
        apertura = (f"El MWh costó {num(valor(d, 'P5', f'coste_mwh_{a0}'), 2, ' €')} en todo {a0} y "
                    f"{num(valor(d, 'P5', f'coste_mwh_{a1}'), 2, ' €')} de enero a {hasta} de {a1}. Para comparar se "
                    f"toman los mismos meses de los dos años, de enero a {hasta}: el MWh pasa de "
                    f"{num(comp[a0], 2, ' €')} a {num(comp[a1], 2, ' €')}. ")
    lineas += ["", "## Pregunta 5 · El coste del MWh", "",
               apertura + f"De la subida de {num(valor(d, 'P5', 'subida_coste_mwh'), 2, ' €/MWh')}, "
               f"{num(valor(d, 'P5', 'subida_parte_enresa'), 2, ' €')} vienen de Enresa. El resto, "
               f"{num(valor(d, 'P5', 'subida_parte_resto'), 2, ' €')}, viene de las demás partidas.", "",
               (f"La misma subida, partida por su causa en el orden de R4: "
               f"{num(valor(d, 'P5', 'subida_por_gastar'), 2, ' €')} vienen de gastar más y "
               f"{num(valor(d, 'P5', 'subida_por_producir'), 2, ' €')} de producir menos. Producir menos sube el "
               f"coste por MWh aunque el gasto no cambie. La parte de producir se mide con el gasto de {a0}; la de "
               f"gastar, con los MWh de {a1} (reglas, apartado 6). "
               # Si los dos repartos redondean igual, se avisa con tres decimales para no tomarlos por la misma cuenta
               + aviso_repartos_iguales(valor(d, "P5", "subida_parte_enresa"), valor(d, "P5", "subida_parte_resto"),
                                        valor(d, "P5", "subida_por_producir"), valor(d, "P5", "subida_por_gastar"))
               ).rstrip(),
               "",
               f"| Componente | {a0} (€/MWh) | {a1} (€/MWh) |", "|---|---:|---:|"]
    for c in ("combustible", "tributos", "operacion_mantenimiento", "amortizacion"):
        if c in pa[a0]["componentes"]:
            lineas.append(f"| {nombres_comp.get(c, c)} | {num(pa[a0]['componentes'][c], 2)} | "
                          f"{num(pa[a1]['componentes'][c], 2)} |")
    lineas += [f"| Total | {num(pa[a0]['coste_mwh'], 2)} | {num(pa[a1]['coste_mwh'], 2)} |",
               f"| De los tributos, Enresa | {num(pa[a0]['enresa_mwh'], 2)} | {num(pa[a1]['enresa_mwh'], 2)} |", "",
               f"La prestación a Enresa costó {num(tarifa['antes'], 2, ' €/MWh')} hasta junio de {tarifa['desde'][:4]} "
               f"y {num(tarifa['despues'], 2, ' €/MWh')} desde julio, por el cambio de tarifa del 01/07/2024.", "",
               "Cada mes, con sus días de parada:", "", "| Mes | Días de parada | Coste por MWh |", "|---|---:|---:|"]
    for x in p5["detalle"]["meses"]:
        coste = "sin MWh" if x["coste_mwh"] is None else num(x["coste_mwh"], 2, " €")
        lineas.append(f"| {mes_texto(x['mes'])} | {x['dias_parada']} | {coste} |")
    lineas += ["", "Septiembre y octubre de 2025 producen poco por la recarga, así que su coste por MWh sale alto. No se "
                   "comparan con un mes sin parada. Marzo de 2024 estuvo entero en parada: no tiene coste por MWh y su "
                   "gasto entra en el del año."]

    # Pregunta 6: antes de cerrar diciembre, solo su motivo; el apartado se escribe con el año cerrado
    p6 = p["P6"]
    if p6.get("sin_calcular"):
        motivo = p6["sin_calcular"]
        lineas += ["", "## Pregunta 6 · El presupuesto de 2026", "", f"No se calcula todavía. {motivo[0].upper()}{motivo[1:]}."]
    else:
        lineas += apartado_pregunta_6(d, p6)
    lineas += apartado_valor(d, p, mes_texto)
    lineas += apartados_finales(d)
    return "\n".join(lineas) + "\n"


def apartado_pregunta_6(d, p6):
    """El apartado de la pregunta 6 con el año cerrado: el presupuesto de 2026 frente a la plantilla."""
    lineas = []
    tot = p6["detalle"]["totales"]
    dif_mwh = 100 * (valor(d, "P6", "mwh_2026") / valor(d, "P6", "mwh_plantilla") - 1)
    lineas += ["", "## Pregunta 6 · El presupuesto de 2026", "",
               f"Con el factor de carga real de 2024 y 2025, {num(valor(d, 'P6', 'factor_carga'), 4)}, la central "
               f"produciría {num(valor(d, 'P6', 'mwh_2026'), 0, ' MWh')} en 2026. Son un {num(dif_mwh, 1, ' %')} más "
               f"que los {num(valor(d, 'P6', 'mwh_plantilla'), 0, ' MWh')} de la plantilla, que usa el 0,90 "
               "presupuestado.", "",
               "| Escenario | Presupuesto del caso | Plantilla que llega | Diferencia |", "|---|---:|---:|---:|"]
    nombres_esc = {"base": "Base, cierre en 2029", "prorroga": "Prórroga, cierre en 2034",
                   "prorroga_sin_ivpee": "Prórroga sin el impuesto del 7 %"}
    for e in sorted(tot, key=lambda k: list(nombres_esc).index(k) if k in nombres_esc else 9):
        lineas.append(f"| {nombres_esc.get(e, e)} | {eur(tot[e]['caso'])} | {eur(tot[e]['plantilla'])} | "
                      f"{eur(tot[e]['diferencia'])} |")
    encima = [e for e in tot if tot[e]["diferencia"] > 0]
    lineas += ["", f"El presupuesto del caso queda por encima de la plantilla en {len(encima)} de los {len(tot)} "
                   f"escenarios. La mayor parte de la diferencia está en el mantenimiento ordinario: en el escenario "
                   f"base, {eur(valor(d, 'P6', 'mantenimiento_ordinario_base'))} frente a "
                   f"{eur(valor(d, 'P6', 'mantenimiento_ordinario_plantilla'))} de la plantilla, porque sale del real "
                   "de 2025 más un 2 % (R10).", "",
               "Diferencia frente a la plantilla por clase, en el escenario base:", "",
               "| Clase | Centro | Caso | Plantilla | Diferencia |", "|---|---|---:|---:|---:|"]
    for x in p6["detalle"]["por_clase"]:
        if x["escenario"] == "base":
            lineas.append(f"| {x['nombre']} | {x['centro_coste']} | {eur(x['importe'])} | {eur(x['plantilla'])} | "
                          f"{eur(x['diferencia'])} |")
    cp = p6["comprobaciones_propias"]
    lineas += ["", f"Lo variable se reparte por las horas de cada mes: {si_no(cp['reparto_por_horas_del_mes'])}. La "
                   f"operación y el mantenimiento salen del real de 2025: {si_no(cp['om_sobre_el_real_de_2025'])}. "
                   f"Entre escenarios solo cambian sus entradas: "
                   f"{si_no(cp['solo_cambian_las_entradas_del_escenario'])}. El detalle por mes está en el JSON, en "
                   "`presupuesto_2026.filas`."]
    return lineas


def apartado_valor(d, p, mes_texto):
    """El apartado de la cifra que mide valor."""
    pv = p["VALOR"]
    tipos = pv["detalle"]["por_tipo"]
    # Los meses de la amortización de la revisión que van con la recarga, sacados del cálculo y no escritos a mano
    meses_rev = [mes_texto(m).split(" de ")[0] for m in pv["detalle"]["meses_de_la_revision_con_la_recarga"]]
    meses_rev_texto = " y ".join([", ".join(meses_rev[:-1]), meses_rev[-1]] if len(meses_rev) > 1 else meses_rev)
    lineas = ["", "## La cifra que mide valor", "",
               f"El {num(valor(d, 'VALOR', 'pct_gestion'), 1, ' %')} de la desviación de {ANIO}, sumada sin signo, "
               f"depende de la gestión de la central. Al lado va la desviación de volumen que no depende de la gestión: "
               f"{eur(valor(d, 'VALOR', 'volumen'))} sin signo, que viene de producir distinto.", "",
               "La cifra suma las desviaciones sin signo: mide cuánto se movió el gasto, no cuánto se pasó. La "
               f"desviación neta del gasto de 2025 frente al presupuesto es de "
               f"{eur(valor(d, 'P3', 'real') - valor(d, 'P3', 'presupuesto'))}, "
               f"{palabra(valor(d, 'P3', 'real') - valor(d, 'P3', 'presupuesto'))} (pregunta 3).", "",
               f"Su rango: sin las desviaciones de los fijos que no pasan el umbral, que nadie tiene que explicar, "
               f"depende de la gestión el {num(valor(d, 'VALOR', 'pct_gestion_rango'), 1, ' %')}. Esas "
               f"desviaciones suman {eur(pv['detalle']['fijos_bajo_el_umbral'])} sin signo y salen de lo que depende "
               "y del total (R5).", "",
               f"Los días de parada de más de la recarga cuentan una sola vez, en neto (R5): su coste de "
               f"{eur(tipos['recarga_eficiencia_con_signo'])} se compensa con los "
               f"{eur(-tipos['volumen_dias_de_mas_con_signo'])} que no se gastaron al no producir esos días, porque "
               "tienen la misma causa. El Organismo Internacional de "
               "Energía Atómica cuenta la energía perdida por alargar una parada programada como pérdida bajo el "
               "control de la dirección de la planta.", "",
               "| Tipo de desviación, sin signo | ¿Depende de la gestión? | Euros |", "|---|---|---:|",
               f"| Precio del combustible consumido | sí | {eur(tipos['precio_depende'])} |",
               f"| Gasto de los fijos y escalonados, salvo la tasa del CSN y el impuesto sobre el combustible gastado | "
               f"sí | {eur(tipos['fijos_depende'])} |",
               f"| Días de más de la recarga, en neto: su coste menos el gasto que no se hizo al no producir | sí | "
               f"{eur(abs(tipos['recarga_eficiencia_con_signo'] + tipos['volumen_dias_de_mas_con_signo']))} |",
               f"| Recarga, por el coste por día | sí | {eur(tipos['recarga_coste_por_dia'])} |",
               f"| Volumen de las cuatro variables, el resto | no | {eur(tipos['volumen'])} |",
               f"| Precio de Enresa, ecotasa e impuesto del 7 % | no | {eur(tipos['precio_no_depende'])} |",
               f"| Tasa del CSN e impuesto sobre el combustible gastado | no | {eur(tipos['fijos_no_depende'])} |",
               f"| Total | | {eur(valor(d, 'VALOR', 'total_sin_signo'))} |", "",
               "Cada desviación se toma sin signo por clase, centro y mes. El mantenimiento en parada y la amortización "
               f"de la revisión de {meses_rev_texto} van con la recarga: no se cuentan otra vez como fijos. Con el "
               f"signo quitado por año saldría el {num(pv['referencia']['valor'], 1, ' %')}, porque un mes "
               "favorable taparía uno desfavorable de la misma partida."]
    return lineas


def apartados_finales(d):
    """Lo que no saca conclusión, las validaciones, los parámetros, los datos personales y los límites."""
    lineas = ["", "## Lo que no saca conclusión", ""]
    hay = False
    for x in d["preguntas"]:
        for s in x["sin_conclusion"]:
            hay = True
            lineas.append(f"- {x['pregunta'] if x['id'] == 'VALOR' else 'Pregunta ' + x['id'][1:]}: {s['grupo']}.")
    if not hay:
        lineas.append("- Ninguna cifra queda sin conclusión.")
    lineas += ["- Ninguna pregunta compara grupos con el total, así que no hay mínimo de casos por grupo."]

    # Validaciones
    v = d["validaciones"]
    textos_v = {"planteamiento_completo": "cada pregunta tiene su planteamiento completo",
                "cifras_con_poblacion": "cada cifra dice su población, sus filas y su periodo",
                "segunda_via": "cada cifra tiene su segunda vía y coinciden",
                "minimo_respetado": "ninguna conclusión sale de un grupo por debajo del mínimo",
                "con_referencia": "cada resultado lleva su referencia",
                "comprobaciones_calculadas": "las comprobaciones tienen su resultado o su motivo",
                "reproducible": "dos ejecuciones seguidas dan las mismas cifras",
                "sin_resultados_escritos": "el script no lleva ninguna comprobación con el resultado escrito",
                "raw_intacto": "data/raw/ no cambia"}
    lineas += ["", "## Validaciones", ""]
    for k, texto in textos_v.items():
        nota = " (no aplica: no se comparan grupos)" if k == "minimo_respetado" and v.get(k) is None else ""
        lineas.append(f"- {texto}: {si_no(v.get(k))}{nota}.")

    # Parámetros
    lineas += ["", "## Parámetros usados", ""]
    for x in d["parametros"]:
        lineas.append(f"- {x['nombre']}: {x['valor']} ({x['origen']}).")

    # Datos personales y límites
    lineas += ["", "## Datos personales", "", d["datos_personales"], "", "## Límites", ""]
    for x in d["limites"]:
        lineas.append(f"- {x}")
    if d["pendientes"]:
        lineas += ["", "Pendiente de la persona responsable:", ""]
        for x in d["pendientes"]:
            lineas.append(f"- {x['pregunta']} Opciones: {' o '.join(x['opciones'])}.")
    return lineas


# =====================================================================================================================
# 13. Ejecución
# =====================================================================================================================

def parametros(fecha):
    """Los valores con que se ejecuta, con su origen."""
    return [
        {"nombre": "fecha de referencia", "valor": fecha.strftime("%d/%m/%Y"),
         "origen": "reglas de negocio §5: el último extracto de data/raw/, contrastado con el corte del manifiesto"},
        {"nombre": "umbral de explicación", "valor": f"{g.numero(100 * UMBRAL_PCT)} % del flexible y {g.numero(UMBRAL_EUR)} € a la vez, "
                                                     "sin signo", "origen": "R1"},
        {"nombre": "tarifas presupuestadas", "valor": "; ".join(f"{NOMBRE_TARIFA.get(c, c)} {g.numero(v, 4).rstrip('0').rstrip(',')}"
                                                       for c, v in sorted(TARIFAS.items()))
                                             + " €/MWh; impuesto del 7 % por el precio presupuestado del mes",
         "origen": "R3; data/parametros/tarifas.csv"},
        {"nombre": "actividad presupuestada", "valor": "1.000 MW; factor 0,90; " + (
            f"parada del {PARADA_PRESUPUESTADA[0]:%d/%m} al {PARADA_PRESUPUESTADA[1]:%d/%m/%Y}" if PARADA_PRESUPUESTADA
            else f"{ANIO} sin parada presupuestada"), "origen": "R3 y §5; data/parametros/paradas_presupuestadas.csv"},
        {"nombre": f"parada real de {ANIO}", "valor": (f"del {PARADA_REAL[0]:%d/%m} al {PARADA_REAL[1]:%d/%m/%Y}"
                                                       if PARADA_REAL else "sin parada"),
         "origen": "los días de parada de la operación de cada mes"},
        {"nombre": "coeficiente fiscal", "valor": "3 % por los meses en servicio entre 12", "origen": "R9"},
        {"nombre": "operación y mantenimiento de 2026", "valor": "real de cada mes de 2025 por 1,02", "origen": "R10"},
        {"nombre": "tasa del CSN de 2026", "valor": "5.299.683,90 € en dozavas partes", "origen": "CN-06 2.3"},
        {"nombre": "impuesto sobre el combustible gastado",
         "valor": "el del último mes del extracto, que reparte en 18 meses el ciclo de la última recarga",
         "origen": "CN-06 2.3; versión 1.1"},
        {"nombre": "fecha de cierre por escenario", "valor": "base 31/12/2029; prórrogas 31/12/2034",
         "origen": "reglas de negocio §5 y R10"},
        {"nombre": "nivel en que se quita el signo", "valor": ", ".join(NIVEL_SIN_SIGNO), "origen": "R5"},
        {"nombre": "mínimo de casos por grupo", "valor": "no se usa", "origen": "planteamientos: no hay grupos"},
        {"nombre": "confianza del intervalo", "valor": "no se usa", "origen": "planteamientos: no hay grupos"}]


def ejecutar(caso):
    """Lee, calcula dos veces, valida y escribe el JSON y el informe; también cuando para o falla."""
    inicio = time.perf_counter()
    caso = Path(caso)
    informes = caso / "informes"
    # La fecha de cierre, del último extracto contrastado con el manifiesto; si no se puede fijar, el script para
    try:
        fecha, motivo_fecha = fecha_cierre.fecha_de_cierre(caso / "data" / "raw"), None
    except fecha_cierre.FechaDeCierreMal as error:
        fecha, motivo_fecha = None, str(error)
    r = {"metodo": "indicadores-y-analisis", "version_metodo": VERSION_METODO, "script": SCRIPT,
         "fecha_datos": fecha.isoformat() if fecha else None,
         "fecha_ejecucion": datetime.now().isoformat(timespec="seconds"),
         "entorno": {"python": platform.python_version(), "pandas": pd.__version__,
                     "numpy": np.__version__, "pyarrow": pyarrow.__version__},
         "entradas": [], "resultado": {}, "pendientes": []}
    codigo = 0
    raw = caso / "data" / "raw"
    raw_antes = huellas_carpeta(raw) if raw.exists() else {}
    try:
        if motivo_fecha:
            raise Parada(f"no se puede fijar la fecha de cierre: {motivo_fecha}")
        # 13.1 La fase anterior: la transformación y el exploratorio; la huella de cada tabla que se lee
        trans = leer_json(informes / "transformacion-datos.json")
        if trans is None:
            raise Parada("falta informes/transformacion-datos.json")
        if trans.get("resultado", {}).get("estado") in ("PARADO", "ERROR"):
            raise Parada(f"la transformación está en {trans['resultado']['estado']}")
        expl = leer_json(informes / EXPLORATORIO)
        if expl is None or expl.get("resultado", {}).get("estado") in ("PARADO", "ERROR"):
            raise Parada("el exploratorio no existe o está PARADO o en ERROR")
        tablas, sumas, entradas = leer_entradas(caso)
        r["entradas"] = entradas
        suyas = {s["tabla"]: s["sha256"] for s in trans.get("salidas", [])}
        distintas = [e["ruta"] for e in entradas if e["sha256"] and suyas.get(Path(e["ruta"]).stem) != e["sha256"]]
        if distintas:
            raise Parada(f"huella distinta de la de transformacion-datos.json: {', '.join(distintas)}")
        # 13.2 El cálculo, dos veces, para la validación de que es reproducible
        c = calcular(tablas, sumas, fecha)
        c2 = calcular(tablas, sumas, fecha)
        reproducible = json.dumps(limpio(c), sort_keys=True) == json.dumps(limpio(c2), sort_keys=True)
        propio = Path(__file__).read_text(encoding="utf-8")
        raw_despues = huellas_carpeta(raw) if raw.exists() else {}
        validaciones = {**c["validaciones_calculo"], "reproducible": reproducible,
                        "sin_resultados_escritos": not re.findall(ESCRITA_A_MANO, propio),
                        "raw_intacto": raw_antes == raw_despues and bool(raw_antes)}
        p = {x["id"]: x for x in c["preguntas"]}
        r |= {"pendientes": c["pendientes"], "preguntas": c["preguntas"], "presupuesto_2026": c["presupuesto_2026"],
              "validaciones": validaciones, "parametros": parametros(fecha),
              "teoria_aplicada": [
                  "el mapa de funciones; ninguna pregunta compara grupos, así que la comparación de grupos no se usa",
                  "la partición en precio y cantidad, aplicada con R3 y R4 (P3) y con R6 a la recarga (P4); su "
                  "«cuándo no basta sola» pasa a los límites de la pregunta 3",
                  "la amortización fiscal, adaptada al inicio del mes siguiente al alta y al fin en la baja "
                  "(P2)", "cada cifra de varios meses es un cociente de totales (P5 y R5)",
                  "absoluto frente a relativo; la cifra que mide valor suma valores absolutos"],
              "datos_personales": "No existe docs/fuentes/proteccion-datos.json: los datos no pasaron "
                                  "por la protección, porque el caso no tiene datos personales (reglas de negocio §9). Los "
                                  "responsables de los centros van por su cargo, de dim_centro_coste. Este cálculo no "
                                  "usa ni deja ninguna columna con datos de personas.",
              "limites": [x for q in c["preguntas"] for x in q["limites"]]
              + ["el reparto del gasto entre centros y el de la recarga, mitad gasto y mitad revisión, son supuestos "
                 "sin fuente (reglas de negocio §13)", "las cifras del JSON van sin redondear; el informe las redondea la mitad "
                                            "hacia arriba"]}
        if any(v is False for v in validaciones.values()):
            fallan = [k for k, v in validaciones.items() if v is False]
            r["resultado"] = {"estado": "ERROR", "riesgo": "alto",
                              "resumen": f"Validaciones en falso: {', '.join(fallan)}. Nada de esta ejecución vale.",
                              "siguiente": "revisar el script"}
            codigo = 2
        else:
            estado = "AVISO" if c["pendientes"] else "OK"
            valor_pct = next(x["valor"] for x in p["VALOR"]["cifras"] if x["nombre"] == "pct_gestion")
            cerrados = next(x["valor"] for x in p["P1"]["cifras"] if x["nombre"] == "meses_cerrados")
            pasan = next(x["valor"] for x in p["P3"]["cifras"] if x["nombre"] == "pasan_umbral")
            r["resultado"] = {
                "estado": estado, "riesgo": "bajo" if estado == "OK" else "medio",
                "resumen": f"Seis preguntas y la cifra que mide valor calculadas por dos vías que coinciden: "
                           f"{cerrados} meses cerrados, {pasan} combinaciones sobre el umbral y "
                           f"el {g.numero(valor_pct, 1)} % de la desviación sin signo que depende de la gestión."
                           + (" Queda una pregunta para la persona responsable." if c["pendientes"] else ""),
                "siguiente": "la segunda vía en Power BI y el script 07 con la plantilla de 2026"
                             + ("; antes, la respuesta a la pregunta pendiente" if c["pendientes"] else "")}
    except Parada as motivo:
        codigo = 1
        r["resultado"] = {"estado": "PARADO", "riesgo": "alto", "resumen": f"El script paró: {motivo}",
                          "siguiente": "resolver el motivo de la parada antes de seguir"}
    except Exception as error:      # fallo técnico: el JSON se escribe igual, en ERROR; el error sale por la consola
        codigo = 2
        r["resultado"] = {"estado": "ERROR", "riesgo": "alto",
                          "resumen": f"Fallo técnico: {type(error).__name__}: {error}",
                          "siguiente": "revisar el script; nada de esta ejecución vale"}
        traceback.print_exc()
    r["resultado"]["artefactos"] = [f"informes/{NOMBRE}.json", f"informes/{NOMBRE}.md"]
    r["resultado"] = {k: r["resultado"][k] for k in ("estado", "riesgo", "resumen", "artefactos", "siguiente")}
    r["segundos"] = round(time.perf_counter() - inicio, 3)
    d = limpio(r)

    # 13.3 El JSON y, solo desde él, el informe
    informes.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(d, ensure_ascii=False, indent=2, allow_nan=False)
    (informes / f"{NOMBRE}.json").write_text(texto, encoding="utf-8")
    try:
        (informes / f"{NOMBRE}.md").write_text(informe_md(json.loads(texto)), encoding="utf-8")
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
