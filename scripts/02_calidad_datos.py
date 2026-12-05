"""Diagnóstico de calidad de los datos de la Central Nuclear Meridiana (método calidad-datos).

Sigue el plan aprobado por la persona responsable el 01/12/2026 (informes/plan_calidad_datos.md). Lee las doce tablas de
data/raw/ tal como llegan (el extracto son 24 ficheros que se leen como una sola tabla, con el nombre de su fichero en
una columna), parte del diccionario del origen y escribe:

- informes/calidad-datos.json, para los pasos siguientes;
- informes/calidad-datos.md, generado de ese mismo diccionario de Python en la misma ejecución.

Diagnostica y no corrige: no rellena, no quita, no junta ni transforma datos. Pasar los presupuestos a filas solo se
hace en memoria, para el cuadre de la carga. No escribe nada en data/raw/.

Orden de las dependencias: lee docs/fuentes/diccionario-datos-origen.json, que deja
scripts/01_diccionario_datos.py. Si las huellas de ese JSON no son las de los ficheros, para.

Para con estado ERROR, y lo deja escrito en el JSON, si el cuadre de la carga no cuadra, si falla una de las
validaciones 6, 7, 9 y 10 del método o si una de las ocho comprobaciones básicas tiene una fila en contra: un dato
imposible (fechas al revés, un factor de carga fuera de 0 a 1, porcentajes que no suman 100) no se diagnostica, se para.

Se ejecuta desde cualquier carpeta con el Python del entorno creado con environment_congelado.yml:
    python -W error scripts/02_calidad_datos.py
"""

import calendar
import csv
import hashlib
import json
import math
import platform
import re
import sys
import time
import unicodedata
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import numpy as np
import pandas as pd

# La fecha de cierre sale de los extractos que han llegado (reglas de negocio 1.10, §5); el módulo vive junto a este
# script
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fecha_cierre  # noqa: E402

# Versión del método con que se escribió el script
VERSION_METODO = "20/11/2026"

# =====================================================================================================================
# 1. Configuración del caso
# =====================================================================================================================
# Lo que sale del plan aprobado, de las reglas de negocio o del método va aquí, con su procedencia. Las cifras no: se
# miden en cada ejecución.

CASO = Path(__file__).resolve().parents[1]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]

# 1.1 Las doce tablas y el patrón de su fichero; el extracto son varios ficheros
TABLAS = [
    {"tabla": "jerarquia_centros", "patron": "jerarquia_centros.csv", "varios_ficheros": False},
    {"tabla": "centros_coste", "patron": "centros_coste.csv", "varios_ficheros": False},
    {"tabla": "clases_coste", "patron": "clases_coste.csv", "varios_ficheros": False},
    {"tabla": "proyectos", "patron": "proyectos.csv", "varios_ficheros": False},
    {"tabla": "elementos_pep", "patron": "elementos_pep.csv", "varios_ficheros": False},
    {"tabla": "activos_fijos", "patron": "activos_fijos.csv", "varios_ficheros": False},
    {"tabla": "amortizacion_fiscal", "patron": "amortizacion_fiscal.csv", "varios_ficheros": False},
    {"tabla": "operacion_mensual", "patron": "operacion_mensual.csv", "varios_ficheros": False},
    {"tabla": "presupuesto_gasto_2025", "patron": "presupuesto_gasto_2025.csv", "varios_ficheros": False},
    {"tabla": "presupuesto_gasto_2026", "patron": "presupuesto_gasto_2026.csv", "varios_ficheros": False},
    {"tabla": "presupuesto_proyectos", "patron": "presupuesto_proyectos.csv", "varios_ficheros": False},
    {"tabla": "extracto", "patron": "extracto_*.csv", "varios_ficheros": True},
]

# 1.2 Presupuestos con los meses en columnas y las columnas que identifican cada fila (plan §2; reglas R10)
PRESUPUESTOS = {
    "presupuesto_gasto_2025": ["escenario", "clase_coste", "centro_coste"],
    "presupuesto_gasto_2026": ["escenario", "clase_coste", "centro_coste"],
    "presupuesto_proyectos": ["proyecto", "elemento_pep"],
}

# 1.3 Plan aprobado y primer mes del real. La fecha de referencia no se escribe aquí: es la del último extracto de
# data/raw/, contrastada con el corte del manifiesto (reglas de negocio §5); la fija ejecutar()
PRIMER_MES_DEL_REAL = (2024, 1)                              # reglas de negocio §7, población: del real de enero de 2024
PLAN_APROBADO = {"por": "persona responsable del proyecto", "fecha": "2026-12-01"}
# Solo el real puede tener fechas futuras: el extracto y la operación (plan §5)
FECHAS_DEL_REAL = [("extracto", "fecha_contabilizacion"), ("operacion_mensual", "mes")]
# Fechas que pasan del horizonte con explicación en las reglas (plan §5)
FECHAS_EXPLICADAS = {
    ("proyectos", "fecha_liberacion"): "los proyectos recogen su vida entera: la inversión de 2026 empieza el 01/01/2026 (reglas de negocio §3)",
    ("proyectos", "fecha_fin"): "los proyectos recogen su vida entera (reglas de negocio §3)",
    ("activos_fijos", "fecha_alta"): "los activos recogen su vida entera (reglas de negocio §3)",
    ("activos_fijos", "fecha_fin_amortizacion"): "el plan de amortización llega hasta la fecha de cierre o la recarga siguiente (reglas de negocio §3 y R9)",
    ("centros_coste", "valido_hasta"): "31/12/9999 es «sin fin» (reglas de negocio §5)",
}

# 1.4 Parámetros del método, con el valor del plan aprobado (plan §5) y de dónde sale
PARAMETROS = [
    {"nombre": "límite del rango intercuartílico", "valor": 1.5, "origen": "por defecto; las reglas no fijan otro"},
    {"nombre": "límite del z robusto", "valor": 3.5, "origen": "por defecto; las reglas no fijan otro"},
    {"nombre": "segmento mínimo para el reparto de vacíos", "valor": 30, "origen": "por defecto"},
    {"nombre": "concentración de vacíos en un segmento", "valor": 2, "origen": "por defecto: el doble del porcentaje global"},
    {"nombre": "dimensiones del reparto de vacíos", "valor": "año, mes, centro de coste, clase de coste y tabla",
     "origen": "plan de calidad §5"},
    {"nombre": "categoría rara", "valor": "menos del 2,5 % de las filas o menos de 5 apariciones",
     "origen": "la de diccionario-datos; las reglas no fijan otra"},
    {"nombre": "código de ausencia numérico candidato", "valor": 5,
     "origen": "por defecto: un valor en un extremo del rango con el 5 % de las filas o más"},
    {"nombre": "colas de cada magnitud", "valor": 10, "origen": "por defecto: diez valores por cada lado"},
    {"nombre": "fecha de Excel candidata", "valor": "número entre 20.000 y 60.000 en una columna de fecha",
     "origen": "por defecto; no se da: las fechas llegan como texto aaaa-mm-dd"},
    {"nombre": "horizonte de fechas futuras", "valor": None,     # la fecha de cierre; la pone resultado_base()
     "origen": "reglas de negocio §5 (fecha de referencia), en el real: extracto y operación"},
    {"nombre": "columna casi vacía", "valor": "más de la mitad de las filas vacías",
     "origen": "aprobado por la persona responsable el 01/12/2026 (plan §11, decisión 2)"},
]

# 1.5 Tarifas y fechas que fijan las reglas y se comprueban en los datos
TARIFA_ENRESA = [  # (desde, tarifa de la norma), por el coeficiente 0,99 de la central (reglas de negocio §5)
    (date(2024, 1, 1), Decimal("7.98")),
    (date(2024, 7, 1), Decimal("10.36")),
]
COEFICIENTE_ENRESA = Decimal("0.99")
RECARGAS_REALES = [(date(2024, 3, 1), date(2024, 4, 7)), (date(2025, 9, 15), date(2025, 10, 26))]   # reglas de negocio §5
PARADA_PRESUPUESTADA_2025 = (date(2025, 9, 15), date(2025, 10, 19))                                  # reglas de negocio §5 y R3
TARIFA_ENRESA_PRESUPUESTO = Decimal("10.2564")                                                       # reglas R3
FACTOR_PRESUPUESTO = Decimal("0.90")                                                                  # reglas R3
POTENCIA_MW = Decimal("1000")                                                                        # reglas de negocio §2
FISCAL_MAXIMA_PCT = Decimal("0.03")                                                                  # reglas R9
VARIABLES = ["CL01", "CL02", "CL03", "CL04"]          # Enresa, ecotasa, impuesto del 7 % y combustible (reglas de negocio §4)
TODOS_LOS_MESES = ["CL05", "CL06", "CL12"]            # combustible gastado, CSN y amortización (reglas de negocio §5, R8)
ORIGENES_DE_CIERRE = ["devengo", "amortizacion", "liquidacion", "activacion"]                       # regla aprobada 6
TEXTOS_DE_AUSENCIA = ["none", "null", "n/a", "na", "-", "pendiente", "unknown", "desconocido", "sin dato",
                      "sin datos", "nan", "?"]
FECHAS_CENTINELA = ["0000-00-00", "1900-01-01"]
PATRON_ORDEN = r"(?i)\b(?:ignora|olvida|recalcula|instrucci[oó]n|desobedece|borra los)\b"
TEORIA = ["el orden del diagnóstico", "nulos", "duplicados", "valores únicos",
          "estadísticos y escala", "atípicos: esquema de decisión", "categorías raras",
          "cargar las fechas y comprobar que lo son", "lo que no ve el diagnóstico y qué se entrega"]


def config_por_defecto():
    """Configuración del caso real: rutas desde la carpeta del caso y los parámetros del método."""
    return {
        "raiz": CASO,
        "raw": "data/raw",
        "manifiesto": "data/raw/manifest.json",
        "diccionario_origen": "docs/fuentes/diccionario-datos-origen.json",
        "proteccion": "docs/fuentes/proteccion-datos.json",
        "salida_json": "informes/calidad-datos.json",
        "salida_md": "informes/calidad-datos.md",
        "script": "scripts/02_calidad_datos.py",
        "tablas": TABLAS,
        "presupuestos": PRESUPUESTOS,
        "iqr": 1.5,
        "z": 3.5,
        "segmento_minimo": 30,
        "factor_concentracion": 2,
        "codigo_pct": 5.0,
        "colas": 10,
        "casi_vacia_pct": 50.0,
    }


# =====================================================================================================================
# 2. Lectura y utilidades
# =====================================================================================================================

def huella(ruta):
    """Huella SHA-256 de un fichero, leída por bloques."""
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 16), b""):
            h.update(bloque)
    return h.hexdigest()


def huellas_raw(raiz, raw):
    """Huella de cada CSV de la carpeta de datos, por ruta relativa a la carpeta del caso."""
    return {p.relative_to(raiz).as_posix(): huella(p) for p in sorted(raw.glob("*.csv"))}


def leer_csv(ruta):
    """Lee un CSV como texto, sin convertir los vacíos en nulos (dtype=str, keep_default_na=False)."""
    return pd.read_csv(ruta, dtype=str, keep_default_na=False, encoding="utf-8")


def num(serie):
    """Texto a número decimal de coma flotante; la celda vacía pasa a nulo. Para estadísticos, no para sumar."""
    return pd.to_numeric(serie.mask(serie.eq("")), errors="coerce")


def fec(serie):
    """Texto aaaa-mm-dd a fecha, con su formato; la celda vacía o no válida pasa a NaT."""
    return pd.to_datetime(serie.mask(serie.eq("")), format="%Y-%m-%d", errors="coerce")


def suma(serie):
    """Suma exacta con Decimal de una columna de importes en texto; las celdas vacías no suman."""
    return sum((Decimal(v) for v in serie if v != ""), Decimal("0"))


def dec(texto):
    """Un importe en texto a Decimal; vacío es None."""
    return Decimal(texto) if texto != "" else None


def es_fin_de_mes(fechas):
    """True donde la fecha es el último día de su mes."""
    return fechas.dt.day.eq(fechas.dt.days_in_month)


def pct(parte, total):
    """Porcentaje con dos decimales; None si el total es cero."""
    return round(100 * parte / total, 2) if total else None


def euros(x):
    """Decimal a número con dos decimales para el JSON."""
    return float(Decimal(x).quantize(Decimal("0.01"), ROUND_HALF_UP)) if x is not None else None


def por_anio(mascara, anios):
    """Cuántas filas marca la máscara en cada año."""
    return {str(a): int(mascara[anios.eq(a)].sum()) for a in sorted(anios.unique())}


def leer_tablas(cfg, raw):
    """Lee las tablas de la configuración; devuelve las tablas y cada fichero por separado, para el cuadre."""
    tablas, ficheros = {}, {}
    for spec in cfg["tablas"]:
        rutas = sorted(raw.glob(spec["patron"]))
        partes = []
        for ruta in rutas:
            df = leer_csv(ruta)
            ficheros[ruta.stem] = {"tabla": spec["tabla"], "ruta": ruta, "df": df}
            partes.append(df.assign(fichero=ruta.stem) if spec["varios_ficheros"] else df)
        if partes:
            tablas[spec["tabla"]] = pd.concat(partes, ignore_index=True) if len(partes) > 1 else partes[0]
    return tablas, ficheros


# =====================================================================================================================
# 3. Cuadre de la carga (plan §2): se leyó todo lo que llegó
# =====================================================================================================================

def leer_con_csv(ruta):
    """Segunda lectura del fichero con el módulo csv: filas y suma exacta del importe, si lo hay."""
    with open(ruta, encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))
    total = sum((Decimal(r["importe"]) for r in filas if r.get("importe")), Decimal("0")) if filas and "importe" in filas[0] else None
    return len(filas), total


def cuadre_de_la_carga(tablas, ficheros, manifiesto, presupuestos, dicc_ficheros):
    """Filas, sumas y huellas de cada fichero por dos lecturas y contra el manifiesto; presupuestos antes y después
    de pasarlos a filas, en memoria. Devuelve las líneas del cuadre y la lista de lo que no cuadra."""
    fallos, lineas = [], []
    esquema = [c["campo"] for c in manifiesto.get("esquema", [])]
    for stem, f in sorted(ficheros.items()):
        df, ruta = f["df"], f["ruta"]
        filas_csv, suma_csv = leer_con_csv(ruta)
        suma_pd = suma(df["importe"]) if "importe" in df.columns else None
        esperadas = esquema if f["tabla"] == "extracto" else \
            [c["campo"] for c in manifiesto.get("tablas", {}).get(f["tabla"], {}).get("columnas", [])]
        linea = {"fichero": stem, "tabla": f["tabla"], "filas": len(df), "filas_csv": filas_csv,
                 "filas_manifiesto": manifiesto.get("filas", {}).get(stem), "columnas": df.shape[1],
                 "columnas_manifiesto": len(esperadas), "sha256": huella(ruta),
                 "sha256_manifiesto": manifiesto.get("huellas_sha256", {}).get(stem),
                 "suma_importe": euros(suma_pd), "suma_importe_csv": euros(suma_csv)}
        problemas = []
        if not (linea["filas"] == filas_csv == linea["filas_manifiesto"]):
            problemas.append(f"filas {linea['filas']} con pandas, {filas_csv} con csv y {linea['filas_manifiesto']} en el manifiesto")
        if linea["columnas"] != linea["columnas_manifiesto"]:
            problemas.append(f"{linea['columnas']} columnas frente a {linea['columnas_manifiesto']} del manifiesto")
        if linea["sha256"] != linea["sha256_manifiesto"]:
            problemas.append("la huella no es la del manifiesto")
        if suma_pd != suma_csv:
            problemas.append(f"la suma del importe no coincide por las dos lecturas: {suma_pd} y {suma_csv}")
        if dicc_ficheros is not None and stem in dicc_ficheros:
            d = dicc_ficheros[stem]
            linea["filas_diccionario"] = d.get("filas")
            linea["suma_importe_diccionario"] = d.get("suma_importe")
            if d.get("filas") != linea["filas"]:
                problemas.append(f"filas {linea['filas']} frente a {d.get('filas')} del diccionario del origen")
            if d.get("suma_importe") is not None and suma_pd is not None and \
                    Decimal(repr(d["suma_importe"])).quantize(Decimal("0.01")) != suma_pd:
                problemas.append(f"suma {suma_pd} frente a {d['suma_importe']} del diccionario del origen")
        linea["cuadra"] = not problemas
        fallos += [f"{stem}: {p}" for p in problemas]
        lineas.append(linea)

    # Total del extracto: la suma de los ficheros por las dos lecturas
    extracto = [x for x in lineas if x["tabla"] == "extracto"]
    total = {"ficheros": len(extracto), "filas": sum(x["filas"] for x in extracto),
             "suma_importe": suma(tablas["extracto"]["importe"]) if "extracto" in tablas else None}

    # Presupuestos: la suma de los doce meses en columnas es la misma que tras pasar cada mes a una fila
    presus = []
    for nombre, ids in presupuestos.items():
        if nombre not in tablas:
            continue
        ancho = tablas[nombre]
        largo = ancho.melt(id_vars=ids, value_vars=MESES, var_name="mes", value_name="importe")
        antes = sum((suma(ancho[m]) for m in MESES), Decimal("0"))
        despues = suma(largo["importe"])
        p = {"tabla": nombre, "filas_antes": len(ancho), "filas_despues": len(largo), "suma_antes": euros(antes),
             "suma_despues": euros(despues), "suma": str(antes)}
        p["cuadra"] = bool(antes == despues and len(largo) == 12 * len(ancho))
        if not p["cuadra"]:
            fallos.append(f"{nombre}: {len(ancho)} filas y {antes} € antes; {len(largo)} filas y {despues} € después")
        presus.append(p)
    return {"ficheros": lineas, "total_extracto": {**total, "suma_importe": euros(total["suma_importe"]),
                                                    "suma_exacta": str(total["suma_importe"])},
            "presupuestos": presus, "fallos": fallos}


# =====================================================================================================================
# 4. Funciones de método (bloques 3.2 a 3.11): no saben nada de la central
# =====================================================================================================================

def veredicto_reparto(vacio, dimensiones, minimo, factor):
    """Reparto de los vacíos de una columna por segmentos (bloque 3.4). `vacio` es una serie booleana; `dimensiones`
    un diccionario nombre → serie con el segmento de cada fila. Devuelve el veredicto y los segmentos."""
    n = len(vacio)
    global_pct = pct(int(vacio.sum()), n) or 0.0
    if not vacio.any():
        return {"global_pct": 0.0, "veredicto": "sin_nulos", "segmentos": [], "dimensiones": list(dimensiones),
                "umbral_pct": 0.0, "umbral_alcanzable": True}
    segmentos, evaluable, concentra = [], False, False
    umbral = factor * global_pct
    for nombre, serie in dimensiones.items():
        etiquetas = serie.where(serie.ne(""), "(vacío)")
        for valor, grupo in vacio.groupby(etiquetas, sort=True):
            filas = len(grupo)
            p = pct(int(grupo.sum()), filas)
            marca = filas >= minimo and p >= umbral
            evaluable = evaluable or filas >= minimo
            concentra = concentra or marca
            segmentos.append({"dimension": nombre, "segmento": str(valor), "filas": filas,
                              "vacios": int(grupo.sum()), "pct": p, "concentra": bool(marca)})
    veredicto = "concentrados" if concentra else ("repartidos" if evaluable else "no_se_puede_saber")
    return {"global_pct": global_pct, "veredicto": veredicto, "segmentos": segmentos, "dimensiones": list(dimensiones),
            "umbral_pct": round(umbral, 2), "umbral_alcanzable": bool(umbral <= 100)}


def vacios_por_fila(df, excluir):
    """Cuántas filas tienen 0, 1, 2… celdas vacías, con todas las columnas y sin las casi vacías (§8)."""
    vac = df.eq("")
    con = vac.sum(axis=1).value_counts().sort_index()
    sin = vac.drop(columns=[c for c in excluir if c in vac.columns]).sum(axis=1).value_counts().sort_index()
    return {"con_todas": {str(k): int(v) for k, v in con.items()},
            "sin_casi_vacias": {str(k): int(v) for k, v in sin.items()}, "excluidas": list(excluir)}


def codigos_texto(serie):
    """Textos de ausencia y celdas de solo espacios en una columna leída como texto (§4)."""
    encontrados = {}
    for v in serie:
        if v != "" and v.strip() == "":
            encontrados["(solo espacios)"] = encontrados.get("(solo espacios)", 0) + 1
        elif v.strip().lower() in TEXTOS_DE_AUSENCIA:
            encontrados[v] = encontrados.get(v, 0) + 1
    return encontrados


def instrucciones(serie):
    """Posiciones de las celdas de texto con forma de orden: se registran y no se obedecen (bloque 3.7)."""
    return [int(i) for i in serie.index[serie.str.contains(PATRON_ORDEN, regex=True)]]


def normalizar(texto):
    """Minúsculas, sin tildes, sin espacios por fuera y con guion bajo en lo que no es letra ni número."""
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "_", sin_tildes.strip().lower()).strip("_")


def nombres(columnas):
    """Nombres de columna con su forma normalizada, lo que tienen de problemático y sus colisiones (§9)."""
    salida = []
    norm = [normalizar(c) for c in columnas]
    for c, nc in zip(columnas, norm):
        senales = [s for s, cumple in [("espacios", " " in c), ("tildes o eñes", c != unicodedata.normalize(
            "NFKD", c).encode("ascii", "ignore").decode("ascii")), ("mayúsculas", c != c.lower()),
            ("símbolos o puntos", bool(re.search(r"[^\w ]", c)))] if cumple]
        otras = [o for o, no in zip(columnas, norm) if no == nc and o != c]
        salida.append({"columna": c, "normalizado": nc, "senales": senales, "colision_con": ", ".join(otras)})
    return salida


def variantes_que_colapsan(serie):
    """Grupos de valores distintos que quedan iguales al normalizar: duplicados lógicos o categorías inconsistentes."""
    grupos = {}
    for v in serie[serie.ne("")].unique():
        grupos.setdefault(normalizar(v), []).append(v)
    return [sorted(g) for g in grupos.values() if len(g) > 1]


def escala(valores):
    """Cuántas cifras enteras tiene cada valor distinto de cero y si saltan de orden de magnitud (§3). Un salto es un
    número de cifras sin valores entre dos que sí tienen; el factor es la potencia de diez entre los dos grupos."""
    v = valores.dropna()
    nz = v[v.ne(0)].abs()
    cifras = nz.map(lambda x: len(str(int(x)))).value_counts().sort_index()
    ocupadas = [int(k) for k in cifras.index]
    huecos = [k for k in range(min(ocupadas), max(ocupadas) + 1) if k not in ocupadas] if ocupadas else []
    salto = bool(huecos)
    factor, uniforme = None, None
    if salto:
        corte = huecos[0]
        bajos = cifras[cifras.index < corte]
        altos = cifras[cifras.index > corte]
        factor = 10 ** (int(altos.idxmax()) - int(bajos.idxmax()))
        digitos = nz.map(lambda x: len(str(int(x))))
        grupo_bajo, grupo_alto = nz[digitos < corte], nz[digitos > corte]
        uniforme = bool(((grupo_alto / factor) >= grupo_bajo.min()).all() and ((grupo_alto / factor) <= grupo_bajo.max()).all())
    return {"cifras": {str(k): int(n) for k, n in cifras.items()}, "ceros": int(v.eq(0).sum()), "salto": salto,
            "factor": factor, "factor_uniforme": uniforme}


def colas(valores, n):
    """Los n valores distintos más bajos y más altos con su recuento y el mayor salto entre dos seguidos (§7)."""
    cuenta = valores.dropna().value_counts().sort_index()
    bajos = [{"valor": float(k), "filas": int(c)} for k, c in cuenta.head(n).items()]
    altos = [{"valor": float(k), "filas": int(c)} for k, c in cuenta.tail(n).iloc[::-1].items()]
    salto = None
    if len(cuenta) > 1:
        idx = np.asarray(cuenta.index, dtype=float)
        i = int(np.argmax(np.diff(idx)))
        salto = {"desde": float(idx[i]), "hasta": float(idx[i + 1])}
    return {"bajos": bajos, "altos": altos, "mayor_salto": salto}


def atipicos(valores, k_iqr, k_z):
    """Atípicos por rango intercuartílico y por z robusto con mediana y desviación absoluta mediana (bloque 3.8).
    Solo detectan; con dispersión cero no se marca nada y se dice."""
    v = valores.dropna().astype(float)
    q1, q3 = float(v.quantile(0.25)), float(v.quantile(0.75))
    rango = q3 - q1
    mediana = float(v.median())
    mad = float((v - mediana).abs().median())
    dispersion_cero = bool(v.std(ddof=0) == 0) if len(v) else True
    lim_inf, lim_sup = q1 - k_iqr * rango, q3 + k_iqr * rango
    marca_iqr = pd.Series(False, index=v.index) if dispersion_cero else (v < lim_inf) | (v > lim_sup)
    if dispersion_cero or mad == 0:
        marca_z, z_val = pd.Series(False, index=v.index), None
    else:
        z = 0.6745 * (v - mediana) / mad
        marca_z, z_val = z.abs() > k_z, int((z.abs() > k_z).sum())
    return {"n": int(len(v)), "q1": q1, "q3": q3, "lim_inf": lim_inf, "lim_sup": lim_sup, "mediana": mediana,
            "mad": mad, "iqr": int(marca_iqr.sum()), "z_robusto": z_val, "los_dos": int((marca_iqr & marca_z).sum()),
            "limite_iqr": k_iqr, "limite_z": k_z, "dispersion_cero": dispersion_cero,
            "nota": "dispersión cero: no se marca ningún valor" if dispersion_cero else
            ("desviación absoluta mediana cero: el z robusto no se puede calcular" if mad == 0 else ""),
            "_marcas": (marca_iqr, marca_z)}


def cruce(izq, df_izq, clave_izq, der, df_der, clave_der, cardinalidad, magnitud_hijo=None, magnitud_maestro=None,
          supuesta=False, nota=""):
    """Relación entre dos tablas por una o varias columnas (§13): claves sin pareja en los dos lados, antes y después
    de igualar el formato (sin guardarlo), unicidad en el maestro y las filas y euros que arrastran."""
    def claves(df, cols, igualar=False):
        sub = df[cols]
        sub = sub[sub.ne("").all(axis=1)]
        if igualar:
            sub = sub.apply(lambda s: s.str.strip().str.upper())
        return sub.apply(tuple, axis=1) if len(sub) else pd.Series([], dtype=object)

    ki, kd = claves(df_izq, clave_izq), claves(df_der, clave_der)
    si, sd = set(ki), set(kd)
    ki2, kd2 = set(claves(df_izq, clave_izq, True)), set(claves(df_der, clave_der, True))
    huerf_izq, huerf_der = si - sd, sd - si
    filas_izq = ki.index[ki.map(lambda k: k in huerf_izq).astype(bool)] if huerf_izq else []
    filas_der = kd.index[kd.map(lambda k: k in huerf_der).astype(bool)] if huerf_der else []
    # El formato es distinto si alguna clave cambia al quitarle los espacios por fuera y pasarla a mayúsculas
    distinto = any(tuple(x.strip().upper() for x in k) != k for k in si | sd)

    def importe(df, filas, cols):
        if not cols:
            return None
        return euros(sum((suma(df.loc[filas, c]) for c in cols), Decimal("0")))

    return {"izquierda": izq, "derecha": der, "clave": [f"{izq}.{c}" for c in clave_izq] + [f"{der}.{c}" for c in clave_der],
            "cardinalidad_esperada": cardinalidad, "supuesta": supuesta,
            "claves_izquierda": len(si), "claves_derecha": len(sd),
            "sin_pareja_izquierda": len(huerf_izq), "sin_pareja_derecha": len(huerf_der),
            "pct_sin_pareja_izquierda": pct(len(huerf_izq), len(si)), "pct_sin_pareja_derecha": pct(len(huerf_der), len(sd)),
            "claves_sin_pareja_izquierda": sorted("|".join(k) for k in huerf_izq),
            "claves_sin_pareja_derecha": sorted("|".join(k) for k in huerf_der),
            "filas_sin_pareja_izquierda": int(len(filas_izq)), "filas_sin_pareja_derecha": int(len(filas_der)),
            "euros_sin_pareja_izquierda": importe(df_izq, filas_izq, magnitud_hijo),
            "euros_sin_pareja_derecha": importe(df_der, filas_der, magnitud_maestro),
            "formato_distinto": bool(distinto),
            "sin_pareja_izquierda_tras_igualar": len(ki2 - kd2), "sin_pareja_derecha_tras_igualar": len(kd2 - ki2),
            "unica_en_maestro": bool(not kd.duplicated().any()), "nota": nota}


# =====================================================================================================================
# 5. El diagnóstico del caso
# =====================================================================================================================

def anadir(lista, **campos):
    """Añade un problema con todas sus claves; el identificador se pone al final."""
    base = {"bloque": "", "tabla": "", "columna": "", "resultado": "", "filas_afectadas": 0, "pct_filas": 0.0,
            "observacion": "", "posible_accion": "", "decision_de_negocio": False, "mueve_cifras": None}
    base.update(campos)
    lista.append(base)


def campos_dicc(dicc):
    """Ficha de cada columna del diccionario del origen, por (tabla, columna)."""
    return {(t["tabla"], c["columna"]): c for t in dicc["tablas"] for c in t["campos"]}


def bloque_inspeccion(t, dicc, fichas):
    """3.1: lo que el diccionario no trae, la cobertura temporal de cada tabla con fechas."""
    tablas = []
    for td in dicc["tablas"]:
        fechas = [{"columna": c["columna"], "minimo": c["minimo"], "maximo": c["maximo"]}
                  for c in td["campos"] if c["rol"] == "fecha"]
        tablas.append({"tabla": td["tabla"], "filas": td["filas"], "columnas": td["columnas_origen"],
                       "clave": td["clave"], "que_es_una_fila": td["que_es_una_fila"], "fechas": fechas})
    ex = t["extracto"]
    meses = sorted(ex["fichero"].str[-6:].unique())
    esperados = [f"{a}{m:02d}" for a in range(int(meses[0][:4]), int(meses[-1][:4]) + 1) for m in range(1, 13)]
    op = sorted(t["operacion_mensual"]["mes"].str[:7].str.replace("-", "").unique())
    return {"tablas": tablas,
            "cobertura": {"extracto_meses": len(meses), "extracto_desde": meses[0], "extracto_hasta": meses[-1],
                          "extracto_meses_que_faltan": [m for m in esperados if m not in meses],
                          "operacion_meses": len(op), "operacion_meses_que_faltan": [m for m in esperados if m not in op]}}


def bloque_estructura(t, fichas, cfg):
    """3.2: columnas vacías, casi vacías y constantes, forma de la tabla y nombres de columna."""
    vacias, casi, constantes, nom = [], [], [], []
    for (tabla, col), c in fichas.items():
        if not c["viene_en_el_origen"]:
            continue
        filas = len(t[tabla])
        if c["vacios"] == filas:
            vacias.append({"tabla": tabla, "columna": col})
        elif 100 * c["vacios"] / filas > cfg["casi_vacia_pct"]:
            casi.append({"tabla": tabla, "columna": col, "vacios": c["vacios"], "pct": pct(c["vacios"], filas)})
        if c["distintos"] == 1:
            constantes.append({"tabla": tabla, "columna": col, "valor": t[tabla][col].iloc[0]})
    for tabla, df in t.items():
        nom += [{"tabla": tabla, **x} for x in nombres([c for c in df.columns if c != "fichero" or tabla != "extracto"])]
    # Forma de la tabla: meses en columnas, columnas con dos datos y celdas anidadas
    meses_en_columnas = [tabla for tabla, df in t.items() if set(MESES) <= set(df.columns)]
    texto = t["extracto"]["texto"]
    con_mes = texto.str.contains(r"\b\d{2}/\d{4}\b", regex=True)
    con_factura = texto.str.contains(r"factura \d+", regex=True)
    anidadas = {tabla: int(df.apply(lambda s: s.str.match(r"^\s*[\[{]")).to_numpy().sum()) for tabla, df in t.items()}
    return {"columnas_vacias": vacias, "columnas_casi_vacias": casi, "columnas_constantes": constantes,
            "nombres_con_senales": [x for x in nom if x["senales"] or x["colision_con"]], "nombres": nom,
            "forma": {"meses_en_columnas": meses_en_columnas,
                      "texto_con_mes": {"filas": int(con_mes.sum()), "pct": pct(int(con_mes.sum()), len(texto))},
                      "texto_con_numero_de_factura": {"filas": int(con_factura.sum()), "pct": pct(int(con_factura.sum()), len(texto))},
                      "celdas_anidadas": sum(anidadas.values())},
            "columna_de_la_lectura": {"tabla": "extracto", "columna": "fichero",
                                      "motivo": "la añade la lectura con el nombre del fichero de cada apunte"}}


TOCA = {"texto": "str", "entero": "int", "decimal2": "float (Decimal para sumar)", "decimal3": "float (Decimal para sumar)",
        "decimal4": "float (Decimal para sumar)", "fecha": "datetime64"}


def bloque_tipos(t, fichas):
    """3.3: la tabla de tipos de cada columna (§6) con sus avisos."""
    salida = []
    for (tabla, col), c in fichas.items():
        serie = t[tabla][col]
        llenos = serie[serie.ne("")]
        toca = "str" if c["rol"] in ("codigo", "identificador", "clave") else TOCA.get(c["tipo_declarado"], "str")
        avisos = []
        distintos = set(llenos.str.lower().unique())
        if len(distintos) == 2 and distintos <= {"si", "no", "s", "n", "1", "0", "true", "false", "sí"}:
            avisos.append("booleano_enmascarado")
        if c["rol"] in ("codigo", "identificador") and len(llenos) and llenos.str.fullmatch(r"\d+").all():
            avisos.append("codigo_numerico")
        if c["rol"] == "fecha" and len(llenos) and llenos.str.fullmatch(r"\d+(\.\d+)?").any():
            n = pd.to_numeric(llenos, errors="coerce")
            if n.between(20000, 60000).any():
                avisos.append("fecha_excel")
        salida.append({"tabla": tabla, "columna": col, "leido": "str (lectura forzada a texto)",
                       "sin_forzar": c["tipo_que_infiere_pandas_sin_forzar"], "rol": c["rol"],
                       "declarado": c["tipo_declarado"], "toca": toca,
                       "pct_no_convierte": pct(c["no_convierte"], len(serie)),
                       "muestra": list(llenos.drop_duplicates().head(3)), "aviso": " | ".join(avisos)})
    return salida


def bloque_ausentes(t, fichas, dicc, cfg, problemas):
    """3.4: celdas vacías por columna, reparto por segmento, códigos de ausencia y vacíos por fila."""
    celdas = {tabla: {} for tabla in t}
    for (tabla, col), c in fichas.items():
        if c["viene_en_el_origen"]:
            celdas[tabla][col] = int(c["vacios"])
    total = sum(sum(v.values()) for v in celdas.values())

    # Reparto por segmento: en el extracto por año, mes, centro y clase; en las tablas maestras, la tabla es el segmento
    ex = t["extracto"]
    clases = t["clases_coste"]
    sin_centro_por_regla = set(clases.loc[clases["grupo"].isin(["proyecto", "balance"]), "clase_coste"])
    reparto = []
    for (tabla, col), n in [((tb, c), v) for tb, cols in celdas.items() for c, v in cols.items() if v > 0]:
        vacio = t[tabla][col].eq("")
        if tabla == "extracto":
            dims = {"año": ex["ejercicio"], "mes": ex["fichero"].str[-6:], "centro de coste": ex["centro_coste"],
                    "clase de coste": ex["clase_coste"]}
            if col == "centro_coste":
                dims.pop("centro de coste")
        else:
            dims = {"tabla": pd.Series(tabla, index=t[tabla].index)}
        r = veredicto_reparto(vacio, dims, cfg["segmento_minimo"], cfg["factor_concentracion"])
        r = {"tabla": tabla, "columna": col, **r, "explicacion": "", "es_problema": False}
        ficha = fichas[(tabla, col)]
        doc = ficha.get("vacio_documentado") or {}
        r["vacio_documentado"] = doc.get("texto")
        r["vacios_fuera_de_lo_documentado"] = doc.get("filas_que_incumplen")
        if tabla == "extracto" and col == "centro_coste":
            fuera = int((vacio & ~ex["clase_coste"].isin(sin_centro_por_regla)).sum())
            r["vacios_fuera_de_las_clases_de_proyecto_y_balance"] = fuera
            r["explicacion"] = ("forma del dato que fijan las reglas (§3): los apuntes a proyectos y las activaciones "
                                "no llevan centro. Fuera de las clases de proyecto y de balance hay "
                                f"{fuera} vacíos, así que la concentración por mes viene de los meses con más apuntes "
                                "de esas clases")
        elif r["veredicto"] == "no_se_puede_saber":
            r["explicacion"] = "ningún segmento llega al mínimo de filas"
        elif not r["umbral_alcanzable"]:
            r["explicacion"] = ("con más de la mitad de las filas vacías, el doble del porcentaje global pasa del 100 %: "
                                "ningún segmento puede concentrar por esta regla; el reparto se lee en los segmentos")
        reparto.append(r)

    # Códigos de ausencia: textos y espacios, fechas centinela y números en un extremo del rango
    codigos = []
    for tabla, df in t.items():
        for col in df.columns:
            for cod, n in codigos_texto(df[col]).items():
                codigos.append({"tabla": tabla, "columna": col, "codigo": cod, "tipo": "texto", "filas": n,
                                "pct_filas": pct(n, len(df)), "documentado": False, "coincide_con": "",
                                "mismas_filas_que": [], "explicacion": ""})
    for (tabla, col), c in fichas.items():
        if c["rol"] == "fecha":
            serie = t[tabla][col]
            for cod in FECHAS_CENTINELA + ["9999-12-31"]:
                n = int(serie.eq(cod).sum())
                if n:
                    doc = (tabla, col) == ("centros_coste", "valido_hasta") and cod == "9999-12-31"
                    codigos.append({"tabla": tabla, "columna": col, "codigo": cod, "tipo": "fecha", "filas": n,
                                    "pct_filas": pct(n, len(serie)), "documentado": bool(doc), "coincide_con": "",
                                    "mismas_filas_que": [],
                                    "explicacion": "«sin fin» (reglas de negocio §5)" if doc else ""})
        if c["rol"] != "magnitud":
            continue
        df = t[tabla]
        v = num(df[col])
        llenos = v.dropna()
        for extremo in sorted({llenos.min(), llenos.max()}):
            n = int(llenos.eq(extremo).sum())
            if 100 * n / len(df) < cfg["codigo_pct"]:
                continue
            forma = bool(extremo in (0, -1) or (float(extremo).is_integer() and abs(extremo) >= 9 and
                                                 set(str(int(abs(extremo)))) == {"9"}))
            sig = c.get("significado_cero") if extremo == 0 else None
            mascara = v.eq(extremo)
            mismas = [o for o in df.columns if o != col and fichas.get((tabla, o), {}).get("rol") == "magnitud"
                      and num(df[o]).eq(extremo).equals(mascara)]
            codigos.append({"tabla": tabla, "columna": col, "codigo": float(extremo), "tipo": "numerico",
                            "filas": n, "pct_filas": pct(n, len(df)), "forma_de_codigo": forma,
                            "documentado": bool(sig), "coincide_con": "", "mismas_filas_que": mismas,
                            "explicacion": (sig or {}).get("texto", "") if sig else
                            ("" if forma else "extremo de la columna sin forma de código (no es 0, −1 ni una serie de nueves)")})
    for x in codigos:
        if x["tipo"] == "numerico" and x["forma_de_codigo"] and not x["documentado"]:
            anadir(problemas, bloque="3.4", tabla=x["tabla"], columna=x["columna"],
                   resultado=f"el valor {x['codigo']} llega en {x['filas']} filas ({x['pct_filas']} %), en un extremo del rango",
                   filas_afectadas=x["filas"], pct_filas=x["pct_filas"],
                   observacion="ningún documento explica ese valor", posible_accion="preguntar si es un código de ausencia")
        if x["tipo"] == "texto":
            anadir(problemas, bloque="3.4", tabla=x["tabla"], columna=x["columna"],
                   resultado=f"«{x['codigo']}» en {x['filas']} filas", filas_afectadas=x["filas"], pct_filas=x["pct_filas"],
                   observacion="texto que puede ser una ausencia", posible_accion="preguntar si es una ausencia o una categoría")

    # Formas de vacío en los ficheros: comillas vacías que otra lectura podría tomar por un valor
    comillas = {}
    for spec in cfg["tablas"]:
        for ruta in sorted((Path(cfg["raiz"]) / cfg["raw"]).glob(spec["patron"])):
            n = ruta.read_text(encoding="utf-8").count('""')
            if n:
                comillas[ruta.name] = n

    # Vacíos por fila: con todas las columnas y sin las casi vacías
    # La definición aprobada (más de la mitad de las filas vacías) se aplica tabla a tabla
    casi = {tabla: [c for (tb, c), f in fichas.items() if tb == tabla and f["viene_en_el_origen"]
                    and 100 * f["vacios"] / len(df) > cfg["casi_vacia_pct"]] for tabla, df in t.items()}
    por_fila = []
    for tabla, df in t.items():
        origen = df.drop(columns=["fichero"]) if tabla == "extracto" else df
        por_fila.append({"tabla": tabla, **vacios_por_fila(origen, casi[tabla])})
    return {"celdas_vacias": {"total": total, "por_tabla": celdas,
                              "fuente": "diccionario del origen (vacíos por columna), las mismas celdas que pandas lee como nulo sin forzar el texto",
                              "comillas_vacias_en_los_ficheros": comillas},
            "nulos_por_segmento": reparto, "codigos_de_ausencia": codigos, "vacios_por_fila": por_fila,
            "casi_vacias": casi}


def bloque_duplicados(t, fichas):
    """3.5 y 3.6: duplicados exactos, sin identificadores, por clave, casi duplicados y lógicos; claves y grano."""
    salida = []
    sin_ids_extracto = ["id_apunte", "documento", "posicion"]
    for tabla, df in t.items():
        ids = sin_ids_extracto if tabla == "extracto" else \
            [c for c in df.columns if fichas.get((tabla, c), {}).get("rol") == "identificador"]
        clave = next(td["clave"] for td in DICC_TABLAS if td["tabla"] == tabla)
        logicos = []
        for c in df.columns:
            if fichas.get((tabla, c), {}).get("rol") in ("identificador", "texto_libre", "categorica", "clave"):
                logicos += [{"columna": c, "valores": g} for g in variantes_que_colapsan(df[c])]
        d = {"tabla": tabla, "exactos": int(df.duplicated().sum()),
             "exactos_sin_identificadores": int(df.drop(columns=ids).duplicated().sum()) if ids else None,
             "identificadores_quitados": ids, "clave": clave, "clave_unica": bool(not df.duplicated(subset=clave).any()),
             "por_clave": int(df.duplicated(subset=clave).sum()), "casi_duplicados": None, "logicos": len(logicos),
             "logicos_detalle": logicos}
        if tabla == "extracto":
            # Casi duplicados del plan (§3): misma clase, centro, mes e importe. Varias facturas de la misma clase en
            # el mismo mes son legítimas (reglas de negocio §5): se cuentan sin llamarlas error.
            grupo = ["clase_coste", "centro_coste", "fichero", "importe"]
            rep = df[df.duplicated(subset=grupo, keep=False)]
            d["casi_duplicados"] = int(len(rep))
            d["casi_duplicados_grupos"] = int(rep.groupby(grupo).ngroups) if len(rep) else 0
            d["casi_duplicados_por_origen"] = {k: int(v) for k, v in rep["origen"].value_counts().items()}
            # Si dentro de cada grupo cambia el elemento de proyecto, son cargos iguales a dos elementos distintos
            d["casi_duplicados_grupos_con_elementos_distintos"] = int(
                rep.groupby(grupo)["elemento_pep"].nunique().gt(1).sum()) if len(rep) else 0
            d["documento_y_posicion_unicos"] = bool(not df.duplicated(subset=["documento", "posicion"]).any())
        salida.append(d)
    return salida


def bloque_categoricas(t, fichas, dicc):
    """3.7: categorías raras del diccionario, variantes, espacios por fuera y texto con forma de orden."""
    raras = [{"tabla": r["tabla"], "columna": r["columna"], "categoria": r["categoria"], "filas": r["filas"],
              "pct": r["pct"], "de_diccionario": True, "documentada": r["documentada"]} for r in dicc["categorias_raras"]]
    variantes, espacios, ordenes = [], [], []
    for (tabla, col), c in fichas.items():
        if c["rol"] in ("categorica", "texto_libre", "clave", "booleana"):
            variantes += [{"tabla": tabla, "columna": col, "valores": g} for g in variantes_que_colapsan(t[tabla][col])]
            if c.get("espacios"):
                espacios.append({"tabla": tabla, "columna": col, "filas": c["espacios"]})
        if c["rol"] == "texto_libre":
            ordenes += [{"tabla": tabla, "columna": col, "fila": i} for i in instrucciones(t[tabla][col])]
    return {"categorias_raras": raras, "variantes": variantes, "espacios_por_fuera": espacios,
            "instrucciones_en_texto": ordenes}


def bloque_numericas(t, fichas, cfg, problemas):
    """3.3 y 3.8: escala, colas y atípicos de cada magnitud; el importe también por clase, el factor sin parada."""
    escalas, colas_l, outliers, magnitudes = [], [], [], []
    for (tabla, col), c in fichas.items():
        if c["rol"] != "magnitud":
            continue
        v = num(t[tabla][col])
        magnitudes.append({"tabla": tabla, "columna": col})
        e = escala(v)
        e.update({"tabla": tabla, "columna": col})
        escalas.append(e)
        colas_l.append({"tabla": tabla, "columna": col, **colas(v, cfg["colas"])})
        a = atipicos(v, cfg["iqr"], cfg["z"])
        marca_iqr, marca_z = a.pop("_marcas")
        outliers.append({"tabla": tabla, "columna": col, "grupo": "toda la columna", **a,
                         "_dos": list(v.dropna().index[(marca_iqr & marca_z).to_numpy()])})

    # El importe del extracto mezcla clases que no se comparan: también por clase de coste (plan §3)
    ex = t["extracto"]
    imp = num(ex["importe"])
    for clase in sorted(ex["clase_coste"].unique()):
        sub = imp[ex["clase_coste"].eq(clase)]
        a = atipicos(sub, cfg["iqr"], cfg["z"])
        marca_iqr, marca_z = a.pop("_marcas")
        marcados = ex.loc[sub.index[(marca_iqr | marca_z).to_numpy()], ["id_apunte", "fichero", "importe", "origen"]]
        outliers.append({"tabla": "extracto", "columna": "importe", "grupo": f"clase {clase}", **a,
                         "marcados": marcados.to_dict("records"), "_dos": list(sub.index[(marca_iqr & marca_z).to_numpy()])})

    # El factor de carga, en los 24 meses (arriba) y en los 20 sin parada; junio de 2025 contra los otros 19
    op = t["operacion_mensual"]
    factor = num(op["factor_carga"])
    sin_parada = op["dias_parada"].eq("0")
    a = atipicos(factor[sin_parada], cfg["iqr"], cfg["z"])
    marca_iqr, marca_z = a.pop("_marcas")
    outliers.append({"tabla": "operacion_mensual", "columna": "factor_carga", "grupo": "meses sin parada", **a,
                     "marcados": op.loc[factor[sin_parada].index[(marca_iqr | marca_z).to_numpy()], ["mes", "factor_carga"]].to_dict("records"),
                     "_dos": list(factor[sin_parada].index[(marca_iqr & marca_z).to_numpy()])})
    for o in outliers:
        o["explicacion"] = explicar_atipicos(o, t, outliers) if o["los_dos"] else ""
    return {"escala": escalas, "colas": colas_l, "outliers": outliers, "magnitudes": magnitudes}


def explicar_atipicos(o, t, outliers):
    """Explicación medida de los valores que marcan los dos métodos; vacía si ninguna regla del caso los explica.
    Un atípico no es un error: se busca antes si lo explica lo que mide la columna."""
    ex, op = t["extracto"], t["operacion_mensual"]
    filas = o["_dos"]
    con_parada = set(op.index[op["dias_parada"].ne("0")])
    factor_raro = next((set(x["_dos"]) for x in outliers if x["grupo"] == "meses sin parada"), set())
    meses_raros = set(op.loc[sorted(con_parada | factor_raro), "mes"].str[:7].str.replace("-", ""))
    if o["tabla"] == "operacion_mensual" and set(filas) <= con_parada | factor_raro:
        return ("los valores marcados son de meses con parada o de junio de 2025 (cuestión del factor de carga): "
                "la operación sigue a las horas disponibles y al factor del mes")
    if o["tabla"] == "extracto" and o["grupo"] == "toda la columna":
        return "la columna mezcla clases que no se comparan (plan §3); se mide también clase a clase"
    if o["tabla"] == "extracto" and o["grupo"] in (f"clase {c}" for c in VARIABLES) and \
            set(ex.loc[filas, "fichero"].str[-6:]) <= meses_raros:
        return ("los meses marcados son meses con parada o junio de 2025: las partidas variables siguen a los MWh del mes "
                "(reglas de negocio §4)")
    if o["tabla"] == "extracto" and o["grupo"] == "clase CL10":
        # Cada certificación cubre unos días; el importe por día de cada elemento no cambia
        dias = ex["texto"].str.extract(r"(\d{2})/(\d{2}) a (\d{2})/(\d{2})/(\d{4})")
        if dias.notna().all(axis=1).loc[ex["clase_coste"].eq("CL10")].all():
            n = dias[2].astype(float) - dias[0].astype(float) + 1
            por_dia = (num(ex["importe"]) / n)[ex["clase_coste"].eq("CL10")]
            por_proyecto = por_dia.groupby(ex["proyecto"]).nunique()
            if por_proyecto.eq(1).all():
                return ("cada certificación de la recarga cubre los días de su texto; el importe por día es fijo en cada "
                        "proyecto: " + ", ".join(f"{p} {euros(Decimal(str(v)))} €" for p, v in por_dia.groupby(ex['proyecto']).first().items()))
    if o["tabla"] == "extracto" and o["grupo"] in ("clase CL12", "clase CL13"):
        imp = ex["importe"]
        moda = imp.groupby(ex["activo"]).agg(lambda s: s.mode().iloc[0])
        if all(imp[i] == moda[ex.at[i, "activo"]] for i in filas):
            return "cada activo tiene su cuota mensual: los valores marcados son la cuota de su activo"
    if o["tabla"] in ("amortizacion_fiscal", "activos_fijos"):
        act = t["activos_fijos"].set_index("activo")
        tabla = t[o["tabla"]]
        if set(tabla.loc[filas, "activo"].map(act["clase"])) == {"instalacion"}:
            return ("los valores marcados son de la instalación entera, una clase de activo distinta de las inversiones y "
                    "las revisiones (reglas de negocio §3)")
        if o["columna"] != "coste":
            ratio = num(tabla[o["columna"]]) / tabla["activo"].map(act["coste"]).map(float)
            r = atipicos(ratio, o["limite_iqr"], o["limite_z"])
            r.pop("_marcas")
            if r["los_dos"] == 0:
                return ("la escala sigue al coste de cada activo: en proporción a su coste no queda ningún valor marcado "
                        "por los dos métodos")
    return ""


def bloque_fechas(t, fichas, fecha):
    """3.9: mínimo y máximo, no válidas, convención demostrada, futuras y cobertura; el horizonte es la fecha de
    cierre."""
    salida = []
    horizonte = pd.Timestamp(fecha)
    for (tabla, col), c in fichas.items():
        if c["rol"] != "fecha":
            continue
        serie = t[tabla][col]
        llenas = serie[serie.ne("")]
        f = fec(llenas)
        iso = llenas.str.fullmatch(r"\d{4}-\d{2}-\d{2}")
        dia_mayor_12 = int((llenas.str[8:10].astype(int) > 12).sum()) if iso.all() else 0
        futuras = int((f > horizonte).sum())
        es_real = (tabla, col) in FECHAS_DEL_REAL
        salida.append({"tabla": tabla, "columna": col, "minimo": c["minimo"], "maximo": c["maximo"],
                       "no_validas": int(f.isna().sum()), "convencion": "aaaa-mm-dd",
                       "demostrada": bool(iso.all() and dia_mayor_12 > 0), "valores_con_dia_mayor_que_12": dia_mayor_12,
                       "documentada": "data/raw/README.md: fechas aaaa-mm-dd",
                       "posteriores_al_horizonte": futuras, "horizonte_aplica": es_real,
                       "explicacion_futuras": FECHAS_EXPLICADAS.get((tabla, col), "") if futuras and not es_real else ""})
    return salida


# 5.1 Reglas que ya deciden (plan §7) y las de las reglas de negocio con su cifra
def dias_en(intervalo, anio, mes):
    """Días de un intervalo de fechas que caen en un mes."""
    ini, fin = intervalo
    primero, ultimo = date(anio, mes, 1), date(anio, mes, calendar.monthrange(anio, mes)[1])
    a, b = max(ini, primero), min(fin, ultimo)
    return (b - a).days + 1 if a <= b else 0


def tarifa_vigente(dia):
    """Tarifa de Enresa de la norma vigente en un día, por el coeficiente de la central."""
    vigente = [t for desde, t in TARIFA_ENRESA if desde <= dia][-1]
    return (vigente * COEFICIENTE_ENRESA).quantize(Decimal("0.0001"))


def regla(id_, texto, fuente, total, en_contra, por_anio_=None, detalle="", medible=True, ref=""):
    """Una regla con su cifra: filas o unidades comprobadas y cuántas la incumplen, por año si la tabla tiene fecha."""
    return {"id": id_, "regla": texto, "fuente": fuente, "medible": medible, "total": total,
            "filas_en_contra": en_contra, "por_anio": por_anio_, "detalle": detalle, "se_comprueba_en": ref}


def reglas_de_negocio(t, fichas, referencia):
    """Las reglas de negocio que se pueden comprobar en los datos, cada una con su cifra; las de análisis, sin ella.

    Se miden a la fecha de cierre, `referencia` (reglas de negocio §5): lo que es de un año entero, como la tabla fiscal, solo en los años
    cerrados; lo que pasa al terminar un proyecto o al dar de alta un activo, solo si ya pasó a esa fecha."""
    ex, op = t["extracto"], t["operacion_mensual"]
    anio = ex["ejercicio"]
    mes = ex["fichero"].str[-6:]
    fecha = fec(ex["fecha_contabilizacion"])
    imp = [Decimal(x) for x in ex["importe"]]
    tc, te = ex["centro_coste"].ne(""), ex["elemento_pep"].ne("")
    activ = ex["origen"].eq("activacion")
    proy = t["proyectos"].set_index("proyecto")
    cent = t["centros_coste"].set_index("centro_coste")
    jer = t["jerarquia_centros"]
    R = []

    mal = (tc & te) | (~tc & ~te & ~activ)
    R.append(regla("RN-01", "cada apunte de gasto va a un solo objeto: un centro o un elemento de proyecto, nunca a los dos ni a ninguno",
                   "reglas de negocio §3", len(ex), int(mal.sum()), por_anio(mal, anio),
                   f"con los dos {int((tc & te).sum())}; sin ninguno {int((~tc & ~te).sum())}, de ellos activaciones {int((~tc & ~te & activ).sum())}"))
    mal = activ & (tc | te)
    R.append(regla("RN-02", "una activación no lleva objeto de coste", "reglas de negocio §3", int(activ.sum()), int(mal.sum()), por_anio(mal, anio)))
    nodos = set(jer.loc[jer["tipo"].ne("centro"), "nodo"])
    mal = ex["centro_coste"].isin(nodos)
    R.append(regla("RN-03", "los nodos del árbol solo agrupan: no reciben apuntes", "reglas de negocio §3", int(tc.sum()), int(mal.sum()), por_anio(mal, anio)))
    creados = set(proy.index[proy["estado"].eq("creado")])
    mal = ex["proyecto"].isin(creados)
    R.append(regla("RN-04", "un proyecto creado no admite apuntes", "reglas de negocio §3", int(te.sum()), int(mal.sum()), por_anio(mal, anio),
                   f"proyectos creados: {', '.join(sorted(creados))}"))
    lib = fec(ex["proyecto"].map(proy["fecha_liberacion"]).fillna(""))
    fin = fec(ex["proyecto"].map(proy["fecha_fin"]).fillna(""))
    mal = te & ((fecha < lib) | (fecha > fin))
    R.append(regla("RN-05", "un apunte a un proyecto cae entre su fecha de liberación y su fecha de fin", "reglas de negocio §5",
                   int(te.sum()), int(mal.sum()), por_anio(mal, anio)))
    desde = fec(ex["centro_coste"].map(cent["valido_desde"]).fillna(""))
    hasta = fec(ex["centro_coste"].map(cent["valido_hasta"]).fillna(""))
    mal = tc & ((fecha < desde) | (fecha > hasta))
    R.append(regla("RN-06", "un apunte a un centro cae dentro de la validez del centro", "reglas de negocio §5", int(tc.sum()),
                   int(mal.sum()), por_anio(mal, anio)))

    # Devengos de las partidas variables solo en los meses con producción; las tres fijas, todos los meses
    meses_op = op["mes"].str[:7].str.replace("-", "")
    mwh = dict(zip(meses_op, [Decimal(x) for x in op["mwh_brutos"]]))
    presentes = set(zip(mes, ex["clase_coste"]))
    meses = sorted(set(mes))
    mal_var = [(m, c) for m in meses for c in VARIABLES if ((m, c) in presentes) != (mwh.get(m, Decimal(0)) > 0)]
    sin_var = sorted({m for m in meses for c in VARIABLES if (m, c) not in presentes})
    R.append(regla("RN-07", "un mes sin producción no tiene devengos de Enresa, ecotasa, impuesto del 7 % ni combustible; un mes con producción los tiene",
                   "reglas de negocio §5 y R8", len(meses) * len(VARIABLES), len(mal_var),
                   {a: sum(1 for m, _ in mal_var if m[:4] == a) for a in sorted({m[:4] for m in meses})},
                   f"meses con cada partida variable: " + ", ".join(f"{c} {sum(1 for m in meses if (m, c) in presentes)}" for c in VARIABLES)
                   + f"; meses sin ellas: {', '.join(sin_var)}"))
    mal_fijo = [(m, c) for m in meses for c in TODOS_LOS_MESES if (m, c) not in presentes]
    R.append(regla("RN-08", "el impuesto sobre el combustible gastado, la dozava del CSN y la amortización están todos los meses",
                   "reglas de negocio §5 y R8", len(meses) * len(TODOS_LOS_MESES), len(mal_fijo),
                   {a: sum(1 for m, _ in mal_fijo if m[:4] == a) for a in sorted({m[:4] for m in meses})},
                   ", ".join(f"{c} en {sum(1 for m in meses if (m, c) in presentes)} meses" for c in TODOS_LOS_MESES)))

    # Tarifa de Enresa: el importe del mes entre sus MWh, a cuatro decimales con la mitad hacia arriba
    enresa = ex[ex["clase_coste"].eq("CL01")]
    tarifas, mal_t = {}, []
    for m, g in enresa.groupby(enresa["fichero"].str[-6:]):
        t_mes = (suma(g["importe"]) / mwh[m]).quantize(Decimal("0.0001"), ROUND_HALF_UP)
        esperada = tarifa_vigente(date(int(m[:4]), int(m[4:]), 1))
        tarifas.setdefault("hasta_jun_2024" if m <= "202406" else "desde_jul_2024", set()).add(str(t_mes))
        if t_mes != esperada:
            mal_t.append(m)
    R.append(regla("RN-09", "la tarifa de Enresa cambia el 01/07/2024: 7,98 y 10,36 €/MWh por el coeficiente 0,99", "reglas de negocio §5",
                   int(enresa["fichero"].nunique()), len(mal_t), {a: sum(1 for m in mal_t if m[:4] == a) for a in ("2024", "2025")},
                   "; ".join(f"{'hasta junio de 2024' if k == 'hasta_jun_2024' else 'desde julio de 2024'}: "
                             f"{', '.join(x.replace('.', ',') for x in sorted(v))} €/MWh" for k, v in tarifas.items())))
    R[-1]["tarifas"] = {k: sorted(v) for k, v in tarifas.items()}

    # Paradas: los días de la operación son los de las recargas reales; la presupuestada de 2025 sale del presupuesto
    dias_op = dict(zip(meses_op, op["dias_parada"].astype(int)))
    mal_p = [m for m in meses_op if dias_op[m] != sum(dias_en(r, int(m[:4]), int(m[4:])) for r in RECARGAS_REALES)]
    dias_anio = {a: int(sum(v for m, v in dias_op.items() if m[:4] == a)) for a in sorted({m[:4] for m in meses_op})}
    R.append(regla("RN-10", "una parada se fecha de su primer a su último día parado: del 01/03/2024 al 07/04/2024 y del 15/09/2025 al 26/10/2025",
                   "reglas de negocio §5", len(meses_op), len(mal_p), {a: sum(1 for m in mal_p if m[:4] == a) for a in dias_anio},
                   "días de parada por año: " + ", ".join(f"{a} {d}" for a, d in dias_anio.items())))
    p25 = t["presupuesto_gasto_2025"]
    fila = p25[p25["clase_coste"].eq("CL01")]
    dias_presu, mal_pp = 0, []
    for i, m in enumerate(MESES, start=1):
        horas = Decimal(fila[m].iloc[0]) / TARIFA_ENRESA_PRESUPUESTO / FACTOR_PRESUPUESTO / POTENCIA_MW
        parados = calendar.monthrange(2025, i)[1] - horas / 24
        dias_presu += parados
        if parados != dias_en(PARADA_PRESUPUESTADA_2025, 2025, i):
            mal_pp.append(m)
    R.append(regla("RN-11", "la parada de 2025 se presupuestó del 15/09 al 19/10/2025 (35 días): se lee en el presupuesto de Enresa",
                   "reglas de negocio §5 y R3", 12, len(mal_pp), {"2025": len(mal_pp)},
                   f"días de parada que da el presupuesto de Enresa de 2025: {dias_presu.normalize()}"))
    mal = ex["moneda"].ne("EUR")
    R.append(regla("RN-12", "los importes van en euros", "reglas de negocio §6", len(ex), int(mal.sum()), por_anio(mal, anio)))

    # Una liquidación deja el proyecto a cero: saldo acumulado de cada elemento al cierre de cada mes con movimiento
    pep = ex[te].assign(_imp=[imp[i] for i in ex.index[te]], _mes=mes[te])
    saldos, mal_s = 0, []
    for elem, g in pep.groupby("elemento_pep"):
        acumulado = Decimal("0")
        for m, gm in g.groupby("_mes"):
            acumulado += sum(gm["_imp"], Decimal("0"))
            saldos += 1
            if acumulado != 0:
                mal_s.append((elem, m))
    R.append(regla("RN-13", "una liquidación deja el proyecto a cero: saldo de cada elemento al cierre de cada mes con movimiento",
                   "reglas de negocio §5", saldos, len(mal_s), {a: sum(1 for _, m in mal_s if m[:4] == a) for a in ("2024", "2025")},
                   f"{saldos} combinaciones de elemento y mes"))

    # El cierre del mes (R8): los seis controles. Los meses esperados van del primero del real al de la fecha de cierre
    primero = date(*PRIMER_MES_DEL_REAL, 1)
    meses_esperados = [f"{a}{m:02d}" for a in range(primero.year, referencia.year + 1) for m in range(1, 13)
                       if primero <= date(a, m, 1) <= referencia]
    faltan = [m for m in meses_esperados if m not in meses]
    R.append(regla("RN-14", "cierre del mes 1: está el extracto de cada mes", "reglas R8", len(meses_esperados), len(faltan),
                   {a: sum(1 for m in faltan if m[:4] == a) for a in ("2024", "2025")}))
    R.append(regla("RN-15", "cierre del mes 2: están los devengos del mes", "reglas R8", None, None, medible=True,
                   ref="RN-07 y RN-08"))
    R.append(regla("RN-16", "cierre del mes 3: ningún apunte de gasto va sin objeto", "reglas R8", None, None, ref="RN-01"))
    recargas = [p for p in proy.index if proy.loc[p, "tipo"] == "recarga"]
    mal_r, det_r = [], []
    for p in recargas:
        liq = pep[pep["proyecto"].eq(p) & pep["clase_coste"].eq("CL20")]
        total_liq = sum(liq["_imp"], Decimal("0"))
        mant = sum(liq.loc[liq["elemento_pep"].str.endswith("-MANT"), "_imp"], Decimal("0"))
        saldo = sum(pep.loc[pep["proyecto"].eq(p), "_imp"], Decimal("0"))
        parte = (mant / total_liq) if total_liq else None
        det_r.append(f"{p}: liquidado {es(euros(-total_liq))} €, a mantenimiento el {es(float(parte) * 100 if parte is not None else None)} %, "
                     f"saldo final {es(euros(saldo))} €")
        if saldo != 0 or parte != Decimal("0.5"):
            mal_r.append(p)
    anio_proy = proy["fecha_liberacion"].str[:4]
    R.append(regla("RN-17", "cierre del mes 4: cada recarga terminada se liquida entera, la mitad a gasto y la mitad a activo en curso",
                   "reglas R8 y §3", len(recargas), len(mal_r),
                   {a: sum(1 for p in mal_r if anio_proy[p] == a) for a in sorted({anio_proy[p] for p in recargas})},
                   "; ".join(det_r)))
    bajas = ex[ex["clase_coste"].eq("CL14")]
    inicio_recarga = {r[0].year: f"{r[0].year}{r[0].month:02d}" for r in RECARGAS_REALES}
    mal_b = [i for i, b in bajas.iterrows() if b["fichero"][-6:] != inicio_recarga.get(int(b["ejercicio"]))]
    R.append(regla("RN-18", "cierre del mes 5: la revisión anterior se da de baja el mes de la recarga siguiente", "reglas R8 y §5",
                   len(bajas), len(mal_b), por_anio(pd.Series(bajas.index.isin(mal_b), index=bajas.index), bajas["ejercicio"]),
                   "; ".join(f"{b['activo']} en {b['fichero'][-6:]}" for _, b in bajas.iterrows())))
    act = t["activos_fijos"].set_index("activo")
    # Una inversión está terminada si su fecha de fin es la de cierre o anterior: la que acaba después aún no ha pasado
    # a activo, aunque el maestro llegue con su estado final
    inversiones = [p for p in proy.index if proy.loc[p, "tipo"] == "inversion" and proy.loc[p, "estado"] == "cerrado"
                   and date.fromisoformat(proy.loc[p, "fecha_fin"]) <= referencia]
    mal_i = [p for p in inversiones if p not in act.index or
             suma(ex.loc[activ & ex["activo"].eq(p), "importe"]) != Decimal(act.loc[p, "coste"])]
    R.append(regla("RN-19", "cierre del mes 6: cada proyecto de inversión terminado ha pasado a activo", "reglas R8",
                   len(inversiones), len(mal_i),
                   {a: sum(1 for p in mal_i if anio_proy[p] == a) for a in sorted({anio_proy[p] for p in inversiones})},
                   ", ".join(inversiones)))

    # La amortización contable y la fiscal (R9). La tabla fiscal es anual: se concilia en los años cerrados enteros a
    # la fecha de cierre (reglas de negocio §5)
    cerrados = {a for a in set(anio) | set(t["amortizacion_fiscal"]["ejercicio"])
                if fecha_cierre.anio_cerrado(referencia, int(a))}
    amort = ex[ex["clase_coste"].isin(["CL12", "CL13"])]
    por_par = {k: suma(g["importe"]) for k, g in amort[amort["ejercicio"].isin(cerrados)].groupby(["activo", "ejercicio"])}
    fis = t["amortizacion_fiscal"]
    pares = list(zip(fis["activo"], fis["ejercicio"]))
    fis_c = fis[fis["ejercicio"].isin(cerrados)]
    pares_c = list(zip(fis_c["activo"], fis_c["ejercicio"]))
    mal_a = [k for k, c in zip(pares_c, fis_c["contable"]) if por_par.get(k, Decimal("0")) != Decimal(c)]
    sobran = [k for k in por_par if k not in pares_c]
    R.append(regla("RN-20", "la amortización del extracto (CL12 y CL13) de cada activo y año es la contable de la tabla fiscal",
                   "reglas R9; ficha, pregunta 2", len(pares_c), len(mal_a) + len(sobran),
                   {a: sum(1 for k in mal_a + sobran if k[1] == a) for a in sorted(fis_c["ejercicio"].unique())},
                   f"{len(pares_c)} pares de los años cerrados; del extracto sin fila fiscal {len(sobran)}"))
    coste = act["coste"].map(Decimal)
    mal_f = [k for k, fm in zip(pares, fis["fiscal_maxima"])
             if Decimal(fm) != (coste[k[0]] * FISCAL_MAXIMA_PCT).quantize(Decimal("0.01"), ROUND_HALF_UP)]
    R.append(regla("RN-21", "la amortización fiscal máxima es el 3 % del coste del activo", "reglas R9; diccionario de la organización",
                   len(pares), len(mal_f), {a: sum(1 for k in mal_f if k[1] == a) for a in sorted(fis["ejercicio"].unique())}))
    # Las activaciones de un activo suman su coste cuando ya está dado de alta a la fecha de cierre
    activados = sorted(a for a in ex.loc[activ, "activo"].unique() if date.fromisoformat(act.loc[a, "fecha_alta"]) <= referencia)
    mal_c = [a for a in activados if suma(ex.loc[activ & ex["activo"].eq(a), "importe"]) != coste[a]]
    anio_alta = act["fecha_alta"].str[:4]
    R.append(regla("RN-22", "las activaciones de cada activo suman su coste", "reglas R9 y §3", len(activados), len(mal_c),
                   {a: sum(1 for x in mal_c if anio_alta[x] == a) for a in sorted({anio_alta[x] for x in activados})},
                   ", ".join(activados)))
    mal = ex["clase_coste"].isin(["CL12", "CL13"]) & pd.Series([x < 0 for x in imp], index=ex.index)
    R.append(regla("RN-23", "la amortización nunca sale negativa", "reglas R9", len(amort), int(mal.sum()), por_anio(mal, anio)))

    # Vacíos documentados: los comprobó el diccionario del origen en los dos sentidos
    for (tabla, col), c in fichas.items():
        doc = c.get("vacio_documentado")
        if doc:
            R.append(regla(f"RN-V-{tabla}.{col}", doc["texto"], doc["procedencia"] + "; comprobado en el diccionario del origen",
                           len(t[tabla]), doc["filas_que_incumplen"], None))

    # Las reglas de análisis no son una propiedad de los datos que llegan: no tienen cifra aquí
    for id_, texto in [("R1", "umbral de explicación"), ("R2", "la recarga se explica siempre"), ("R3", "presupuesto flexible"),
                       ("R4", "los cuatro tipos de desviación"), ("R5", "la cifra que mide valor"),
                       ("R6", "la desviación de la recarga"), ("R7", "la energía que no se produjo"),
                       ("R10-metodo", "presupuesto de 2026 por inductor y tarifa"), ("R11", "quién responde"),
                       ("R12", "segunda vía"), ("§5", "un vacío no se rellena; lo cargado a un proyecto no es gasto hasta que se liquida")]:
        R.append(regla(f"RN-{id_}", texto, f"reglas de negocio {id_}", None, None, medible=False,
                       detalle="criterio de análisis o de tratamiento: no se mide en los datos que llegan"))
    R.append(regla("RN-R10", "los presupuestos llegan con los meses en columnas: misma suma antes y después de pasarlos a filas",
                   "reglas R10; datos necesarios §3", None, None, ref="cuadre de la carga"))
    return R, {"tarifas": {k: sorted(v) for k, v in tarifas.items()}, "dias_parada": dias_anio, "saldos": saldos,
               "saldos_mal": len(mal_s), "pares": len(pares_c), "pares_mal": len(mal_a) + len(sobran),
               "fiscal_mal": len(mal_f), "meses": meses, "presentes": presentes}


def afirmaciones_diccionario(t, dicc):
    """Las afirmaciones del diccionario de la organización, rehechas fila a fila para tener su cifra por año, y su
    total comparado con el que midió el diccionario del origen."""
    op, fis, ex = t["operacion_mensual"], t["amortizacion_fiscal"], t["extracto"]
    anio_op = op["mes"].str[:4]
    dias = op["mes"].map(lambda s: calendar.monthrange(int(s[:4]), int(s[5:7]))[1])
    marcas = {}
    marcas["horas_disponibles"] = (op["horas_disponibles"].astype(int).ne(dias * 24 - 24 * op["dias_parada"].astype(int)), anio_op)
    calc = pd.Series([(Decimal(1000) * Decimal(h) * Decimal(f)).quantize(Decimal("0.001"), "ROUND_FLOOR")
                      for h, f in zip(op["horas_disponibles"], op["factor_carga"])], index=op.index)
    marcas["mwh_brutos"] = (pd.Series([c != Decimal(m) for c, m in zip(calc, op["mwh_brutos"])], index=op.index), anio_op)
    marcas["valor_energia"] = (pd.Series([(Decimal(m) * Decimal(p)).quantize(Decimal("0.01"), ROUND_HALF_UP) != Decimal(v)
                                          for m, p, v in zip(op["mwh_brutos"], op["precio_eur_mwh"], op["valor_energia"])],
                                         index=op.index), anio_op)
    marcas["factor_carga"] = (op["horas_disponibles"].eq("0") & op["factor_carga"].ne(""), anio_op)
    marcas["ajuste"] = (pd.Series([Decimal(c) - Decimal(f) != Decimal(a) for c, f, a in
                                   zip(fis["contable"], fis["fiscal"], fis["ajuste"])], index=fis.index), fis["ejercicio"])
    marcas["fiscal|la menor de la contable y la máxima"] = (pd.Series(
        [min(Decimal(c), Decimal(x)) != Decimal(f) for c, x, f in zip(fis["contable"], fis["fiscal_maxima"], fis["fiscal"])],
        index=fis.index), fis["ejercicio"])
    acumulado, mal = {}, []
    for i in fis.sort_values(["activo", "ejercicio"]).index:
        ca, fa = acumulado.get(fis.at[i, "activo"], (Decimal(0), Decimal(0)))
        ca, fa = ca + Decimal(fis.at[i, "contable"]), fa + Decimal(fis.at[i, "fiscal"])
        acumulado[fis.at[i, "activo"]] = (ca, fa)
        mal.append((i, fa > ca))
    marcas["fiscal|sin pasar de la contable acumulada"] = (pd.Series(dict(mal)).reindex(fis.index), fis["ejercicio"])
    anio = ex["ejercicio"]
    marcas["periodo"] = (~ex["periodo"].isin([str(i) for i in range(1, 13)]), anio)
    marcas["ejercicio|periodo"] = (ex["ejercicio"].ne(ex["fecha_contabilizacion"].str[:4]) |
                                  ex["periodo"].astype(int).ne(ex["fecha_contabilizacion"].str[5:7].astype(int)), anio)
    marcas["fecha_contabilizacion"] = (ex["fichero"].str[-6:].ne(ex["fecha_contabilizacion"].str[:7].str.replace("-", "")), anio)
    ids = ex["id_apunte"].astype(int)
    marcas["id_apunte"] = (ids.duplicated(), anio)
    n = ex.groupby("fichero").size()
    marcas["fichero"] = (ex["fichero"].isin(n[(n < 30) | (n > 49)].index), anio)

    salida = []
    for d in dicc["comprobaciones_declaradas"]:
        clave = "|".join(d["columnas"])
        if clave == "fiscal":
            clave = f"fiscal|{d['regla']}"
        mascara, anios = marcas[clave]
        mascara = mascara.astype(bool)
        if clave == "id_apunte":
            huecos = len(set(range(ids.min(), ids.max() + 1)) - set(ids))
            propias = int(mascara.sum()) + huecos
        elif clave == "fichero":
            propias = int(len(n[(n < 30) | (n > 49)]))
        else:
            propias = int(mascara.sum())
        salida.append({"tabla": d["tabla"], "columnas": d["columnas"], "afirmacion": d["regla"],
                       "procedencia": d["procedencia"], "filas_en_contra": propias,
                       "por_anio": {str(a): int(mascara[anios.eq(a)].sum()) for a in sorted(anios.unique())},
                       "diccionario_del_origen": d["filas_que_incumplen"],
                       "coincide": bool(propias == d["filas_que_incumplen"]), "detalle": d.get("detalle", "")})
    return salida


def _fila_en_contra(R, prefijo, n, tabla, columnas, texto, fuente, total, mal, anios=None, filas=None, clave="regla"):
    """Añade a R una comprobación con sus filas en contra, su reparto por año y las filas que la incumplen."""
    filas = filas if filas is not None else [int(i) for i in mal[mal].index] if hasattr(mal, "index") else []
    R.append({"id": f"{prefijo}-{n:02d}", "tabla": tabla, "columnas": columnas, clave: texto, "fuente": fuente,
              "total": total, "filas_que_incumplen": int(mal.sum()) if hasattr(mal, "sum") else len(mal),
              "por_anio": por_anio(mal, anios) if anios is not None else None, "filas": filas})
    return R[-1]


def comprobaciones_basicas(t):
    """Las ocho comprobaciones básicas de que un dato es posible: no son reglas de negocio ni se aprueban. Una fila en
    contra es un dato imposible que llegó mal, y el script para con ERROR (bloques 3.9 y 3.10 del método)."""
    cen, pro, act, op = t["centros_coste"], t["proyectos"], t["activos_fijos"], t["operacion_mensual"]
    elem, presu = t["elementos_pep"], t["presupuesto_proyectos"]
    fuente = "comprobación básica de calidad (bloques 3.9 y 3.10): un dato que no puede ser"
    R = []

    def nueva(n, tabla, columnas, texto, total, mal, anios=None, filas=None):
        _fila_en_contra(R, "CB", n, tabla, columnas, texto, fuente, total, mal, anios, filas, clave="comprobacion")

    # Fechas relacionadas que no casan (3.9): lo que empieza tiene que empezar antes de acabar
    nueva(1, "centros_coste", ["valido_desde", "valido_hasta"], "la validez de un centro empieza antes de acabar",
          len(cen), fec(cen["valido_desde"]) >= fec(cen["valido_hasta"]), cen["valido_desde"].str[:4])
    # Las tablas maestras con fecha se reparten por el año de su primera fecha
    anio_pro = pro["fecha_liberacion"].str[:4]
    nueva(2, "proyectos", ["fecha_liberacion", "fecha_fin"], "un proyecto se libera antes de su fecha de fin",
          len(pro), fec(pro["fecha_liberacion"]) >= fec(pro["fecha_fin"]), anio_pro)
    # Un activo no puede tener amortizado o pendiente más de lo que costó
    coste = num(act["coste"])
    nueva(3, "activos_fijos", ["pendiente_1_1_2024", "fiscal_acumulada_1_1_2024", "coste"],
          "lo pendiente de amortizar y la amortización fiscal acumulada de un activo no pasan de su coste", len(act),
          (num(act["pendiente_1_1_2024"]) > coste) | (num(act["fiscal_acumulada_1_1_2024"]) > coste),
          act["fecha_alta"].str[:4])
    # Rangos físicos de la operación: un factor fuera de 0 a 1 o un precio no positivo no existen
    f = num(op["factor_carga"])
    anio_op = op["mes"].str[:4]
    nueva(4, "operacion_mensual", ["factor_carga", "precio_eur_mwh"],
          "el factor de carga está entre 0 y 1; el precio de la energía es positivo", len(op),
          (f < 0) | (f > 1) | (num(op["precio_eur_mwh"]) <= 0), anio_op)
    dias_mes = op["mes"].map(lambda s: calendar.monthrange(int(s[:4]), int(s[5:7]))[1])
    nueva(5, "operacion_mensual", ["dias_parada", "mes"], "los días de parada de un mes no pasan de los días de ese mes",
          len(op), op["dias_parada"].astype(int) > dias_mes, anio_op)
    # Las partes de un todo suman el todo
    porcentajes = elem.assign(_p=elem["porcentaje"].astype(int)).groupby("proyecto")["_p"].sum()
    mal_p = porcentajes.ne(100)
    nueva(6, "elementos_pep", ["proyecto", "porcentaje"], "los porcentajes de los elementos de un proyecto suman 100",
          len(porcentajes), mal_p, pd.Series(porcentajes.index.map(dict(zip(pro["proyecto"], anio_pro))), index=porcentajes.index),
          filas=[str(p) for p in mal_p[mal_p].index])
    por_proyecto = {p: sum((suma(g[m]) for m in MESES), Decimal("0")) for p, g in presu.groupby("proyecto")}
    total_pro = dict(zip(pro["proyecto"], pro["presupuesto"].map(Decimal)))
    mal_pr = pd.Series({p: v != total_pro.get(p) for p, v in por_proyecto.items()})
    nueva(7, "presupuesto_proyectos", ["proyecto", "ene a dic", "proyectos.presupuesto"],
          "el presupuesto de un proyecto repartido por meses suma su presupuesto total", len(por_proyecto), mal_pr,
          pd.Series(mal_pr.index.map(dict(zip(pro["proyecto"], anio_pro))), index=mal_pr.index),
          filas=[str(p) for p in mal_pr[mal_pr].index])
    # Sin activo no hay nada que amortizar: el fin de la amortización va después del alta
    nueva(8, "activos_fijos", ["fecha_alta", "fecha_fin_amortizacion"],
          "un activo termina de amortizarse después de su fecha de alta", len(act),
          fec(act["fecha_alta"]) >= fec(act["fecha_fin_amortizacion"]), act["fecha_alta"].str[:4])
    return R


def reglas_aprobadas(t):
    """Las cinco reglas de negocio de las reglas 1.4 §5, de cómo trabajan esta central y su SAP: cada una con sus
    filas en contra."""
    ex = t["extracto"]
    anio = ex["ejercicio"]
    imp = num(ex["importe"])
    fecha = fec(ex["fecha_contabilizacion"])
    fuente = "reglas de negocio 1.4, §5 «Lo que cumplen siempre los datos que llegan», aprobada el 01/12/2026"
    R = []

    def nueva(n, tabla, columnas, texto, total, mal, anios=None, filas=None):
        _fila_en_contra(R, "RA", n, tabla, columnas, texto, fuente, total, mal, anios, filas)["aprobada"] = True

    nueva(1, "extracto", ["importe"], "ningún apunte tiene importe cero", len(ex), imp.eq(0), anio)
    nueva(2, "extracto", ["importe", "origen"], "solo las liquidaciones tienen importe negativo", len(ex),
          imp.lt(0) & ex["origen"].ne("liquidacion"), anio)
    cierre = ex["origen"].isin(ORIGENES_DE_CIERRE)
    nueva(3, "extracto", ["origen", "fecha_contabilizacion"],
          "los devengos, las amortizaciones, las liquidaciones y las activaciones se contabilizan el último día del mes",
          int(cierre.sum()), cierre & ~es_fin_de_mes(fecha), anio)
    pos = ex.assign(_p=ex["posicion"].astype(int)).groupby("documento")["_p"].apply(lambda s: sorted(s) != list(range(1, len(s) + 1)))
    mal = ex["documento"].isin(pos[pos].index)
    nueva(4, "extracto", ["documento", "posicion"], "las posiciones de cada documento van seguidas desde la 1",
          int(ex["documento"].nunique()), mal, anio)
    R[-1]["documentos_que_incumplen"] = int(pos.sum())
    mant = ex["clase_coste"].eq("CL11")
    liq = ex[ex["origen"].eq("liquidacion") & ex["clase_coste"].eq("CL20") & ex["elemento_pep"].str.endswith("-MANT")]
    sin_pareja = pd.Series(False, index=ex.index)
    for i in ex.index[mant]:
        par = liq[liq["documento"].eq(ex.at[i, "documento"]) & (num(liq["importe"]) == -imp[i])]
        sin_pareja[i] = len(par) != 1
    nueva(5, "extracto", ["clase_coste", "documento", "importe"],
          "cada apunte de mantenimiento en parada comparte documento con su liquidación, por el importe contrario",
          int(mant.sum()), sin_pareja, anio)
    return R


def reglas_nuevas(t):
    """Reglas candidatas que el script ve en los datos además de las del apartado 5; no se ejecutan como reglas del
    caso hasta que la persona responsable las apruebe (comprobaciones §11). Hoy no hay ninguna: un dato que no puede
    ser no es una regla candidata, es una comprobación básica."""
    return []


def cuestiones_reconocimiento(t, outliers, R):
    """Las siete cuestiones que dejó el reconocimiento (plan §9), cada una con la medida del script."""
    op, ex = t["operacion_mensual"], t["extracto"]
    C = []
    marzo = op[op["mes"].eq("2024-03-01")].iloc[0]
    con_cualquier_factor = Decimal(1000) * Decimal(marzo["horas_disponibles"]) * Decimal("1")
    C.append({"id": "CR-01", "cuestion": "factor de carga de marzo de 2024 con 0 horas disponibles",
              "factor": float(marzo["factor_carga"]), "horas_disponibles": int(marzo["horas_disponibles"]),
              "mwh_brutos": float(marzo["mwh_brutos"]), "valor_energia": float(marzo["valor_energia"]),
              "mwh_con_factor_1": float(con_cualquier_factor),
              "partidas_variables_en_el_mes": sum(1 for c in VARIABLES if ("202403", c) in R["presentes"]),
              "lectura": "no mueve ninguna cifra: con 0 horas los MWh son 0 con cualquier factor; qué representa el valor no se puede saber con los datos"})

    # Junio de 2025 frente a los otros 19 meses sin parada
    f = num(op["factor_carga"])
    sin_parada = op["dias_parada"].eq("0")
    jun = op["mes"].eq("2025-06-01")
    otros = f[sin_parada & ~jun]
    x = float(f[jun].iloc[0])
    med = float(otros.median())
    mad = float((otros - med).abs().median())
    q1, q3 = float(otros.quantile(0.25)), float(otros.quantile(0.75))
    fila_jun = op[jun].iloc[0]
    C.append({"id": "CR-02", "cuestion": "factor de carga de junio de 2025, 0,8000 justo", "factor": x,
              "meses_comparados": int(len(otros)), "mediana_otros": med, "mad_otros": mad,
              "z_robusto": round(0.6745 * (x - med) / mad, 2) if mad else None,
              "desviaciones_tipicas": round((x - float(otros.mean())) / float(otros.std(ddof=1)), 2),
              "q1_otros": q1, "q3_otros": q3, "limite_inferior_iqr": q1 - 1.5 * (q3 - q1),
              "fuera_por_iqr": bool(x < q1 - 1.5 * (q3 - q1)), "fuera_por_z": bool(mad and abs(0.6745 * (x - med) / mad) > 3.5),
              "minimo_otros": float(otros.min()), "mwh_brutos": float(fila_jun["mwh_brutos"]),
              "devengos_variables_del_mes": {
                  "apuntes": int((ex["fichero"].str[-6:].eq("202506") & ex["clase_coste"].isin(VARIABLES)).sum()),
                  "importe": euros(suma(ex.loc[ex["fichero"].str[-6:].eq("202506") & ex["clase_coste"].isin(VARIABLES), "importe"]))},
              "mwh_de_la_formula": float(Decimal(1000) * Decimal(fila_jun["horas_disponibles"]) * Decimal(fila_jun["factor_carga"])),
              "lectura": "si el dato es bueno solo lo puede decir la planta: no se puede saber con los datos"})

    mant = ex[ex["clase_coste"].eq("CL11")]
    C.append({"id": "CR-03", "cuestion": "apuntes de mantenimiento en parada unidos a su proyecto solo por el documento",
              "apuntes": int(len(mant)), "con_proyecto_o_elemento": int((mant["proyecto"].ne("") | mant["elemento_pep"].ne("")).sum()),
              "se_comprueba_en": "RA-05"})

    # INV2024 e INV2025 como activo: en qué apuntes, por clase de coste y ejercicio
    inv = ex[ex["activo"].isin(["INV2024", "INV2025"])]
    tabla_inv = [{"activo": a, "clase_coste": c, "ejercicio": e, "apuntes": int(len(g)), "importe": euros(suma(g["importe"]))}
                 for (a, c, e), g in inv.groupby(["activo", "clase_coste", "ejercicio"])]
    C.append({"id": "CR-04", "cuestion": "INV2024 e INV2025 son a la vez código de proyecto y de activo",
              "apuntes_como_activo": tabla_inv,
              "apuntes_con_ese_codigo_como_proyecto": {p: int(ex["proyecto"].eq(p).sum()) for p in ("INV2024", "INV2025")}})

    fecha = fec(ex["fecha_contabilizacion"])
    finde = fecha.dt.day_of_week >= 5
    C.append({"id": "CR-05", "cuestion": "apuntes contabilizados en sábado o domingo", "apuntes": int(finde.sum()),
              "pct": pct(int(finde.sum()), len(ex)),
              "por_dia": {"sábado": int((fecha.dt.day_of_week == 5).sum()), "domingo": int((fecha.dt.day_of_week == 6).sum())},
              "por_origen": {k: int(v) for k, v in ex.loc[finde, "origen"].value_counts().items()},
              "fuera_del_mes_de_su_fichero": int((finde & ex["fichero"].str[-6:].ne(fecha.dt.strftime("%Y%m"))).sum())})

    # Diciembre con el redondeo de las dozavas: filas con once meses iguales y diciembre distinto
    redondeo = []
    for nombre in ("presupuesto_gasto_2025", "presupuesto_gasto_2026"):
        df = t[nombre]
        for _, fila in df.iterrows():
            once = {fila[m] for m in MESES[:11]}
            if len(once) == 1 and fila["dic"] != fila["ene"]:
                redondeo.append({"tabla": nombre, "escenario": fila["escenario"], "clase_coste": fila["clase_coste"],
                                 "centro_coste": fila["centro_coste"], "mes": float(fila["ene"]), "diciembre": float(fila["dic"]),
                                 "diferencia": euros(Decimal(fila["dic"]) - Decimal(fila["ene"])),
                                 "suma_doce_meses": euros(sum(Decimal(fila[m]) for m in MESES))})
    C.append({"id": "CR-06", "cuestion": "partidas fijas que cargan el redondeo de las dozavas en diciembre",
              "filas": redondeo, "por_tabla": {n: sum(1 for r in redondeo if r["tabla"] == n) for n in ("presupuesto_gasto_2025", "presupuesto_gasto_2026")}})
    C.append({"id": "CR-07", "cuestion": "texto vacío frente a nulo: una sola forma de vacío, la celda sin nada",
              "se_comprueba_en": "celdas_vacias y codigos_de_ausencia"})
    return C


def bloque_cruces(t):
    """3.11: las quince relaciones declaradas y los dos cruces supuestos del plan (§8)."""
    ex, j, c, cl, p, e, a = (t["extracto"], t["jerarquia_centros"], t["centros_coste"], t["clases_coste"], t["proyectos"],
                             t["elementos_pep"], t["activos_fijos"])
    centros_j = j[j["tipo"].eq("centro")]
    X = [
        cruce("extracto", ex, ["clase_coste"], "clases_coste", cl, ["clase_coste"], "N:1", ["importe"]),
        cruce("extracto", ex, ["centro_coste"], "centros_coste", c, ["centro_coste"], "N:1", ["importe"]),
        cruce("extracto", ex, ["elemento_pep"], "elementos_pep", e, ["elemento_pep"], "N:1", ["importe"]),
        cruce("extracto", ex, ["proyecto"], "proyectos", p, ["proyecto"], "N:1", ["importe"], ["presupuesto"]),
        cruce("extracto", ex, ["activo"], "activos_fijos", a, ["activo"], "N:1", ["importe"], ["coste"]),
        cruce("elementos_pep", e, ["proyecto"], "proyectos", p, ["proyecto"], "N:1", None, ["presupuesto"]),
        cruce("centros_coste", c, ["nodo_padre"], "jerarquia_centros", j, ["nodo"], "N:1"),
        cruce("jerarquia_centros", j, ["nodo_padre"], "jerarquia_centros", j, ["nodo"], "N:1"),
        cruce("amortizacion_fiscal", t["amortizacion_fiscal"], ["activo"], "activos_fijos", a, ["activo"], "N:1",
              ["contable"], ["coste"]),
        cruce("presupuesto_gasto_2025", t["presupuesto_gasto_2025"], ["clase_coste"], "clases_coste", cl, ["clase_coste"], "N:1", MESES),
        cruce("presupuesto_gasto_2025", t["presupuesto_gasto_2025"], ["centro_coste"], "centros_coste", c, ["centro_coste"], "N:1", MESES),
        cruce("presupuesto_gasto_2026", t["presupuesto_gasto_2026"], ["clase_coste"], "clases_coste", cl, ["clase_coste"], "N:1", MESES),
        cruce("presupuesto_gasto_2026", t["presupuesto_gasto_2026"], ["centro_coste"], "centros_coste", c, ["centro_coste"], "N:1", MESES),
        cruce("presupuesto_proyectos", t["presupuesto_proyectos"], ["proyecto"], "proyectos", p, ["proyecto"], "N:1", MESES, ["presupuesto"]),
        cruce("presupuesto_proyectos", t["presupuesto_proyectos"], ["elemento_pep"], "elementos_pep", e, ["elemento_pep"], "N:1", MESES),
    ]
    # Con más de una columna: el proyecto de cada apunte y de cada fila del presupuesto es el de su elemento
    X.append(cruce("extracto", ex, ["elemento_pep", "proyecto"], "elementos_pep", e, ["elemento_pep", "proyecto"], "N:1",
                   ["importe"], nota="relación con las dos columnas: el proyecto del apunte es el de su elemento"))
    X.append(cruce("presupuesto_proyectos", t["presupuesto_proyectos"], ["elemento_pep", "proyecto"], "elementos_pep", e,
                   ["elemento_pep", "proyecto"], "N:1", MESES, nota="relación con las dos columnas"))
    X.append(cruce("centros_coste", c, ["centro_coste"], "jerarquia_centros", centros_j, ["nodo"], "1:1",
                   nota="los centros son las hojas del árbol (diccionario de la organización)"))
    # Supuestos: sin clave declarada
    ex_mes = pd.DataFrame({"mes": ex["fichero"].str[-6:]})
    op_mes = pd.DataFrame({"mes": t["operacion_mensual"]["mes"].str[:7].str.replace("-", "")})
    X.append(cruce("extracto", ex_mes, ["mes"], "operacion_mensual", op_mes, ["mes"], "N:1", supuesta=True,
                   nota="sin clave declarada: el mes del fichero frente al mes de la operación"))
    real25 = ex[ex["ejercicio"].eq("2025") & ex["centro_coste"].ne("")]
    X.append(cruce("extracto 2025 a centros", real25, ["clase_coste", "centro_coste"], "presupuesto_gasto_2025",
                   t["presupuesto_gasto_2025"], ["clase_coste", "centro_coste"], "N:1", ["importe"], MESES, supuesta=True,
                   nota="sin clave declarada: los pares de clase y centro del real de 2025 frente a los del presupuesto"))
    return X


def explicar_cruces(X, t):
    """Explicación documentada de cada padre sin uso; lo que no la tenga va a problemas."""
    cl = t["clases_coste"]
    sin_gasto = set(cl.loc[cl["grupo"].isin(["proyecto", "balance"]), "clase_coste"])
    pro = t["proyectos"]
    creados = set(pro.loc[pro["estado"].eq("creado"), "proyecto"])
    anios_presupuesto = {p for p in t["presupuesto_proyectos"]["proyecto"]}
    for x in X:
        sobran = set(x["claves_sin_pareja_derecha"])
        # El proyecto de cada clave sobrante: el propio código o el prefijo del elemento
        proyectos_sobrantes = {k.split("|")[-1].split("-")[0] for k in sobran}
        exp = ""
        if sobran and x["derecha"] == "clases_coste" and x["izquierda"].startswith("presupuesto_gasto") and sobran <= sin_gasto:
            exp = "las clases de proyecto y de balance no tienen presupuesto de gasto porque no son gasto (reglas de negocio §4 y §5)"
        elif sobran and x["izquierda"] == "extracto" and x["derecha"] in ("proyectos", "elementos_pep") and \
                proyectos_sobrantes <= creados:
            exp = "la inversión de 2026 está creada y no admite apuntes (reglas de negocio §3)"
        elif sobran and x["izquierda"] == "presupuesto_proyectos" and not (proyectos_sobrantes & anios_presupuesto):
            exp = "el presupuesto de proyectos solo trae los de 2025 y 2026; faltan los de 2024 (diccionario de la organización)"
        elif sobran and x["derecha"] == "jerarquia_centros":
            exp = "el árbol tiene raíz, nodos y centros: no todos son padre de algo (reglas de negocio §3)"
        x["explicacion_sin_pareja_derecha"] = exp
    return X


# =====================================================================================================================
# 6. El resultado: bloque común, validaciones y escritura
# =====================================================================================================================

def resultado_base(cfg, huellas, fecha):
    """El bloque común del resultado, con las entradas por huella; las filas y columnas se rellenan al leer. La fecha
    de cierre es la de los datos y el horizonte de las fechas futuras; None si no se pudo fijar."""
    raiz = Path(cfg["raiz"])
    parametros = [dict(p) for p in PARAMETROS]
    for p in parametros:
        if p["nombre"] == "horizonte de fechas futuras":
            p["valor"] = fecha.isoformat() if fecha else None
    return {
        "metodo": "calidad-datos",
        "version_metodo": VERSION_METODO,
        "script": cfg.get("script", "scripts/02_calidad_datos.py"),
        "fecha_datos": fecha.isoformat() if fecha else None,
        "fecha_ejecucion": datetime.now().isoformat(timespec="seconds"),
        "entorno": {"python": platform.python_version(), "pandas": pd.__version__,
                    "numpy": np.__version__},
        "entradas": [{"ruta": r, "sha256": h, "filas": None, "columnas": None} for r, h in huellas.items()],
        "resultado": {"estado": "AVISO", "riesgo": "bajo", "resumen": "",
                      "artefactos": [cfg["salida_json"], cfg["salida_md"]],
                      "siguiente": "correccion-datos, tras la revisión de la persona responsable; después, el diseño del modelo de datos"},
        "pendientes": [],
        "con_diccionario": False,
        "plan_aprobado": dict(PLAN_APROBADO),
        "parametros": parametros,
        "teoria_aplicada": TEORIA,
        "validacion": {"comprobaciones": [], "fallos": []},
    }


def validar(r, antes, despues):
    """Validaciones 6, 7, 9 y 10 del método. Devuelve un mensaje por cada una que falla."""
    fallos = []
    con_vacios = [(tb, c) for tb, cols in r.get("celdas_vacias", {}).get("por_tabla", {}).items() for c, n in cols.items() if n > 0]
    veredictos = {(x["tabla"], x["columna"]) for x in r.get("nulos_por_segmento", [])
                  if x.get("veredicto") in ("sin_nulos", "repartidos", "concentrados", "no_se_puede_saber")}
    falta = [f"{tb}.{c}" for tb, c in con_vacios if (tb, c) not in veredictos]
    if falta:
        fallos.append(f"validación 6: variables con vacíos sin veredicto de reparto: {', '.join(falta)}")
    sin_recuento = [f"{x['izquierda']}-{x['derecha']}" for x in r.get("cruces", [])
                    if x.get("sin_pareja_izquierda") is None or x.get("sin_pareja_derecha") is None]
    if sin_recuento or not r.get("cruces"):
        fallos.append(f"validación 7: relaciones sin recuento de claves sin pareja en los dos lados: {', '.join(sin_recuento) or 'ninguna relación'}")
    if antes != despues:
        cambian = [k for k in set(antes) | set(despues) if antes.get(k) != despues.get(k)]
        fallos.append(f"validación 9: la huella de data/raw cambió en {', '.join(sorted(cambian))}")
    con_escala = {(x["tabla"], x["columna"]) for x in r.get("escala", []) if x.get("cifras") is not None}
    con_colas = {(x["tabla"], x["columna"]) for x in r.get("colas", []) if x.get("bajos") is not None}
    sin = [f"{m['tabla']}.{m['columna']}" for m in r.get("magnitudes", [])
           if (m["tabla"], m["columna"]) not in con_escala or (m["tabla"], m["columna"]) not in con_colas]
    sin_param = not r.get("parametros")
    if sin or sin_param or not r.get("magnitudes"):
        partes = []
        if sin or not r.get("magnitudes"):
            partes.append(f"magnitudes sin escala o sin colas: {', '.join(sin) or 'no hay magnitudes'}")
        if sin_param:
            partes.append("el JSON no lleva los parámetros")
        fallos.append("validación 10: " + "; ".join(partes))
    # Comprobaciones básicas: tienen que estar y no tener ninguna fila en contra
    if "comprobaciones_basicas" not in r:
        fallos.append("comprobaciones básicas: el JSON no las lleva")
    for x in r.get("comprobaciones_basicas", []):
        if x["filas_que_incumplen"]:
            fallos.append(f"comprobación básica {x['id']}: {x['filas_que_incumplen']} filas en contra de "
                          f"«{x['comprobacion']}» (filas {x['filas']}); es un dato imposible que llegó mal")
    return fallos


def cerrar(cfg, r, antes, despues):
    """Pasa las validaciones, pone ERROR si alguna falla y escribe el JSON y el informe."""
    fallos = validar(r, antes, despues)
    r["validacion"] = {"comprobaciones": [
        {"comprobacion": "6. cada variable con vacíos tiene su veredicto de reparto", "cumple": not any(f.startswith("validación 6") for f in fallos)},
        {"comprobacion": "7. cada relación tiene su recuento de claves sin pareja en los dos lados", "cumple": not any(f.startswith("validación 7") for f in fallos)},
        {"comprobacion": "9. data/raw intacto: huellas iguales antes y después", "cumple": not any(f.startswith("validación 9") for f in fallos)},
        {"comprobacion": "10. cada magnitud con su escala y sus colas; el JSON lleva los parámetros", "cumple": not any(f.startswith("validación 10") for f in fallos)},
        {"comprobacion": "las ocho comprobaciones básicas, sin ninguna fila en contra", "cumple": not any(f.startswith("comprobaci") for f in fallos)},
    ], "fallos": fallos}
    if fallos:
        r["resultado"]["estado"] = "ERROR"
        r["resultado"]["riesgo"] = "alto"
        r["resultado"]["resumen"] = f"El diagnóstico no está completo: {len(fallos)} validaciones fallan. Nada de esta ejecución vale."
    escribir(cfg, r)
    return r


def limpiar(x):
    """Prepara el resultado para JSON: NaN e infinitos a null, tipos de numpy a tipos de Python."""
    if isinstance(x, dict):
        return {str(k): limpiar(v) for k, v in x.items() if not str(k).startswith("_")}
    if isinstance(x, (list, tuple, set)):
        return [limpiar(v) for v in x]
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.floating, float)):
        return None if math.isnan(x) or math.isinf(x) else float(x)
    if isinstance(x, np.bool_):
        return bool(x)
    if isinstance(x, Decimal):
        return float(x)
    if isinstance(x, (pd.Timestamp, date)):
        return x.isoformat()
    return x


def escribir(cfg, r):
    """Escribe el JSON y genera de él el informe, en la misma ejecución; nunca en data/raw."""
    raiz = Path(cfg["raiz"])
    limpio = limpiar(r)
    texto = json.dumps(limpio, ensure_ascii=False, indent=2, allow_nan=False)
    md = generar_md(limpio)
    for destino, contenido in ((raiz / cfg["salida_json"], texto), (raiz / cfg["salida_md"], md)):
        if (raiz / cfg["raw"]).resolve() in destino.resolve().parents:
            raise ValueError(f"no se escribe en data/raw: {destino}")
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(contenido, encoding="utf-8")


# =====================================================================================================================
# 7. El informe para la persona, generado del JSON
# =====================================================================================================================

APARTADOS = ["Fuente analizada", "Resumen", "Inspección general", "Estructura", "Tipos y formatos", "Valores ausentes",
             "Duplicados", "Claves y granularidad", "Categóricas y texto", "Numéricas y outliers", "Fechas",
             "Reglas lógicas e integridad", "Cruces entre tablas", "Reglas candidatas para aprobar",
             "Resumen de problemas detectados", "Posibles acciones", "Parámetros usados", "Datos personales",
             "Límites de esta revisión"]


def es(x, dec=2):
    """Número con formato español: punto de miles y coma decimal."""
    if x is None:
        return "sin dato"
    if isinstance(x, str):
        return x
    if dec == 0 or (isinstance(x, int) and not isinstance(x, bool)):
        return f"{int(round(x)):,}".replace(",", ".")
    return f"{x:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def generar_md(r):
    """El informe Markdown con los 19 apartados del método, en su orden, sin cifras que no estén en el JSON."""
    L = [f"# Calidad de los datos de la Central Nuclear Meridiana", ""]
    est = r["resultado"]["estado"]
    sec = {k: [] for k in APARTADOS}
    completo = "reglas_de_negocio" in r

    # 1. Fuente analizada
    s = sec["Fuente analizada"]
    cuadre = r.get("cuadre_carga", {})
    tot = cuadre.get("total_extracto", {})
    s += [f"- Doce tablas de `data/raw/` en {len(r['entradas'])} ficheros CSV; el extracto son {es(tot.get('ficheros'))} ficheros "
          "leídos como una sola tabla, con el nombre de su fichero en la columna `fichero`.",
          f"- Fecha de ejecución: {r['fecha_ejecucion']}. Fecha de los datos: {r['fecha_datos']}.",
          f"- Python {r['entorno']['python']} y pandas {r['entorno']['pandas']}.",
          f"- Se partió del diccionario del origen: {'sí, con las mismas huellas que los ficheros' if r['con_diccionario'] else 'no'}.",
          f"- Plan aprobado por la {r['plan_aprobado']['por']} el {r['plan_aprobado']['fecha']}.",
          "- Teoría aplicada: " + "; ".join(r.get("teoria_aplicada", [])) + ". Marca el orden del "
          "diagnóstico, cómo se leen los vacíos y los atípicos y cómo se comprueban las fechas.",
          "- Cada fichero con su tamaño y su huella SHA-256:"]
    tam = {e["ruta"]: e.get("bytes") for e in r["entradas"]}
    s += [f"  - `{e['ruta']}`: {es(e['filas'])} filas, {es(e['columnas'])} columnas, {es(tam.get(e['ruta']))} bytes, `{e['sha256']}`"
          for e in r["entradas"]]
    s += ["", "**Cuadre de la carga.** " + (
        f"Todo lo que llegó se leyó: {es(tot.get('filas'))} apuntes en {es(tot.get('ficheros'))} ficheros con "
        f"{es(tot.get('suma_importe'))} €, iguales por la lectura con pandas y por la del módulo csv, con las filas y las "
        "huellas del manifiesto." if not cuadre.get("fallos") else
        f"No cuadra en {len(cuadre['fallos'])} puntos, que se listan abajo; el diagnóstico no siguió.")]
    for p in cuadre.get("presupuestos", []):
        s.append(f"- `{p['tabla']}`: de {es(p['filas_antes'])} a {es(p['filas_despues'])} filas al pasar los meses a filas; "
                 f"{es(p['suma_antes'])} € antes y {es(p['suma_despues'])} € después.")
    for f in cuadre.get("fallos", []):
        s.append(f"- No cuadra: {f}")

    # 2. Resumen
    sec["Resumen"] += [f"Estado **{est}**, riesgo {r['resultado']['riesgo']}. {r['resultado']['resumen']}"]
    if completo:
        sec["Resumen"] += ["", "Lo principal:"] + [f"- {p['tabla']}.{p['columna']}: {p['resultado']}." for p in r["problemas"]]
    if not completo:
        for k in APARTADOS[2:]:
            sec[k] = ["No se llegó a calcular: la ejecución paró antes (ver «Fuente analizada» y «Resumen»)."]
        for f in r["validacion"].get("fallos", []):
            sec["Resumen"].append(f"- {f}")
        if r.get("motivo_parada"):
            sec["Resumen"].append(f"- {r['motivo_parada']}")
    else:
        _md_detalle(r, sec)
    for k in APARTADOS:
        L += [f"## {k}", ""] + sec[k] + [""]
    return "\n".join(L)


def _md_detalle(r, sec):
    """Los apartados 3 a 19 del informe, cuando el diagnóstico se completó."""
    ins = r["inspeccion"]
    s = sec["Inspección general"]
    s.append(f"Las doce tablas suman {es(sum(t['filas'] for t in ins['tablas']))} filas; las filas, columnas, tipos y roles "
             "son los del diccionario del origen, que este diagnóstico no recalcula.")
    for t in ins["tablas"]:
        fechas = "; ".join(f"{f['columna']} de {f['minimo']} a {f['maximo']}" for f in t["fechas"])
        s.append(f"- `{t['tabla']}`: {es(t['filas'])} filas y {es(t['columnas'])} columnas, clave {', '.join(t['clave'])}"
                 + (f"; fechas: {fechas}." if fechas else "."))
    cob = ins["cobertura"]
    s.append(f"- Cobertura: el extracto trae {cob['extracto_meses']} meses, de {cob['extracto_desde']} a {cob['extracto_hasta']}, "
             f"sin meses que falten ({len(cob['extracto_meses_que_faltan'])}); la operación trae {cob['operacion_meses']}.")

    e = r["estructura"]
    s = sec["Estructura"]
    s.append(("Ninguna columna llega vacía entera." if not e["columnas_vacias"] else
              "Columnas vacías enteras: " + ", ".join(f"`{c['tabla']}.{c['columna']}`" for c in e["columnas_vacias"]) + ".")
             + f" Las casi vacías, con más de la mitad de sus filas vacías, son {len(e['columnas_casi_vacias'])}:")
    s += [f"- `{c['tabla']}.{c['columna']}`: {es(c['vacios'])} vacíos, el {es(c['pct'])} %." for c in e["columnas_casi_vacias"]]
    s.append("Columnas constantes, con un solo valor: " + "; ".join(f"`{c['tabla']}.{c['columna']}` ({c['valor']})"
                                                                for c in e["columnas_constantes"]) + ".")
    f = e["forma"]
    s += [f"- Forma de la tabla: {len(f['meses_en_columnas'])} tablas traen los meses en columnas "
          f"({', '.join(f['meses_en_columnas'])}). Cada fila son doce hechos.",
          f"- El texto del apunte lleva dentro el mes en {es(f['texto_con_mes']['filas'])} filas, el {es(f['texto_con_mes']['pct'])} %. "
          f"El número de factura aparece en {es(f['texto_con_numero_de_factura']['filas'])}, el {es(f['texto_con_numero_de_factura']['pct'])} %. "
          "Se registra sin separarlo.",
          f"- Celdas con estructuras anidadas: {es(f['celdas_anidadas'])}.",
          f"- La columna `fichero` del extracto la añade la lectura.",
          f"- Nombres de columna: {len(e['nombres'])} revisados; con espacios, tildes, mayúsculas o símbolos, o que colisionan al "
          f"normalizar: {len(e['nombres_con_senales'])}."]

    s = sec["Tipos y formatos"]
    tipos = r["tipos"]
    avisos = [x for x in tipos if x["aviso"]]
    s.append(f"Se leyeron las {len(tipos)} columnas como texto y se convirtió cada una al tipo de su rol. "
             f"Con avisos de la tabla de tipos: {len(avisos)}.")
    s += [f"- `{x['tabla']}.{x['columna']}` ({x['rol']}): {x['aviso'].replace('_', ' ')}; sin forzar, pandas la lee como {x['sin_forzar']}."
          for x in avisos]
    no_conv = [x for x in tipos if x["pct_no_convierte"]]
    s.append(f"- Columnas con valores que no convierten a su tipo: {len(no_conv)}.")
    sal = [x for x in r["escala"] if x["salto"]]
    s.append(f"- Escala: {len(r['escala'])} magnitudes con su recuento de cifras enteras; con un salto de orden de magnitud, {len(sal)}.")
    s += [f"  - `{x['tabla']}.{x['columna']}`: cifras {x['cifras']}, factor {es(x['factor'], 0)}, uniforme "
          f"{'sí' if x['factor_uniforme'] else 'no'}. {x.get('explicacion', '')}" for x in sal]

    s = sec["Valores ausentes"]
    cv = r["celdas_vacias"]
    textos = sum(1 for c in r["codigos_de_ausencia"] if c["tipo"] == "texto")
    comillas = len(cv["comillas_vacias_en_los_ficheros"])
    s.append(f"Los ficheros traen {es(cv['total'])} celdas vacías. "
             + ("Es la única forma de vacío: ningún fichero trae comillas vacías ni textos de ausencia. " if not textos and not comillas else
                f"Además del vacío llegan {comillas} ficheros con comillas vacías y {textos} textos de ausencia. ")
             + "Power Query tiene que contar las mismas, columna a columna:")
    for tb, cols in cv["por_tabla"].items():
        llenas = {c: n for c, n in cols.items() if n}
        s.append(f"- `{tb}`: " + (", ".join(f"{c} {es(n)}" for c, n in llenas.items()) if llenas else "ninguna") +
                 f" (de {len(cols)} columnas).")
    s.append("")
    s.append("Reparto de los vacíos por segmento:")
    for x in r["nulos_por_segmento"]:
        conc = [g for g in x["segmentos"] if g["concentra"]]
        dims = {}
        for g in x["segmentos"]:
            if g["filas"] >= 30:
                dims.setdefault(g["dimension"], []).append(g["pct"])
        rango = "; ".join(f"por {d} del {es(min(v))} % al {es(max(v))} %" for d, v in dims.items())
        s.append(f"- `{x['tabla']}.{x['columna']}`: {es(x['global_pct'])} % vacío, **{x['veredicto'].replace('_', ' ')}**"
                 + (f" ({rango})" if rango else "") + ".")
        if conc:
            s.append("  - Concentran: " + "; ".join(f"{g['dimension']} {g['segmento']} {es(g['pct'])} % de {es(g['filas'])} filas" for g in conc[:8])
                     + (f" y {len(conc) - 8} segmentos más." if len(conc) > 8 else "."))
        if x["explicacion"]:
            s.append(f"  - {x['explicacion'][0].upper()}{x['explicacion'][1:]}.")
        if x.get("vacio_documentado"):
            s.append(f"  - Documentado: {x['vacio_documentado']}; vacíos fuera de lo documentado {es(x['vacios_fuera_de_lo_documentado'])}.")
    num_c = [c for c in r["codigos_de_ausencia"] if c["tipo"] == "numerico"]
    doc = [c for c in num_c if c["documentado"]]
    forma = [c for c in num_c if c["forma_de_codigo"] and not c["documentado"]]
    s += ["", f"Códigos de ausencia candidatos: {len(num_c)} valores numéricos en un extremo del rango con el 5 % de las filas o más. "
          f"De ellos, {len(doc)} son ceros que el diccionario del origen explica; con forma de código y sin explicación, {len(forma)}. "
          "El resto son extremos ordinarios de tablas pequeñas, donde una sola fila ya pasa del 5 %."]
    s += [f"- `{c['tabla']}.{c['columna']}` = {c['codigo']}: {es(c['filas'])} filas; {c['explicacion']}." for c in r["codigos_de_ausencia"]
          if c["tipo"] == "fecha"]
    s.append("")
    s.append("Vacíos por fila en las tablas con columnas casi vacías, contando todas las columnas y sin ellas:")

    def reparto_filas(d):
        return "; ".join(f"{es(n)} filas con {k} {'celda vacía' if k == '1' else 'celdas vacías'}" for k, n in d.items())
    for vp in r["vacios_por_fila"]:
        if vp["excluidas"]:
            s.append(f"- `{vp['tabla']}`, con todas: {reparto_filas(vp['con_todas'])}.")
            s.append(f"- `{vp['tabla']}`, sin {', '.join(vp['excluidas'])}: {reparto_filas(vp['sin_casi_vacias'])}.")
    otras = [vp["tabla"] for vp in r["vacios_por_fila"] if not vp["excluidas"]]
    s.append(f"- En las otras {len(otras)} tablas no hay columnas casi vacías; su recuento por fila está en el JSON.")

    s = sec["Duplicados"]
    for d in r["duplicados"]:
        extra = ""
        if d["tabla"] == "extracto":
            extra = (f" Casi duplicados con la misma clase, centro, mes e importe: {es(d['casi_duplicados'])} filas en "
                     f"{es(d['casi_duplicados_grupos'])} grupos, por origen "
                     + ", ".join(f"{k} {v}" for k, v in d["casi_duplicados_por_origen"].items())
                     + f". En {es(d['casi_duplicados_grupos_con_elementos_distintos'])} de esos grupos cambia el elemento de "
                     "proyecto: son cargos iguales a dos elementos distintos. Varias facturas de la misma clase en el mismo mes "
                     "son legítimas.")
        sin_ids = es(d["exactos_sin_identificadores"]) if d["exactos_sin_identificadores"] is not None else "no aplica, no tiene identificador"
        s.append(f"- `{d['tabla']}`: exactos {es(d['exactos'])}; sin identificadores {sin_ids}; "
                 f"por clave {es(d['por_clave'])}; lógicos {es(d['logicos'])}.{extra}")

    s = sec["Claves y granularidad"]
    repetidas = [d["tabla"] for d in r["duplicados"] if not d["clave_unica"]]
    s.append(f"La clave que declara la organización es única en {len(r['duplicados']) - len(repetidas)} de las "
             f"{len(r['duplicados'])} tablas" + (f"; se repite en {', '.join(repetidas)}." if repetidas else "."))
    ex = next(d for d in r["duplicados"] if d["tabla"] == "extracto")
    s += [f"- En el extracto, la pareja de documento y posición es única: {'sí' if ex['documento_y_posicion_unicos'] else 'no'}. Una fila es un apunte.",
          "- En los tres presupuestos cada fila son doce hechos, un mes por columna; el cuadre de la carga los pasó a filas en memoria."]

    s = sec["Categóricas y texto"]
    cat = r["categoricas"]
    s.append(f"Categorías raras, tomadas del diccionario del origen: {len(r['categorias_raras'])}, todas nombradas en la documentación. "
             "En tablas de 3 a 39 filas casi cualquier categoría queda por debajo de cinco apariciones.")
    s.append("- " + "; ".join(f"`{x['tabla']}.{x['columna']}` {x['categoria']} ({es(x['filas'])})" for x in r["categorias_raras"]) + ".")
    s.append(f"- Valores que colapsan al normalizar: {len(cat['variantes'])}. Con espacios por fuera: {len(cat['espacios_por_fuera'])}. "
             f"Celdas de texto con forma de orden: {len(r['instrucciones_en_texto'])}.")

    s = sec["Numéricas y outliers"]
    s.append(f"Atípicos de las {len(r['magnitudes'])} magnitudes, por rango intercuartílico (1,5) y por z robusto (3,5). Solo "
             "detectan: un atípico no es un error.")
    for o in r["outliers"]:
        if o["iqr"] or o["z_robusto"] or o["grupo"] != "toda la columna":
            if o["grupo"].startswith("clase") and not (o["iqr"] or o["z_robusto"]):
                continue
            s.append(f"- `{o['tabla']}.{o['columna']}` ({o['grupo']}, {es(o['n'])} valores): rango intercuartílico {es(o['iqr'])}, "
                     f"z robusto {es(o['z_robusto'])}, los dos {es(o['los_dos'])}." + (f" {o['nota'][0].upper()}{o['nota'][1:]}." if o["nota"] else "")
                     + (f" Explicación: {o['explicacion']}." if o.get("explicacion") else
                        (" Ninguna regla del caso lo explica: va a problemas." if o["los_dos"] else "")))
    sin = [o for o in r["outliers"] if o["grupo"] == "toda la columna" and not o["iqr"] and not o["z_robusto"]]
    s.append(f"- Sin ningún valor marcado en toda la columna: {len(sin)} magnitudes.")
    s.append(f"- Colas: cada magnitud tiene en el JSON sus diez valores más bajos y más altos con su recuento y su mayor salto ({len(r['colas'])}).")

    s = sec["Fechas"]
    s.append("Todas las fechas llegan como texto aaaa-mm-dd y se convierten con ese formato.")
    for f in r["fechas"]:
        s.append(f"- `{f['tabla']}.{f['columna']}`: de {f['minimo']} a {f['maximo']}; no válidas {es(f['no_validas'])}; "
                 f"posteriores al {r['fecha_datos']} {es(f['posteriores_al_horizonte'])}"
                 + (f" ({f['explicacion_futuras']})" if f["explicacion_futuras"] else "")
                 + ("; la convención se demuestra con días mayores que 12" if f["demostrada"] else
                    "; ningún valor tiene el día mayor que 12, así que la convención la fija la documentación de los datos") + ".")

    s = sec["Reglas lógicas e integridad"]
    cb = r["comprobaciones_basicas"]
    s.append(f"Las {len(cb)} comprobaciones básicas de que un dato es posible tienen {es(sum(x['filas_que_incumplen'] for x in cb))} "
             "filas en contra. Si una tuviera alguna, el diagnóstico pararía con error: un dato imposible no se diagnostica.")
    s += [f"- {x['id']}, {x['comprobacion']} (`{x['tabla']}`: {', '.join(x['columnas'])}): {es(x['filas_que_incumplen'])} en contra de {es(x['total'])}."
          for x in cb]
    s.append("")
    med = [x for x in r["reglas_de_negocio"] if x["medible"] and x["filas_en_contra"] is not None]
    s.append(f"Las reglas de negocio que se miden en los datos son {len(med)}; las filas en contra suman "
             f"{es(sum(x['filas_en_contra'] for x in med))}.")
    for x in med:
        anios = f" Por año: {', '.join(f'{a} {n}' for a, n in x['por_anio'].items())}." if x["por_anio"] else ""
        s.append(f"- {x['id']}, {x['regla']} ({x['fuente']}): {es(x['filas_en_contra'])} en contra de {es(x['total'])}."
                 + (f" {x['detalle'][:1].upper()}{x['detalle'][1:]}." if x["detalle"] else "") + anios)
    ref = [x for x in r["reglas_de_negocio"] if x["se_comprueba_en"]]
    s += [f"- {x['id']}, {x['regla']}: se comprueba en {x['se_comprueba_en']}." for x in ref]
    s.append("")
    s.append(f"Afirmaciones del diccionario de la organización: {len(r['afirmaciones_diccionario'])}, rehechas fila a fila. "
             "El total coincide con el del diccionario del origen en "
             f"{sum(1 for a in r['afirmaciones_diccionario'] if a['coincide'])}.")
    s += [f"- `{a['tabla']}.{', '.join(a['columnas'])}`, {a['afirmacion']}: {es(a['filas_en_contra'])} en contra "
          f"(por año {', '.join(f'{k} {v}' for k, v in a['por_anio'].items())})." for a in r["afirmaciones_diccionario"]]
    s.append("")
    s.append("Las cuestiones que dejó el reconocimiento, con la medida del script:")
    for c in r["cuestiones_reconocimiento"]:
        s.append(f"- {c['cuestion'][0].upper()}{c['cuestion'][1:]}: " + _md_cuestion(c))
    s.append("")
    s.append("No hay riesgos para un modelo que señalar: el caso no entrena ninguno.")

    s = sec["Cruces entre tablas"]
    huerfanas = sum(x["sin_pareja_izquierda"] for x in r["cruces"])
    sin_exp = sum(1 for x in r["cruces"] if x["sin_pareja_derecha"] and not x.get("explicacion_sin_pareja_derecha"))
    s.append(f"Se revisaron {len(r['cruces'])} relaciones. Claves hijas sin padre: {huerfanas}. Relaciones con padres sin uso "
             f"que ningún documento explica: {sin_exp}.")
    for x in r["cruces"]:
        txt = (f"- `{x['izquierda']}` a `{x['derecha']}` ({x['cardinalidad_esperada']}{', supuesta' if x['supuesta'] else ''}): "
               f"sin pareja a la izquierda {es(x['sin_pareja_izquierda'])} claves ({es(x['filas_sin_pareja_izquierda'])} filas"
               + (f", {es(x['euros_sin_pareja_izquierda'])} €" if x["euros_sin_pareja_izquierda"] is not None else "") + "); "
               f"sin pareja a la derecha {es(x['sin_pareja_derecha'])}"
               + (f" ({', '.join(x['claves_sin_pareja_derecha'])})" if x["claves_sin_pareja_derecha"] else "")
               + (f", {es(x['euros_sin_pareja_derecha'])} €" if x["euros_sin_pareja_derecha"] else "")
               + f"; clave única en el maestro: {'sí' if x['unica_en_maestro'] else 'no'}"
               + ("; formato distinto entre las dos tablas" if x["formato_distinto"] else "") + ".")
        s.append(txt)
        if x.get("explicacion_sin_pareja_derecha"):
            s.append(f"  - {x['explicacion_sin_pareja_derecha'][0].upper()}{x['explicacion_sin_pareja_derecha'][1:]}.")
    cr4 = next(c for c in r["cuestiones_reconocimiento"] if c["id"] == "CR-04")
    s.append("- INV2024 e INV2025 como activo: " + "; ".join(
        f"{a['activo']} en {a['clase_coste']} de {a['ejercicio']}, {es(a['apuntes'])} apuntes" for a in cr4["apuntes_como_activo"]) + ".")

    s = sec["Reglas candidatas para aprobar"]
    aprob = [x for x in r["reglas_candidatas"] if x["aprobada"]]
    nuevas = [x for x in r["reglas_candidatas"] if not x["aprobada"]]
    s.append(f"De las doce reglas candidatas del plan, cinco son reglas de negocio de esta central y su SAP: están aprobadas en "
             f"las reglas de negocio 1.4, apartado 5, «Lo que cumplen siempre los datos que llegan». Se comprueban aquí como "
             f"reglas del caso. Las filas en contra suman {es(sum(x['filas_que_incumplen'] for x in aprob))}. Las otras siete, "
             "con la que el script vio después, son comprobaciones básicas de que un dato es posible: no se aprueban y están en "
             "«Reglas lógicas e integridad».")
    s += [f"- {x['id']}, {x['regla']} (`{x['tabla']}`: {', '.join(x['columnas'])}): {es(x['filas_que_incumplen'])} en contra de {es(x['total'])}."
          + (f" Por año: {', '.join(f'{a} {n}' for a, n in x['por_anio'].items())}." if x["por_anio"] else "")
          for x in aprob]
    if nuevas:
        s.append("")
        s.append("El script encontró estas otras, que esperan aprobación:")
        s += [f"- {x['id']}, {x['regla']} (`{x['tabla']}`: {', '.join(x['columnas'])}): la incumplirían {es(x['filas_que_incumplen'])} filas de {es(x['total'])}."
              for x in nuevas]
    else:
        s.append("El script no encontró otras reglas candidatas.")

    s = sec["Resumen de problemas detectados"]
    if r["problemas"]:
        s += [f"- {p['id']} (bloque {p['bloque']}), `{p['tabla']}.{p['columna']}`: {p['resultado']}. "
              f"{p['observacion'][:1].upper()}{p['observacion'][1:]}." for p in r["problemas"]]
    else:
        s.append("No hay problemas detectados.")

    s = sec["Posibles acciones"]
    s.append("Se derivan de los resultados y no se ejecutan en esta fase. Si quitar o corregir algo cambia alguna respuesta lo mide la corrección.")
    s += [f"- Para {p['id']}: {p['posible_accion']}." for p in r["problemas"] if p["posible_accion"]]
    s += [f"- Pendiente {p['id']}: {p['pregunta']} Opciones: {' / '.join(p['opciones'])}." for p in r["pendientes"]]

    s = sec["Parámetros usados"]
    s += [f"- {p['nombre'][:1].upper()}{p['nombre'][1:]}: {es(p['valor'], 1) if isinstance(p['valor'], float) else p['valor']}. "
          f"Sale de: {p['origen']}." for p in r["parametros"]]

    s = sec["Datos personales"]
    dp = r["datos_personales_informe"]
    s += [f"- {dp['proteccion']}",
          f"- {dp['reglas']}",
          f"- Columnas de datos personales que usa o deja este diagnóstico: {len(r['datos_personales'])}."]

    s = sec["Límites de esta revisión"]
    s.append(f"- Relaciones revisadas en el bloque 3.11: {len(r['cruces'])}, con sus claves sin pareja en los dos lados.")
    s.append("- Dimensiones del reparto de vacíos: año, mes, centro de coste y clase de coste en el extracto; la tabla en las "
             "maestras, donde ningún segmento llega a 30 filas. Un segmento no revisado, como el origen o el documento, puede "
             "esconder una concentración.")
    s += [f"- {n['control'][:1].upper()}{n['control'][1:]}. {n['motivo'][:1].upper()}{n['motivo'][1:]}." for n in r["no_aplicado"]]


def _md_cuestion(c):
    """Una línea con la medida de cada cuestión del reconocimiento."""
    if c["id"] == "CR-01":
        return (f"factor {es(c['factor'], 4)} con {es(c['horas_disponibles'])} horas; MWh {es(c['mwh_brutos'], 3)}. "
                f"Con factor 1 saldrían {es(c['mwh_con_factor_1'], 3)}. El mes trae {c['partidas_variables_en_el_mes']} partidas variables. "
                f"{c['lectura'][0].upper()}{c['lectura'][1:]}.")
    if c["id"] == "CR-02":
        return (f"factor {es(c['factor'], 4)} frente a una mediana de {es(c['mediana_otros'], 4)} en los otros {c['meses_comparados']} meses "
                f"sin parada, cuyo mínimo es {es(c['minimo_otros'], 4)}. Z robusto {es(c['z_robusto'])}; a {es(c['desviaciones_tipicas'])} "
                f"desviaciones típicas de la media. Fuera del rango intercuartílico: {'sí' if c['fuera_por_iqr'] else 'no'}. "
                f"Sus {es(c['mwh_brutos'], 3)} MWh son los de la fórmula ({es(c['mwh_de_la_formula'], 3)}). "
                f"{c['lectura'][0].upper()}{c['lectura'][1:]}.")
    if c["id"] == "CR-03":
        return f"{c['apuntes']} apuntes, con proyecto o elemento {c['con_proyecto_o_elemento']}; se comprueba en {c['se_comprueba_en']}."
    if c["id"] == "CR-04":
        return "; ".join(f"{a['activo']} en {a['clase_coste']} de {a['ejercicio']}: {es(a['apuntes'])} apuntes, {es(a['importe'])} €"
                         for a in c["apuntes_como_activo"]) + "."
    if c["id"] == "CR-05":
        return (f"{es(c['apuntes'])} apuntes, el {es(c['pct'])} %: {es(c['por_dia']['sábado'])} en sábado y {es(c['por_dia']['domingo'])} en domingo. "
                f"Por origen: {', '.join(f'{k} {v}' for k, v in c['por_origen'].items())}. Fuera del mes de su fichero: {c['fuera_del_mes_de_su_fichero']}.")
    if c["id"] == "CR-06":
        return "; ".join(f"{x['tabla'][-4:]} {x['escenario']} {x['clase_coste']} {x['centro_coste']}: diciembre "
                         f"{'+' if x['diferencia'] > 0 else ''}{es(x['diferencia'])} € sobre el mes, {es(x['suma_doce_meses'])} € en el año"
                         for x in c["filas"]) + "."
    return f"se comprueba en {c['se_comprueba_en']}."


# =====================================================================================================================
# 8. La ejecución entera
# =====================================================================================================================

DICC_TABLAS = []   # las tablas del diccionario del origen; se llenan al leerlo


def leer_diccionario(cfg, huellas):
    """Lee el diccionario del origen y comprueba que describe estos ficheros: misma huella en cada entrada."""
    ruta = Path(cfg["raiz"]) / cfg["diccionario_origen"]
    if not ruta.exists():
        return None, False, f"no existe {cfg['diccionario_origen']}"
    dicc = json.loads(ruta.read_text(encoding="utf-8"))
    if dicc["resultado"]["estado"] in ("PARADO", "ERROR"):
        return dicc, False, f"el diccionario del origen paró con estado {dicc['resultado']['estado']}"
    suyas = {e["ruta"]: e["sha256"] for e in dicc["entradas"]}
    if suyas != huellas:
        return dicc, False, "las huellas del diccionario del origen no son las de los ficheros"
    return dicc, True, ""


def diagnosticar(cfg, r, t, dicc, fecha):
    """Todos los bloques del método sobre las tablas leídas, partiendo del diccionario del origen, a la fecha de
    cierre."""
    DICC_TABLAS.clear()
    DICC_TABLAS.extend(dicc["tablas"])
    fichas = campos_dicc(dicc)
    problemas, pendientes, no_aplicado = [], [], []

    r["inspeccion"] = bloque_inspeccion(t, dicc, fichas)
    r["estructura"] = bloque_estructura(t, fichas, cfg)
    r["nombres"] = [x for x in r["estructura"]["nombres"]]
    r["tipos"] = bloque_tipos(t, fichas)
    aus = bloque_ausentes(t, fichas, dicc, cfg, problemas)
    r["celdas_vacias"] = aus["celdas_vacias"]
    r["nulos_por_segmento"] = aus["nulos_por_segmento"]
    r["codigos_de_ausencia"] = aus["codigos_de_ausencia"]
    r["vacios_por_fila"] = aus["vacios_por_fila"]
    r["duplicados"] = bloque_duplicados(t, fichas)
    cat = bloque_categoricas(t, fichas, dicc)
    r["categoricas"] = {"variantes": cat["variantes"], "espacios_por_fuera": cat["espacios_por_fuera"]}
    r["categorias_raras"] = cat["categorias_raras"]
    r["instrucciones_en_texto"] = cat["instrucciones_en_texto"]
    nume = bloque_numericas(t, fichas, cfg, problemas)
    r.update(nume)
    r["fechas"] = bloque_fechas(t, fichas, fecha)
    RN, aux = reglas_de_negocio(t, fichas, fecha)
    r["reglas_de_negocio"] = RN
    r["afirmaciones_diccionario"] = afirmaciones_diccionario(t, dicc)
    r["comprobaciones_basicas"] = comprobaciones_basicas(t)
    RA = reglas_aprobadas(t)
    r["reglas_candidatas"] = RA
    r["cuestiones_reconocimiento"] = cuestiones_reconocimiento(t, r["outliers"], aux)
    r["cruces"] = explicar_cruces(bloque_cruces(t), t)
    r["riesgos_modelo"] = []
    r["datos_personales"] = [{"tabla": d.get("tabla"), "columna": d.get("columna")} for d in dicc.get("datos_personales", [])]

    # Variantes y espacios: son problemas si aparecen
    for v in cat["variantes"]:
        anadir(problemas, bloque="3.7", tabla=v["tabla"], columna=v["columna"], resultado=f"valores que colapsan al normalizar: {', '.join(v['valores'])}",
               observacion="la misma categoría escrita de dos formas", posible_accion="unificar en la corrección")
    for o in cat["instrucciones_en_texto"]:
        anadir(problemas, bloque="3.7", tabla=o["tabla"], columna=o["columna"], resultado=f"texto con forma de orden en la fila {o['fila']}",
               observacion="se registra y no se obedece", posible_accion="revisar el texto con quien lo escribió")
    for e in r["escala"]:
        if e["salto"]:
            e["explicacion"] = ""
            act = t["activos_fijos"]
            if e["tabla"] == "activos_fijos":
                ratio = (num(act[e["columna"]]) / num(act["coste"])).dropna()
                e["proporcion_del_coste"] = {"minimo": round(float(ratio.min()), 4), "maximo": round(float(ratio.max()), 4),
                                             "salto": escala(ratio)["salto"]}
                if not e["proporcion_del_coste"]["salto"]:
                    e["explicacion"] = (f"los activos van de una revisión de recarga a la instalación entera: en proporción a "
                                        f"su coste, la columna va de {es(ratio.min(), 4)} a {es(ratio.max(), 4)}, sin salto")
            if not e["explicacion"]:
                anadir(problemas, bloque="3.3", tabla=e["tabla"], columna=e["columna"],
                       resultado=f"salto de orden de magnitud, factor {e['factor']}", observacion="posible escala perdida",
                       posible_accion="preguntar al dueño del dato antes de usar la columna")

    # Atípicos que marcan los dos métodos y que nada del caso explica: lo que el plan no prevé va a problemas (§12)
    for o in r["outliers"]:
        if o["los_dos"] and not o["explicacion"]:
            tabla = t[o["tabla"]]
            if o["tabla"] == "extracto":
                det = "; ".join(f"apunte {tabla.at[i, 'id_apunte']} de {tabla.at[i, 'fichero'][-6:]}, {es(float(tabla.at[i, 'importe']))} €"
                                for i in o["_dos"])
            else:
                det = "; ".join(f"fila {i}" for i in o["_dos"])
            anadir(problemas, bloque="3.8", tabla=o["tabla"], columna=o["columna"],
                   resultado=f"{o['los_dos']} valores marcados por los dos métodos en {o['grupo']} ({det})",
                   filas_afectadas=o["los_dos"], pct_filas=pct(o["los_dos"], o["n"]),
                   observacion=f"mediana {es(o['mediana'])}; ninguna regla del caso los explica. Un atípico no es un error",
                   posible_accion="preguntar a administración si esos meses llevan algo extraordinario; la corrección mide si cambia alguna respuesta",
                   mueve_cifras=True)

    # Reglas de negocio, afirmaciones y reglas aprobadas con filas en contra
    for x in RN:
        if x["medible"] and x["filas_en_contra"]:
            anadir(problemas, bloque="3.10", tabla="", columna=x["id"], resultado=f"{x['filas_en_contra']} en contra de {x['total']}: {x['regla']}",
                   filas_afectadas=x["filas_en_contra"], observacion=x["detalle"],
                   posible_accion="preguntar a control de gestión antes de usar esas filas")
    for a in r["afirmaciones_diccionario"]:
        if not a["coincide"]:
            anadir(problemas, bloque="3.10", tabla=a["tabla"], columna=", ".join(a["columnas"]),
                   resultado=f"el recuento rehecho ({a['filas_en_contra']}) no coincide con el del diccionario del origen ({a['diccionario_del_origen']})",
                   observacion="dos medidas de la misma afirmación que no casan", posible_accion="revisar las dos implementaciones")
    for x in RA:
        if x["filas_que_incumplen"]:
            anadir(problemas, bloque="3.10", tabla=x["tabla"], columna=", ".join(x["columnas"]),
                   resultado=f"{x['filas_que_incumplen']} filas incumplen {x['id']}: {x['regla']} (filas {x['filas']})",
                   filas_afectadas=x["filas_que_incumplen"], pct_filas=pct(x["filas_que_incumplen"], x["total"]),
                   observacion="regla aprobada en las reglas 1.4 §5: avisa de algo que llegó mal",
                   posible_accion="preguntar a control de gestión antes de usar esa fila; nunca quitarla")
    for x in r["cruces"]:
        sin_exp = x["sin_pareja_derecha"] and not x.get("explicacion_sin_pareja_derecha")
        if x["sin_pareja_izquierda"] or sin_exp:
            anadir(problemas, bloque="3.11", tabla=x["izquierda"], columna=", ".join(x["clave"]),
                   resultado=f"claves sin pareja: {x['sin_pareja_izquierda']} a la izquierda y {x['sin_pareja_derecha']} a la derecha",
                   filas_afectadas=x["filas_sin_pareja_izquierda"], observacion=x["nota"],
                   posible_accion="preguntar antes de cruzar: una clave sin pareja no es un error por sí sola")

    # Las dos cuestiones del factor de carga del reconocimiento pasan a problemas
    cr1 = next(c for c in r["cuestiones_reconocimiento"] if c["id"] == "CR-01")
    anadir(problemas, bloque="3.10", tabla="operacion_mensual", columna="factor_carga",
           resultado=f"marzo de 2024 trae un factor de {es(cr1['factor'], 4)} con {cr1['horas_disponibles']} horas disponibles",
           filas_afectadas=1, pct_filas=pct(1, len(t["operacion_mensual"])),
           observacion="contradice al diccionario de la organización: sin horas no hay factor. No mueve ninguna cifra: los MWh del mes son 0 con cualquier factor. Qué representa no se puede saber con los datos",
           posible_accion="ninguna sobre las cifras; si se quiere saber qué representa, preguntar a operación",
           mueve_cifras=False)
    cr2 = next(c for c in r["cuestiones_reconocimiento"] if c["id"] == "CR-02")
    anadir(problemas, bloque="3.8", tabla="operacion_mensual", columna="factor_carga",
           resultado=(f"junio de 2025 trae un factor de {es(cr2['factor'], 4)}, con z robusto {es(cr2['z_robusto'])} frente a los "
                      f"otros {cr2['meses_comparados']} meses sin parada, cuyo mínimo es {es(cr2['minimo_otros'], 4)}"),
           filas_afectadas=1, pct_filas=pct(1, len(t["operacion_mensual"])),
           observacion=(f"sus MWh son los de la fórmula con ese factor y de ellos salen los {cr2['devengos_variables_del_mes']['apuntes']} "
                        f"devengos variables del mes, {es(cr2['devengos_variables_del_mes']['importe'])} €. Si el dato es bueno solo lo "
                        "puede decir la planta: no se puede saber con los datos"),
           posible_accion="confirmar el dato con operación; la corrección mide si cambia alguna respuesta",
           mueve_cifras=True)

    # Reglas que se ven en los datos y nadie ha escrito: esperan la aprobación de la persona responsable (§11)
    for x in reglas_nuevas(t):
        r["reglas_candidatas"].append(x)
        pendientes.append({"id": f"P-{len(pendientes) + 1:02d}", "tabla": x["tabla"], "columna": ", ".join(x["columnas"]),
                           "pregunta": f"¿Se aprueba la regla candidata {x['id']}, «{x['regla']}»? Hoy la incumplen "
                                       f"{x['filas_que_incumplen']} filas de {x['total']}.",
                           "opciones": ["aprobarla: pasa a las reglas de negocio por la cascada y se comprueba en la ejecución siguiente",
                                        "descartarla"]})

    # Lo que no se aplicó y por qué
    no_aplicado += [
        {"control": "riesgos para un modelo", "motivo": "el caso no entrena ningún modelo (ficha, «El problema»)"},
        {"control": "rangos de la tabla «Lo esperable»", "motivo": "las reglas no tienen esa tabla; los rangos de negocio son los que fijan las propias reglas, comprobados en el bloque 3.10"},
        {"control": "fechas de Excel", "motivo": "todas las fechas llegan como texto aaaa-mm-dd; se buscó un número entre 20.000 y 60.000 y no hay ninguno"},
        {"control": "veredicto de concentración en columnas con más de la mitad vacía", "motivo": "el doble del porcentaje global pasa del 100 %: la regla no puede dar «concentrados»; se dan los porcentajes de cada segmento"},
        {"control": "correlación entre variables", "motivo": "no es un bloque del método; las columnas calculadas de la operación ya se comprueban con sus fórmulas declaradas"},
        {"control": "cómo cuenta Power Query las celdas vacías", "motivo": "se comprueba en el paso siguiente con el recuento por columna de este JSON"},
        {"control": "si el factor de carga de junio de 2025 es bueno", "motivo": "no se puede saber con los datos: solo lo dice la planta"},
        {"control": "las reglas de análisis R1 a R7, R10, R11 y R12", "motivo": "son criterios de cálculo, no propiedades de los datos que llegan"},
    ]
    for i, p in enumerate(problemas, start=1):
        p["id"] = f"C-{i:02d}"
    r["problemas"] = problemas
    r["pendientes"] = pendientes
    r["no_aplicado"] = no_aplicado
    r["datos_personales_informe"] = datos_personales(cfg)
    r["controles"] = controles(r, t)
    return r


def datos_personales(cfg):
    """El apartado de datos personales que pide la regla 6 del bloque común."""
    ruta = Path(cfg["raiz"]) / cfg["proteccion"]
    if ruta.exists():
        p = json.loads(ruta.read_text(encoding="utf-8"))
        return {"proteccion": f"Protección descrita en {cfg['proteccion']}: {json.dumps(p, ensure_ascii=False)[:400]}",
                "reglas": "Ver las reglas de negocio, apartado 9."}
    return {"proteccion": f"No existe {cfg['proteccion']}: los datos no pasaron por la protección. Ninguna columna llegó "
                          "protegida, así que no hay técnica, aprobación ni protocolo que nombrar.",
            "reglas": "Las reglas de negocio (apartado 9) dicen que no hay datos personales: los responsables de cada centro "
                      "aparecen por su cargo. El diccionario del origen no encontró ninguno en claro."}


def controles(r, t):
    """Las cifras de control, con nombres fijos, para compararlas con tests/cifras_de_referencia.json."""
    ex = t["extracto"]
    rn = {x["id"]: x for x in r["reglas_de_negocio"]}
    ra = {x["id"]: x for x in r["reglas_candidatas"]}
    imp = num(ex["importe"])
    fecha = fec(ex["fecha_contabilizacion"])
    tc, te = ex["centro_coste"].ne(""), ex["elemento_pep"].ne("")
    sin_obj = ~tc & ~te
    cierre = ex["origen"].isin(ORIGENES_DE_CIERRE)
    cr = {c["id"]: c for c in r["cuestiones_reconocimiento"]}
    inv = {(a["activo"], a["clase_coste"], a["ejercicio"]): a["apuntes"] for a in cr["CR-04"]["apuntes_como_activo"]}
    presentes = set(zip(ex["fichero"].str[-6:], ex["clase_coste"]))
    meses = sorted(ex["fichero"].str[-6:].unique())
    tarifas = rn["RN-09"]["tarifas"]
    return {
        "apuntes": len(ex),
        "ficheros_extracto": int(ex["fichero"].nunique()),
        "suma_extracto": r["cuadre_carga"]["total_extracto"]["suma_exacta"],
        "apuntes_fecha_fuera_de_su_fichero": int(ex["fichero"].str[-6:].ne(fecha.dt.strftime("%Y%m")).sum()),
        "presupuestos": {p["tabla"]: {"filas_antes": p["filas_antes"], "filas_despues": p["filas_despues"], "suma": p["suma"]}
                         for p in r["cuadre_carga"]["presupuestos"]},
        "apuntes_por_origen": {k: int(v) for k, v in ex["origen"].value_counts().items()},
        "celdas_vacias_total": r["celdas_vacias"]["total"],
        "celdas_vacias_extracto": {c: r["celdas_vacias"]["por_tabla"]["extracto"][c] for c in ("centro_coste", "elemento_pep", "proyecto", "activo")},
        "apuntes_con_centro_y_elemento": int((tc & te).sum()),
        "apuntes_sin_objeto": int(sin_obj.sum()),
        "apuntes_sin_objeto_que_no_son_activacion_cl30": int((sin_obj & ex["clase_coste"].ne("CL30")).sum()),
        "importes_negativos": int(imp.lt(0).sum()),
        "negativos_que_no_son_liquidacion_cl20": int((imp.lt(0) & ~(ex["origen"].eq("liquidacion") & ex["clase_coste"].eq("CL20"))).sum()),
        "importes_cero": int(imp.eq(0).sum()),
        "apuntes_en_fin_de_semana": cr["CR-05"]["apuntes"],
        "apuntes_de_cierre": int(cierre.sum()),
        "apuntes_de_cierre_fuera_del_ultimo_dia": ra["RA-03"]["filas_que_incumplen"],
        "documentos": int(ex["documento"].nunique()),
        "documentos_con_posiciones_no_seguidas": ra["RA-04"]["documentos_que_incumplen"],
        "apuntes_a_proyecto": int(te.sum()),
        "apuntes_a_proyecto_fuera_de_fechas": rn["RN-05"]["filas_en_contra"],
        "saldos_elemento_mes": rn["RN-13"]["total"],
        "saldos_elemento_mes_distintos_de_cero": rn["RN-13"]["filas_en_contra"],
        "mantenimiento_en_parada": cr["CR-03"]["apuntes"],
        "mantenimiento_en_parada_sin_su_liquidacion": ra["RA-05"]["filas_que_incumplen"],
        "meses_con_partida": {c: sum(1 for m in meses if (m, c) in presentes) for c in VARIABLES + TODOS_LOS_MESES},
        "tarifa_enresa": tarifas,
        "dias_parada": {a: int(sum(int(d) for m, d in zip(t["operacion_mensual"]["mes"], t["operacion_mensual"]["dias_parada"]) if m[:4] == a))
                        for a in sorted(t["operacion_mensual"]["mes"].str[:4].unique())},
        "pares_amortizacion": rn["RN-20"]["total"],
        "pares_amortizacion_con_diferencia": rn["RN-20"]["filas_en_contra"],
        "filas_fiscal_maxima_distinta_del_3_por_ciento": rn["RN-21"]["filas_en_contra"],
        "activaciones_distintas_del_coste": rn["RN-22"]["filas_en_contra"],
        "inv2024_activaciones_2024": inv.get(("INV2024", "CL30", "2024"), 0),
        "inv2024_amortizaciones_2025": inv.get(("INV2024", "CL12", "2025"), 0),
        "inv2025_activaciones_2025": inv.get(("INV2025", "CL30", "2025"), 0),
        "comprobaciones_basicas_filas_en_contra": {x["id"]: x["filas_que_incumplen"] for x in r["comprobaciones_basicas"]},
        "reglas_aprobadas_filas_en_contra": {x["id"]: x["filas_que_incumplen"] for x in r["reglas_candidatas"] if x["aprobada"]},
    }


def resumir(r):
    """Estado, riesgo y resumen de una ejecución completa."""
    en_contra = sum(x["filas_que_incumplen"] for x in r["reglas_candidatas"] if x["aprobada"]) + \
        sum(x["filas_que_incumplen"] for x in r["comprobaciones_basicas"]) + \
        sum(x["filas_en_contra"] or 0 for x in r["reglas_de_negocio"] if x["medible"])
    r["resultado"]["estado"] = "AVISO" if (r["problemas"] or r["pendientes"]) else "OK"
    # Riesgo para quien use el resultado: alto si una regla tiene filas en contra; medio si un problema puede mover cifras
    r["resultado"]["riesgo"] = "alto" if en_contra else ("medio" if any(p.get("mueve_cifras") for p in r["problemas"]) else "bajo")
    n_p, n_q = len(r["problemas"]), len(r["pendientes"])
    r["resultado"]["resumen"] = (
        f"Las doce tablas se leyeron enteras, con {r['cuadre_carga']['total_extracto']['filas']} apuntes en el extracto; las "
        f"ocho comprobaciones básicas, las reglas del caso y las cinco del apartado 5 tienen {en_contra} filas en contra. Quedan {n_p} "
        f"{'problema' if n_p == 1 else 'problemas'} con su cifra y {n_q} {'pendiente' if n_q == 1 else 'pendientes'} "
        "para la persona responsable.")


def ejecutar(cfg):
    """Lee, cuadra la carga, comprueba el diccionario, diagnostica, valida y escribe. Devuelve el resultado."""
    t0 = time.perf_counter()
    raiz = Path(cfg["raiz"])
    raw = raiz / cfg["raw"]
    antes = huellas_raw(raiz, raw)
    # La fecha de cierre, del último extracto contrastado con el manifiesto (reglas de negocio §5); si no se puede fijar, para
    try:
        fecha, motivo_fecha = fecha_cierre.fecha_de_cierre(raw), ""
    except fecha_cierre.FechaDeCierreMal as error:
        fecha, motivo_fecha = None, f"no se puede fijar la fecha de cierre: {error}"
    r = resultado_base(cfg, antes, fecha)
    t, ficheros = leer_tablas(cfg, raw)
    por_ruta = {f["ruta"].relative_to(raiz).as_posix(): f["df"] for f in ficheros.values()}
    for e in r["entradas"]:
        df = por_ruta.get(e["ruta"])
        e["filas"], e["columnas"] = (len(df), df.shape[1]) if df is not None else (None, None)
        e["bytes"] = (raiz / e["ruta"]).stat().st_size
    manifiesto = json.loads((raiz / cfg["manifiesto"]).read_text(encoding="utf-8"))
    dicc, coincide, motivo = leer_diccionario(cfg, antes)
    r["con_diccionario"] = coincide
    dicc_ficheros = None
    if coincide:
        dicc_ficheros = {}
        for td in dicc["tablas"]:
            for f in td["lectura"].get("ficheros", []):
                dicc_ficheros[f["fichero"]] = f
    r["cuadre_carga"] = cuadre_de_la_carga(t, ficheros, manifiesto, cfg["presupuestos"], dicc_ficheros)
    if r["cuadre_carga"]["fallos"]:
        r["resultado"].update({"estado": "ERROR", "riesgo": "alto",
                               "resumen": f"El cuadre de la carga no cuadra en {len(r['cuadre_carga']['fallos'])} puntos: el diagnóstico no sigue."})
        r["segundos"] = round(time.perf_counter() - t0, 2)
        escribir(cfg, r)
        return r
    if motivo_fecha:
        r["resultado"].update({"estado": "PARADO", "riesgo": "alto",
                               "resumen": f"El diagnóstico no empieza: {motivo_fecha}.",
                               "siguiente": "revisar la entrega: los extractos y el corte del manifiesto"})
        r["motivo_parada"] = motivo_fecha
        r["segundos"] = round(time.perf_counter() - t0, 2)
        escribir(cfg, r)
        return r
    if not coincide:
        r["resultado"].update({"estado": "PARADO", "riesgo": "alto",
                               "resumen": f"El diagnóstico no empieza: {motivo}. Hay que repetir la cadena desde diccionario-datos.",
                               "siguiente": "diccionario-datos"})
        r["motivo_parada"] = motivo
        r["segundos"] = round(time.perf_counter() - t0, 2)
        escribir(cfg, r)
        return r
    diagnosticar(cfg, r, t, dicc, fecha)
    resumir(r)
    despues = huellas_raw(raiz, raw)
    r["huellas_iguales"] = antes == despues
    r["segundos"] = round(time.perf_counter() - t0, 2)
    return cerrar(cfg, r, antes, despues)


if __name__ == "__main__":
    print(sys.executable)
    resultado = ejecutar(config_por_defecto())
    print(f"estado {resultado['resultado']['estado']}; {resultado['resultado']['resumen']}")
    for fallo in resultado.get("validacion", {}).get("fallos", []) + resultado.get("cuadre_carga", {}).get("fallos", []):
        print(f"FALLO: {fallo}")
    print(f"segundos {resultado.get('segundos')}")
    sys.exit(0 if resultado["resultado"]["estado"] in ("OK", "AVISO") else 1)
