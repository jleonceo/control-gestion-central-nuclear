"""Cuadro de mando de la Central Nuclear Meridiana en un solo HTML, con las cuatro páginas del Power BI.

Sigue assets/06_patron_cuadro_de_mando.md: un HTML que se abre sin internet, con los datos y el JavaScript dentro, sin
librerías. Repite las cuatro páginas que escribe scripts/10_cuadro_de_mando.py en Power BI: el gasto, las desviaciones,
la producción y la recarga, con filtros de año, mes, centro, partida y proyecto, de lo general a lo concreto (D8).

Las cifras no son nuevas. Con los filtros de partida (año 2025, todo lo demás «Todos») tienen que dar las de
informes/indicadores.json, que deja scripts/06_indicadores.py; con otro filtro, el navegador repite el mismo cálculo que
`resumen()` hace en Python, y la prueba lo compara. Antes de escribir nada, para si:
- una entrada es más vieja que el script que la crea (`comprobar_orden`);
- una cifra sin filtros no coincide con indicadores.json, o los MWh presupuestados no dan los de la pregunta 3;
- cambia la huella de data/ entre el principio y el final.

El mínimo de 30 casos del patrón no aplica: el caso no tiene clientes; cada cifra es una suma de apuntes de la central.

Lee: data/processed/ (extracto, presupuestos, operación y maestros) e informes/indicadores.json.
Deja: informes/cuadro_de_mando.html, informes/cuadro_de_mando_html.json y informes/cuadro_de_mando_desviaciones.csv.
Prueba: tests/probar_11_cuadro_de_mando_html.py. Capturas: informes/capturas_cuadro_mando/, con Chrome sin ventana.

Uso:
    python -W error scripts/11_cuadro_de_mando_html.py
Sale con 0 si escribe y con 1 si para.
"""

import calendar
import csv
import datetime as dt
import hashlib
import html
import json
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pandas as pd

# =====================================================================================================================
# 0 · Configuración
# =====================================================================================================================

CASO = Path(__file__).resolve().parents[1]
PROC = CASO / "data" / "processed"
DATA = CASO / "data"
RUTA_IND = CASO / "informes" / "indicadores.json"
RUTA_HTML = CASO / "informes" / "cuadro_de_mando.html"
RUTA_JSON = CASO / "informes" / "cuadro_de_mando_html.json"
RUTA_CSV = CASO / "informes" / "cuadro_de_mando_desviaciones.csv"

# El Python tiene que tener las versiones del entorno congelado del caso, esté donde esté instalado
sys.path.insert(0, str(Path(__file__).resolve().parent))
import entorno_del_caso  # noqa: E402

# Cada entrada con el script que la crea: si la entrada es más vieja, sus cifras son de antes del último cambio
ORDEN = [(RUTA_IND, CASO / "scripts" / "06_indicadores.py"),
         (PROC / "hechos_extracto.parquet", CASO / "scripts" / "04_transformacion_datos.py")]

# La actividad presupuestada de la regla R3. La parada presupuestada de cada año la mantiene control de gestión en
# data/parametros/ (reglas de negocio §5); un año con la fila vacía no tiene recarga
POTENCIA_MW, FACTOR_PRESUPUESTADO = 1000, 0.90
RUTA_PARADAS = DATA / "parametros" / "paradas_presupuestadas.csv"


def paradas_presupuestadas():
    """La parada presupuestada de cada año, de su primer a su último día, o None si el año no tiene recarga."""
    with open(RUTA_PARADAS, encoding="utf-8", newline="") as h:
        return {int(f["anio"]): (dt.date.fromisoformat(f["primer_dia"]), dt.date.fromisoformat(f["ultimo_dia"]))
                if f["primer_dia"] else None for f in csv.DictReader(h)}


def filtros_de_partida(d):
    """Los filtros con los que se abre el cuadro: el año de la fecha de cierre y la última recarga."""
    return {"anio": int(d["fecha_datos"][:4]), "mes": "Todos", "centro": "Todos", "partida": "Todos",
            "proyecto": d["listas"]["proyectos"][0]}
CLASE_RECARGA = "CL10"          # los trabajos de la recarga cargados a su proyecto (reglas de negocio §3)

CENTIMO = 0.005


class Parada(Exception):
    """El script para a propósito: una guardia salta antes de escribir."""


# =====================================================================================================================
# 1 · Ayudas
# =====================================================================================================================

def exigir(condicion, motivo):
    """Para con su motivo si la condición no se cumple."""
    if not condicion:
        raise Parada(motivo)


def huella(carpeta):
    """SHA-256 de todos los ficheros de una carpeta, en orden de ruta."""
    h = hashlib.sha256()
    for f in sorted(p for p in carpeta.rglob("*") if p.is_file()):
        h.update(str(f.relative_to(carpeta)).encode("utf-8"))
        h.update(f.read_bytes())
    return h.hexdigest()


def comprobar_orden(pares):
    """Para si una entrada es más vieja que el script que la crea (patrón 06, §8)."""
    for entrada, creador in pares:
        exigir(entrada.exists(), f"falta {entrada.name}: hay que lanzar antes {creador.name}")
        exigir(entrada.stat().st_mtime >= creador.stat().st_mtime,
               f"{entrada.name} es más vieja que {creador.name}: hay que lanzar antes {creador.name}")


def redondear(x, decimales=2):
    """Redondeo como Excel (la mitad hacia arriba), no al par."""
    return float(Decimal(str(x)).quantize(Decimal(1).scaleb(-decimales), rounding=ROUND_HALF_UP))


def cerca(a, b, tol=CENTIMO):
    """Dos cifras iguales con la tolerancia dada; dos vacíos también lo son."""
    if a is None or b is None:
        return a is None and b is None
    return abs(float(a) - float(b)) <= tol


# =====================================================================================================================
# 2 · Datos del HTML: una fila por combinación, todo lo que el navegador necesita para filtrar
# =====================================================================================================================

def mwh_presupuestados(anio, mes):
    """MWh presupuestados de un mes por la regla R3: cada día fuera de la parada presupuestada, 24 h a 1.000 MW y 0,90."""
    parada = paradas_presupuestadas().get(anio)
    dias = 0
    for d in range(1, calendar.monthrange(anio, mes)[1] + 1):
        dia = dt.date(anio, mes, d)
        if parada is None or not parada[0] <= dia <= parada[1]:
            dias += 1
    return dias * 24 * POTENCIA_MW * FACTOR_PRESUPUESTADO


def preparar_datos():
    """Las tablas del cuadro como listas, con los nombres que lee la Dirección en lugar de los códigos de SAP."""
    ind = json.loads(RUTA_IND.read_text(encoding="utf-8"))
    fecha_datos = pd.Timestamp(ind["fecha_datos"])
    ext = pd.read_parquet(PROC / "hechos_extracto.parquet")
    pres = pd.read_parquet(PROC / "hechos_presupuesto_gasto.parquet")
    oper = pd.read_parquet(PROC / "hechos_operacion.parquet")
    clases = pd.read_parquet(PROC / "dim_clase_coste.parquet").set_index("clase_coste")["nombre"]
    centros = pd.read_parquet(PROC / "dim_centro_coste.parquet").set_index("centro_coste")
    pep = pd.read_parquet(PROC / "dim_elemento_pep.parquet").set_index("elemento_pep")
    pres_proy = pd.read_parquet(PROC / "hechos_presupuesto_proyectos.parquet")

    # El gasto: los apuntes a los tres centros de coste, por año, mes, centro y partida (reglas de negocio §5)
    g = ext[ext["centro_coste"].notna()].copy()
    g["anio"], g["mes"] = g["ejercicio"].astype(int), g["periodo"].astype(int)
    g["centro"], g["partida"] = g["centro_coste"].map(centros["nombre"]), g["clase_coste"].map(clases)
    exigir(g["centro"].notna().all() and g["partida"].notna().all(), "un apunte con centro o partida sin maestro")
    gasto = (g.groupby(["anio", "mes", "centro", "partida"], as_index=False)["importe"].sum()
             .sort_values(["anio", "mes", "centro", "partida"]))

    # El presupuesto del escenario base, solo de los meses cerrados: los de después no se comparan (reglas de negocio §5)
    p = pres[(pres["escenario"] == "base") & (pd.to_datetime(pres["fecha_mes"]) <= fecha_datos)].copy()
    fm = pd.to_datetime(p["fecha_mes"])
    p["anio"], p["mes"] = fm.dt.year, fm.dt.month
    p["centro"], p["partida"] = p["centro_coste"].map(centros["nombre"]), p["clase_coste"].map(clases)
    presupuesto = (p.groupby(["anio", "mes", "centro", "partida"], as_index=False)["importe"].sum()
                   .sort_values(["anio", "mes", "centro", "partida"]))

    # Las desviaciones frente al flexible, tal cual las dejó scripts/06 (pregunta 3); a quién se pide: R1
    p3 = next(x for x in ind["preguntas"] if x["id"] == "P3")
    desv = []
    for f in p3["detalle"]["filas"]:
        anio, mes = int(f["mes"][:4]), int(f["mes"][5:7])
        pasa, recarga = bool(f["pasa_umbral"]), bool(f["con_la_recarga"])
        quien = "Proyecto de la recarga" if recarga else centros.loc[f["centro_coste"], "responsable"]
        desv.append([anio, mes, centros.loc[f["centro_coste"], "nombre"], f["nombre"], f["real"], f["flexible"],
                     f["desviacion_flexible"], int(pasa), int(recarga), quien if pasa else None, f["presupuesto"],
                     f["grupo"]])

    # La operación de la planta, con los MWh presupuestados solo en los años con presupuesto de gasto
    anios_con_presupuesto = set(presupuesto["anio"])
    om = pd.to_datetime(oper["mes"])
    operacion = [[int(m.year), int(m.month), float(r.mwh_brutos), float(r.horas_disponibles), int(r.dias_parada),
                  mwh_presupuestados(m.year, m.month) if m.year in anios_con_presupuesto else None]
                 for m, r in zip(om, oper.itertuples()) if m <= fecha_datos]

    # La recarga: los trabajos cargados a los elementos de sus proyectos, y su presupuesto (reglas de negocio §3)
    es_recarga = pep["tipo_proyecto"].eq("recarga")
    rc = ext[ext["clase_coste"].eq(CLASE_RECARGA) & ext["elemento_pep"].map(es_recarga).fillna(False).astype(bool)].copy()
    rc["proyecto"], rc["elemento"] = rc["elemento_pep"].map(pep["nombre_proyecto"]), rc["elemento_pep"].map(pep["nombre_elemento"])
    rc["anio"], rc["mes"] = rc["ejercicio"].astype(int), rc["periodo"].astype(int)
    recarga = rc.groupby(["proyecto", "elemento", "anio", "mes"], as_index=False)["importe"].sum()
    pp = pres_proy[pres_proy["elemento_pep"].map(es_recarga).fillna(False).astype(bool)].copy()
    fp = pd.to_datetime(pp["fecha_mes"])
    pp["proyecto"], pp["elemento"] = pp["elemento_pep"].map(pep["nombre_proyecto"]), pp["elemento_pep"].map(pep["nombre_elemento"])
    pp["anio"], pp["mes"] = fp.dt.year, fp.dt.month
    recarga_presu = pp.groupby(["proyecto", "elemento", "anio", "mes"], as_index=False)["importe"].sum()

    def filas(df, cols):
        return [[x.item() if hasattr(x, "item") else x for x in fila] for fila in df[cols].itertuples(index=False)]

    # La recarga del último año partida en días y coste por día, con la energía que no se produjo (pregunta 4, versión 1.1)
    p4 = {c["nombre"]: c["valor"] for c in next(x for x in ind["preguntas"] if x["id"] == "P4")["cifras"]}
    reparto = [p4.get(k) for k in ("dias_presupuestados", "dias_reales", "eficiencia", "coste_por_dia",
                                   "energia_no_producida_mwh")]

    return {
        "fecha_datos": ind["fecha_datos"],
        "gasto": filas(gasto, ["anio", "mes", "centro", "partida", "importe"]),
        "presupuesto": filas(presupuesto, ["anio", "mes", "centro", "partida", "importe"]),
        "desv": desv,
        "oper": operacion,
        "recarga": filas(recarga, ["proyecto", "elemento", "anio", "mes", "importe"]),
        "recarga_presu": filas(recarga_presu, ["proyecto", "elemento", "anio", "mes", "importe"]),
        "recarga_reparto": reparto,
        "listas": {
            "anios": sorted({int(x) for x in gasto["anio"]}),
            "centros": [centros.loc[c, "nombre"] for c in ["OPER", "MANT", "ESTR"] if c in centros.index],
            "partidas": sorted(set(gasto["partida"])),
            "proyectos": sorted(set(recarga["proyecto"]), reverse=True),
        },
    }


# =====================================================================================================================
# 3 · Resumen en Python: las cifras de arriba de cada pestaña para cualquier filtro (lo que compara la prueba)
# =====================================================================================================================

def _vale(f, anio, mes, centro=None, partida=None):
    """Si una fila entra en los filtros de año, mes, centro y partida («Todos» deja pasar todo)."""
    return (anio == f["anio"] and (f["mes"] == "Todos" or mes == f["mes"])
            and (centro is None or f["centro"] == "Todos" or centro == f["centro"])
            and (partida is None or f["partida"] == "Todos" or partida == f["partida"]))


def resumen(d, f):
    """Las cifras de arriba de las cuatro pestañas con los filtros `f`; None donde no hay dato (no es un cero)."""
    # Gasto: el real con presupuesto suma solo los meses que tienen presupuesto con estos filtros (como en Power BI)
    gasto = [r for r in d["gasto"] if _vale(f, r[0], r[1], r[2], r[3])]
    pres = [r for r in d["presupuesto"] if _vale(f, r[0], r[1], r[2], r[3])]
    meses_con_pres = {(r[0], r[1]) for r in pres}
    real = sum(r[4] for r in gasto)
    presupuesto = sum(r[4] for r in pres) if pres else None
    real_con_pres = sum(r[4] for r in gasto if (r[0], r[1]) in meses_con_pres)
    desviacion = real_con_pres - presupuesto if presupuesto is not None else None
    ejecucion = real_con_pres / presupuesto if presupuesto else None

    # Desviaciones frente al flexible: las filas de la pregunta 3 con los mismos filtros
    dv = [r for r in d["desv"] if _vale(f, r[0], r[1], r[2], r[3])]
    pasan = [r for r in dv if r[7]]

    # Producción: es de toda la central; el centro y la partida solo cambian el gasto del coste por MWh
    op = [r for r in d["oper"] if _vale(f, r[0], r[1])]
    mwh = sum(r[2] for r in op)
    horas = sum(r[3] for r in op)
    presup_mwh = [r[5] for r in op if r[5] is not None]

    # Recarga: el proyecto elegido; la desviación, solo de los elementos con presupuesto
    rc = [r for r in d["recarga"] if r[0] == f["proyecto"] and _vale(f, r[2], r[3])]
    rp = [r for r in d["recarga_presu"] if r[0] == f["proyecto"] and _vale(f, r[2], r[3])]
    coste = sum(r[4] for r in rc) if rc else None
    pres_rc = sum(r[4] for r in rp)
    desv_rc = None
    for el in sorted({r[1] for r in rc} | {r[1] for r in rp}):
        p_el = sum(r[4] for r in rp if r[1] == el)
        if p_el != 0:
            c_el = sum(r[4] for r in rc if r[1] == el)
            desv_rc = (desv_rc or 0) + c_el - p_el

    return {
        "gasto": {"real": real, "presupuesto": presupuesto, "desviacion": desviacion, "ejecucion": ejecucion},
        "desviaciones": {"desviacion_flexible": redondear(sum(r[6] for r in dv)), "combinaciones": len(dv),
                         "pasan": len(pasan), "a_responsable": sum(1 for r in pasan if not r[8])},
        "produccion": {"mwh": mwh, "mwh_presupuestados": sum(presup_mwh) if presup_mwh else None,
                       "factor": mwh / (POTENCIA_MW * horas) if horas else None,
                       "coste_mwh": real / mwh if mwh else None},
        "recarga": {"coste": coste, "presupuesto": pres_rc if pres_rc != 0 else None, "desviacion": desv_rc,
                    "dias": sum(r[4] for r in op)},
    }


PASOS_PUENTE = [("Producir distinto de lo previsto", None), ("Precio de las partidas que siguen a los MWh", "variable"),
                ("La recarga, la parte que va a gasto", "escalonado"), ("Gastos fijos", "fijo")]


def puente(d, f):
    """Los cuatro pasos del presupuesto al real con los filtros `f` (versión 1.1): producir distinto, el flexible menos el
    presupuesto (R3 y R4); y lo que queda frente al flexible en las partidas variables, en las de la recarga y en las
    fijas. Suman el real menos el presupuesto de las combinaciones de la pregunta 3."""
    dv = [r for r in d["desv"] if _vale(f, r[0], r[1], r[2], r[3])]
    return [(paso, sum(r[5] - r[10] for r in dv) if grupo is None else sum(r[4] - r[5] for r in dv if r[11] == grupo))
            for paso, grupo in PASOS_PUENTE]


# =====================================================================================================================
# 4 · Comprobaciones: las cifras sin filtros contra indicadores.json (scripts/06), antes de escribir
# =====================================================================================================================

def comparaciones(d):
    """Cada cifra sin filtros frente a su cifra de indicadores.json, con la diferencia calculada."""
    ind = json.loads(RUTA_IND.read_text(encoding="utf-8"))

    def cifra(pregunta, nombre):
        p = next(x for x in ind["preguntas"] if x["id"] == pregunta)
        return next(c["valor"] for c in p["cifras"] if c["nombre"] == nombre)

    f = d["filtros_de_partida"]
    a = f["anio"]
    r = resumen(d, f)
    ranterior = resumen(d, f | {"anio": a - 1})
    p3 = next(x for x in ind["preguntas"] if x["id"] == "P3")
    p4 = next(x for x in ind["preguntas"] if x["id"] == "P4")
    filas = [
        (f"gasto real de {a}", r["gasto"]["real"], "P3 real", cifra("P3", "real"), CENTIMO),
        (f"presupuesto de {a}", r["gasto"]["presupuesto"], "P3 presupuesto", cifra("P3", "presupuesto"), CENTIMO),
        ("partida, centro y mes revisados", r["desviaciones"]["combinaciones"], "P3 combinaciones",
         cifra("P3", "combinaciones"), 0),
        ("pasan el umbral", r["desviaciones"]["pasan"], "P3 pasan_umbral", cifra("P3", "pasan_umbral"), 0),
        ("se piden a su responsable", r["desviaciones"]["a_responsable"], "P3 al_centro", cifra("P3", "al_centro"), 0),
        (f"MWh presupuestados de {a}", r["produccion"]["mwh_presupuestados"], "P3 mwh presupuestado",
         p3["detalle"]["mwh"]["presupuestado"], CENTIMO),
        (f"coste por MWh de {a}", r["produccion"]["coste_mwh"], f"P5 coste_mwh_{a}", cifra("P5", f"coste_mwh_{a}"),
         CENTIMO),
        (f"coste por MWh de {a - 1}", ranterior["produccion"]["coste_mwh"], f"P5 coste_mwh_{a - 1}",
         cifra("P5", f"coste_mwh_{a - 1}"), CENTIMO),
        ("puente del presupuesto al real", sum(v for _, v in puente(d, f)), "P3 real menos presupuesto",
         cifra("P3", "real") - cifra("P3", "presupuesto"), CENTIMO),
    ]
    # La recarga solo se compara en un año que la tiene: en otro, la pregunta 4 va sin cifras (scripts/06)
    if p4["cifras"]:
        filas += [
            (f"coste de la recarga de {a}", r["recarga"]["coste"], "P4 coste_real_proyecto",
             cifra("P4", "coste_real_proyecto"), CENTIMO),
            ("presupuesto de la recarga", r["recarga"]["presupuesto"], "P4 presupuesto_proyecto",
             cifra("P4", "presupuesto_proyecto"), CENTIMO),
            ("desviación de la recarga", r["recarga"]["desviacion"], "P4 desviacion_recarga",
             cifra("P4", "desviacion_recarga"), CENTIMO),
            (f"días de parada de {a}", r["recarga"]["dias"], "P4 dias_reales", cifra("P4", "dias_reales"), 0),
        ]
    return [{"cifra": n, "cuadro": v, "referencia": ref, "valor_referencia": vr,
             "diferencia": None if v is None or vr is None else float(v) - float(vr),
             "coincide": cerca(v, vr, tol)} for n, v, ref, vr, tol in filas]


# =====================================================================================================================
# 5 · CSV de las desviaciones que pasan el umbral, sin filtros
# =====================================================================================================================

def decimal_csv(x):
    """Dos decimales con coma, redondeados como Excel."""
    return f"{redondear(x):.2f}".replace(".", ",")


def texto_csv(d):
    """Las desviaciones que pasan el umbral, de la mayor a la menor, con punto y coma."""
    filas = sorted((r for r in d["desv"] if r[7]), key=lambda r: (-r[6], r[0], r[1], r[3]))
    lineas = ["Selección: todas las desviaciones que pasan el umbral",
              "Partida;Centro de coste;Mes;Real (€);Flexible (€);Desviación (€);A quién se pide"]
    for r in filas:
        lineas.append(f"{r[3]};{r[2]};{r[0]}-{r[1]:02d};{decimal_csv(r[4])};{decimal_csv(r[5])};{decimal_csv(r[6])};{r[9]}")
    return "\n".join(lineas) + "\n"


# =====================================================================================================================
# 6 · HTML: estilos, esqueleto de las pestañas, JavaScript y montaje
# =====================================================================================================================

CSS = """
*{box-sizing:border-box}body{margin:0;font-family:'Segoe UI',Arial,sans-serif;color:#0b0b0b;background:#fff;font-size:14px}
header{display:flex;align-items:baseline;gap:28px;padding:12px 24px 0}header b{font-size:18px}
nav button{background:none;border:0;padding:4px 0;margin-right:22px;font:inherit;font-size:15px;color:#52514e;cursor:pointer}
nav button[aria-selected=true]{color:#0b0b0b;font-weight:700;text-decoration:underline;text-underline-offset:6px}
.filtros{display:flex;gap:14px;padding:10px 24px 0;flex-wrap:wrap}.filtros label{display:flex;flex-direction:column;font-size:12px;color:#52514e}
.filtros select{font:inherit;font-size:13px;padding:2px 4px;min-width:120px}.filtros select:disabled{opacity:.45;pointer-events:none}
.viendo{padding:6px 24px;color:#52514e;font-size:13px;display:flex;gap:16px;align-items:center}
.viendo button{font:inherit;font-size:12px}
main{padding:0 24px}.pestana{display:none}.pestana.activa{display:block}
h2{font-size:19px;margin:6px 0 8px}
.cifras{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
.cifra{background:#f3f3f1;padding:8px 12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.cifra .num{font-size:28px;font-weight:700;color:#2a78d6}.cifra .num.mal{color:#eb6834}.num.bien{color:#1baf7a}
.cifra .eti{font-size:13px;color:#0b0b0b;overflow:hidden;text-overflow:ellipsis}.cifra .ctx{font-size:12px;color:#52514e}
.nota{color:#52514e;font-size:12.5px;margin:6px 0 4px}
.fila{display:grid;grid-template-columns:1fr 1fr;gap:20px}
.grafico h3{font-size:15px;margin:6px 0 0}.grafico .sub{font-size:12px;color:#52514e;margin-bottom:4px}
.tabla{max-height:300px;overflow:auto}table{border-collapse:collapse;width:100%;font-size:12.5px}
th{position:sticky;top:0;background:#fff;text-align:right;font-weight:600;border-bottom:1px solid #0b0b0b;padding:3px 6px}
th:first-child,td:first-child{text-align:left}td{text-align:right;padding:2px 6px;white-space:nowrap}
tr.total td{border-top:1px solid #0b0b0b;font-weight:700}td.mal{color:#eb6834}td.bien{color:#1baf7a}
footer{padding:8px 24px;color:#52514e;font-size:12px}
#tip{position:fixed;display:none;background:#fff;border:1px solid #898781;box-shadow:0 2px 8px rgba(0,0,0,.18);padding:6px 8px;font-size:12px;max-width:320px;pointer-events:none;z-index:9}
svg text{font-family:'Segoe UI',Arial,sans-serif}
"""


def cifras_html(pestana, lista):
    """La fila de cifras de una pestaña: cada una con su id y su data-valor, que rellena el JavaScript."""
    celdas = "".join(f'<div class="cifra" tabindex="0" id="c-{pestana}-{n}" data-valor=""><div class="num">—</div>'
                      f'<div class="eti">{html.escape(e)}</div><div class="ctx"></div></div>' for n, e in lista)
    return f'<div class="cifras">{celdas}<!--fin-cifras--></div>'


def seccion(pestana, titulo, cifras, nota, graficos):
    """Una pestaña: título, cifras, nota y como mucho dos gráficos."""
    g = "".join(f'<div class="grafico" id="g-{pestana}-{i}"><h3>{html.escape(t)}</h3><div class="sub">{html.escape(s)}</div>'
                f'<div class="lienzo"></div></div>' for i, (t, s) in enumerate(graficos, start=1))
    return (f'<section class="pestana" id="p-{pestana}"><h2>{html.escape(titulo)}</h2>{cifras_html(pestana, cifras)}'
            f'<p class="nota">{html.escape(nota)}</p><div class="fila">{g}</div></section>')


CUERPO = (
    '<header><b>Central Nuclear Meridiana · cuadro de mando</b><nav role="tablist">'
    '<button role="tab" data-p="gasto">El gasto</button><button role="tab" data-p="desviaciones">Las desviaciones</button>'
    '<button role="tab" data-p="produccion">Producción y coste por MWh</button><button role="tab" data-p="recarga">La recarga</button>'
    '</nav></header>'
    '<div class="filtros"><label>Año<select id="f-anio"></select></label><label>Mes del año<select id="f-mes"></select></label>'
    '<label>Centro de coste<select id="f-centro"></select></label><label>Partida<select id="f-partida"></select></label>'
    '<label>Proyecto<select id="f-proyecto"></select></label></div>'
    '<div class="viendo"><span id="viendo"></span><button id="quitar">Quitar filtros</button>'
    '<button id="descarga">Descargar las desviaciones (CSV)</button></div><main>'
    + seccion("gasto", "El gasto de la central frente a su presupuesto",
              [("real", "Gasto real (€)"), ("presupuesto", "Presupuesto (€)"),
               ("desviacion", "Desviación (€; positiva, desfavorable)"), ("ejecucion", "Ejecución del presupuesto")],
              "Gasto: los apuntes a los tres centros de coste. Solo el último año cerrado tiene presupuesto.",
              [("Del presupuesto al real: qué explica la desviación", "En €. Suman la desviación. Naranja: sube el "
                "gasto · verde: lo baja"),
               ("Gasto y presupuesto por partida", "En €, de los meses con presupuesto. Naranja: desfavorable · verde: "
                "favorable")])
    + seccion("desviaciones", "Las desviaciones frente al presupuesto flexible y a quién se piden",
              [("desviacion_flexible", "Desviación sin producir distinto (€)"),
               ("combinaciones", "Partida, centro y mes revisados"),
               ("pasan", "Pasan el umbral"), ("a_responsable", "Se piden a su responsable")],
              "Flexible: el presupuesto con el gasto variable ajustado a los MWh producidos. Se explica si pasa el 5 % y "
              "100.000 €.",
              [("Desviación frente al flexible por partida", "En €. Pasan el umbral: naranja, desfavorable; verde, "
                "favorable"),
               ("Las desviaciones que pasan el umbral", "En €. Las de la recarga se explican en su proyecto")])
    + seccion("produccion", "La producción de la central y el coste de cada MWh",
              [("mwh", "MWh producidos"), ("mwh_presupuestados", "MWh presupuestados"), ("factor", "Factor de carga"),
               ("coste_mwh", "Coste por MWh (€)")],
              "La producción es de toda la central. El centro y la partida solo cambian el coste por MWh.",
              [("MWh producidos y presupuestados de cada mes", "Azul: producidos · gris: presupuestados"),
               ("Coste por MWh acumulado del año", "En €: el gasto hasta cada mes entre sus MWh")])
    + seccion("recarga", "La recarga: su coste frente al presupuesto",
              [("coste", "Coste de la recarga (€)"), ("presupuesto", "Presupuesto (€)"),
               ("desviacion", "Desviación (€; positiva, desfavorable)"), ("dias", "Días de parada de la central")],
              "Coste: los trabajos cargados a su proyecto. La recarga anterior tiene presupuesto de proyecto, no "
              "repartido por meses.",
              [("Coste y presupuesto por elemento del proyecto", "En €. Azul: coste · gris: presupuesto"),
               ("Coste y presupuesto de cada mes", "En €, con los días de parada. Debajo, la del último año partida")])
    + '</main><footer id="pie"></footer><div id="tip" role="tooltip"></div>'
)

JS = r"""
const D = JSON.parse(document.getElementById('datos').textContent);
const AZUL='#2a78d6', NARANJA='#eb6834', VERDE='#1baf7a', GRIS='#898781', TINTA='#0b0b0b', SEC='#52514e', REJ='#e1e0d9';
// El color de una desviación por su signo: naranja si sube el gasto, verde si lo baja, gris si es cero
function colorSigno(v){return v>0?NARANJA:(v<0?VERDE:SEC);}
function claseSigno(v){return v>0?'mal':(v<0?'bien':'');}
const MESES=['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic'];
const MESES_L=['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre'];
const PARTIDA=D.filtros_de_partida;
const APLICA={gasto:['anio','mes','centro','partida'],desviaciones:['anio','mes','centro','partida'],
  produccion:['anio','mes','centro','partida'],recarga:['anio','mes','proyecto']};
let F=Object.assign({},PARTIDA), P='gasto';

// Números a la española: punto de miles, coma decimal, redondeo de la mitad hacia arriba
function redondeo(x,d){const k=Math.pow(10,d);return Math.sign(x)*Math.round(Math.abs(x)*k+1e-9)/k;}
function num(x,d=0){if(x===null||x===undefined)return '—';const r=redondeo(x,d);const s=Math.abs(r).toFixed(d).split('.');
  s[0]=s[0].replace(/\B(?=(\d{3})+(?!\d))/g,'.');return (r<0?'-':'')+s.join(',');}
function pct(x){return x===null?'—':num(x*100,1)+' %';}

// Selección: igual que _vale() en Python
function vale(anio,mes,centro,partida){return anio===F.anio&&(F.mes==='Todos'||mes===F.mes)
  &&(centro===undefined||F.centro==='Todos'||centro===F.centro)&&(partida===undefined||F.partida==='Todos'||partida===F.partida);}
function suma(a,i){return a.reduce((s,r)=>s+r[i],0);}

// Las cifras de arriba: el mismo cálculo que resumen() en Python
function resumen(){
  const g=D.gasto.filter(r=>vale(r[0],r[1],r[2],r[3])), p=D.presupuesto.filter(r=>vale(r[0],r[1],r[2],r[3]));
  const mp=new Set(p.map(r=>r[0]+'-'+r[1]));
  const real=suma(g,4), pres=p.length?suma(p,4):null, rcp=g.filter(r=>mp.has(r[0]+'-'+r[1])).reduce((s,r)=>s+r[4],0);
  const dv=D.desv.filter(r=>vale(r[0],r[1],r[2],r[3])), pasan=dv.filter(r=>r[7]);
  const op=D.oper.filter(r=>vale(r[0],r[1])), mwh=suma(op,2), horas=suma(op,3), pm=op.filter(r=>r[5]!==null);
  const rc=D.recarga.filter(r=>r[0]===F.proyecto&&vale(r[2],r[3])), rp=D.recarga_presu.filter(r=>r[0]===F.proyecto&&vale(r[2],r[3]));
  let drc=null; const els=[...new Set(rc.map(r=>r[1]).concat(rp.map(r=>r[1])))].sort();
  for(const el of els){const pe=rp.filter(r=>r[1]===el).reduce((s,r)=>s+r[4],0);
    if(pe!==0){const ce=rc.filter(r=>r[1]===el).reduce((s,r)=>s+r[4],0);drc=(drc||0)+ce-pe;}}
  const prc=suma(rp,4);
  return {gasto:{real:real,presupuesto:pres,desviacion:pres===null?null:rcp-pres,ejecucion:pres?rcp/pres:null},
    desviaciones:{desviacion_flexible:redondeo(suma(dv,6),2),combinaciones:dv.length,pasan:pasan.length,
      a_responsable:pasan.filter(r=>!r[8]).length},
    produccion:{mwh:mwh,mwh_presupuestados:pm.length?suma(pm,5):null,factor:horas?mwh/(1000*horas):null,coste_mwh:mwh?real/mwh:null},
    recarga:{coste:rc.length?suma(rc,4):null,presupuesto:prc!==0?prc:null,desviacion:drc,dias:suma(op,4)}};
}

// Dirección de la página: la pestaña y los filtros, para recargar o compartir el enlace
function leerDireccion(){const q=new URLSearchParams(location.hash.slice(1));
  if(q.get('pestana'))P=q.get('pestana');
  for(const k of Object.keys(PARTIDA)){if(q.has(k)){const v=q.get(k);F[k]=(k==='anio'||k==='mes')&&v!=='Todos'?Number(v):v;}}}
function escribirDireccion(){const q=new URLSearchParams({pestana:P});
  for(const k of Object.keys(PARTIDA))if(F[k]!==PARTIDA[k])q.set(k,F[k]);history.replaceState(null,'','#'+q.toString());}

// Filtros, cada uno con «Todos» salvo el año y el proyecto, que siempre llevan uno
function opciones(id,vals,etis,todos){const s=document.getElementById(id);s.innerHTML=(todos?'<option value="Todos">Todos</option>':'')
  +vals.map((v,i)=>`<option value="${v}">${etis?etis[i]:v}</option>`).join('');}
function montarFiltros(){opciones('f-anio',D.listas.anios);opciones('f-mes',[1,2,3,4,5,6,7,8,9,10,11,12],MESES_L,true);
  opciones('f-centro',D.listas.centros,null,true);opciones('f-partida',D.listas.partidas,null,true);opciones('f-proyecto',D.listas.proyectos);
  for(const k of Object.keys(PARTIDA))document.getElementById('f-'+k).addEventListener('change',e=>{const v=e.target.value;
    F[k]=(k==='anio'||k==='mes')&&v!=='Todos'?Number(v):v;dibujar();});}

function textoViendo(){const a=APLICA[P],t=[];if(a.includes('mes')&&F.mes!=='Todos')t.push(MESES_L[F.mes-1]+' de '+F.anio);else t.push(String(F.anio));
  if(a.includes('centro')&&F.centro!=='Todos')t.push(F.centro);if(a.includes('partida')&&F.partida!=='Todos')t.push(F.partida);
  if(a.includes('proyecto'))t.push(F.proyecto);return 'Viendo: '+t.join(' · ');}

// Piezas: cifra, etiqueta al pasar el ratón, SVG
function cifra(p,n,v,texto,tip,signo){const el=document.getElementById('c-'+p+'-'+n);el.dataset.valor=v===null?'':String(v);
  const nu=el.querySelector('.num');nu.textContent=texto;nu.classList.toggle('mal',signo>0);nu.classList.toggle('bien',signo<0);el.dataset.tip=tip;}
function svg(w,h){return `<svg viewBox="0 0 ${w} ${h}" width="100%" height="${h}" role="img">`;}
function escala(max){if(max<=0)return 1;const e=Math.pow(10,Math.floor(Math.log10(max)));for(const m of[1,2,2.5,5,10])if(m*e>=max)return m*e;return 10*e;}
// El eje de los euros escribe los millones como «M€», como los documentos del caso; los demás, el número entero
function corto(x,unidad){if(unidad!=='€'||Math.abs(x)<1e6)return num(x,0);const m=x/1e6;return num(m,Number.isInteger(redondeo(m,1))?0:1)+' M€';}

// Columnas de dos series por mes (azul y gris)
function columnas(id,etis,a,b,nA,nB,unidad){const W=560,H=230,L=60,B=30,max=escala(Math.max(1,...a,...b.filter(x=>x!==null)));
  const ancho=(W-L-10)/Math.max(etis.length,1);let s=svg(W,H);
  for(let i=0;i<=4;i++){const y=H-B-(H-B-10)*i/4;s+=`<line x1="${L}" x2="${W}" y1="${y}" y2="${y}" stroke="${REJ}"/><text x="${L-6}" y="${y+4}" font-size="10" text-anchor="end" fill="${SEC}">${corto(max*i/4,unidad)}</text>`;}
  etis.forEach((e,i)=>{const x=L+i*ancho,bw=ancho*0.38;[[a[i],AZUL,nA,0],[b[i],GRIS,nB,1]].forEach(([v,c,n,k])=>{if(v===null||v===undefined)return;
    const h=(H-B-10)*Math.max(v,0)/max;s+=`<rect x="${x+ancho*0.1+k*bw}" y="${H-B-h}" width="${bw}" height="${h}" fill="${c}" tabindex="0" data-tip="${e} · ${n}: ${num(v,0)} ${unidad}"/>`;});
    s+=`<text x="${x+ancho/2}" y="${H-B+14}" font-size="10" text-anchor="middle" fill="${SEC}">${e}</text>`;});
  document.querySelector('#'+id+' .lienzo').innerHTML=s+'</svg>';}

// Barras horizontales con signo (naranja lo que se destaca)
function barras(id,etis,vals,colores,tips){const W=560,fila=20,L=250,H=fila*etis.length+20,max=Math.max(1,...vals.map(Math.abs));
  const cero=L+(W-L-60)*(Math.min(...vals,0)<0?Math.abs(Math.min(...vals,0))/(max+Math.abs(Math.min(...vals,0))):0),esc=(W-L-60)/(max+Math.abs(Math.min(...vals,0)));
  let s=svg(W,H);etis.forEach((e,i)=>{const y=6+i*fila,v=vals[i],w=Math.abs(v)*esc,x=v<0?cero-w:cero;
    s+=`<text x="${L-6}" y="${y+13}" font-size="11" text-anchor="end" fill="${SEC}">${e.length>42?e.slice(0,41)+'…':e}</text>`
     +`<rect x="${x}" y="${y+2}" width="${Math.max(w,0.5)}" height="${fila-6}" fill="${colores[i]}" tabindex="0" data-tip="${tips[i]}"/>`
     +`<text x="${v<0?cero+4:x+w+4}" y="${y+13}" font-size="10" text-anchor="start" fill="${TINTA}">${num(v,0)}</text>`;});
  s+=`<line x1="${cero}" x2="${cero}" y1="0" y2="${H-14}" stroke="${GRIS}"/>`;document.querySelector('#'+id+' .lienzo').innerHTML=s+'</svg>';}

// Línea de una serie
function linea(id,etis,vals,unidad){const W=560,H=200,L=60,B=30,ok=vals.filter(v=>v!==null),max=escala(Math.max(1,...ok));let s=svg(W,H);
  for(let i=0;i<=4;i++){const y=H-B-(H-B-10)*i/4;s+=`<line x1="${L}" x2="${W}" y1="${y}" y2="${y}" stroke="${REJ}"/><text x="${L-6}" y="${y+4}" font-size="10" text-anchor="end" fill="${SEC}">${num(max*i/4,0)}</text>`;}
  const paso=(W-L-20)/Math.max(etis.length-1,1);let d='';
  vals.forEach((v,i)=>{if(v===null)return;const x=L+10+i*paso,y=H-B-(H-B-10)*v/max;d+=(d?'L':'M')+x+' '+y;
    s+=`<circle cx="${x}" cy="${y}" r="4" fill="${AZUL}" tabindex="0" data-tip="${etis[i]} · ${num(v,2)} ${unidad}"/>`;});
  etis.forEach((e,i)=>{s+=`<text x="${L+10+i*paso}" y="${H-B+14}" font-size="10" text-anchor="middle" fill="${SEC}">${e}</text>`;});
  document.querySelector('#'+id+' .lienzo').innerHTML=s+`<path d="${d}" fill="none" stroke="${AZUL}" stroke-width="2"/></svg>`;}

function tabla(id,cab,filas,total){let h='<div class="tabla"><table><thead><tr>'+cab.map(c=>`<th>${c}</th>`).join('')+'</tr></thead><tbody>';
  for(const f of filas)h+='<tr>'+f.map(c=>typeof c==='object'&&c!==null?`<td class="${c.cls||''}">${c.t}</td>`:`<td>${c}</td>`).join('')+'</tr>';
  if(total)h+='<tr class="total">'+total.map(c=>typeof c==='object'&&c!==null?`<td class="${c.cls||''}">${c.t}</td>`:`<td>${c}</td>`).join('')+'</tr>';
  document.querySelector('#'+id+' .lienzo').innerHTML=h+'</tbody></table></div>';}

function mesesDelFiltro(){return F.mes==='Todos'?[1,2,3,4,5,6,7,8,9,10,11,12]:[F.mes];}

// Una función por pestaña
function dibujarGasto(r){const g=r.gasto;
  cifra('gasto','real',g.real,num(g.real),'Gasto real: suma de los apuntes a los tres centros de coste en la selección.');
  cifra('gasto','presupuesto',g.presupuesto,num(g.presupuesto),'Presupuesto del escenario base de los meses de la selección.');
  cifra('gasto','desviacion',g.desviacion,num(g.desviacion),'Gasto real de los meses con presupuesto menos el presupuesto. Positiva: se gastó más.',g.desviacion);
  cifra('gasto','ejecucion',g.ejecucion,pct(g.ejecucion),'Gasto real de los meses con presupuesto entre el presupuesto.');
  const gs=D.gasto.filter(x=>vale(x[0],x[1],x[2],x[3])),ps=D.presupuesto.filter(x=>vale(x[0],x[1],x[2],x[3]));
  // El puente: el mismo cálculo que puente() en Python
  const dv=D.desv.filter(x=>vale(x[0],x[1],x[2],x[3]));
  const pasos=[['Producir distinto de lo previsto',dv.reduce((s,x)=>s+x[5]-x[10],0)]].concat(
    [['Precio de las partidas que siguen a los MWh','variable'],['La recarga, la parte que va a gasto','escalonado'],['Gastos fijos','fijo']]
      .map(([n,gr])=>[n,dv.filter(x=>x[11]===gr).reduce((s,x)=>s+x[4]-x[5],0)]));
  barras('g-gasto-1',pasos.map(x=>x[0]),pasos.map(x=>x[1]),pasos.map(x=>colorSigno(x[1])),pasos.map(x=>`${x[0]}: ${num(x[1])} €`));
  const mp=new Set(ps.map(x=>x[1]+'|'+x[3]+'|'+x[2])),parts=[...new Set(gs.map(x=>x[3]))];
  const filas=parts.map(pa=>{const rr=gs.filter(x=>x[3]===pa&&mp.has(x[1]+'|'+pa+'|'+x[2])).reduce((s,x)=>s+x[4],0),
    pp=ps.filter(x=>x[3]===pa).reduce((s,x)=>s+x[4],0);return [pa,rr,pp,rr-pp];}).filter(f=>f[2]!==0).sort((a,b)=>b[1]-a[1]);
  tabla('g-gasto-2',['Partida','Real','Presupuesto','Desviación'],filas.map(f=>[f[0],num(f[1]),num(f[2]),{t:num(f[3]),cls:claseSigno(f[3])}]),
    filas.length?['Total',num(filas.reduce((s,f)=>s+f[1],0)),num(filas.reduce((s,f)=>s+f[2],0)),{t:num(filas.reduce((s,f)=>s+f[3],0)),cls:claseSigno(filas.reduce((s,f)=>s+f[3],0))}]:null);}

function dibujarDesviaciones(r){const v=r.desviaciones;
  cifra('desviaciones','desviacion_flexible',v.desviacion_flexible,num(v.desviacion_flexible),'Gasto real menos el presupuesto flexible de las combinaciones de la selección. No lleva lo que cambió el gasto por producir distinto de lo previsto.',v.desviacion_flexible);
  cifra('desviaciones','combinaciones',v.combinaciones,num(v.combinaciones),'Combinaciones de partida, centro y mes con presupuesto revisadas.');
  cifra('desviaciones','pasan',v.pasan,num(v.pasan),'Desviaciones que pasan a la vez el 5 % del flexible y 100.000 €.');
  cifra('desviaciones','a_responsable',v.a_responsable,num(v.a_responsable),'De las que pasan el umbral, las que se piden al responsable del centro; las demás, al proyecto de la recarga.');
  const dv=D.desv.filter(x=>vale(x[0],x[1],x[2],x[3])),parts=[...new Set(dv.map(x=>x[3]))];
  const f=parts.map(pa=>{const q=dv.filter(x=>x[3]===pa);return [pa,redondeo(q.reduce((s,x)=>s+x[6],0),2),q.some(x=>x[7])];}).sort((a,b)=>b[1]-a[1]);
  barras('g-desviaciones-1',f.map(x=>x[0]),f.map(x=>x[1]),f.map(x=>x[2]?colorSigno(x[1]):SEC),f.map(x=>`${x[0]} · desviación frente al flexible: ${num(x[1])} €${x[2]?' · alguna pasa el umbral':''}`));
  const pas=dv.filter(x=>x[7]).sort((a,b)=>b[6]-a[6]);
  tabla('g-desviaciones-2',['Partida','Mes','Real','Flexible','Desviación','A quién se pide'],pas.map(x=>[x[3],MESES[x[1]-1]+' '+x[0],num(x[4]),num(x[5]),num(x[6]),x[9]]));}

function dibujarProduccion(r){const v=r.produccion;
  cifra('produccion','mwh',v.mwh,num(v.mwh),'MWh brutos producidos por la central en los meses de la selección.');
  cifra('produccion','mwh_presupuestados',v.mwh_presupuestados,num(v.mwh_presupuestados),'Cada día fuera de la parada presupuestada, 24 horas a 1.000 MW y un factor de 0,90. Solo el año con presupuesto.');
  cifra('produccion','factor',v.factor,pct(v.factor),'MWh producidos entre los que daría la central a plena potencia en sus horas.');
  cifra('produccion','coste_mwh',v.coste_mwh,num(v.coste_mwh,2),'Gasto real de la selección entre los MWh producidos.');
  const ms=mesesDelFiltro(),op=D.oper.filter(x=>vale(x[0],x[1]));
  columnas('g-produccion-1',ms.map(m=>MESES[m-1]),ms.map(m=>op.filter(x=>x[1]===m).reduce((s,x)=>s+x[2],0)),
    ms.map(m=>{const q=op.find(x=>x[1]===m);return q?q[5]:null;}),'Producidos','Presupuestados','MWh');
  let ga=0,mw=0;const todos=[1,2,3,4,5,6,7,8,9,10,11,12],acum=todos.map(m=>{
    ga+=D.gasto.filter(x=>x[0]===F.anio&&x[1]===m&&(F.centro==='Todos'||x[2]===F.centro)&&(F.partida==='Todos'||x[3]===F.partida)).reduce((s,x)=>s+x[4],0);
    mw+=D.oper.filter(x=>x[0]===F.anio&&x[1]===m).reduce((s,x)=>s+x[2],0);return mw?ga/mw:null;});
  linea('g-produccion-2',todos.map(m=>MESES[m-1]),acum,'€ por MWh');}

function dibujarRecarga(r){const v=r.recarga;
  cifra('recarga','coste',v.coste,num(v.coste),'Trabajos de la recarga cargados a los elementos de su proyecto.');
  cifra('recarga','presupuesto',v.presupuesto,num(v.presupuesto),'Presupuesto de los elementos del proyecto en los meses de la selección.');
  cifra('recarga','desviacion',v.desviacion,num(v.desviacion),'Coste menos presupuesto de los elementos con presupuesto. Positiva: costó más.',v.desviacion);
  cifra('recarga','dias',v.dias,num(v.dias),'Días de parada de la central en los meses de la selección.');
  const rc=D.recarga.filter(x=>x[0]===F.proyecto&&vale(x[2],x[3])),rp=D.recarga_presu.filter(x=>x[0]===F.proyecto&&vale(x[2],x[3]));
  const els=[...new Set(rc.map(x=>x[1]).concat(rp.map(x=>x[1])))].sort();
  const ce=els.map(e=>rc.filter(x=>x[1]===e).reduce((s,x)=>s+x[4],0)),pe=els.map(e=>{const q=rp.filter(x=>x[1]===e);return q.length?q.reduce((s,x)=>s+x[4],0):null;});
  columnas('g-recarga-1',els,ce,pe,'Coste','Presupuesto','€');
  const ms=[...new Set(rc.map(x=>x[3]))].sort((a,b)=>a-b);
  const f=ms.map(m=>{const c=rc.filter(x=>x[3]===m).reduce((s,x)=>s+x[4],0),q=rp.filter(x=>x[3]===m),p=q.length?q.reduce((s,x)=>s+x[4],0):null,
    dias=D.oper.filter(x=>x[0]===F.anio&&x[1]===m).reduce((s,x)=>s+x[4],0);return [MESES[m-1]+' '+F.anio,c,p,p===null?null:c-p,dias];});
  const tc=f.reduce((s,x)=>s+x[1],0),tp=f.some(x=>x[2]!==null)?f.reduce((s,x)=>s+(x[2]||0),0):null,td=f.some(x=>x[3]!==null)?f.reduce((s,x)=>s+(x[3]||0),0):null;
  tabla('g-recarga-2',['Mes','Coste','Presupuesto','Desviación','Días de parada'],f.map(x=>[x[0],num(x[1]),num(x[2]),{t:num(x[3]),cls:claseSigno(x[3])},num(x[4])]),
    f.length?['Total',num(tc),num(tp),{t:num(td),cls:claseSigno(td)},num(f.reduce((s,x)=>s+x[4],0))]:null);
  // La recarga del último año partida, debajo: las cifras de la pregunta 4, que no cambian con los filtros (versión 1.1)
  const R=D.recarga_reparto;if(R&&R[0]!==null){const l=document.querySelector('#g-recarga-2 .lienzo');
    l.innerHTML+='<div class="tabla"><table><thead><tr><th>Días previstos</th><th>Días reales</th><th>Días de más (€)</th><th>Coste por día (€)</th><th>MWh no producidos</th></tr></thead><tbody><tr>'
      +[num(R[0]),num(R[1]),num(R[2]),num(R[3]),num(R[4])].map((c,i)=>`<td${i===2||i===3?' class="'+claseSigno(R[i])+'"':''}>${c}</td>`).join('')+'</tr></tbody></table></div>';}}

// Un filtro en gris dice al pasar el ratón en qué pestañas se usa, para que no parezca un fallo
function dondeSeUsa(k){const n=[...document.querySelectorAll('nav button')].filter(b=>APLICA[b.dataset.p].includes(k)).map(b=>b.textContent);
  return n.length>1?n.slice(0,-1).join(', ')+' y '+n[n.length-1]:n.join('');}

function dibujar(){
  document.querySelectorAll('nav button').forEach(b=>b.setAttribute('aria-selected',b.dataset.p===P));
  document.querySelectorAll('.pestana').forEach(s=>s.classList.toggle('activa',s.id==='p-'+P));
  for(const k of Object.keys(PARTIDA)){const s=document.getElementById('f-'+k);s.value=String(F[k]);s.disabled=!APLICA[P].includes(k);
    const et=s.closest('label');if(s.disabled)et.dataset.tip='Este filtro solo se usa en '+dondeSeUsa(k)+'.';else delete et.dataset.tip;}
  const r=resumen();dibujarGasto(r);dibujarDesviaciones(r);dibujarProduccion(r);dibujarRecarga(r);
  document.getElementById('viendo').textContent=textoViendo();
  document.getElementById('quitar').disabled=Object.keys(PARTIDA).every(k=>F[k]===PARTIDA[k]);
  escribirDireccion();}

// Etiquetas al pasar el ratón o con el tabulador; Escape las esconde
const tip=document.getElementById('tip');
function verTip(e){const t=e.target.closest('[data-tip]');if(!t){tip.style.display='none';return;}tip.textContent=t.dataset.tip;tip.style.display='block';
  const b=t.getBoundingClientRect();let x=b.left,y=b.bottom+6;if(x+330>innerWidth)x=innerWidth-334;if(y+60>innerHeight)y=b.top-60;tip.style.left=x+'px';tip.style.top=y+'px';}
['mouseover','focusin'].forEach(ev=>document.addEventListener(ev,verTip));
['mouseout','focusout'].forEach(ev=>document.addEventListener(ev,()=>tip.style.display='none'));
document.addEventListener('keydown',e=>{if(e.key==='Escape')tip.style.display='none';});

// Descarga del CSV de las desviaciones que pasan el umbral, con la selección en la primera línea
function dosDec(x){return redondeo(x,2).toFixed(2).replace('.',',');}
document.getElementById('descarga').addEventListener('click',()=>{const pas=D.desv.filter(x=>vale(x[0],x[1],x[2],x[3])&&x[7]).sort((a,b)=>b[6]-a[6]);
  const l=['Selección: '+textoViendo().replace('Viendo: ',''),'Partida;Centro de coste;Mes;Real (€);Flexible (€);Desviación (€);A quién se pide']
   .concat(pas.map(x=>`${x[3]};${x[2]};${x[0]}-${String(x[1]).padStart(2,'0')};${dosDec(x[4])};${dosDec(x[5])};${dosDec(x[6])};${x[9]}`));
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([l.join('\n')+'\n'],{type:'text/csv;charset=utf-8'}));
  const parte=[F.anio,F.mes==='Todos'?'':'mes-'+F.mes,F.centro==='Todos'?'':F.centro,F.partida==='Todos'?'':F.partida].filter(Boolean).join('_');
  a.download=('desviaciones_'+parte+'_datos-'+D.fecha_datos+'.csv').toLowerCase().replace(/\s+/g,'-');a.click();});

document.querySelectorAll('nav button').forEach(b=>{b.addEventListener('click',()=>{P=b.dataset.p;dibujar();});
  b.addEventListener('keydown',e=>{const t=[...document.querySelectorAll('nav button')],i=t.indexOf(b);
    if(e.key==='ArrowRight'||e.key==='ArrowLeft'){const n=t[(i+(e.key==='ArrowRight'?1:t.length-1))%t.length];n.focus();n.click();}});});
document.getElementById('quitar').addEventListener('click',()=>{F=Object.assign({},PARTIDA);dibujar();});
const fd=D.fecha_datos.split('-');
document.getElementById('pie').textContent='Fuente: extractos mensuales de SAP, presupuesto y operación de la planta. Datos a '+fd[2]+'/'+fd[1]+'/'+fd[0]+'.';
leerDireccion();montarFiltros();dibujar();
const listo=document.createElement('div');listo.id='listo';listo.hidden=true;document.body.appendChild(listo);
"""


def montar_html(d):
    """El HTML entero, con los datos dentro en un bloque JSON."""
    datos = json.dumps(d, ensure_ascii=False, allow_nan=False).replace("</", "<\\/")
    return ("<!DOCTYPE html><html lang=\"es\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            f"<title>Central Nuclear Meridiana · cuadro de mando</title><style>{CSS}</style></head><body>{CUERPO}"
            f"<script type=\"application/json\" id=\"datos\">{datos}</script><script>{JS}</script></body></html>")


# =====================================================================================================================
# 7 · Principal
# =====================================================================================================================

def main():
    """Comprueba, calcula, compara y escribe; para sin escribir si algo no cuadra."""
    entorno_del_caso.avisar()
    comprobar_orden(ORDEN)
    antes = huella(DATA)
    d = preparar_datos()
    d["filtros_de_partida"] = filtros_de_partida(d)
    comp = comparaciones(d)
    malas = [c for c in comp if not c["coincide"]]
    exigir(not malas, "cifras que no dan las de indicadores.json: " + "; ".join(
        f"{c['cifra']} {c['cuadro']} frente a {c['valor_referencia']}" for c in malas))
    RUTA_HTML.write_text(montar_html(d), encoding="utf-8")
    RUTA_CSV.write_text(texto_csv(d), encoding="utf-8-sig")
    despues = huella(DATA)
    exigir(antes == despues, "la huella de data/ cambió mientras se escribía el cuadro")
    salida = {
        "script": "scripts/11_cuadro_de_mando_html.py",
        "fecha_datos": d["fecha_datos"],
        "fecha_ejecucion": dt.datetime.now().isoformat(timespec="seconds"),
        "artefactos": [str(p.relative_to(CASO)).replace("\\", "/") for p in (RUTA_HTML, RUTA_CSV)],
        "filtros_de_partida": d["filtros_de_partida"],
        "cifras_sin_filtros": resumen(d, d["filtros_de_partida"]),
        "comparaciones_con_indicadores": comp,
        "todas_coinciden": all(c["coincide"] for c in comp),
        "minimo_de_casos": {"valor": None, "motivo": "no aplica: el caso no tiene clientes; cada cifra suma apuntes de la central"},
        "huella_data": {"antes": antes, "despues": despues, "igual": antes == despues},
    }
    RUTA_JSON.write_text(json.dumps(salida, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    print(f"Escrito {RUTA_HTML.name}: {len(comp)} cifras iguales a indicadores.json; huella de data/ igual")


if __name__ == "__main__":
    try:
        main()
    except Parada as e:
        print("PARA:", e)
        sys.exit(1)
