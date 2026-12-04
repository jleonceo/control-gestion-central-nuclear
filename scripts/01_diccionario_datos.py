"""Diccionario de datos del origen de la Central Nuclear Meridiana (método diccionario-datos).

Lee las doce tablas de data/raw/ tal como llegan (el extracto son 24 ficheros que se describen como una sola tabla),
perfila cada columna, la compara con el diccionario de la organización (data/raw/diccionario.md) y escribe:

- docs/fuentes/diccionario-datos-origen.json, para calidad-datos;
- docs/fuentes/diccionario-datos-origen.md, generado de ese mismo JSON en la misma ejecución.

No corrige, no renombra, no imputa y no cruza tablas. No escribe nada en data/raw/.
Depende solo de data/raw/ y de los documentos del caso; no lee la salida de ningún otro script.

Se ejecuta desde cualquier carpeta con el Python del entorno creado con environment_congelado.yml:
    python -W error scripts/01_diccionario_datos.py
"""

import calendar
import hashlib
import json
import platform
import re
import sys
import time
import unicodedata
from datetime import date, datetime
from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal
from pathlib import Path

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
# Todo lo que sale de los documentos del caso va aquí, separado del cálculo, con su procedencia. Las cifras no: se
# miden en cada ejecución.

CASO = Path(__file__).resolve().parents[1]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]

# 1.1 Tablas: el nombre con que se describen, el patrón de su fichero y su sección en el diccionario de la organización
TABLAS = [
    {"tabla": "jerarquia_centros", "patron": "jerarquia_centros.csv", "doc": "jerarquia_centros", "varios_ficheros": False},
    {"tabla": "centros_coste", "patron": "centros_coste.csv", "doc": "centros_coste", "varios_ficheros": False},
    {"tabla": "clases_coste", "patron": "clases_coste.csv", "doc": "clases_coste", "varios_ficheros": False},
    {"tabla": "proyectos", "patron": "proyectos.csv", "doc": "proyectos", "varios_ficheros": False},
    {"tabla": "elementos_pep", "patron": "elementos_pep.csv", "doc": "elementos_pep", "varios_ficheros": False},
    {"tabla": "activos_fijos", "patron": "activos_fijos.csv", "doc": "activos_fijos", "varios_ficheros": False},
    {"tabla": "amortizacion_fiscal", "patron": "amortizacion_fiscal.csv", "doc": "amortizacion_fiscal", "varios_ficheros": False},
    {"tabla": "operacion_mensual", "patron": "operacion_mensual.csv", "doc": "operacion_mensual", "varios_ficheros": False},
    {"tabla": "presupuesto_gasto_2025", "patron": "presupuesto_gasto_2025.csv", "doc": "presupuesto_gasto_2025", "varios_ficheros": False},
    {"tabla": "presupuesto_gasto_2026", "patron": "presupuesto_gasto_2026.csv", "doc": "presupuesto_gasto_2026", "varios_ficheros": False},
    {"tabla": "presupuesto_proyectos", "patron": "presupuesto_proyectos.csv", "doc": "presupuesto_proyectos", "varios_ficheros": False},
    {"tabla": "extracto", "patron": "extracto_*.csv", "doc": "extracto_AAAAMM", "varios_ficheros": True},
]

# 1.2 Rol de cada columna. Se decide con el nombre, el tipo declarado, la cardinalidad y lo que dice el diccionario de
# la organización; nunca solo con el tipo. Un año o un mes contable es un código.
ROLES = {
    "jerarquia_centros.nodo": "identificador", "jerarquia_centros.nodo_padre": "clave",
    "jerarquia_centros.nombre": "texto_libre", "jerarquia_centros.tipo": "categorica",
    "centros_coste.centro_coste": "identificador", "centros_coste.nombre": "texto_libre",
    "centros_coste.nodo_padre": "clave", "centros_coste.responsable": "texto_libre",
    "centros_coste.valido_desde": "fecha", "centros_coste.valido_hasta": "fecha",
    "centros_coste.centro_beneficio": "categorica",
    "clases_coste.clase_coste": "identificador", "clases_coste.nombre": "texto_libre",
    "clases_coste.grupo": "categorica", "clases_coste.tributo": "booleana", "clases_coste.inductor": "texto_libre",
    "proyectos.proyecto": "identificador", "proyectos.nombre": "texto_libre", "proyectos.tipo": "categorica",
    "proyectos.estado": "categorica", "proyectos.fecha_liberacion": "fecha", "proyectos.fecha_fin": "fecha",
    "proyectos.presupuesto": "magnitud",
    "elementos_pep.elemento_pep": "identificador", "elementos_pep.proyecto": "clave",
    "elementos_pep.nombre": "texto_libre", "elementos_pep.receptor": "categorica",
    "elementos_pep.porcentaje": "magnitud",
    "activos_fijos.activo": "identificador", "activos_fijos.nombre": "texto_libre", "activos_fijos.clase": "categorica",
    "activos_fijos.fecha_alta": "fecha", "activos_fijos.coste": "magnitud",
    "activos_fijos.pendiente_1_1_2024": "magnitud", "activos_fijos.fecha_fin_amortizacion": "fecha",
    "activos_fijos.fiscal_acumulada_1_1_2024": "magnitud",
    "amortizacion_fiscal.activo": "clave", "amortizacion_fiscal.ejercicio": "codigo",
    "amortizacion_fiscal.contable": "magnitud", "amortizacion_fiscal.fiscal_maxima": "magnitud",
    "amortizacion_fiscal.fiscal": "magnitud", "amortizacion_fiscal.ajuste": "magnitud",
    "operacion_mensual.mes": "fecha", "operacion_mensual.dias_parada": "magnitud",
    "operacion_mensual.horas_disponibles": "magnitud", "operacion_mensual.factor_carga": "magnitud",
    "operacion_mensual.mwh_brutos": "magnitud", "operacion_mensual.precio_eur_mwh": "magnitud",
    "operacion_mensual.valor_energia": "magnitud",
    "presupuesto_proyectos.proyecto": "clave", "presupuesto_proyectos.elemento_pep": "clave",
    "extracto.id_apunte": "identificador", "extracto.sociedad": "categorica", "extracto.area_costes": "categorica",
    "extracto.ejercicio": "codigo", "extracto.periodo": "codigo", "extracto.documento": "codigo",
    "extracto.posicion": "codigo", "extracto.fecha_contabilizacion": "fecha", "extracto.clase_coste": "clave",
    "extracto.centro_coste": "clave", "extracto.elemento_pep": "clave", "extracto.proyecto": "clave",
    "extracto.activo": "clave", "extracto.texto": "texto_libre", "extracto.importe": "magnitud",
    "extracto.moneda": "categorica", "extracto.origen": "categorica", "extracto.fichero": "codigo",
}
for _p in ("presupuesto_gasto_2025", "presupuesto_gasto_2026"):
    ROLES.update({f"{_p}.escenario": "categorica", f"{_p}.clase_coste": "clave", f"{_p}.centro_coste": "clave"})
for _p in ("presupuesto_gasto_2025", "presupuesto_gasto_2026", "presupuesto_proyectos"):
    ROLES.update({f"{_p}.{m}": "magnitud" for m in MESES})

# 1.3 Dominios que fija la documentación: lo que llegue fuera es una contradicción y una decisión de negocio
DOMINIOS = {
    "jerarquia_centros.tipo": (["raiz", "nodo", "centro"], "declarado"),
    "clases_coste.grupo": (["variable", "escalonado", "fijo", "proyecto", "balance"], "declarado; reglas de negocio §4"),
    "clases_coste.tributo": (["si", "no"], "declarado"),
    "proyectos.tipo": (["recarga", "inversion"], "declarado; reglas de negocio §3"),
    "proyectos.estado": (["cerrado", "creado"], "declarado (al 31/12/2025); reglas de negocio §3"),
    "elementos_pep.receptor": (["MANT", "activo en curso"], "declarado; reglas de negocio §3"),
    "activos_fijos.clase": (["instalacion", "inversion", "revision"], "declarado; reglas de negocio §3"),
    "presupuesto_gasto_2025.escenario": (["base"], "declarado"),
    "presupuesto_gasto_2026.escenario": (["base", "prorroga", "prorroga_sin_ivpee"], "declarado; reglas de negocio R10"),
    "extracto.sociedad": (["MER1"], "declarado"),
    "extracto.area_costes": (["MER0"], "declarado"),
    "extracto.moneda": (["EUR"], "declarado; reglas de negocio §6"),
    "extracto.origen": (["devengo", "factura", "liquidacion", "amortizacion", "baja", "activacion"],
                        "declarado; reglas de negocio §5"),
}

# 1.4 Vacíos que la documentación explica: `esperado` marca las filas donde el vacío tiene que estar. Se comprueba en
# los dos sentidos: un vacío fuera de esas filas, o un valor dentro de ellas, incumple.
VACIOS = {
    "jerarquia_centros.nodo_padre": {"texto": "vacío en la raíz del árbol, que no tiene padre",
                                     "procedencia": "declarado; reglas de negocio §3",
                                     "esperado": lambda d: d["tipo"].eq("raiz")},
    "activos_fijos.pendiente_1_1_2024": {"texto": "vacío si el alta es posterior al 1/1/2024",
                                         "procedencia": "declarado; reglas de negocio §3",
                                         "esperado": lambda d: d["fecha_alta"].gt("2024-01-01")},
    "activos_fijos.fiscal_acumulada_1_1_2024": {"texto": "vacío si el alta es posterior al 1/1/2024",
                                                "procedencia": "declarado; reglas de negocio §3",
                                                "esperado": lambda d: d["fecha_alta"].gt("2024-01-01")},
    "extracto.centro_coste": {"texto": "vacío si el apunte va a un elemento PEP o es una activación (balance)",
                              "procedencia": "declarado; reglas de negocio §3",
                              "esperado": lambda d: d["elemento_pep"].ne("") | d["origen"].eq("activacion")},
    "extracto.elemento_pep": {"texto": "vacío si el apunte va a un centro o es una activación (balance)",
                              "procedencia": "declarado; reglas de negocio §3",
                              "esperado": lambda d: d["centro_coste"].ne("") | d["origen"].eq("activacion")},
    "extracto.proyecto": {"texto": "vacío si el apunte no lleva elemento PEP: es el proyecto de su elemento",
                          "procedencia": "declarado",
                          "esperado": lambda d: d["elemento_pep"].eq("")},
    "extracto.activo": {"texto": "lleno solo en amortización, baja y activación",
                        "procedencia": "declarado",
                        "esperado": lambda d: ~d["origen"].isin(["amortizacion", "baja", "activacion"])},
}

# 1.5 Qué significa el cero de cada magnitud y qué significa que falte la fila de un periodo, con su procedencia.
# `cero` None: no documentado; si aparece un cero, la columna pasa a decisión de negocio. `cero_explicado` limita las
# filas y columnas donde el cero tiene ese significado; fuera de ellas, el cero tampoco está documentado.
SIN_PERIODO = ("la tabla no tiene periodos: una fila por entidad", "declarado (clave primaria)")
MAGNITUDES = {
    "proyectos.presupuesto": {"cero": None, "sin_fila": SIN_PERIODO},
    "elementos_pep.porcentaje": {"cero": None, "sin_fila": SIN_PERIODO},
    "activos_fijos.coste": {"cero": None, "sin_fila": SIN_PERIODO},
    "activos_fijos.pendiente_1_1_2024": {"cero": None, "sin_fila": SIN_PERIODO},
    "activos_fijos.fiscal_acumulada_1_1_2024": {"cero": None, "sin_fila": SIN_PERIODO},
    "amortizacion_fiscal.contable": {
        "cero": ("no hubo amortización contable ese año: la inversión de un año empieza a amortizarse el año siguiente",
                 "reglas de negocio §3 y R9"),
        "sin_fila": ("el activo no estaba vivo ese año: aún no se había dado de alta o ya se había dado de baja",
                     "reglas de negocio §3 y R9")},
    "amortizacion_fiscal.fiscal_maxima": {"cero": None, "sin_fila": ("la del activo y año que falta, como en contable", "reglas de negocio R9")},
    "amortizacion_fiscal.fiscal": {
        "cero": ("la contable del año es cero, así que la fiscal también: es la menor de las dos", "declarado"),
        "sin_fila": ("la del activo y año que falta, como en contable", "reglas de negocio R9")},
    "amortizacion_fiscal.ajuste": {
        "cero": ("la contable y la fiscal coinciden: no hay ajuste ese año", "declarado (contable − fiscal)"),
        "sin_fila": ("la del activo y año que falta, como en contable", "reglas de negocio R9")},
    "operacion_mensual.dias_parada": {
        "cero": ("mes sin parada por recarga", "declarado"),
        "sin_fila": ("un mes sin fila no tiene operación; 2026 no tiene real y eso no es un cero", "reglas de negocio §5")},
    "operacion_mensual.horas_disponibles": {
        "cero": ("mes entero en parada", "declarado (horas del mes menos 24 por día de parada); reglas de negocio §5"),
        "sin_fila": ("un mes sin fila no tiene operación; 2026 no tiene real y eso no es un cero", "reglas de negocio §5")},
    "operacion_mensual.factor_carga": {
        "cero": None,
        "sin_fila": ("un mes sin fila no tiene operación; 2026 no tiene real y eso no es un cero", "reglas de negocio §5")},
    "operacion_mensual.mwh_brutos": {
        "cero": ("mes sin producción, entero en parada: marzo de 2024 no es un hueco del cierre", "reglas de negocio §5"),
        "sin_fila": ("un mes sin fila no tiene operación; 2026 no tiene real y eso no es un cero", "reglas de negocio §5")},
    "operacion_mensual.precio_eur_mwh": {
        "cero": None,
        "sin_fila": ("el precio de 2026 no llega en la operación: solo lo trae, implícito, la plantilla de 2026",
                     "datos necesarios §7; reglas de negocio R10")},
    "operacion_mensual.valor_energia": {
        "cero": ("MWh brutos cero por el precio del mes", "declarado (MWh brutos × precio)"),
        "sin_fila": ("un mes sin fila no tiene operación; 2026 no tiene real y eso no es un cero", "reglas de negocio §5")},
    "extracto.importe": {
        "cero": None,
        "sin_fila": ("un mes sin producción no lleva devengos de las cuatro partidas variables; cualquier otro devengo "
                     "que falte deja el mes sin cerrar", "reglas de negocio §5 y R8")},
}
for _p in ("presupuesto_gasto_2025", "presupuesto_gasto_2026"):
    for _m in MESES:
        MAGNITUDES[f"{_p}.{_m}"] = {
            "cero": ("no se presupuesta importe de esa partida ese mes: el mantenimiento en parada y la baja de la "
                     "revisión solo van con la recarga; la amortización de la revisión se para entre la baja de la "
                     "anterior y la revisión nueva; el escenario de prórroga sin el impuesto del 7 % no lleva ese "
                     "impuesto", "reglas de negocio §2, §3, §5 y R10"),
            "cero_explicado": (lambda d, m=_m: d["clase_coste"].isin(["CL11", "CL14"])
                               | (d["clase_coste"].eq("CL13") & (m in ("sep", "oct")))
                               | (d["escenario"].eq("prorroga_sin_ivpee") & d["clase_coste"].eq("CL03"))),
            "sin_fila": ("las clases de proyecto y de balance no tienen presupuesto de gasto porque no son gasto",
                         "reglas de negocio §4 y §5")}
for _m in MESES:
    MAGNITUDES[f"presupuesto_proyectos.{_m}"] = {
        "cero": ("mes sin trabajos presupuestados del proyecto: la recarga de 2025 se presupuestó del 15/09 al 19/10",
                 "reglas de negocio R3"),
        "cero_explicado": (lambda d, m=_m: d["proyecto"].str.startswith("REC") & (m not in ("sep", "oct"))),
        "sin_fila": ("la tabla trae los proyectos de 2025 y 2026; los de 2024 no tienen fila", "declarado")}

# 1.6 Significados que añaden las reglas a lo que dice el diccionario de la organización
SIGNIFICADOS = {
    "centros_coste.valido_hasta": ("31/12/9999 es la forma de decir «sin fin»", "reglas de negocio §3 y §5"),
    "proyectos.fecha_fin": ("recoge la vida entera del proyecto: puede pasar de la fecha de referencia", "datos necesarios §3"),
    "activos_fijos.fecha_alta": ("recoge la vida entera del activo: la instalación es de 1988", "datos necesarios §3"),
    "activos_fijos.fecha_fin_amortizacion": ("recoge la vida entera del activo: puede pasar de la fecha de referencia", "datos necesarios §3"),
    "operacion_mensual.dias_parada": ("una parada se fecha de su primer a su último día parado; sus días son los de esta columna", "reglas de negocio §5"),
    "extracto.importe": ("en euros, sin IVA; un importe negativo es un abono: las liquidaciones lo son", "reglas de negocio §6"),
    "extracto.fecha_contabilizacion": ("cada apunte vale en su fecha, dentro de su mes contable", "reglas de negocio §5"),
    "extracto.fichero": ("fichero del que llega la fila; no viene en el origen: lo añade la lectura", "medido"),
}

# 1.7 Lo que ningún documento ni dato deja saber, con la fuente que lo dice
NO_SE_PUEDE_SABER = {
    "activos_fijos.fiscal_acumulada_1_1_2024": (
        "la amortización fiscal acumulada antes de 2024 pasa del 3 % anual y no está leído qué método del artículo "
        "12.1 de la ley se aplicó; afecta solo al ajuste fiscal", "reglas de negocio §13"),
}


# 1.8 Afirmaciones del diccionario de la organización que se comprueban dentro de una sola tabla. Cada función recibe
# la tabla leída como texto y devuelve (filas que incumplen, detalle sin datos personales).
def _horas(d):
    """Horas disponibles = días del mes × 24 − 24 × días de parada."""
    dias = d["mes"].map(lambda s: calendar.monthrange(int(s[:4]), int(s[5:7]))[1])
    mal = d["horas_disponibles"].astype(int).ne(dias * 24 - 24 * d["dias_parada"].astype(int))
    return int(mal.sum()), ", ".join(d.loc[mal, "mes"])


def _mwh(d):
    """MWh brutos = 1.000 × horas disponibles × factor, a la baja al kWh."""
    calc = [(Decimal(1000) * Decimal(h) * Decimal(f)).quantize(Decimal("0.001"), ROUND_FLOOR)
            for h, f in zip(d["horas_disponibles"], d["factor_carga"])]
    mal = [c != Decimal(m) for c, m in zip(calc, d["mwh_brutos"])]
    return sum(mal), ", ".join(d.loc[mal, "mes"])


def _valor(d):
    """Valor de la energía = MWh brutos × precio, al céntimo."""
    calc = [(Decimal(m) * Decimal(p)).quantize(Decimal("0.01"), ROUND_HALF_UP)
            for m, p in zip(d["mwh_brutos"], d["precio_eur_mwh"])]
    mal = [c != Decimal(v) for c, v in zip(calc, d["valor_energia"])]
    return sum(mal), ", ".join(d.loc[mal, "mes"])


def _factor_sin_horas(d):
    """Factor de carga informado en un mes con 0 horas disponibles: la definición no puede darlo."""
    mal = d["horas_disponibles"].eq("0") & d["factor_carga"].ne("")
    return int(mal.sum()), "; ".join(f"{m}: factor {f}" for m, f in zip(d.loc[mal, "mes"], d.loc[mal, "factor_carga"]))


def _ajuste(d):
    """Ajuste = contable − fiscal."""
    mal = [Decimal(c) - Decimal(f) != Decimal(a) for c, f, a in zip(d["contable"], d["fiscal"], d["ajuste"])]
    return sum(mal), ", ".join(d.loc[mal, "activo"] + " " + d.loc[mal, "ejercicio"])


def _fiscal_menor(d):
    """Fiscal = la menor entre la contable y la máxima."""
    mal = [min(Decimal(c), Decimal(x)) != Decimal(f)
           for c, x, f in zip(d["contable"], d["fiscal_maxima"], d["fiscal"])]
    return sum(mal), ", ".join(d.loc[mal, "activo"] + " " + d.loc[mal, "ejercicio"])


def _fiscal_acumulada(d):
    """La fiscal acumulada de cada activo no pasa de su contable acumulada, año a año."""
    acumulado, mal = {}, []
    for activo, ejercicio, c, f in sorted(zip(d["activo"], d["ejercicio"], d["contable"], d["fiscal"])):
        ca, fa = acumulado.get(activo, (Decimal("0"), Decimal("0")))
        ca, fa = ca + Decimal(c), fa + Decimal(f)
        acumulado[activo] = (ca, fa)
        if fa > ca:
            mal.append(f"{activo} {ejercicio}")
    return len(mal), ", ".join(mal)


def _periodo(d):
    """Periodo de 1 a 12."""
    mal = ~d["periodo"].isin([str(i) for i in range(1, 13)])
    return int(mal.sum()), ""


def _ejercicio_periodo(d):
    """Ejercicio y periodo son el año y el mes de la fecha de contabilización."""
    mal = d["ejercicio"].ne(d["fecha_contabilizacion"].str[:4]) | \
        d["periodo"].astype(int).ne(d["fecha_contabilizacion"].str[5:7].astype(int))
    return int(mal.sum()), ""


def _fichero_mes(d):
    """Cada fichero trae solo los apuntes de su mes."""
    mal = d["fichero"].str[-6:].ne(d["fecha_contabilizacion"].str[:7].str.replace("-", ""))
    return int(mal.sum()), ""


def _secuencia(d):
    """El número de apunte es secuencial en los 24 ficheros: sin repetidos ni huecos."""
    ids = d["id_apunte"].astype(int)
    repetidos = int(ids.duplicated().sum())
    huecos = len(set(range(ids.min(), ids.max() + 1)) - set(ids))
    return repetidos + huecos, f"del {ids.min()} al {ids.max()}; repetidos {repetidos}; huecos {huecos}"


def _filas_por_fichero(d):
    """Entre 30 y 49 filas por fichero."""
    n = d.groupby("fichero").size()
    fuera = n[(n < 30) | (n > 49)]
    return len(fuera), f"de {n.min()} a {n.max()} filas por fichero"


COMPROBACIONES = [
    {"tabla": "operacion_mensual", "columnas": ["horas_disponibles"], "funcion": _horas, "procedencia": "declarado",
     "regla": "horas del mes (días × 24) menos 24 por día de parada", "clase_si_falla": "decision_de_negocio"},
    {"tabla": "operacion_mensual", "columnas": ["mwh_brutos"], "funcion": _mwh, "procedencia": "declarado",
     "regla": "MWh brutos = 1.000 × horas disponibles × factor, a la baja al kWh", "clase_si_falla": "decision_de_negocio"},
    {"tabla": "operacion_mensual", "columnas": ["valor_energia"], "funcion": _valor, "procedencia": "declarado",
     "regla": "MWh brutos × precio, al céntimo", "clase_si_falla": "decision_de_negocio"},
    {"tabla": "operacion_mensual", "columnas": ["factor_carga"], "funcion": _factor_sin_horas, "procedencia": "declarado",
     "regla": "producción sobre la potencia en las horas disponibles: sin horas disponibles no hay factor",
     "clase_si_falla": "no_se_puede_saber"},
    {"tabla": "amortizacion_fiscal", "columnas": ["ajuste"], "funcion": _ajuste, "procedencia": "declarado",
     "regla": "contable − fiscal", "clase_si_falla": "decision_de_negocio"},
    {"tabla": "amortizacion_fiscal", "columnas": ["fiscal"], "funcion": _fiscal_menor, "procedencia": "declarado",
     "regla": "la menor de la contable y la máxima", "clase_si_falla": "decision_de_negocio"},
    {"tabla": "amortizacion_fiscal", "columnas": ["fiscal"], "funcion": _fiscal_acumulada, "procedencia": "declarado",
     "regla": "sin pasar de la contable acumulada", "clase_si_falla": "decision_de_negocio"},
    {"tabla": "extracto", "columnas": ["periodo"], "funcion": _periodo, "procedencia": "declarado",
     "regla": "mes contable, de 1 a 12", "clase_si_falla": "decision_de_negocio"},
    {"tabla": "extracto", "columnas": ["ejercicio", "periodo"], "funcion": _ejercicio_periodo,
     "procedencia": "declarado; reglas de negocio §5",
     "regla": "año y mes contable: los de la fecha de contabilización", "clase_si_falla": "decision_de_negocio"},
    {"tabla": "extracto", "columnas": ["fecha_contabilizacion"], "funcion": _fichero_mes, "procedencia": "declarado",
     "regla": "extracto de SAP de un mes: cada fichero trae su mes", "clase_si_falla": "decision_de_negocio"},
    {"tabla": "extracto", "columnas": ["id_apunte"], "funcion": _secuencia, "procedencia": "declarado",
     "regla": "número del apunte, secuencial en los 24 ficheros", "clase_si_falla": "decision_de_negocio"},
    {"tabla": "extracto", "columnas": ["fichero"], "funcion": _filas_por_fichero, "procedencia": "declarado",
     "regla": "entre 30 y 49 filas por mes", "clase_si_falla": "decision_de_negocio"},
]

# 1.9 Filtros de negocio de las reglas que dejan filas fuera de una parte del análisis, contados en su propia tabla
FILTROS = [
    {"tabla": "extracto", "procedencia": "reglas de negocio §5",
     "regla": "el gasto del mes son los apuntes a los tres centros: lo cargado a proyectos y las activaciones quedan "
              "fuera del gasto hasta que se liquidan", "excluye": lambda d: d["centro_coste"].eq("")},
    {"tabla": "extracto", "procedencia": "reglas de negocio §7, población del análisis",
     "regla": "las desviaciones, solo en 2025: los apuntes de 2024 quedan fuera de la comparación con el presupuesto",
     "excluye": lambda d: d["ejercicio"].eq("2024")},
    {"tabla": "extracto", "procedencia": "reglas de negocio R6",
     "regla": "la recarga de 2024 no entra en las desviaciones del gasto", "excluye": lambda d: d["proyecto"].eq("REC2024")},
    {"tabla": "operacion_mensual", "procedencia": "reglas de negocio §7, población del análisis",
     "regla": "el coste por MWh, solo en los meses con MWh", "excluye": lambda d: d["mwh_brutos"].map(Decimal).eq(0)},
]


def config_por_defecto():
    """Configuración del caso: rutas desde la carpeta del caso y los bloques de arriba. La fecha de los datos es la
    del último extracto de data/raw/, contrastada con el corte del manifiesto (reglas de negocio §5)."""
    return {
        "raiz": CASO,
        "raw": "data/raw",
        "diccionario_org": "data/raw/diccionario.md",
        "manifiesto": "data/raw/manifest.json",
        "schema_ini": "data/raw/schema.ini",
        "proteccion": "docs/fuentes/proteccion-datos.json",
        "salida_json": "docs/fuentes/diccionario-datos-origen.json",
        "salida_md": "docs/fuentes/diccionario-datos-origen.md",
        "script": "scripts/01_diccionario_datos.py",
        "contexto": ["docs/negocio/reglas-negocio.md",
                     "docs/negocio/01_ficha_del_caso.md", "data/raw/README.md",
                     "data/raw/diccionario.md", "data/raw/manifest.json", "data/raw/schema.ini"],
        "no_se_lee": [("data/raw/excel/", "copias en Excel de las mismas tablas; el caso trabaja con los CSV")],
        "codigo_de_carga": "scripts/",
        "fecha_datos": fecha_cierre.fecha_de_cierre(CASO / "data" / "raw").isoformat(),
        "tablas": TABLAS,
        "roles": ROLES,
        "dominios": DOMINIOS,
        "vacios": VACIOS,
        "magnitudes": MAGNITUDES,
        "significados": SIGNIFICADOS,
        "no_se_puede_saber": NO_SE_PUEDE_SABER,
        "comprobaciones": COMPROBACIONES,
        "filtros": FILTROS,
        "lecturas": {},
        "max_lista": 15,
        "rara_pct": 0.025,
        "rara_n": 5,
    }


# =====================================================================================================================
# 2. Lectura
# =====================================================================================================================

CODIFICACIONES = ["utf-8", "utf-8-sig", "cp1252", "latin-1"]
SEPARADORES = [",", ";", "\t", "|"]
FORMATO = {"entero": r"-?\d+", "decimal2": r"-?\d+\.\d{2}", "decimal3": r"-?\d+\.\d{3}",
           "decimal4": r"-?\d+\.\d{4}", "fecha": r"\d{4}-\d{2}-\d{2}"}
SCHEMA_A_TIPO = {"Text": "texto", "Long": "entero", "Double": "decimal", "DateTime": "fecha"}


def huella(ruta):
    """Huella SHA-256 de un fichero, leída por bloques."""
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 16), b""):
            h.update(bloque)
    return h.hexdigest()


def detectar_codificacion(ruta):
    """Prueba utf-8, utf-8-sig, cp1252 y latin-1, en ese orden; devuelve la codificación y sus avisos."""
    datos = Path(ruta).read_bytes()
    if datos.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig", ["el fichero empieza por la marca BOM: se lee como utf-8-sig"]
    for cod in CODIFICACIONES:
        try:
            datos.decode(cod)
        except UnicodeDecodeError:
            continue
        avisos = [] if cod == "utf-8" else [f"no es utf-8: se lee como {cod}"]
        return cod, avisos
    raise ValueError(f"{ruta}: ninguna codificación lo lee")


def detectar_separador(linea):
    """El separador que más aparece en la cabecera, entre coma, punto y coma, tabulador y barra."""
    return max(SEPARADORES, key=linea.count)


def leer_csv(ruta):
    """Lee un CSV como texto, sin convertir vacíos; devuelve la tabla y las decisiones de lectura."""
    cod, avisos = detectar_codificacion(ruta)
    with open(ruta, encoding=cod, newline="") as f:
        cabecera = f.readline()
    sep = detectar_separador(cabecera)
    crudo = pd.read_csv(ruta, dtype=str, keep_default_na=False, encoding=cod, sep=sep)
    # Lo que pandas haría sin forzar el texto: sirve para ver qué lector convertiría un vacío en nulo o un código en número
    por_defecto = pd.read_csv(ruta, encoding=cod, sep=sep)
    lectura = {"codificacion": cod, "separador": sep, "decimal": ".", "hoja": None, "fila_cabecera": 0, "avisos": avisos}
    return crudo, por_defecto, lectura


def leer_diccionario_org(ruta):
    """Lee el diccionario de la organización: descripción, clave, filas y columnas de cada tabla."""
    tablas, actual, descripcion_pendiente = {}, None, False
    for linea in Path(ruta).read_text(encoding="utf-8").splitlines():
        if m := re.match(r"^## `(.+)`", linea):
            actual = tablas.setdefault(m.group(1), {"descripcion": "", "clave": [], "filas": None, "columnas": []})
            descripcion_pendiente = True
        elif actual is None:
            continue
        elif m := re.match(r"^Clave primaria: `(.+?)`\. Filas: (\d+)", linea):
            actual["clave"] = [c.strip() for c in m.group(1).split(",")]
            actual["filas"] = int(m.group(2))
            actual["filas_texto"] = linea.split("Filas:")[1].strip()
        elif m := re.match(r"^\| `(\w+)` \| (\w+) \| (.*?) \| (.*?) \|$", linea):
            actual["columnas"].append({"columna": m.group(1), "tipo": m.group(2), "que_es": m.group(3).strip(),
                                       "relacion": m.group(4).strip()})
        elif descripcion_pendiente and linea.strip() and not linea.startswith("|"):
            actual["descripcion"] = linea.strip()
            descripcion_pendiente = False
    return tablas


def leer_schema_ini(ruta):
    """Lee schema.ini: el tipo y el ancho de cada columna de cada fichero."""
    esquema, actual = {}, None
    if not Path(ruta).exists():
        return esquema
    for linea in Path(ruta).read_text(encoding="utf-8").splitlines():
        if m := re.match(r"^\[(.+)\]$", linea.strip()):
            actual = esquema.setdefault(Path(m.group(1)).stem, {})
        elif actual is not None and (m := re.match(r"^Col\d+=(\w+) (\w+)(?: Width (\d+))?", linea.strip())):
            actual[m.group(1)] = {"tipo": m.group(2), "ancho": int(m.group(3)) if m.group(3) else None}
    return esquema


# =====================================================================================================================
# 3. Perfil de cada columna
# =====================================================================================================================

def formato_incumplido(serie, tipo):
    """Cuántos valores no vacíos no tienen la forma del tipo declarado (decimales exactos, fecha aaaa-mm-dd)."""
    patron = FORMATO.get(tipo)
    if patron is None:
        return 0
    llenos = serie[serie.ne("")]
    malos = ~llenos.str.fullmatch(patron)
    if tipo == "fecha":
        malos = malos | ~llenos.map(_fecha_valida)
    return int(malos.sum())


def _fecha_valida(texto):
    """True si el texto es una fecha de calendario aaaa-mm-dd; admite el año 9999."""
    try:
        date.fromisoformat(texto)
    except ValueError:
        return False
    return True


def convertir(serie, tipo):
    """Pasa una columna leída como texto a su tipo; el vacío queda nulo. Devuelve la serie y los que no convierten."""
    if tipo == "texto":
        return serie, 0
    llenos = serie.ne("")
    if tipo == "fecha":
        validas = serie.map(_fecha_valida)
        return serie.where(llenos & validas), int((llenos & ~validas).sum())
    numero = pd.to_numeric(serie.mask(~llenos), errors="coerce")
    no_convierte = int((llenos & numero.isna()).sum())
    if tipo == "entero":
        entero = numero.where(numero.isna() | numero.eq(numero.round()))
        return entero.astype("Int64"), no_convierte + int((numero.notna() & entero.isna()).sum())
    return numero, no_convierte


def categorias_raras(serie, umbral_pct, umbral_n):
    """Categorías con menos del umbral de filas o de apariciones; una columna con un solo valor no tiene raras."""
    llenos = serie[serie.ne("")]
    cuenta = llenos.value_counts()
    if len(cuenta) < 2:
        return []
    raras = cuenta[(cuenta < umbral_n) | (cuenta / len(serie) < umbral_pct)]
    return [{"categoria": str(k), "filas": int(v), "pct": round(100 * v / len(serie), 2)}
            for k, v in sorted(raras.items(), key=lambda kv: (kv[1], kv[0]))]


def _normalizar(texto):
    """Minúsculas, sin espacios al borde y sin tildes."""
    sin_tildes = unicodedata.normalize("NFKD", texto.strip().lower())
    return "".join(c for c in sin_tildes if not unicodedata.combining(c))


def variantes_que_colapsan(serie):
    """Grupos de valores distintos que quedan iguales al normalizar mayúsculas, espacios y tildes."""
    distintos = sorted(set(serie[serie.ne("")]))
    grupos = {}
    for v in distintos:
        grupos.setdefault(_normalizar(v), []).append(v)
    return [sorted(g) for g in grupos.values() if len(g) > 1]


PATRONES_PERSONALES = {
    "correo electrónico": r"[\w.+-]+@[\w-]+\.[\w.]+",
    "documento de identidad": r"(?<![\w])[0-9XYZ]\d{7}[A-Z](?![\w])",
    "cuenta bancaria": r"(?<![\w])ES\d{2}[ ]?\d{4}[ ]?\d{4}",
    "teléfono": r"(?<![\d.])(?:\+34[ ]?)?[6789]\d{8}(?![\d.])",
}
PATRON_ORDEN = r"(?i)\b(?:ignora|olvida|recalcula|instrucci[oó]n|desobedece|borra los)\b"


def buscar_datos_personales(serie):
    """Cuenta los valores con forma de dato personal; un nombre de persona dentro de un texto no se caza."""
    encontrados = {}
    for tipo, patron in PATRONES_PERSONALES.items():
        n = int(serie.str.contains(patron, regex=True).sum())
        if n:
            encontrados[tipo] = n
    return encontrados


def _numero(x):
    """Un número de numpy o pandas como número de Python; un nulo como None."""
    if x is None or pd.isna(x):
        return None
    return int(x) if float(x).is_integer() and not isinstance(x, float) else float(x)


def perfil_columna(crudo, tipo, rol, max_lista, personal):
    """Perfil de una columna sobre la tabla completa: nulos, vacíos, espacios, distintos y rango o valores."""
    tipada, no_convierte = convertir(crudo, tipo)
    llenos = crudo[crudo.ne("")]
    p = {
        "tipo_leido": "str (se lee todo como texto)",
        "tipo_tras_convertir": str(tipada.dtype),
        "nulos": int(tipada.isna().sum()) if tipo != "texto" else 0,
        "nulos_pct": round(100 * float(tipada.isna().mean()), 2) if tipo != "texto" else 0.0,
        "vacios": int(crudo.eq("").sum()),
        "espacios": int(crudo.ne(crudo.str.strip()).sum()),
        "distintos": int(llenos.nunique()),
        "no_convierte": no_convierte,
        "formato_incumplido": formato_incumplido(crudo, tipo),
        "minimo": None, "maximo": None, "valores": None, "ceros": None,
    }
    if tipo == "fecha" and len(llenos):
        validas = llenos[llenos.map(_fecha_valida)]
        p["minimo"], p["maximo"] = (validas.min(), validas.max()) if len(validas) else (None, None)
    elif tipo != "texto" and tipada.notna().any():
        p["minimo"], p["maximo"] = _numero(tipada.min()), _numero(tipada.max())
    if rol == "magnitud":
        p["ceros"] = int(tipada.eq(0).sum())
    if tipo == "texto" and not personal and p["distintos"] <= max_lista:
        cuenta = llenos.value_counts()
        p["valores"] = [{"valor": str(k), "frecuencia": int(v)}
                        for k, v in sorted(cuenta.items(), key=lambda kv: (-kv[1], kv[0]))]
    return p, tipada


# =====================================================================================================================
# 4. Clase de cada campo y contradicciones con el diccionario de la organización
# =====================================================================================================================

ORDEN_CLASE = {"resuelto": 0, "no_se_puede_saber": 1, "decision_de_negocio": 2}
LECTURAS = {
    "dominio": ["el valor es válido y el documento está desfasado", "el valor es un error de los datos"],
    "rara": ["es una categoría válida con pocas filas", "es una variante o un error de otra categoría"],
    "variantes": ["son la misma categoría escrita de dos formas", "son categorías distintas"],
    "vacio": ["el vacío significa que el dato no aplica a esa fila", "el vacío es un dato que falta"],
    "cero": ["el cero es un dato: no hubo importe", "el cero es un hueco: el dato no llegó"],
    "formato": ["el valor se lee tal como llega", "el valor es un error de carga"],
    "personal": ["la columna no se usa", "la columna se protege fuera del caso antes de seguir"],
    "comprobacion": ["la documentación está desfasada", "los datos tienen un error en esas filas"],
}


def peor_clase(clases):
    """La clase de una columna la manda lo peor que tenga: decisión de negocio, no se puede saber, resuelto."""
    return max(clases, key=ORDEN_CLASE.get, default="resuelto")


def comparar_columnas(tabla, documentadas, llegan):
    """Columnas documentadas que no llegan y columnas que llegan sin documentar."""
    contr = []
    for c in documentadas:
        if c not in llegan:
            contr.append({"tabla": tabla, "columna": c, "documento": "diccionario.md",
                          "que_dice_el_documento": "la columna existe",
                          "que_dicen_los_datos": "la columna no llega en el fichero", "filas": None})
    for c in llegan:
        if c not in documentadas:
            contr.append({"tabla": tabla, "columna": c, "documento": "diccionario.md",
                          "que_dice_el_documento": "no la documenta",
                          "que_dicen_los_datos": "la columna llega sin documentar", "filas": None})
    return contr


# =====================================================================================================================
# 5. Una tabla entera
# =====================================================================================================================

def describir_tabla(cfg, spec, doc, manifiesto, esquema, proteccion):
    """Lee los ficheros de una tabla, perfila cada columna y devuelve su ficha, sus contradicciones y sus entradas."""
    raiz, tabla = cfg["raiz"], spec["tabla"]
    rutas = sorted((raiz / cfg["raw"]).glob(spec["patron"]))
    if not rutas:
        raise FileNotFoundError(f"{tabla}: no hay ningún fichero {spec['patron']}")

    # 5.1 Lectura de cada fichero, con su huella y su cuadre frente al manifiesto
    partes, por_defecto, ficheros, entradas, lecturas, sumas = [], {}, [], [], [], []
    for ruta in rutas:
        crudo, defecto, lectura = leer_csv(ruta)
        lecturas.append(lectura)
        por_defecto[ruta.stem] = defecto
        h = huella(ruta)
        # La suma de importes, con Decimal sobre el texto leído: sin el redondeo de la coma flotante
        suma = (sum((Decimal(x) for x in crudo["importe"] if x != ""), Decimal("0"))
                if "importe" in crudo.columns else None)
        sumas.append(suma)
        ficheros.append({"fichero": ruta.stem, "filas": len(crudo), "sha256": h,
                         "suma_importe": float(suma) if suma is not None else None,
                         "filas_manifiesto": manifiesto.get("filas", {}).get(ruta.stem),
                         "sha256_manifiesto": manifiesto.get("huellas_sha256", {}).get(ruta.stem)})
        entradas.append({"ruta": ruta.relative_to(raiz).as_posix(), "sha256": h, "filas": len(crudo),
                         "columnas": crudo.shape[1]})
        partes.append(crudo.assign(fichero=ruta.stem) if spec["varios_ficheros"] else crudo)
    cabeceras = {tuple(p.columns) for p in partes}
    df = pd.concat(partes, ignore_index=True) if len(partes) > 1 else partes[0]
    columnas_origen = [c for c in df.columns if c != "fichero" or not spec["varios_ficheros"]]

    lectura = {k: lecturas[0][k] for k in ("codificacion", "separador", "decimal", "hoja", "fila_cabecera")}
    lectura["avisos"] = sorted({a for lec in lecturas for a in lec["avisos"]})
    if len({lec["codificacion"] for lec in lecturas}) > 1 or len({lec["separador"] for lec in lecturas}) > 1:
        lectura["avisos"].append("los ficheros no comparten codificación o separador")
    if len(cabeceras) > 1:
        lectura["avisos"].append("los ficheros no traen las mismas columnas")
    if spec["varios_ficheros"]:
        lectura["ficheros"] = ficheros
        lectura["suma_importe"] = float(sum(sumas, Decimal("0"))) if None not in sumas else None
        lectura["avisos"].append("la columna fichero no viene en el origen: la añade la lectura con el nombre del fichero")
    else:
        lectura.update({k: ficheros[0][k] for k in ("filas_manifiesto", "sha256_manifiesto")})
        if ficheros[0]["suma_importe"] is not None:
            lectura["suma_importe"] = ficheros[0]["suma_importe"]

    # 5.2 Contradicciones de estructura: columnas, filas y clave frente al diccionario de la organización
    doc_cols = {c["columna"]: c for c in doc.get("columnas", [])}
    contradicciones = comparar_columnas(tabla, list(doc_cols), columnas_origen)
    if doc.get("filas") is not None and doc["filas"] != len(df):
        contradicciones.append({"tabla": tabla, "columna": "", "documento": "diccionario.md",
                                "que_dice_el_documento": f"Filas: {doc['filas']}",
                                "que_dicen_los_datos": f"{len(df)} filas", "filas": len(df)})
    clave = [c for c in doc.get("clave", []) if c in df.columns]
    clave_unica = bool(clave) and not df.duplicated(clave).any() and not df[clave].eq("").any().any()
    if clave and not clave_unica:
        contradicciones.append({"tabla": tabla, "columna": ", ".join(clave), "documento": "diccionario.md",
                                "que_dice_el_documento": "clave primaria",
                                "que_dicen_los_datos": f"{int(df.duplicated(clave).sum())} claves repetidas",
                                "filas": int(df.duplicated(clave).sum())})

    # 5.3 Las afirmaciones del diccionario que se comprueban dentro de esta tabla
    motivos = {c: [] for c in df.columns}
    comprobadas = []
    for comp in [c for c in cfg["comprobaciones"] if c["tabla"] == tabla]:
        n, detalle = comp["funcion"](df)
        comprobadas.append({"tabla": tabla, "columnas": comp["columnas"], "regla": comp["regla"],
                            "procedencia": comp["procedencia"], "filas_que_incumplen": int(n), "detalle": detalle})
        if n:
            for c in comp["columnas"]:
                motivos[c].append({"clase": comp["clase_si_falla"], "tipo": "comprobacion",
                                   "motivo": f"{_filas(n)} incumplen «{comp['regla']}» ({detalle})",
                                   "procedencia": comp["procedencia"]})
                if "declarado" in comp["procedencia"]:
                    contradicciones.append({"tabla": tabla, "columna": c, "documento": "diccionario.md",
                                            "que_dice_el_documento": comp["regla"],
                                            "que_dicen_los_datos": f"{_filas(n)} no lo cumplen: {detalle}",
                                            "filas": int(n)})

    # 5.4 Perfil de cada columna
    campos, raras_tabla, personales, instrucciones = [], [], [], []
    for col in df.columns:
        clave_col = f"{tabla}.{col}"
        d_col = doc_cols.get(col, {})
        tipo = d_col.get("tipo", "texto")
        rol = cfg["roles"].get(clave_col, "sin_confirmar")
        prot = proteccion.get(col)

        # Datos personales: por la protección declarada o por su forma en una columna de texto
        en_claro = buscar_datos_personales(df[col]) if tipo == "texto" else {}
        personal = bool(en_claro) or (prot is not None and prot.get("tecnica") != "ninguna")
        if personal:
            rol = "dato_personal"
            personales.append({"tabla": tabla, "columna": col, "en_claro": en_claro,
                               "proteccion": prot})
        if en_claro:
            motivos[col].append({"clase": "decision_de_negocio", "tipo": "personal",
                                 "motivo": f"dato personal en claro: {en_claro}", "procedencia": "medido"})

        perfil, tipada = perfil_columna(df[col], tipo, rol, cfg["max_lista"], personal)

        # Significado: el del diccionario de la organización, más lo que añaden las reglas
        if d_col:
            significado, procedencia = d_col["que_es"], "declarado"
        elif clave_col in cfg["significados"]:
            significado, procedencia = cfg["significados"][clave_col]
        else:
            significado, procedencia = "sin documentar: no se deduce de su nombre", "sin_confirmar"
        nota = cfg["significados"].get(clave_col) if d_col else None

        # Tipo: el que declaran el diccionario, el esquema de schema.ini y el manifiesto
        sch = esquema.get(rutas[0].stem, {}).get(col)
        man = {c["campo"]: c["tipo"] for c in manifiesto.get("tablas", {}).get(rutas[0].stem, {}).get("columnas", [])}
        tipo_schema = SCHEMA_A_TIPO.get(sch["tipo"]) if sch else None
        familia = "decimal" if tipo.startswith("decimal") else tipo
        if d_col and sch and tipo_schema != familia:
            contradicciones.append({"tabla": tabla, "columna": col, "documento": "schema.ini",
                                    "que_dice_el_documento": f"{sch['tipo']}",
                                    "que_dicen_los_datos": f"el diccionario declara {tipo}", "filas": None})
        if d_col and col in man and man[col] != tipo:
            contradicciones.append({"tabla": tabla, "columna": col, "documento": "manifest.json",
                                    "que_dice_el_documento": man[col],
                                    "que_dicen_los_datos": f"el diccionario declara {tipo}", "filas": None})
        largo = int(df[col].str.len().max()) if len(df) else 0
        if sch and sch.get("ancho") and largo > sch["ancho"]:
            contradicciones.append({"tabla": tabla, "columna": col, "documento": "schema.ini",
                                    "que_dice_el_documento": f"ancho {sch['ancho']}",
                                    "que_dicen_los_datos": f"un valor de {largo} caracteres", "filas": None})

        # Formato y conversión al tipo declarado
        if perfil["formato_incumplido"] or perfil["no_convierte"]:
            n = max(perfil["formato_incumplido"], perfil["no_convierte"])
            motivos[col].append({"clase": "decision_de_negocio", "tipo": "formato",
                                 "motivo": f"{n} valores sin el formato de {tipo}", "procedencia": "medido"})
            contradicciones.append({"tabla": tabla, "columna": col, "documento": "diccionario.md",
                                    "que_dice_el_documento": f"tipo {tipo}",
                                    "que_dicen_los_datos": f"{n} valores no tienen el formato ni convierten a {tipo}",
                                    "filas": n})

        # Columna vacía
        if perfil["vacios"] == len(df):
            motivos[col].append({"clase": "no_se_puede_saber", "tipo": "vacia",
                                 "motivo": "la columna no trae ningún valor", "procedencia": "medido"})

        # Dominio documentado y categorías
        dominio = cfg["dominios"].get(clave_col)
        llenos = set(df[col][df[col].ne("")])
        if dominio:
            fuera = sorted(llenos - set(dominio[0]))
            if fuera:
                n = int(df[col].isin(fuera).sum())
                motivos[col].append({"clase": "decision_de_negocio", "tipo": "dominio",
                                     "motivo": f"{_filas(n)} fuera del dominio documentado", "procedencia": "medido"})
                contradicciones.append({"tabla": tabla, "columna": col, "documento": "diccionario.md",
                                        "que_dice_el_documento": ", ".join(dominio[0]),
                                        "que_dicen_los_datos": f"{_filas(n)} con valores fuera de esa lista",
                                        "filas": n})
        raras = []
        if rol in ("categorica", "booleana") and not personal:
            raras = categorias_raras(df[col], cfg["rara_pct"], cfg["rara_n"])
            documentadas = set(dominio[0]) if dominio else set()
            for r in raras:
                r["documentada"] = r["categoria"] in documentadas
                raras_tabla.append({"tabla": tabla, "columna": col, **r})
            no_doc = [r["categoria"] for r in raras if not r["documentada"]]
            if no_doc:
                motivos[col].append({"clase": "decision_de_negocio", "tipo": "rara",
                                     "motivo": f"{len(no_doc)} categorías raras sin documentar", "procedencia": "medido"})
            variantes = variantes_que_colapsan(df[col])
            if variantes:
                motivos[col].append({"clase": "decision_de_negocio", "tipo": "variantes",
                                     "motivo": f"{len(variantes)} grupos de valores que colapsan al normalizar",
                                     "procedencia": "medido"})

        # Vacíos: explicados por la documentación o no
        reg_vacio = cfg["vacios"].get(clave_col)
        vacio_doc = None
        if reg_vacio:
            esperado = reg_vacio["esperado"](df)
            vacio = df[col].eq("")
            incumplen = int(((vacio & ~esperado) | (~vacio & esperado)).sum())
            vacio_doc = {"texto": reg_vacio["texto"], "procedencia": reg_vacio["procedencia"],
                         "filas_que_incumplen": incumplen}
            if incumplen:
                motivos[col].append({"clase": "decision_de_negocio", "tipo": "vacio",
                                     "motivo": f"{_filas(incumplen)} no siguen «{reg_vacio['texto']}»",
                                     "procedencia": reg_vacio["procedencia"]})
                contradicciones.append({"tabla": tabla, "columna": col, "documento": "diccionario.md",
                                        "que_dice_el_documento": reg_vacio["texto"],
                                        "que_dicen_los_datos": f"{_filas(incumplen)} no lo siguen", "filas": incumplen})
        elif 0 < perfil["vacios"] < len(df):
            motivos[col].append({"clase": "decision_de_negocio", "tipo": "vacio",
                                 "motivo": f"{perfil['vacios']} vacíos sin significado documentado",
                                 "procedencia": "medido"})

        # Magnitudes: qué significa su cero y su fila que falta
        sig_cero = sig_sin_fila = None
        if rol == "magnitud":
            reg = cfg["magnitudes"].get(clave_col, {"cero": None, "sin_fila": None})
            ceros = tipada.eq(0).fillna(False).astype(bool)
            if reg.get("cero"):
                explicado = reg["cero_explicado"](df) if reg.get("cero_explicado") else pd.Series(True, index=df.index)
                sin_explicar = int((ceros & ~explicado).sum())
                sig_cero = {"texto": reg["cero"][0], "procedencia": reg["cero"][1], "filas_con_cero": int(ceros.sum()),
                            "ceros_fuera_de_lo_documentado": sin_explicar}
            else:
                sin_explicar = int(ceros.sum())
                sig_cero = {"texto": "no documentado", "procedencia": "sin_confirmar",
                            "filas_con_cero": int(ceros.sum()), "ceros_fuera_de_lo_documentado": sin_explicar}
            if sin_explicar:
                motivos[col].append({"clase": "decision_de_negocio", "tipo": "cero",
                                     "motivo": f"{sin_explicar} ceros sin significado documentado",
                                     "procedencia": "medido"})
            sig_sin_fila = ({"texto": reg["sin_fila"][0], "procedencia": reg["sin_fila"][1]}
                            if reg.get("sin_fila") else {"texto": "no documentado", "procedencia": "sin_confirmar"})

        # Lo que ninguna fuente deja saber
        if clave_col in cfg["no_se_puede_saber"]:
            texto, proc = cfg["no_se_puede_saber"][clave_col]
            motivos[col].append({"clase": "no_se_puede_saber", "tipo": "documentado", "motivo": texto,
                                 "procedencia": proc})

        # Texto libre: una celda con forma de orden es dato y se apunta
        if rol == "texto_libre":
            for i in df.index[df[col].str.contains(PATRON_ORDEN, regex=True)]:
                instrucciones.append({"tabla": tabla, "columna": col, "fila": int(i) + 1})

        # Lo que leería un lector que no fuerza el texto: vacíos que pasan a nulo y códigos que pasan a número
        tipos_defecto = sorted({str(d[col].dtype) for d in por_defecto.values() if col in d.columns})
        nulos_defecto = sum(int(d[col].isna().sum()) for d in por_defecto.values() if col in d.columns)

        campo = {
            "columna": col, "viene_en_el_origen": col in columnas_origen,
            "tipo_leido": perfil["tipo_leido"], "tipo_declarado": d_col.get("tipo"),
            "tipo_schema_ini": sch["tipo"] if sch else None, "tipo_manifiesto": man.get(col),
            "tipo_tras_convertir": perfil["tipo_tras_convertir"],
            "tipo_que_infiere_pandas_sin_forzar": " | ".join(tipos_defecto) or None,
            "nulos_si_pandas_lee_sin_forzar": nulos_defecto,
            "rol": rol,
            "nulos": perfil["nulos"], "nulos_pct": perfil["nulos_pct"], "vacios": perfil["vacios"],
            "espacios": perfil["espacios"], "distintos": perfil["distintos"],
            "no_convierte": perfil["no_convierte"], "formato_incumplido": perfil["formato_incumplido"],
            "minimo": perfil["minimo"], "maximo": perfil["maximo"],
            "valores": None if personal else perfil["valores"],
            "ceros": perfil["ceros"],
            "relacion_declarada": d_col.get("relacion") or None,
            "significado": significado, "procedencia": procedencia,
            "nota_de_las_reglas": {"texto": nota[0], "procedencia": nota[1]} if nota else None,
            "vacio_documentado": vacio_doc,
            "categorias_raras": raras,
            "proteccion": ({"tecnica": prot.get("tecnica"), "resultado": prot.get("resultado")} if prot else None),
            "significado_cero": sig_cero, "significado_sin_fila": sig_sin_fila,
            "clase": peor_clase([m["clase"] for m in motivos[col]]),
            "motivos_clase": motivos[col],
        }
        campos.append(campo)

    # 5.5 Ficha de la tabla
    relaciones = [{"columna": c["columna"], "apunta_a": c["relacion"], "procedencia": "declarado",
                   "se_comprueba_en": "calidad-datos, bloque 3.11"} for c in doc.get("columnas", []) if c["relacion"]]
    ficha = {
        "tabla": tabla,
        "fichero": (f"data/raw/{spec['patron']}" if not spec["varios_ficheros"] else
                    f"data/raw/{spec['patron']} ({len(rutas)} ficheros)"),
        "lectura": lectura,
        "que_es_una_fila": doc.get("descripcion") or "sin documentar",
        "que_es_una_fila_procedencia": "declarado" if doc.get("descripcion") else "sin_confirmar",
        "filas": len(df), "filas_documentadas": doc.get("filas"),
        "columnas": int(df.shape[1]), "columnas_origen": len(columnas_origen),
        "clave": clave, "clave_procedencia": "declarado" if clave else None, "clave_unica": clave_unica,
        "claves_hacia_otras_tablas": relaciones,
        "comprobaciones_declaradas": comprobadas,
        "campos": campos,
    }
    return ficha, contradicciones, entradas, raras_tabla, personales, instrucciones, df


# =====================================================================================================================
# 6. El diccionario entero
# =====================================================================================================================

def construir(cfg):
    """Describe todas las tablas, valida el resultado y escribe el JSON y el Markdown; devuelve el diccionario."""
    raiz = Path(cfg["raiz"])
    inicio = time.perf_counter()
    raw = raiz / cfg["raw"]
    huellas_antes = {p.name: huella(p) for p in sorted(raw.glob("*.csv"))}
    resultado = {
        "metodo": "diccionario-datos",
        "version_metodo": VERSION_METODO,
        "script": cfg["script"],
        "fecha_datos": cfg["fecha_datos"],
        "fecha_ejecucion": datetime.now().isoformat(timespec="seconds"),
        "entorno": {"python": platform.python_version(), "pandas": pd.__version__},
        "entradas": [],
        "resultado": {"estado": "ERROR", "riesgo": "alto", "resumen": "", "artefactos": [cfg["salida_json"], cfg["salida_md"]],
                      "siguiente": ""},
        "pendientes": [],
    }
    try:
        _construir(cfg, raiz, raw, huellas_antes, resultado)
    except Exception as e:  # noqa: BLE001 - el JSON se escribe también cuando falla
        resultado["resultado"].update({"estado": "ERROR", "riesgo": "alto",
                                       "resumen": f"fallo técnico: {type(e).__name__}: {e}",
                                       "siguiente": "arreglar el fallo y volver a ejecutar"})
        escribir(cfg, raiz, resultado, md=None)
        raise
    resultado["segundos"] = round(time.perf_counter() - inicio, 2)
    md = generar_md(resultado)
    escribir(cfg, raiz, resultado, md)
    return resultado


def _construir(cfg, raiz, raw, huellas_antes, resultado):
    """El trabajo de construir, separado para que un fallo deje igualmente su JSON con estado ERROR."""
    # 6.1 Documentos de la organización y del caso
    doc_org = leer_diccionario_org(raiz / cfg["diccionario_org"]) if (raiz / cfg["diccionario_org"]).exists() else {}
    ruta_man = raiz / cfg["manifiesto"]
    manifiesto = json.loads(ruta_man.read_text(encoding="utf-8")) if ruta_man.exists() else {}
    esquema = leer_schema_ini(raiz / cfg["schema_ini"])
    ruta_prot = raiz / cfg["proteccion"]
    prot_json = json.loads(ruta_prot.read_text(encoding="utf-8")) if ruta_prot.exists() else None
    proteccion = {c["columna"]: c for c in (prot_json or {}).get("columnas", [])} if prot_json else {}

    # 6.2 Cada tabla
    tablas, contradicciones, raras, personales, instrucciones, comprobadas, dfs = [], [], [], [], [], [], {}
    for spec in cfg["tablas"]:
        ficha, contr, entradas, r, p, ins, df = describir_tabla(cfg, spec, doc_org.get(spec["doc"], {}),
                                                                manifiesto, esquema, proteccion)
        tablas.append(ficha)
        contradicciones += contr
        raras += r
        personales += p
        instrucciones += ins
        comprobadas += ficha["comprobaciones_declaradas"]
        resultado["entradas"] += entradas
        dfs[spec["tabla"]] = df
    tablas_doc = {s["doc"] for s in cfg["tablas"]}
    for nombre in doc_org:
        if nombre not in tablas_doc:
            contradicciones.append({"tabla": nombre, "columna": "", "documento": "diccionario.md",
                                    "que_dice_el_documento": "la tabla existe",
                                    "que_dicen_los_datos": "no llega ningún fichero suyo", "filas": None})

    # 6.3 Filtros de negocio y columnas que no llegan al análisis
    filtros = [{"tabla": f["tabla"], "regla": f["regla"], "procedencia": f["procedencia"],
                "filas_afectadas": int(f["excluye"](dfs[f["tabla"]]).sum()), "filas_tabla": len(dfs[f["tabla"]])}
               for f in cfg["filtros"] if f["tabla"] in dfs]
    carga = raiz / cfg.get("codigo_de_carga", "scripts/")
    otros_scripts = sorted(p.name for p in carga.glob("*.py")
                           if p.resolve() != (raiz / cfg["script"]).resolve()) if carga.exists() else []
    no_llegan = []
    for ruta, motivo in cfg.get("no_se_lee", []):
        no_llegan.append({"tabla": ruta, "columna": "todas", "motivo": motivo})

    # 6.4 Pendientes: cada columna de decisión de negocio, con sus lecturas posibles
    pendientes = []
    for t in tablas:
        for c in t["campos"]:
            if c["clase"] != "decision_de_negocio":
                continue
            motivos = [m for m in c["motivos_clase"] if m["clase"] == "decision_de_negocio"]
            opciones = cfg["lecturas"].get(f"{t['tabla']}.{c['columna']}") or LECTURAS[motivos[0]["tipo"]]
            pendientes.append({"id": f"P-{len(pendientes) + 1:02d}", "tabla": t["tabla"], "columna": c["columna"],
                               "pregunta": "; ".join(m["motivo"] for m in motivos) + ": ¿qué lectura vale?",
                               "opciones": opciones})
    no_saber = [{"tabla": t["tabla"], "columna": c["columna"],
                 "motivo": "; ".join(m["motivo"] for m in c["motivos_clase"] if m["clase"] == "no_se_puede_saber"),
                 "procedencia": "; ".join(m["procedencia"] for m in c["motivos_clase"] if m["clase"] == "no_se_puede_saber")}
                for t in tablas for c in t["campos"] if c["clase"] == "no_se_puede_saber"]

    # 6.5 Bloque propio del diccionario
    resultado.update({
        "diccionario_organizacion": cfg["diccionario_org"] if doc_org else None,
        "proteccion_datos": cfg["proteccion"] if prot_json else None,
        "parametros": [
            {"nombre": "orden de codificaciones", "valor": ", ".join(CODIFICACIONES), "origen": "por defecto"},
            {"nombre": "filas donde buscar la cabecera de un Excel", "valor": 20, "origen": "por defecto; no aplica: no se lee ningún Excel"},
            {"nombre": "lista completa de valores de un texto", "valor": cfg["max_lista"], "origen": "por defecto"},
            {"nombre": "categoría rara", "valor": f"menos del {_es(100 * cfg['rara_pct'], 1)} % de las filas o menos de {cfg['rara_n']} apariciones", "origen": "por defecto"},
            {"nombre": "apertura de bases de datos", "valor": "solo lectura", "origen": "por defecto; no aplica: no hay bases de datos"},
            {"nombre": "ficheros de un ZIP que no se abren", "valor": "código, pickle, joblib y otro ZIP", "origen": "por defecto; no aplica: no hay ZIP"},
        ],
        "fuentes_de_contexto": [{"ruta": r, "sha256": huella(raiz / r) if (raiz / r).exists() else None}
                                for r in cfg.get("contexto", [])],
        "tablas": tablas,
        "filas_total": int(sum(t["filas"] for t in tablas)),
        "contradicciones": contradicciones,
        "comprobaciones_declaradas": comprobadas,
        "categorias_raras": raras,
        "columnas_que_no_llegan": no_llegan,
        "codigo_de_carga": otros_scripts,
        "filtros_de_negocio": filtros,
        "no_se_puede_saber": no_saber,
        "datos_personales": personales,
        "instrucciones_en_texto": instrucciones,
    })
    resultado["pendientes"] = pendientes

    # 6.6 Validación, calculada con lo que se acaba de ejecutar
    salidas = [raiz / cfg["salida_json"], raiz / cfg["salida_md"]]
    con_ficha = all({c["columna"] for c in t["campos"]} == set(dfs[t["tabla"]].columns) for t in tablas)
    procedencias = all(c["procedencia"] for t in tablas for c in t["campos"])
    sin_valores = all(c["valores"] is None for t in tablas for c in t["campos"] if c["rol"] == "dato_personal")
    en_claro = sum(sum(p["en_claro"].values()) for p in personales)
    pares = []
    for t in tablas:
        if t["lectura"].get("ficheros"):
            pares += [(f["filas"], f["filas_manifiesto"]) for f in t["lectura"]["ficheros"]]
        else:
            pares.append((t["filas"], t["lectura"].get("filas_manifiesto")))
    pares = [p for p in pares if p[1] is not None]
    filas_ok = all(a == b for a, b in pares) if pares else None
    huellas_man = {e["ruta"]: e["sha256"] for e in resultado["entradas"]}
    man_h = manifiesto.get("huellas_sha256", {})
    huellas_ok = (all(man_h.get(Path(r).stem) == h for r, h in huellas_man.items()) if man_h else None)
    decisiones_en_pendientes = ({(t["tabla"], c["columna"]) for t in tablas for c in t["campos"]
                                 if c["clase"] == "decision_de_negocio"}
                                <= {(p["tabla"], p["columna"]) for p in pendientes})
    contr_listadas = all(any(x["tabla"] == t["tabla"] and x["columna"] == c["columna"] for x in contradicciones)
                         for t in tablas for c in t["campos"]
                         for m in c["motivos_clase"] if m["tipo"] in ("formato", "dominio")
                         or (m["tipo"] in ("vacio", "comprobacion") and "declarado" in m["procedencia"]))
    huellas_despues = {p.name: huella(p) for p in sorted(raw.glob("*.csv"))}
    resultado["validacion"] = [
        {"comprobacion": "todas las columnas de la fuente tienen ficha", "cumple": con_ficha},
        {"comprobacion": "cada significado tiene procedencia o dice sin confirmar", "cumple": procedencias},
        {"comprobacion": "ninguna columna de datos personales muestra valores", "cumple": sin_valores},
        {"comprobacion": "no hay datos personales en claro", "cumple": en_claro == 0},
        {"comprobacion": "las filas de cada fichero coinciden con el manifiesto", "cumple": filas_ok},
        {"comprobacion": "las huellas de cada fichero coinciden con el manifiesto", "cumple": huellas_ok},
        {"comprobacion": "cada decisión de negocio está en pendientes", "cumple": decisiones_en_pendientes},
        {"comprobacion": "cada contradicción medida está listada", "cumple": contr_listadas},
        {"comprobacion": "data/raw sin cambios: huellas iguales antes y después", "cumple": huellas_antes == huellas_despues},
        {"comprobacion": "ninguna salida se escribe en data/raw", "cumple": all(raw.resolve() not in s.resolve().parents for s in salidas)},
    ]
    # Las de manifiesto valen None si no hay manifiesto: no se pudo calcular, no es un fallo
    fallan = [v["comprobacion"] for v in resultado["validacion"] if v["cumple"] is False]

    # 6.7 Estado
    sin_proteccion = "" if prot_json else " No existe proteccion-datos.json: los datos no pasaron por la protección."
    n_dec = sum(1 for t in tablas for c in t["campos"] if c["clase"] == "decision_de_negocio")
    n_nss = len(no_saber)
    n_campos = sum(len(t["campos"]) for t in tablas)
    if en_claro:
        estado, riesgo = "PARADO", "alto"
        resumen = f"Hay datos personales en claro en {len(personales)} columnas: el trabajo para hasta protegerlos."
        siguiente = "proteger los datos fuera del caso y volver a ejecutar"
    elif fallan:
        estado, riesgo = "ERROR", "alto"
        resumen = f"Fallan {len(fallan)} validaciones: {'; '.join(fallan)}."
        siguiente = "revisar la validación y volver a ejecutar"
    else:
        estado = "AVISO" if (pendientes or contradicciones or no_saber) else "OK"
        riesgo = "medio" if pendientes else "bajo"
        resumen = (f"{len(tablas)} tablas y {n_campos} columnas descritas; {len(contradicciones)} contradicciones con "
                   f"el diccionario de la organización; {n_dec} columnas de decisión de negocio y {n_nss} que no se "
                   f"pueden saber.")
        siguiente = "calidad-datos: plan antes del script, con el visto bueno de la persona responsable"
    resultado["resultado"].update({"estado": estado, "riesgo": riesgo, "resumen": resumen + sin_proteccion,
                                   "siguiente": siguiente})
    resultado["limites"] = [
        "El diccionario describe una tabla cada vez; las claves huérfanas o repetidas entre tablas se ven primero en el "
        "apartado «Cruces entre tablas» de calidad-datos y se controlan al cruzarlas con integracion-datos.",
        "La detección de datos personales mira columnas enteras; un nombre dentro de texto libre no lo caza.",
        "Las descripciones «sin confirmar» son deducciones y no se usan como regla.",
        "Un cero que no aparece no se pregunta: si llega en un extracto nuevo, su columna pasa a decisión de negocio.",
        "Una categoría rara que la documentación nombra no pasa a decisión de negocio; se lista igual.",
    ]


# =====================================================================================================================
# 7. Salidas: el Markdown sale del mismo diccionario que el JSON
# =====================================================================================================================

def _es(x, dec=2):
    """Cifra con punto de miles y coma decimal."""
    if x is None:
        return "—"
    if isinstance(x, str):
        return x
    if dec == 0 or (isinstance(x, int) and dec == 2):
        return f"{x:,.0f}".replace(",", ".")
    return f"{x:,.{dec}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def _celda(texto):
    """Texto apto para una celda de tabla Markdown."""
    return str(texto).replace("|", "/").replace("\n", " ")


def _filas(n):
    """«1 fila» o «n filas»."""
    return f"{_es(n, 0)} fila" if n == 1 else f"{_es(n, 0)} filas"


def _rango(c):
    """Mínimo y máximo con los decimales de su tipo; un código o un identificador, sin separador de miles."""
    if c["rol"] in ("codigo", "identificador") or isinstance(c["minimo"], str):
        return f"{c['minimo']} a {c['maximo']}"
    tipo = c["tipo_declarado"] or ""
    dec = int(tipo[-1]) if tipo.startswith("decimal") else 0
    return f"{_es(c['minimo'], dec)} a {_es(c['maximo'], dec)}"


CLASE_TXT = {"resuelto": "resuelto", "no_se_puede_saber": "no se puede saber", "decision_de_negocio": "decisión de negocio"}


def generar_md(r):
    """El diccionario para la persona, con las cifras del JSON y nada más."""
    L = []
    L += ["# Diccionario de datos del origen · Central Nuclear Meridiana", "",
          f"Generado por `{r['script']}` el {r['fecha_ejecucion']} a partir de `diccionario-datos-origen.json`, que "
          "dice lo mismo. Las cifras se recalculan en cada ejecución.", ""]
    res = r["resultado"]
    L += [f"**Estado: {res['estado']}** (riesgo {res['riesgo']}). {res['resumen']}", ""]

    # Cabecera
    L += ["## 1. Cabecera", "",
          f"- Fecha de comprobación: {r['fecha_ejecucion']}; fecha de los datos: {r['fecha_datos']}.",
          f"- Fuente: {len(r['entradas'])} ficheros CSV de `data/raw/`, {_es(r['filas_total'], 0)} filas en total.",
          f"- Python {r['entorno']['python']} y pandas {r['entorno']['pandas']}; método diccionario-datos, versión "
          f"{r['version_metodo']}.",
          "- Diccionario de la organización: " + (f"`{r['diccionario_organizacion']}`." if r["diccionario_organizacion"] else "no existe."),
          "- Fuentes de contexto: " + "; ".join(f"`{f['ruta']}`" for f in r["fuentes_de_contexto"]) + ".", ""]

    # Lectura
    L += ["## 2. Lectura", "",
          "Cada fichero se lee como texto, sin convertir los vacíos, y después cada columna pasa al tipo que declara el "
          "diccionario de la organización. Un vacío en una columna de texto se queda como texto vacío; en una columna "
          "con tipo pasa a nulo.", ""]
    L += ["| Tabla | Codificación | Separador | Decimal | Avisos |", "|---|---|---|---|---|"]
    for t in r["tablas"]:
        lec = t["lectura"]
        L.append(f"| {t['tabla']} | {lec['codificacion']} | `{lec['separador']}` | `{lec['decimal']}` | "
                 f"{_celda('; '.join(lec['avisos']) or 'ninguno')} |")
    for x in r["columnas_que_no_llegan"]:
        L.append("")
        L.append(f"No se lee `{x['tabla']}`: {x['motivo']}.")
    L.append("")

    # Resumen
    L += ["## 3. Resumen", "",
          "| Tabla | Qué es una fila | Filas | Columnas | Clave | Clave única | Resueltas | No se puede saber | Decisión de negocio |",
          "|---|---|---:|---:|---|---|---:|---:|---:|"]
    for t in r["tablas"]:
        cl = [c["clase"] for c in t["campos"]]
        L.append(f"| {t['tabla']} | {_celda(t['que_es_una_fila'])} | {_es(t['filas'], 0)} | {t['columnas']} | "
                 f"{', '.join(t['clave']) or '—'} | {'sí' if t['clave_unica'] else 'no'} | {cl.count('resuelto')} | "
                 f"{cl.count('no_se_puede_saber')} | {cl.count('decision_de_negocio')} |")
    L += ["", f"En total, {_es(r['filas_total'], 0)} filas.", ""]

    # Una sección por tabla
    L += ["## 4. Las tablas", ""]
    for i, t in enumerate(r["tablas"], 1):
        L += [f"### 4.{i} {t['tabla']}", "",
              f"Según el diccionario de la organización ({t['que_es_una_fila_procedencia']}): {t['que_es_una_fila']} "
              f"Fichero: `{t['fichero']}`, con {_filas(t['filas'])} y {t['columnas']} columnas. La clave "
              f"{', '.join(t['clave']) or 'no está declarada'} ({t['clave_procedencia'] or 'sin declarar'}) "
              f"{'es única' if t['clave_unica'] else 'no es única'} en los datos.", ""]
        if t["lectura"].get("ficheros"):
            L += ["Los ficheros que forman la tabla, con su cuadre frente al manifiesto:", "",
                  "| Fichero | Filas | Filas del manifiesto | Suma de importes (€) | Huella igual al manifiesto |",
                  "|---|---:|---:|---:|---|"]
            for f in t["lectura"]["ficheros"]:
                L.append(f"| {f['fichero']} | {f['filas']} | {_es(f['filas_manifiesto'], 0)} | {_es(f['suma_importe'])} | "
                         f"{'sí' if f['sha256'] == f['sha256_manifiesto'] else 'no'} |")
            L += ["", f"Suma de importes de los {len(t['lectura']['ficheros'])} ficheros: {_es(t['lectura']['suma_importe'])} €.", ""]
        if t["claves_hacia_otras_tablas"]:
            L.append("Claves hacia otras tablas, declaradas por la organización y comprobadas después en calidad-datos: "
                     + "; ".join(f"`{x['columna']}` → `{x['apunta_a']}`" for x in t["claves_hacia_otras_tablas"]) + ".")
            L.append("")
        L += ["| Columna | Tipo declarado | Rol | Nulos | Vacíos | Distintos | Rango o valores | Clase | Significado (procedencia) |",
              "|---|---|---|---:|---:|---:|---|---|---|"]
        for c in t["campos"]:
            if c["valores"] is not None:
                rango = ", ".join(f"{v['valor']} ({v['frecuencia']})" for v in c["valores"])
            elif c["minimo"] is not None:
                rango = _rango(c)
            else:
                rango = "—"
            sig = f"{c['significado']} ({c['procedencia']})"
            if c["nota_de_las_reglas"]:
                sig += f"; {c['nota_de_las_reglas']['texto']} ({c['nota_de_las_reglas']['procedencia']})"
            L.append(f"| `{c['columna']}` | {c['tipo_declarado'] or '—'} | {c['rol']} | {c['nulos']} | {c['vacios']} | "
                     f"{c['distintos']} | {_celda(rango)} | {CLASE_TXT[c['clase']]} | {_celda(sig)} |")
        L.append("")
        mags = [c for c in t["campos"] if c["significado_cero"]]
        if mags:
            # Las magnitudes con el mismo significado (los doce meses de un presupuesto) van en una sola viñeta
            grupos = {}
            for c in mags:
                z, s = c["significado_cero"], c["significado_sin_fila"]
                grupos.setdefault((z["texto"], z["procedencia"], s["texto"], s["procedencia"]), []).append(c)
            L += ["El cero y la fila que falta de cada magnitud:", ""]
            for (zt, zp, st, sp), cs in grupos.items():
                ceros = ", ".join(f"`{c['columna']}` {c['significado_cero']['filas_con_cero']}" for c in cs)
                fuera = sum(c["significado_cero"]["ceros_fuera_de_lo_documentado"] for c in cs)
                L.append(f"- {ceros} (ceros por columna). Cero: {zt} ({zp}); ceros fuera de lo documentado: {fuera}. "
                         f"Fila que falta: {st} ({sp}).")
            L.append("")
        vac = [c for c in t["campos"] if c["vacio_documentado"]]
        if vac:
            L += ["Vacíos que explica la documentación, comprobados en los dos sentidos:", ""]
            L += [f"- `{c['columna']}`: {c['vacio_documentado']['texto']} ({c['vacio_documentado']['procedencia']}); "
                  f"{c['vacio_documentado']['filas_que_incumplen']} filas no lo siguen." for c in vac]
            L.append("")
        if t["comprobaciones_declaradas"]:
            L += ["Afirmaciones del diccionario de la organización comprobadas en esta tabla:", ""]
            L += [f"- {x['regla']} ({', '.join(x['columnas'])}): {_filas(x['filas_que_incumplen'])} la incumple{'' if x['filas_que_incumplen'] == 1 else 'n'}"
                  + (f"; {x['detalle']}." if x["detalle"] else ".") for x in t["comprobaciones_declaradas"]]
            L.append("")

    # Contradicciones
    L += ["## 5. Contradicciones con el diccionario de la organización", ""]
    if r["contradicciones"]:
        L += ["Mandan los datos. Ninguna se corrige aquí, ni en los datos ni en el documento.", "",
              "| Tabla | Columna | Documento | Qué dice el documento | Qué dicen los datos |", "|---|---|---|---|---|"]
        L += [f"| {x['tabla']} | {x['columna'] or '—'} | {x['documento']} | {_celda(x['que_dice_el_documento'])} | "
              f"{_celda(x['que_dicen_los_datos'])} |" for x in r["contradicciones"]]
    else:
        L.append("No hay ninguna.")
    L.append("")

    # Columnas que no llegan y filtros
    L += ["## 6. Columnas que no llegan al análisis", ""]
    carga = (f"Hay otro código en `scripts/`: {', '.join(r['codigo_de_carga'])}." if r["codigo_de_carga"]
             else "No hay todavía ningún código de carga en `scripts/`: ninguna columna se descarta.")
    L += [carga, ""]
    L += ["## 7. Filtros de negocio", "",
          "Las reglas dejan filas fuera de una parte del análisis; no las quitan de los datos.", ""]
    L += [f"- {f['regla']} ({f['procedencia']}): {f['filas_afectadas']} de {f['filas_tabla']} filas de {f['tabla']}."
          for f in r["filtros_de_negocio"]] or ["- Ninguno."]
    L.append("")

    # Decisiones pendientes y lo que no se puede saber
    L += ["## 8. Decisiones de negocio pendientes", ""]
    if r["pendientes"]:
        for p in r["pendientes"]:
            L.append(f"- **{p['tabla']}.{p['columna']}**: {p['pregunta']} Lecturas: " + "; ".join(p["opciones"]) + ".")
    else:
        L.append("Ninguna columna queda como decisión de negocio: lo que tiene más de una lectura lo fijan las reglas "
                 "o la documentación de la organización.")
    L += ["", "## 9. Lo que no se puede saber", ""]
    L += [f"- **{x['tabla']}.{x['columna']}**: {x['motivo']} ({x['procedencia']})." for x in r["no_se_puede_saber"]] \
        or ["Nada."]
    L.append("")

    # Datos personales
    L += ["## 10. Datos personales", ""]
    if r["proteccion_datos"]:
        L.append(f"Las columnas protegidas y su técnica están en `{r['proteccion_datos']}`.")
    else:
        L.append("No existe `docs/fuentes/proteccion-datos.json`: los datos no pasaron por la protección. "
                 "Las reglas de negocio (apartado 9) dicen que el caso no tiene datos personales y que los responsables "
                 "de cada centro aparecen por su cargo.")
    if r["datos_personales"]:
        L.append("")
        L += [f"- `{p['tabla']}.{p['columna']}`: {', '.join(f'{k} ({v})' for k, v in p['en_claro'].items()) or 'protegida'}; "
              "sus valores no se muestran." for p in r["datos_personales"]]
    else:
        L.append("")
        L.append("Ninguna columna de texto trae correos, teléfonos, documentos de identidad ni cuentas bancarias. Este "
                 "diccionario no usa ni deja ninguna columna de datos personales.")
    if r["instrucciones_en_texto"]:
        L.append("")
        L.append("Celdas de texto con forma de orden, que se tratan como dato: "
                 + "; ".join(f"{x['tabla']}.{x['columna']} fila {x['fila']}" for x in r["instrucciones_en_texto"]) + ".")
    L.append("")

    # Límites y validación
    L += ["## 11. Límites", ""] + [f"- {x}" for x in r["limites"]] + [""]
    L += ["## Validación", ""]
    L += [f"- {v['comprobacion']}: {'sí' if v['cumple'] else ('no' if v['cumple'] is False else 'no se pudo calcular')}."
          for v in r["validacion"]]
    L += ["", "## Parámetros", ""] + [f"- {p['nombre']}: {p['valor']} ({p['origen']})." for p in r["parametros"]]
    L.append("")
    return "\n".join(L)


def _json_valido(x):
    """Sustituye NaN o infinito por None: un JSON no los admite."""
    if isinstance(x, float) and (x != x or x in (float("inf"), float("-inf"))):
        return None
    if isinstance(x, dict):
        return {k: _json_valido(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_json_valido(v) for v in x]
    return x


def escribir(cfg, raiz, resultado, md):
    """Escribe el JSON y, si lo hay, el Markdown, en UTF-8; nunca dentro de data/raw."""
    raw = (raiz / cfg["raw"]).resolve()
    for destino in (raiz / cfg["salida_json"], raiz / cfg["salida_md"]):
        if raw in destino.resolve().parents:
            raise PermissionError(f"{destino} está dentro de data/raw")
    (raiz / cfg["salida_json"]).parent.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(_json_valido(resultado), ensure_ascii=False, indent=2, allow_nan=False, default=str)
    (raiz / cfg["salida_json"]).write_text(texto + "\n", encoding="utf-8")
    if md is not None:
        (raiz / cfg["salida_md"]).write_text(md, encoding="utf-8")


# =====================================================================================================================
# 8. Ejecución
# =====================================================================================================================

if __name__ == "__main__":
    print(sys.executable)
    # Sin fecha de cierre (ningún extracto o un manifiesto con otro corte) no hay diccionario que hacer: para
    try:
        configuracion = config_por_defecto()
    except fecha_cierre.FechaDeCierreMal as error:
        print(f"PARADO: no se puede fijar la fecha de cierre: {error}")
        sys.exit(1)
    salida = construir(configuracion)
    print(f"estado: {salida['resultado']['estado']} · {salida['resultado']['resumen']}")
    print(f"tablas: {len(salida['tablas'])} · filas: {salida['filas_total']} · contradicciones: "
          f"{len(salida['contradicciones'])} · pendientes: {len(salida['pendientes'])} · segundos: {salida['segundos']}")
    sys.exit(0 if salida["resultado"]["estado"] in ("OK", "AVISO") else 1)
