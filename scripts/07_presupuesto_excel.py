"""Presupuesto de gasto de 2026 de la Central Nuclear Meridiana en Excel, con fórmulas vivas y una hoja por escenario.

Especificación: reglas de negocio 1.7, R10; docs/metodo/04_planteamientos.md (pregunta 6, aprobado el
02/12/2026, que es también el permiso para este script); decisión de la persona responsable del 02/12/2026: una hoja de
entradas, una hoja por escenario con las mismas fórmulas y, en cada fila, cómo se calcula en palabras. Rehecho el
03/12/2026 para que se entienda al abrirlo: una hoja «Cómo leer», una pregunta por hoja, el concepto
en la primera columna y el código aparte, las clases agrupadas en los cuatro componentes del coste por MWh con su
subtotal, el coste por MWh y una hoja con los tres escenarios juntos. Las cifras no cambian. El libro se recalcula con
LibreOffice y se cuadra con informes/indicadores.json.

Entradas, de solo lectura:
- de data/processed/: hechos_operacion, hechos_extracto, dim_activo, dim_clase_coste y hechos_presupuesto_gasto. Antes
  de leerlas se comprueba que su huella es la de informes/transformacion-datos.json;
- informes/indicadores.json, que deja scripts/06_indicadores.py: tiene que existir y no estar PARADO ni en ERROR. Su
  fecha_datos da el año; si su pregunta 6 va sin calcular (un cierre que no es el de diciembre), el script para con
  ese motivo. De él solo se leen la fecha y las cifras con que se cuadra el libro;
- data/parametros/tarifas.csv: la tarifa de Enresa, la ecotasa y el combustible vigentes el 1 de enero del año que se
  presupuesta (versión 1.1).
La cuota de la revisión es una fórmula sobre su coste y sus meses; el impuesto del 7 % lleva un tipo por mes; el
impuesto sobre el combustible gastado sale de los kilos de una recarga, con el peso de cada elemento sin redondear
(versión 1.1; variables del caso 1.7, apartado 2.3).

Salidas: informes/presupuesto_2026.xlsx, recalculado por LibreOffice (lleva fórmulas y sus valores), e
informes/presupuesto_2026.json, con el cuadre. El libro solo se deja si pasa todas las validaciones; si no, se quita el
de una ejecución anterior para que nadie use uno que no cuadra.
Sale con 0 si termina en OK, con 1 si para por una de sus reglas (PARADO) y con 2 si falla o no cuadra (ERROR).
Uso:
    python -W error scripts/07_presupuesto_excel.py
    (con --caso RUTA trabaja sobre otra carpeta con la misma estructura, como hace su prueba)
"""

import argparse
import hashlib
import json
import math
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import traceback
from datetime import date, datetime
from pathlib import Path

import openpyxl
import pandas as pd
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.workbook.defined_name import DefinedName

# Las piezas comunes viven en assets/ del caso; se usan desde ahí, sin copiarlas (solo `numero`, para los textos)
ASSETS = Path(__file__).resolve().parents[1] / "assets"
sys.path.insert(0, str(ASSETS))
import graficos as g  # noqa: E402

# =====================================================================================================================
# 1. Configuración
# =====================================================================================================================

# 1.1 Fechas y años: la fecha de cierre es la de indicadores.json y el año que se presupuesta, el siguiente (reglas de negocio §5
# y R10). Los fija fijar_fecha() al leer las entradas
SCRIPT = "scripts/07_presupuesto_excel.py"
FECHA_DATOS = None
ANIO = None
ANIO_PRESUPUESTO = None

# 1.2 Las entradas de R10 (y de R3 para la actividad presupuestada que da el precio de la energía de la plantilla)
POTENCIA_MW = 1000
FACTOR_PRESUPUESTADO = 0.90
# Las tarifas por MWh se leen de data/parametros/tarifas.csv, las vigentes el 1 de enero del año que se presupuesta
TARIFAS = {}
# El tipo del impuesto del 7 % de cada mes del año que se presupuesta, el que fijaba la ley a la fecha de cierre
# (Ley 15/2012, art. 8); y el tipo con el que se hizo la plantilla que llega, del que sale su precio de la energía
TIPOS_IMPUESTO_7 = {2026: [0.07] * 12}
TIPO_IMPUESTO_PLANTILLA = 0.07
SUBIDA_OM = 1.02
# La tasa del CSN del año que se presupuesta (CN-06, apartado 2.3): un presupuesto de otro año necesita la suya
TASA_CSN = {2026: 5299683.90}
# El impuesto sobre el combustible gastado (CN-06 1.7, apartado 2.3): 60 elementos por recarga, cada uno con 211,5 t de
# uranio entre 475 elementos, a 2.190 €/kg (Ley 15/2012, art. 17 bis), repartido en los 18 meses del ciclo
ELEMENTOS_RECARGA, TONELADAS_URANIO, ELEMENTOS_REFERENCIA = 60, 211.5, 475
IMPUESTO_EUR_KG, MESES_CICLO = 2190, 18
CLASES_OM = ("CL07", "CL08", "CL09")
ESCENARIOS = {"base": {"hoja": "4 · Base", "cierre": date(2029, 12, 31), "impuesto_7": 1,
                       "nota": "Base: la central cierra el 31/12/2029 y paga el impuesto del 7 %."},
              "prorroga": {"hoja": "5 · Prórroga", "cierre": date(2034, 12, 31), "impuesto_7": 1,
                           "nota": "Prórroga: la central cierra el 31/12/2034 y paga el impuesto del 7 %."},
              "prorroga_sin_ivpee": {"hoja": "6 · Prórroga sin impuesto", "cierre": date(2034, 12, 31), "impuesto_7": 0,
                                     "nota": "Prórroga sin impuesto: cierra el 31/12/2034 y no paga el impuesto del 7 %."}}

# 1.3 LibreOffice recalcula el libro sin abrir ninguna ventana, con un perfil propio dentro de la carpeta temporal
SOFFICE = next((p for p in [Path(os.environ[v]) / "LibreOffice" / "program" / "soffice.exe"
                            for v in ("ProgramFiles", "ProgramFiles(x86)") if v in os.environ] if p.exists()),
               Path(shutil.which("soffice") or "soffice"))
SEGUNDOS_LIBREOFFICE = 300

# 1.4 La disposición del libro (03/12/2026: tiene que entenderse al abrirlo). Una pregunta por hoja,
# el concepto en la primera columna y el código aparte en la E. Las columnas de los meses son las mismas en todas las
# hojas, para que una fórmula copiada de un mes al siguiente solo cambie de columna
HOJA_HIP, HOJA_DATOS, HOJA_PROD = "1 · Hipótesis", "2 · Datos de partida", "3 · Producción 2026"
HOJA_ESC, HOJA_PLANT = "7 · Escenarios", "8 · Plantilla que llega"
HIP, DATOS, PROD, PLANT = (f"'{h}'!" for h in (HOJA_HIP, HOJA_DATOS, HOJA_PROD, HOJA_PLANT))
COLUMNAS_MES = "FGHIJKLMNOPQ"
COLUMNA_TOTAL = "R"
FILA_MES, FILA_HORAS, FILA_MWH, FILA_PRECIO, FILA_VALOR = 6, 7, 8, 9, 10      # en la hoja de producción
FILA_REAL = {"CL07": 6, "CL08": 7, "CL09": 8}                                   # en la hoja de datos de partida
FILA_CABECERA_ESCENARIO = 6
CENTIMO = 0.005
# Los cuatro componentes del coste por MWh (reglas, apartado 6), cada uno con sus clases
GRUPOS = [("Combustible", ["CL04"]), ("Tributos", ["CL01", "CL02", "CL03", "CL05", "CL06"]),
          ("Operación y mantenimiento", ["CL07", "CL08", "CL09", "CL11"]),
          ("Amortización", ["CL12", "CL13", "CL14"])]
CENTROS = {"OPER": "Operación", "MANT": "Mantenimiento", "ESTR": "Estructura y servicios"}
TITULO_COMPARACION = "¿En qué cambia frente a la plantilla que llega?"
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]

TABLAS = ["hechos_operacion", "hechos_extracto", "dim_activo", "dim_clase_coste", "hechos_presupuesto_gasto"]
NOMBRE = "presupuesto_2026"
# Patrón de una comprobación con su resultado escrito a mano: una clave entre comillas seguida de un booleano
ESCRITA_A_MANO = r'"[^"\n]+"\s*:\s*(?:True|False)\b|\[\s*"[^"\n]+"\s*\]\s*=\s*(?:True|False)\b'
NEGRITA = Font(bold=True)
TITULO = Font(bold=True, size=14)
PREGUNTA = Font(italic=True, size=11, color="1F4E78")
GRIS_LETRA = Font(color="808080")
FONDO_ENTRADA = PatternFill("solid", fgColor="FFF2CC")
FONDO_CABECERA = PatternFill("solid", fgColor="E7E6E6")
FONDO_COMPROBACION = PatternFill("solid", fgColor="DDEBF7")
LINEA = Border(top=Side(style="thin"))
EUROS = "#,##0;-#,##0"
EUROS_MWH = "#,##0.00"


# =====================================================================================================================
# 2. Utilidades
# =====================================================================================================================

class Parada(Exception):
    """El script para a propósito por una de sus reglas: falta algo o algo choca con las reglas."""


def huella(ruta):
    """Huella SHA-256 de un fichero."""
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def leer_json(ruta):
    """Lee un JSON si existe; si no, None."""
    ruta = Path(ruta)
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None


def a_fecha(valor):
    """Una fecha (date, Timestamp o texto ISO) como date."""
    return date.fromisoformat(str(valor)[:10])


def eur(x, decimales=2):
    """Euros a la española, para los textos del libro."""
    return g.numero(x, decimales, " €")


def limpio(x):
    """Pasa a tipos de JSON: NaN e infinito a null, fechas a texto."""
    if isinstance(x, dict):
        return {str(k): limpio(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [limpio(v) for v in x]
    if isinstance(x, float):
        return x if math.isfinite(x) else None
    if isinstance(x, (date, datetime)):
        return x.isoformat()
    return x


# =====================================================================================================================
# 3. Lectura y preparación de los inductores
# =====================================================================================================================

def fijar_fecha(indicadores, caso):
    """El año de cierre y el que se presupuesta, de indicadores.json; con ellos, las tarifas y el tipo del impuesto.

    Para si la pregunta 6 va sin calcular: el presupuesto del año siguiente solo se prepara al cerrar diciembre."""
    global FECHA_DATOS, ANIO, ANIO_PRESUPUESTO, TARIFAS
    p6 = next((p for p in indicadores.get("preguntas", []) if p.get("id") == "P6"), {})
    if p6.get("sin_calcular"):
        raise Parada(p6["sin_calcular"])
    FECHA_DATOS = date.fromisoformat(indicadores["fecha_datos"])
    ANIO, ANIO_PRESUPUESTO = FECHA_DATOS.year, FECHA_DATOS.year + 1
    for nombre, tabla in (("la tasa del CSN", TASA_CSN), ("el tipo del impuesto del 7 % de cada mes", TIPOS_IMPUESTO_7)):
        if ANIO_PRESUPUESTO not in tabla:
            raise Parada(f"el presupuesto de {ANIO_PRESUPUESTO} necesita {nombre} de ese año, y el script no la tiene")
    tarifas = pd.read_csv(Path(caso) / "data" / "parametros" / "tarifas.csv", dtype={"clase_coste": str, "desde": str})
    tarifas = tarifas[tarifas["desde"] <= date(ANIO_PRESUPUESTO, 1, 1).isoformat()].sort_values("desde")
    TARIFAS = {c: float(g["eur_mwh"].iloc[-1]) for c, g in tarifas.groupby("clase_coste")}
    if set(TARIFAS) != {"CL01", "CL02", "CL04"}:
        raise Parada(f"data/parametros/tarifas.csv no trae las tres tarifas de {ANIO_PRESUPUESTO}: {sorted(TARIFAS)}")


def leer_entradas(caso):
    """Las tablas de data/processed/ con su huella comprobada contra la transformación, e indicadores.json."""
    informes = caso / "informes"
    trans = leer_json(informes / "transformacion-datos.json")
    if trans is None or trans.get("resultado", {}).get("estado") in ("PARADO", "ERROR"):
        raise Parada("falta informes/transformacion-datos.json o está PARADO o en ERROR")
    indicadores = leer_json(informes / "indicadores.json")
    if indicadores is None or indicadores.get("resultado", {}).get("estado") not in ("OK", "AVISO"):
        raise Parada("falta informes/indicadores.json o no está en OK ni en AVISO")
    fijar_fecha(indicadores, caso)
    suyas = {s["tabla"]: s["sha256"] for s in trans.get("salidas", [])}
    tablas, entradas = {}, []
    for t in TABLAS:
        ruta = caso / "data" / "processed" / f"{t}.parquet"
        if not ruta.exists():
            raise Parada(f"falta data/processed/{t}.parquet")
        if suyas.get(t) != huella(ruta):
            raise Parada(f"la huella de data/processed/{t}.parquet no es la de transformacion-datos.json")
        tablas[t] = pd.read_parquet(ruta)
        entradas.append({"ruta": f"data/processed/{t}.parquet", "sha256": huella(ruta), "filas": len(tablas[t])})
    entradas.append({"ruta": "informes/indicadores.json", "sha256": huella(informes / "indicadores.json"),
                     "filas": len(indicadores["presupuesto_2026"]["filas"])})
    return tablas, indicadores, entradas


def preparar(tablas):
    """Los inductores que van a las hojas de hipótesis, datos de partida y producción, calculados desde las tablas (no desde indicadores.json)."""
    # 3.1 La operación de los 24 meses, que da el factor de carga real (R10)
    oper = tablas["hechos_operacion"].assign(mes=lambda x: [a_fecha(v) for v in x["mes"]]).sort_values("mes")
    if len(oper) != 24 or oper["mes"].duplicated().any():
        raise Parada("la operación no trae una fila por cada uno de los 24 meses")
    # 3.2 El real de 2025 de la operación y el mantenimiento, por clase y mes: solo los apuntes a un centro de coste
    ext = tablas["hechos_extracto"].assign(fecha=lambda x: [a_fecha(v) for v in x["fecha_contabilizacion"]])
    a_centro = ext[ext["centro_coste"].notna() & (ext["fecha"].map(lambda f: f.year) == ANIO)]
    real_om = {(c, m): float(a_centro.loc[(a_centro["clase_coste"] == c) & (a_centro["fecha"].map(lambda f: f.month) == m),
                                          "importe"].sum()) for c in CLASES_OM for m in range(1, 13)}
    # 3.3 Lo pendiente de amortizar de la instalación y las inversiones al 1 de enero de 2026 (R10)
    act = tablas["dim_activo"].copy()
    act["fecha_alta"] = [a_fecha(v) for v in act["fecha_alta"]]
    act["fecha_fin_amortizacion"] = [a_fecha(v) for v in act["fecha_fin_amortizacion"]]
    amortizado = ext[ext["clase_coste"] == "CL12"].groupby("activo")["importe"].sum()
    activos = []
    for _, a in act[act["clase"].isin(["instalacion", "inversion"])].sort_values("activo").iterrows():
        if a["fecha_alta"] > FECHA_DATOS:
            continue                       # una inversión que aún no ha entrado en servicio no se amortiza en 2026
        if pd.isna(a["pendiente_1_1_2024"]):
            if a["fecha_alta"] < date(ANIO - 1, 1, 1):
                raise Parada(f"el activo {a['activo']} no trae lo pendiente al 1 de enero de {ANIO - 1}")
            inicio = float(a["coste"])     # dado de alta después: tiene pendiente todo su coste
        else:
            inicio = float(a["pendiente_1_1_2024"])
        activos.append({"activo": a["activo"], "nombre": a["nombre"], "inicio": inicio,
                        "amortizado": float(amortizado.get(a["activo"], 0.0))})
    # 3.4 La revisión vigente en 2026: la última dada de alta hasta la fecha de referencia, con su primera cuota
    revisiones = act[(act["clase"] == "revision") & (act["fecha_alta"] <= FECHA_DATOS)].sort_values("fecha_alta")
    if revisiones.empty:
        raise Parada("no hay ninguna revisión dada de alta")
    revision = revisiones.iloc[-1]
    cuotas = ext[(ext["clase_coste"] == "CL13") & (ext["activo"] == revision["activo"])].sort_values("fecha")
    if cuotas.empty:
        raise Parada(f"la revisión {revision['activo']} no tiene cuota en el extracto")
    meses_revision = ((revision["fecha_fin_amortizacion"].year - revision["fecha_alta"].year) * 12
                      + revision["fecha_fin_amortizacion"].month - revision["fecha_alta"].month)
    # 3.5 La plantilla que llega, por escenario, clase, centro y mes; y el nombre de cada clase
    pres = tablas["hechos_presupuesto_gasto"].assign(mes=lambda x: [a_fecha(v) for v in x["fecha_mes"]])
    plantilla = pres[pres["mes"].map(lambda f: f.year) == ANIO_PRESUPUESTO]
    if set(plantilla["escenario"]) != set(ESCENARIOS):
        raise Parada(f"los escenarios de la plantilla {sorted(set(plantilla['escenario']))} no son los de R10")
    nombres = dict(zip(tablas["dim_clase_coste"]["clase_coste"], tablas["dim_clase_coste"]["nombre"]))
    return {"oper": oper, "real_om": real_om, "activos": activos, "revision": revision["activo"],
            "cuota_revision": float(cuotas["importe"].iloc[0]), "fin_revision": revision["fecha_fin_amortizacion"],
            "coste_revision": float(revision["coste"]), "meses_revision": meses_revision,
            "plantilla": plantilla, "nombres": nombres,
            "centro_de": dict(zip(plantilla["clase_coste"], plantilla["centro_coste"]))}


# =====================================================================================================================
# 4. Las fórmulas y sus textos
# =====================================================================================================================

def formula_de(clase, col):
    """La fórmula de una clase en la columna de un mes. Es la misma en las tres hojas: el escenario entra solo por la
    clave de la celda B2 de cada hoja."""
    escenario = "MATCH($B$2,Esc_clave,0)"
    formulas = {
        "CL01": f"=Tarifa_Enresa*{PROD}{col}${FILA_MWH}",
        "CL02": f"=Tarifa_Ecotasa*{PROD}{col}${FILA_MWH}",
        "CL03": f"=INDEX(Tipo_impuesto_7_mes,MONTH({PROD}{col}${FILA_MES}))*{PROD}{col}${FILA_VALOR}"
                f"*INDEX(Esc_impuesto,{escenario})",
        "CL04": f"=Tarifa_Combustible*{PROD}{col}${FILA_MWH}",
        "CL05": "=Impuesto_combustible_mes",
        "CL06": "=Tasa_CSN_anual/12",
        "CL07": f"={DATOS}{col}${FILA_REAL['CL07']}*Subida_OM",
        "CL08": f"={DATOS}{col}${FILA_REAL['CL08']}*Subida_OM",
        "CL09": f"={DATOS}{col}${FILA_REAL['CL09']}*Subida_OM",
        "CL11": "=0",
        "CL12": f"=Pendiente_1_1_2026/(YEAR(INDEX(Esc_cierre,{escenario}))-Anio_presupuesto+1)/12",
        "CL13": f"=IF({PROD}{col}${FILA_MES}<=Fin_revision,Cuota_revision,0)",
        "CL14": "=0"}
    if clase not in formulas:
        raise Parada(f"la clase {clase} de la plantilla no tiene regla en R10")
    return formulas[clase]


def textos_de(clase):
    """Cómo se calcula cada clase en palabras (R10) y cómo se mueve su importe (reglas, apartado 4)."""
    textos = {
        "CL01": (f"{g.numero(TARIFAS['CL01'], 4)} € por cada MWh producido", "variable: sigue a los MWh"),
        "CL02": (f"{g.numero(TARIFAS['CL02'], 2)} € por cada MWh producido", "variable: sigue a los MWh"),
        "CL03": ("el tipo de cada mes por el valor de la energía del mes; cero en el escenario sin el impuesto",
                 "variable: sigue al valor de la energía"),
        "CL04": (f"{g.numero(TARIFAS['CL04'], 1)} € por cada MWh producido", "variable: sigue a los MWh"),
        "CL05": (f"los kilos de la recarga de {ANIO} a 2.190 €/kg, repartidos en los 18 meses del ciclo",
                 "escalonado: cambia con cada recarga"),
        "CL06": (f"tasa de {ANIO_PRESUPUESTO}, {eur(TASA_CSN[ANIO_PRESUPUESTO], 0)}, entre doce", "fijo"),
        "CL07": ("el real del mismo mes de 2025, un 2 % más", "fijo"),
        "CL08": ("el real del mismo mes de 2025, un 2 % más", "fijo"),
        "CL09": ("el real del mismo mes de 2025, un 2 % más", "fijo"),
        "CL11": ("cero: 2026 no tiene recarga", "escalonado: solo en los meses de recarga"),
        "CL12": ("lo pendiente al 1/1/2026 ÷ años hasta el cierre del escenario ÷ 12", "fijo"),
        "CL13": ("la cuota de la revisión de 2025 (su coste entre sus meses), que dura hasta abril de 2027", "fijo"),
        "CL14": ("cero: 2026 no tiene recarga", "escalonado: solo en los meses de recarga")}
    return textos[clase]


# =====================================================================================================================
# 5. El libro
# =====================================================================================================================

def nombre_definido(libro, nombre, hoja, celda):
    """Un nombre definido que apunta a una celda o un rango de una hoja."""
    libro.defined_names[nombre] = DefinedName(nombre, attr_text=f"'{hoja}'!{celda}")


def cabecera(ws, titulo, pregunta, nota=None):
    """Título, la pregunta que contesta la hoja y, si hace falta, una nota."""
    ws["A1"], ws["A1"].font = titulo, TITULO
    ws["A3"], ws["A3"].font = pregunta, PREGUNTA
    if nota:
        ws["A4"] = nota


def fila_de_titulos(ws, fila, textos, derecha_desde=5):
    """Una fila de títulos de columna, en gris; las columnas de cifras, alineadas a la derecha."""
    for k, texto in enumerate(textos):
        c = ws.cell(fila, 1 + k, texto)
        c.font, c.fill = NEGRITA, FONDO_CABECERA
        c.alignment = Alignment(horizontal="right" if k >= derecha_desde else "left")


def meses_en_cabecera(ws, fila, anio, primeras):
    """La fila de títulos con las cinco primeras columnas, los doce meses y el total del año."""
    fila_de_titulos(ws, fila, primeras + [f"{m} {anio}" for m in MESES] + [f"Total {anio}"])


def anchos(ws, a=44, b=74, c=38, d=22, e=9, meses=13):
    """Anchos de columna, paneles fijos e impresión en horizontal a lo ancho de una página."""
    for col, ancho in zip("ABCDE", (a, b, c, d, e)):
        ws.column_dimensions[col].width = ancho
    for col in COLUMNAS_MES + COLUMNA_TOTAL:
        ws.column_dimensions[col].width = meses


def hoja_como_leer(libro):
    """La primera hoja: qué es este presupuesto, en qué orden se lee y qué significan los colores."""
    ws = libro.active
    ws.title = "Cómo leer"
    cabecera(ws, f"Presupuesto de gasto de {ANIO_PRESUPUESTO} · Central Nuclear Meridiana (caso de práctica)",
             "Cómo se lee este libro")
    lineas = [
        ("Qué es", True),
        ("Un presupuesto de gasto: cuánto costará producir la energía cada mes de 2026.", False),
        ("La central no vende la energía: la explota una agrupación de sus eléctricas propietarias, que se la reparte.", False),
        ("Por eso aquí no hay ventas, margen, resultado ni caja. Las vende cada socio, en sus cuentas.", False),
        ("La cifra que lo resume es el coste por MWh: el gasto del mes entre la energía producida.", False),
        ("", False),
        ("En qué orden se lee", True),
        ("1 · Hipótesis: lo que se supone (tarifas, subida, escenarios). En amarillo; cambia una y todo se recalcula.", False),
        ("2 · Datos de partida: los datos reales de 2024 y 2025 de los que sale el presupuesto.", False),
        ("3 · Producción 2026: cuánta energía se producirá cada mes y cuánto vale.", False),
        ("4, 5 y 6: el gasto de cada mes en cada escenario, agrupado en combustible, tributos, operación y "
         "mantenimiento y amortización. Abajo, la comparación con la plantilla que llega.", False),
        ("7 · Escenarios: el año entero de los tres escenarios, uno al lado del otro.", False),
        ("8 · Plantilla que llega: el presupuesto de 2026 que trae la empresa, tal cual, para comparar.", False),
        ("", False),
        ("Los tres escenarios", True),
        ("Base: cierre en 2029 con el impuesto del 7 %. Prórroga: cierre en 2034. Prórroga sin impuesto: cierre en "
         "2034 y sin el impuesto del 7 %.", False),
        ("Cambian las entradas, nunca las fórmulas: las tres hojas llevan las mismas.", False),
        ("", False),
        ("Las reglas", True),
        ("Lo que sube con la producción (Enresa, ecotasa, impuesto del 7 % y combustible), por su tarifa y los MWh.", False),
        ("La operación y el mantenimiento, sobre el real de 2025 con un 2 % más: el mantenimiento ordinario se pasó de "
         "su presupuesto todos los meses de 2025.", False),
        ("La amortización reparte lo que queda por amortizar hasta el cierre de cada escenario.", False),
        ("Cada gasto va al mes en que ocurre: en 2026 no hay recarga, así que no hay gasto de parada.", False),
        ("", False),
        ("Colores", True),
        ("Amarillo: una hipótesis o un dato de partida. Blanco: un cálculo. La columna gris E es el código de cada "
         "línea, para buscarla en los datos.", False),
    ]
    for k, (texto, negrita) in enumerate(lineas):
        c = ws.cell(6 + k, 1, texto)
        if negrita:
            c.font = NEGRITA
    ws.column_dimensions["A"].width = 130


def hoja_hipotesis(libro, d):
    """Todas las hipótesis, cada una con su nombre en las fórmulas, los escenarios y lo que se calcula de ellas."""
    ws = libro.create_sheet(HOJA_HIP)
    cabecera(ws, "1 · Hipótesis", "¿Qué suponemos? Todo lo que se puede cambiar está en amarillo.",
             "La última columna es cómo aparece cada dato dentro de las fórmulas de las otras hojas.")
    fila_de_titulos(ws, 6, ["Concepto", "Valor", "Unidad", "De dónde sale", "Nombre en las fórmulas"])
    parametros = [
        ("Potencia_MW", "Potencia bruta del reactor", POTENCIA_MW, "MW", "reglas, R10"),
        ("Factor_presupuestado", "Factor de carga con el que se hizo la plantilla que llega", FACTOR_PRESUPUESTADO,
         "tanto por uno", "reglas, R3"),
        ("Tarifa_Enresa", "Prestación a Enresa por MWh", TARIFAS["CL01"], "€/MWh", "data/parametros/tarifas.csv"),
        ("Tarifa_Ecotasa", "Ecotasa por MWh", TARIFAS["CL02"], "€/MWh", "data/parametros/tarifas.csv"),
        ("Tarifa_Combustible", "Combustible consumido por MWh", TARIFAS["CL04"], "€/MWh",
         "data/parametros/tarifas.csv"),
        ("Tipo_impuesto_plantilla", "Tipo del impuesto del 7 % con el que se hizo la plantilla que llega",
         TIPO_IMPUESTO_PLANTILLA, "tanto por uno", "la plantilla; de él sale su precio de la energía"),
        ("Subida_OM", "Subida de la operación y el mantenimiento sobre el real de 2025", SUBIDA_OM, "factor",
         "reglas, R10"),
        ("Tasa_CSN_anual", f"Tasa del Consejo de Seguridad Nuclear de {ANIO_PRESUPUESTO}", TASA_CSN[ANIO_PRESUPUESTO],
         "€", "CN-06, apartado 2.3"),
        ("Elementos_recarga", "Elementos de combustible que se sacan en cada recarga", ELEMENTOS_RECARGA, "elementos",
         "variables del caso, apartado 2.3"),
        ("Toneladas_uranio", "Uranio del parque de referencia", TONELADAS_URANIO, "t", "Foro Nuclear"),
        ("Elementos_referencia", "Elementos del parque de referencia", ELEMENTOS_REFERENCIA, "elementos",
         "Foro Nuclear: el peso de cada elemento es el uranio entre los elementos"),
        ("Impuesto_eur_kg", "Impuesto por kilo de combustible gastado", IMPUESTO_EUR_KG, "€/kg",
         "Ley 15/2012, art. 17 bis"),
        ("Meses_ciclo", "Meses del ciclo entre dos recargas", MESES_CICLO, "meses", "reglas, R9"),
        ("Impuesto_combustible_mes", "Impuesto sobre el combustible gastado, cada mes del ciclo",
         "=ROUND(Elementos_recarga*Toneladas_uranio*1000/Elementos_referencia*Impuesto_eur_kg/Meses_ciclo,2)",
         "€ al mes", "los kilos de una recarga por el impuesto, entre los meses del ciclo, al céntimo"),
        ("Coste_revision", f"Coste de la revisión de la recarga de {ANIO}", d["coste_revision"], "€",
         f"coste de {d['revision']} en los activos"),
        ("Meses_revision", "Meses en que se amortiza esa revisión", d["meses_revision"], "meses",
         f"de su alta al fin de su amortización (R9: 18 meses)"),
        ("Cuota_revision", f"Amortización de la revisión de la recarga de {ANIO}, cada mes",
         "=ROUND(Coste_revision/Meses_revision,2)", "€ al mes", "su coste entre sus meses, al céntimo"),
        ("Fin_revision", "Último mes en que se amortiza esa revisión", d["fin_revision"], "fecha",
         f"fin de amortización de {d['revision']}"),
        ("Anio_presupuesto", "Año que se presupuesta", ANIO_PRESUPUESTO, "año", "reglas, R10")]
    fila = 7
    for nombre, concepto, valor, unidad, origen in parametros:
        ws.cell(fila, 1, concepto)
        celda = ws.cell(fila, 2, valor)
        # Una entrada va en amarillo; una cifra que se calcula con otras, como la cuota de la revisión, no
        if not (isinstance(valor, str) and valor.startswith("=")):
            celda.fill = FONDO_ENTRADA
        celda.number_format = ("dd/mm/yyyy" if isinstance(valor, date)
                               else ("0" if unidad in ("año", "meses", "elementos") else "#,##0.00####"))
        ws.cell(fila, 3, unidad), ws.cell(fila, 4, origen)
        ws.cell(fila, 5, nombre).font = GRIS_LETRA
        nombre_definido(libro, nombre, HOJA_HIP, f"$B${fila}")
        fila += 1
    # 5.0 El tipo del impuesto del 7 % de cada mes: una fila por mes, para que un cambio de la ley a mitad de año se
    # escriba en su mes (versión 1.1)
    primera_tipo = fila
    for i, tipo in enumerate(TIPOS_IMPUESTO_7[ANIO_PRESUPUESTO]):
        ws.cell(fila, 1, f"Tipo del impuesto del 7 % en {MESES[i]} de {ANIO_PRESUPUESTO}")
        celda = ws.cell(fila, 2, tipo)
        celda.fill, celda.number_format = FONDO_ENTRADA, "#,##0.00####"
        ws.cell(fila, 3, "tanto por uno"), ws.cell(fila, 4, f"Ley 15/2012, art. 8: el tipo que fijaba a {FECHA_DATOS:%d/%m/%Y}")
        if i == 0:
            ws.cell(fila, 5, "Tipo_impuesto_7_mes").font = GRIS_LETRA
        fila += 1
    nombre_definido(libro, "Tipo_impuesto_7_mes", HOJA_HIP, f"$B${primera_tipo}:$B${fila - 1}")
    # 5.1 Los escenarios: lo único que cambia entre ellos (R10)
    fila += 1
    fila_de_titulos(ws, fila, ["Escenario"] + [e["hoja"][4:] for e in ESCENARIOS.values()] + ["Nombre en las fórmulas"])
    filas_esc = {"Esc_clave": ("Clave que usan las fórmulas (no se toca)", "clave"),
                 "Esc_cierre": ("Fecha de cierre de la central", "cierre"),
                 "Esc_impuesto": ("Impuesto del 7 % (1 sí, 0 no)", "impuesto_7")}
    for nombre, (concepto, campo) in filas_esc.items():
        fila += 1
        ws.cell(fila, 1, concepto)
        for i, (clave, e) in enumerate(ESCENARIOS.items()):
            celda = ws.cell(fila, 2 + i, clave if campo == "clave" else e[campo])
            if campo == "clave":
                celda.font = GRIS_LETRA
            else:
                celda.fill = FONDO_ENTRADA
            if campo == "cierre":
                celda.number_format = "dd/mm/yyyy"
        ws.cell(fila, 5, nombre).font = GRIS_LETRA
        nombre_definido(libro, nombre, HOJA_HIP, f"$B${fila}:$D${fila}")
    # 5.2 Lo que se calcula con los datos de partida
    fila += 2
    ws.cell(fila, 1, "Calculado con los datos de partida (no se toca)").font = NEGRITA
    return fila + 1


def hoja_datos(libro, d, fila_calculadas):
    """Los datos reales de 2024 y 2025 que usa el presupuesto: el real de 2025, los activos y la operación."""
    ws = libro.create_sheet(HOJA_DATOS)
    cabecera(ws, "2 · Datos de partida", "¿De qué datos reales de 2024 y 2025 sale el presupuesto?",
             "Son datos: no se cambian. La hoja 1 calcula con ellos el factor de carga y lo que queda por amortizar.")
    # 5.3 El real de 2025 de la operación y el mantenimiento, por mes: solo los apuntes a un centro de coste
    meses_en_cabecera(ws, 5, ANIO, ["Real de 2025, por mes", "", "", "Centro", "Código"])
    for c in ("CL07", "CL08", "CL09"):
        r = FILA_REAL[c]
        ws.cell(r, 1, d["nombres"].get(c, c)), ws.cell(r, 4, CENTROS.get(d["centro_de"].get(c), ""))
        ws.cell(r, 5, c).font = GRIS_LETRA
        for i, col in enumerate(COLUMNAS_MES):
            celda = ws[f"{col}{r}"]
            celda.value, celda.fill, celda.number_format = d["real_om"][(c, i + 1)], FONDO_ENTRADA, EUROS
        ws[f"{COLUMNA_TOTAL}{r}"] = f"=SUM(F{r}:Q{r})"
        ws[f"{COLUMNA_TOTAL}{r}"].number_format = EUROS
    # 5.4 Los activos: lo pendiente al 1 de enero de 2026 es lo pendiente antes menos lo amortizado en 2024 y 2025
    fila = 11
    fila_de_titulos(ws, fila, ["Activo que se amortiza", "Pendiente al 1/1/2024 o coste",
                               "Amortizado en 2024 y 2025", "Pendiente al 1/1/2026", "Código"])
    primera_activo = fila + 1
    for a in d["activos"]:
        fila += 1
        ws.cell(fila, 1, a["nombre"])
        for col, v in ((2, a["inicio"]), (3, a["amortizado"])):
            celda = ws.cell(fila, col, v)
            celda.fill, celda.number_format = FONDO_ENTRADA, EUROS
        ws.cell(fila, 4, f"=B{fila}-C{fila}").number_format = EUROS
        ws.cell(fila, 5, a["activo"]).font = GRIS_LETRA
    ultima_activo = fila
    # 5.5 La operación de 2024 y 2025, de la que sale el factor de carga real
    fila += 2
    fila_de_titulos(ws, fila, ["Mes de la operación", "Horas sin parada", "MWh brutos", "Días de parada"])
    primera_op = fila + 1
    for _, x in d["oper"].iterrows():
        fila += 1
        ws.cell(fila, 1, x["mes"]).number_format = "mmm-yyyy"
        for col, v in ((2, float(x["horas_disponibles"])), (3, float(x["mwh_brutos"])), (4, int(x["dias_parada"]))):
            celda = ws.cell(fila, col, v)
            celda.fill, celda.number_format = FONDO_ENTRADA, "#,##0"
    ultima_op = fila
    anchos(ws, a=52, b=30, c=26, d=24, e=10)
    ws.freeze_panes = "B6"
    # 5.6 Las dos cifras que salen de estos datos van a la hoja de hipótesis, con su nombre
    wh = libro[HOJA_HIP]
    calculadas = [
        ("Factor_carga", "Factor de carga real de 2024 y 2025", f"=SUM({DATOS}C{primera_op}:C{ultima_op})/"
         f"(Potencia_MW*SUM({DATOS}B{primera_op}:B{ultima_op}))", "tanto por uno", "0.000000",
         "MWh brutos de los 24 meses entre la potencia por las horas sin parada (R10)"),
        ("Pendiente_1_1_2026", "Lo que queda por amortizar al 1/1/2026", f"=SUM({DATOS}D{primera_activo}:D{ultima_activo})",
         "€", EUROS, "la instalación y las inversiones en servicio, de la hoja 2")]
    for k, (nombre, concepto, formula, unidad, formato, origen) in enumerate(calculadas):
        r = fila_calculadas + k
        wh.cell(r, 1, concepto)
        wh.cell(r, 2, formula).number_format = formato
        wh.cell(r, 3, unidad), wh.cell(r, 4, origen)
        wh.cell(r, 5, nombre).font = GRIS_LETRA
        nombre_definido(libro, nombre, HOJA_HIP, f"$B${r}")
    for col, ancho in zip("ABCDE", (62, 18, 14, 66, 26)):
        wh.column_dimensions[col].width = ancho


def hoja_produccion(libro):
    """La energía de cada mes de 2026: horas, MWh, precio de la plantilla y valor de la energía."""
    ws = libro.create_sheet(HOJA_PROD)
    cabecera(ws, "3 · Producción 2026", "¿Cuánta energía producirá la central cada mes de 2026 y cuánto vale?",
             "2026 no tiene recarga: la central funciona todas las horas del mes, al factor de carga real de 2024 y "
             "2025.")
    meses_en_cabecera(ws, 5, ANIO_PRESUPUESTO, ["Concepto", "Cómo se calcula", "", "", ""])
    filas = [(FILA_MES, "Mes", "primer día del mes"),
             (FILA_HORAS, "Horas del mes", "días del mes × 24"),
             (FILA_MWH, "MWh del mes", "1.000 MW × horas × factor de carga real"),
             (FILA_PRECIO, "Precio de la energía (€/MWh)", "el de la plantilla que llega: no hay otra previsión"),
             (FILA_VALOR, "Valor de la energía", "MWh × precio: es la base del impuesto del 7 %; la central no lo cobra")]
    for r, concepto, como in filas:
        ws.cell(r, 1, concepto), ws.cell(r, 2, como)
    for i, col in enumerate(COLUMNAS_MES):
        ws[f"{col}{FILA_MES}"] = date(ANIO_PRESUPUESTO, i + 1, 1)
        ws[f"{col}{FILA_MES}"].number_format = "mmm-yyyy"
        ws[f"{col}{FILA_HORAS}"] = f"=DAY(EOMONTH({col}${FILA_MES},0))*24"
        ws[f"{col}{FILA_MWH}"] = f"=Potencia_MW*{col}${FILA_HORAS}*Factor_carga"
        ws[f"{col}{FILA_PRECIO}"] = (f'=SUMIFS({PLANT}{col}:{col},{PLANT}$A:$A,"base",{PLANT}$B:$B,"CL03")'
                                     f"/Tipo_impuesto_plantilla/(Potencia_MW*{col}${FILA_HORAS}*Factor_presupuestado)")
        ws[f"{col}{FILA_VALOR}"] = f"={col}{FILA_MWH}*{col}{FILA_PRECIO}"
        for r, formato in ((FILA_HORAS, "#,##0"), (FILA_MWH, "#,##0"), (FILA_PRECIO, EUROS_MWH), (FILA_VALOR, EUROS)):
            ws[f"{col}{r}"].number_format = formato
    for r, formula, formato in ((FILA_HORAS, f"=SUM(F{FILA_HORAS}:Q{FILA_HORAS})", "#,##0"),
                                (FILA_MWH, f"=SUM(F{FILA_MWH}:Q{FILA_MWH})", "#,##0"),
                                (FILA_PRECIO, f"=R{FILA_VALOR}/R{FILA_MWH}", EUROS_MWH),
                                (FILA_VALOR, f"=SUM(F{FILA_VALOR}:Q{FILA_VALOR})", EUROS)):
        ws[f"{COLUMNA_TOTAL}{r}"], ws[f"{COLUMNA_TOTAL}{r}"].number_format = formula, formato
    anchos(ws, a=32, b=70, c=2, d=2, e=2)
    ws.freeze_panes = "F6"


def hoja_plantilla(libro, d):
    """La plantilla de 2026 que llega, tal cual, por escenario, clase, centro y mes."""
    ws = libro.create_sheet(HOJA_PLANT)
    cabecera(ws, "8 · Plantilla que llega", f"¿Qué presupuesto de {ANIO_PRESUPUESTO} trae la empresa?",
             "Es la referencia con la que se compara el del caso; no se cambia. De ella sale el precio de la energía.")
    meses_en_cabecera(ws, 5, ANIO_PRESUPUESTO, ["Escenario", "Clase", "Centro", "Concepto", ""])
    p = d["plantilla"]
    fila = 5
    for (esc, clase, centro), grupo in p.groupby(["escenario", "clase_coste", "centro_coste"], sort=False):
        fila += 1
        ws.cell(fila, 1, esc), ws.cell(fila, 2, clase), ws.cell(fila, 3, centro)
        ws.cell(fila, 4, d["nombres"].get(clase, clase))
        por_mes = dict(zip(grupo["mes"].map(lambda f: f.month), grupo["importe"]))
        for i, col in enumerate(COLUMNAS_MES):
            ws[f"{col}{fila}"] = float(por_mes.get(i + 1, 0.0))
            ws[f"{col}{fila}"].number_format = EUROS
        ws[f"{COLUMNA_TOTAL}{fila}"] = f"=SUM(F{fila}:Q{fila})"
        ws[f"{COLUMNA_TOTAL}{fila}"].number_format = EUROS
    anchos(ws, a=20, b=8, c=8, d=46, e=2)
    ws.freeze_panes = "F6"


def clases_y_centros(d):
    """Las clases de la plantilla en el orden de los grupos, con su centro; una clase con dos centros, o sin grupo,
    para."""
    p = d["plantilla"]
    en_grupo = [c for _, clases in GRUPOS for c in clases]
    sobran = sorted(set(p["clase_coste"]) - set(en_grupo))
    if sobran:
        raise Parada(f"las clases {sobran} de la plantilla no tienen grupo")
    salida = []
    for clase in en_grupo:
        centros = sorted(set(p.loc[p["clase_coste"] == clase, "centro_coste"]))
        if not centros:
            continue
        if len(centros) != 1:
            raise Parada(f"la clase {clase} va a más de un centro en la plantilla")
        salida.append((clase, centros[0]))
    return salida


def disposicion(clases):
    """Las filas de una hoja de escenario: los grupos con sus clases y subtotales, el total, los MWh y el coste por MWh;
    después, la plantilla y la diferencia. La usan quien escribe la hoja y quien la cuadra."""
    tiene = {c for c, _ in clases}
    r = FILA_CABECERA_ESCENARIO + 1
    lay = {"caso": {}, "titulo": {}, "subtotal": {}, "plantilla": {}, "diferencia": {}}
    for grupo, suyas in GRUPOS:
        suyas = [c for c in suyas if c in tiene]
        if not suyas:
            continue
        lay["titulo"][grupo] = r
        for c in suyas:
            r += 1
            lay["caso"][c] = r
        r += 1
        lay["subtotal"][grupo] = r
        r += 2
    lay["total"], lay["mwh"], lay["coste"] = r, r + 1, r + 2
    r += 4
    lay["comparacion"] = r
    r += 1
    lay["titulo_plantilla"] = r
    for c, _ in clases:
        r += 1
        lay["plantilla"][c] = r
    lay["total_plantilla"] = r + 1
    r += 3
    lay["titulo_diferencia"] = r
    for c, _ in clases:
        r += 1
        lay["diferencia"][c] = r
    lay["total_diferencia"] = r + 1
    return lay


def fila_suma(hoja, fila, concepto, formula_mes, negrita=True, formato=EUROS, total=None):
    """Una fila de doce meses con su total: el total suma los meses salvo que se dé otra fórmula."""
    hoja.cell(fila, 1, concepto)
    for letra in COLUMNAS_MES:
        hoja[f"{letra}{fila}"] = formula_mes(letra)
        hoja[f"{letra}{fila}"].number_format = formato
    hoja[f"{COLUMNA_TOTAL}{fila}"] = total or f"=SUM(F{fila}:Q{fila})"
    hoja[f"{COLUMNA_TOTAL}{fila}"].number_format = formato
    for k in range(1, 19):
        if negrita:
            hoja.cell(fila, k).font = NEGRITA
        hoja.cell(fila, k).border = LINEA


def hoja_escenario(libro, d, escenario, clases):
    """Una hoja de escenario: el gasto del caso por grupos, el total y el coste por MWh; debajo, la plantilla que llega
    y la diferencia. Las tres hojas llevan las mismas fórmulas: solo cambia la clave de la celda B2."""
    e = ESCENARIOS[escenario]
    hoja = libro.create_sheet(e["hoja"])
    hoja["A1"], hoja["A1"].font = f"{e['hoja']} · presupuesto de gasto de {ANIO_PRESUPUESTO}", TITULO
    hoja["A2"], hoja["A2"].font = "Clave del escenario, no se toca:", GRIS_LETRA
    hoja["B2"], hoja["B2"].font = escenario, GRIS_LETRA
    hoja["A3"], hoja["A3"].font = f"¿Cuánto gastará la central cada mes de {ANIO_PRESUPUESTO} en este escenario?", PREGUNTA
    hoja["A4"] = e["nota"]
    lay = disposicion(clases)
    centro_de = dict(clases)
    meses_en_cabecera(hoja, FILA_CABECERA_ESCENARIO, ANIO_PRESUPUESTO,
                      ["Concepto", "Cómo se calcula", "Cómo se mueve", "Centro que responde", "Código"])
    # 5.7 Los grupos: cada clase con su fórmula y, debajo, el subtotal del grupo
    for grupo, fila_titulo in lay["titulo"].items():
        hoja.cell(fila_titulo, 1, grupo).font = NEGRITA
        suyas = [c for c in dict(GRUPOS)[grupo] if c in lay["caso"]]
        for c in suyas:
            fila = lay["caso"][c]
            como, mueve = textos_de(c)
            for columna, valor in enumerate(("   " + d["nombres"].get(c, c), como, mueve,
                                             CENTROS.get(centro_de[c], centro_de[c]), c), 1):
                hoja.cell(fila, columna, valor)
            hoja.cell(fila, 5).font = GRIS_LETRA
            clase = c
            for columna, letra in enumerate(COLUMNAS_MES, 6):
                hoja.cell(fila, columna, formula_de(clase, letra))
                hoja.cell(fila, columna).number_format = EUROS
            hoja[f"{COLUMNA_TOTAL}{fila}"] = f"=SUM(F{fila}:Q{fila})"
            hoja[f"{COLUMNA_TOTAL}{fila}"].number_format = EUROS
        primera, ultima = lay["caso"][suyas[0]], lay["caso"][suyas[-1]]
        fila_suma(hoja, lay["subtotal"][grupo], f"Subtotal · {grupo}", lambda l: f"=SUM({l}{primera}:{l}{ultima})")
    # 5.8 El total de la central, los MWh y el coste por MWh, la cifra que resume el presupuesto
    subtotales = list(lay["subtotal"].values())
    fila_suma(hoja, lay["total"], "Total gasto de la central", lambda l: "=" + "+".join(f"{l}{s}" for s in subtotales))
    hoja.cell(lay["total"], 2, "suma de los cuatro subtotales")
    fila_suma(hoja, lay["mwh"], "MWh del mes", lambda l: f"={PROD}{l}${FILA_MWH}", negrita=False, formato="#,##0")
    hoja.cell(lay["mwh"], 2, "de la hoja 3")
    fila_suma(hoja, lay["coste"], "Coste por MWh (€/MWh)", lambda l: f"={l}{lay['total']}/{l}{lay['mwh']}",
              formato=EUROS_MWH, total=f"={COLUMNA_TOTAL}{lay['total']}/{COLUMNA_TOTAL}{lay['mwh']}")
    hoja.cell(lay["coste"], 2, "total gasto ÷ MWh: lo que cuesta producir cada MWh")
    # 5.9 La plantilla que llega, buscada por la clave del escenario y la clase; y la diferencia, caso menos plantilla
    hoja.cell(lay["comparacion"], 1, TITULO_COMPARACION).font = TITULO
    hoja.cell(lay["titulo_plantilla"], 1, "Plantilla que llega").font = NEGRITA
    hoja.cell(lay["titulo_diferencia"], 1,
              "Diferencia: presupuesto del caso − plantilla (positivo: el caso presupuesta más gasto)").font = NEGRITA
    for c, centro in clases:
        fp, fd, fc = lay["plantilla"][c], lay["diferencia"][c], lay["caso"][c]
        for f in (fp, fd):
            hoja.cell(f, 1, "   " + d["nombres"].get(c, c)), hoja.cell(f, 4, CENTROS.get(centro, centro))
            hoja.cell(f, 5, c).font = GRIS_LETRA
        for letra in COLUMNAS_MES:
            hoja[f"{letra}{fp}"] = f"=SUMIFS({PLANT}{letra}:{letra},{PLANT}$A:$A,$B$2,{PLANT}$B:$B,$E{fp})"
            hoja[f"{letra}{fd}"] = f"={letra}{fc}-{letra}{fp}"
            for f in (fp, fd):
                hoja[f"{letra}{f}"].number_format = EUROS
        for f in (fp, fd):
            hoja[f"{COLUMNA_TOTAL}{f}"] = f"=SUM(F{f}:Q{f})"
            hoja[f"{COLUMNA_TOTAL}{f}"].number_format = EUROS
    for clave, total in (("plantilla", "total_plantilla"), ("diferencia", "total_diferencia")):
        filas = list(lay[clave].values())
        fila_suma(hoja, lay[total], "Total de la plantilla" if clave == "plantilla" else "Total de la diferencia",
                  lambda l, a=filas[0], b=filas[-1]: f"=SUM({l}{a}:{l}{b})")
    anchos(hoja)
    hoja.freeze_panes = f"F{FILA_CABECERA_ESCENARIO + 1}"
    return lay


def hoja_escenarios(libro, lay):
    """Los tres escenarios, uno al lado del otro: el año entero por grupos, el total y el coste por MWh."""
    ws = libro.create_sheet(HOJA_ESC)
    cabecera(ws, "7 · Escenarios", f"¿Cuánto cambia el gasto de {ANIO_PRESUPUESTO} según cuándo cierre la central?",
             "El año entero de cada escenario, de sus hojas 4, 5 y 6. La prórroga reparte la amortización en más años.")
    fila_de_titulos(ws, 6, ["Concepto", "De dónde sale"] + [e["hoja"][4:] for e in ESCENARIOS.values()], derecha_desde=2)
    filas = [(f"   {grupo}", f"subtotal de {grupo.lower()}", s) for grupo, s in lay["subtotal"].items()]
    filas += [("Total gasto de la central", "suma de los grupos", lay["total"]),
              ("MWh del año", "de la hoja 3", lay["mwh"]),
              ("Coste por MWh (€/MWh)", "total gasto ÷ MWh", lay["coste"]),
              ("Total de la plantilla que llega", "la plantilla de ese escenario", lay["total_plantilla"]),
              ("Diferencia con la plantilla", "presupuesto del caso − plantilla", lay["total_diferencia"])]
    for k, (concepto, origen, fila_origen) in enumerate(filas):
        r = 7 + k
        ws.cell(r, 1, concepto), ws.cell(r, 2, origen)
        for i, e in enumerate(ESCENARIOS.values()):
            c = ws.cell(r, 3 + i, f"='{e['hoja']}'!{COLUMNA_TOTAL}{fila_origen}")
            c.number_format = EUROS_MWH if "MWh (" in concepto else ("#,##0" if "MWh" in concepto else EUROS)
        if not concepto.startswith("   "):
            for col in range(1, 6):
                ws.cell(r, col).font = NEGRITA
                ws.cell(r, col).border = LINEA
    r = 7 + len(filas) + 1
    ws.cell(r, 1, "Total frente al escenario base").font = NEGRITA
    ws.cell(r, 2, "lo que cambia el gasto del año respecto al base")
    fila_total = 7 + len(lay["subtotal"])
    for i in range(3):
        col = "CDE"[i]
        ws[f"{col}{r}"] = f"={col}{fila_total}-$C${fila_total}"
        ws[f"{col}{r}"].number_format = EUROS
    for col, ancho in zip("ABCDE", (36, 40, 18, 18, 22)):
        ws.column_dimensions[col].width = ancho


def escribir_libro(d, ruta):
    """El libro entero, en el orden en que se lee; la plantilla, al final."""
    libro = openpyxl.Workbook()
    hoja_como_leer(libro)
    fila_calculadas = hoja_hipotesis(libro, d)
    hoja_datos(libro, d, fila_calculadas)
    hoja_produccion(libro)
    clases = clases_y_centros(d)
    for escenario in ESCENARIOS:
        lay = hoja_escenario(libro, d, escenario, clases)
    hoja_escenarios(libro, lay)
    hoja_plantilla(libro, d)
    for hoja in libro.worksheets:
        hoja.page_setup.orientation = "landscape"
        hoja.page_setup.fitToWidth, hoja.page_setup.fitToHeight = 1, 0
        hoja.sheet_properties.pageSetUpPr.fitToPage = True
    libro.save(ruta)
    return clases


# =====================================================================================================================
# 6. LibreOffice recalcula y el libro se cuadra con indicadores.json
# =====================================================================================================================

def recalcular(origen, carpeta, perfil):
    """Recalcula el libro con LibreOffice sin ventana, con un perfil propio que se borra al terminar.

    El perfil va en una carpeta de nombre corto: LibreOffice crea dentro rutas de unos 135 caracteres y, con el perfil
    en informes/_tmp_presupuesto_2026/perfil_libreoffice, se cerraba con el código 3221226505 sin recalcular (medido el
    02/12/2026; con el perfil en informes/_lo recalcula)."""
    if not SOFFICE.exists():
        raise Parada(f"no está LibreOffice en {SOFFICE}: sin recalcular no se puede cuadrar el libro")
    salida = carpeta / "recalculado"
    p = subprocess.run([str(SOFFICE), f"-env:UserInstallation={perfil.resolve().as_uri()}", "--headless", "--calc",
                        "--convert-to", "xlsx", "--outdir", str(salida), str(origen)], capture_output=True, text=True,
                       timeout=SEGUNDOS_LIBREOFFICE)
    ruta = salida / origen.name
    if p.returncode != 0 or not ruta.exists():
        raise Parada(f"LibreOffice no recalculó el libro (código {p.returncode}; el perfil está en una ruta de "
                     f"{len(str(perfil.resolve()))} caracteres): {p.stderr[-300:]}")
    return ruta


def cuadrar(ruta, clases, indicadores, d):
    """Lee el libro recalculado y lo compara celda a celda con indicadores.json; calcula cada validación."""
    formulas = openpyxl.load_workbook(ruta)
    valores = openpyxl.load_workbook(ruta, data_only=True)
    lay = disposicion(clases)
    centro_de = dict(clases)
    # 6.1 Ninguna celda con error de cálculo en ninguna hoja
    errores = [f"{ws.title}!{c.coordinate}" for ws in valores.worksheets for fila in ws.iter_rows() for c in fila
               if isinstance(c.value, str) and c.value.startswith("#") and c.value.endswith(("!", "?", "A"))]
    # 6.2 Cada celda de mes del presupuesto es una fórmula; las tres hojas, con el mismo texto; cada fila, con sus textos
    no_formula, contenido, sin_texto = [], {}, []
    for escenario, e in ESCENARIOS.items():
        wf = formulas[e["hoja"]]
        contenido[escenario] = [(c.coordinate, c.value) for fila in wf.iter_rows(min_row=FILA_CABECERA_ESCENARIO)
                                for c in fila]
        for r in lay["caso"].values():
            if not (wf.cell(r, 2).value and wf.cell(r, 3).value):
                sin_texto.append(f"{e['hoja']}!{r}")
            no_formula += [f"{e['hoja']}!{col}{r}" for col in COLUMNAS_MES
                           if not (isinstance(wf[f"{col}{r}"].value, str) and wf[f"{col}{r}"].value.startswith("="))]
    mismas = len({json.dumps(v, default=str) for v in contenido.values()}) == 1
    # 6.3 Cada fila de indicadores.json frente a su celda: caso, plantilla y diferencia
    comparadas, distintas, maxima = 0, [], 0.0
    for x in indicadores["presupuesto_2026"]["filas"]:
        hoja = valores[ESCENARIOS[x["escenario"]]["hoja"]]
        if centro_de.get(x["clase_coste"]) != x["centro_coste"]:
            distintas.append(f"{x['escenario']} {x['clase_coste']} {x['mes']}: sin fila o con otro centro")
            continue
        col = COLUMNAS_MES[int(x["mes"][5:7]) - 1]
        c = x["clase_coste"]
        for fila, clave in ((lay["caso"][c], "importe"), (lay["plantilla"][c], "plantilla"),
                            (lay["diferencia"][c], "diferencia")):
            v = hoja[f"{col}{fila}"].value
            comparadas += 1
            dif = abs(float(v) - float(x[clave])) if isinstance(v, (int, float)) else math.inf
            maxima = max(maxima, dif)
            if dif >= CENTIMO:
                distintas.append(f"{x['escenario']} {x['clase_coste']} {x['mes']} {clave}: libro {v}, JSON {x[clave]}")
    # 6.4 Los totales de cada escenario frente a la pregunta 6; el factor y la cuota de la revisión frente al 06
    p6 = next(p for p in indicadores["preguntas"] if p["id"] == "P6")
    cifras = {c["nombre"]: c["valor"] for c in p6["cifras"]}
    totales = {}
    for escenario, e in ESCENARIOS.items():
        v = valores[e["hoja"]][f"{COLUMNA_TOTAL}{lay['total']}"].value
        totales[escenario] = {"libro": v, "indicadores": cifras.get(f"total_{escenario}")}
    totales_ok = all(isinstance(t["libro"], (int, float)) and t["indicadores"] is not None
                     and abs(t["libro"] - t["indicadores"]) < CENTIMO for t in totales.values())
    hoja_f, celda_f = str(valores.defined_names["Factor_carga"].attr_text).split("!")
    factor = valores[hoja_f.strip("'")][celda_f.replace("$", "")]
    factor_ok = isinstance(factor.value, (int, float)) and abs(factor.value - cifras.get("factor_carga", math.inf)) < 1e-12
    cuota_ok = abs(d["cuota_revision"] - float(p6["detalle"]["cuota_revision"])) < CENTIMO
    esperadas = 3 * len(indicadores["presupuesto_2026"]["filas"])
    validaciones = {"sin_errores_de_calculo": not errores, "todas_las_celdas_de_mes_con_formula": not no_formula,
                    "mismas_formulas_en_los_tres_escenarios": mismas,
                    "cada_fila_con_inductor_y_formula_en_palabras": not sin_texto,
                    "cuadra_celda_a_celda_con_indicadores": not distintas and comparadas == esperadas,
                    "totales_cuadran_con_la_pregunta_6": totales_ok, "factor_de_carga_igual_al_del_06": factor_ok,
                    "cuota_de_la_revision_igual_a_la_del_06": cuota_ok}
    detalle = {"celdas_comparadas": comparadas, "celdas_esperadas": esperadas, "diferencia_maxima": maxima,
               "distintas": distintas[:20], "errores": errores[:20], "sin_formula": no_formula[:20],
               "sin_texto": sin_texto, "totales": totales, "factor_carga_libro": factor.value}
    return validaciones, detalle


# =====================================================================================================================
# 7. Ejecución
# =====================================================================================================================

def ejecutar(caso):
    """Lee, escribe el libro, lo recalcula, lo cuadra y deja el libro y su JSON; también cuando para o falla."""
    inicio = time.perf_counter()
    caso = Path(caso)
    informes = caso / "informes"
    tmp = informes / "_tmp07"
    perfil = informes / "_lo"
    destino = informes / f"{NOMBRE}.xlsx"
    r = {"script": SCRIPT, "fecha_datos": None,
         "fecha_ejecucion": datetime.now().isoformat(timespec="seconds"),
         "entorno": {"python": platform.python_version(), "pandas": pd.__version__,
                     "openpyxl": openpyxl.__version__, "libreoffice": SOFFICE.name},
         "entradas": [], "resultado": {}}
    codigo = 0
    try:
        for carpeta in (tmp, perfil):
            if carpeta.exists():
                shutil.rmtree(carpeta)
        tmp.mkdir(parents=True)
        tablas, indicadores, entradas = leer_entradas(caso)
        r["entradas"], r["fecha_datos"] = entradas, FECHA_DATOS.isoformat()
        d = preparar(tablas)
        borrador = tmp / f"{NOMBRE}.xlsx"
        clases = escribir_libro(d, borrador)
        recalculado = recalcular(borrador, tmp, perfil)
        validaciones, detalle = cuadrar(recalculado, clases, indicadores, d)
        validaciones["sin_resultados_escritos"] = not re.findall(ESCRITA_A_MANO,
                                                                 Path(__file__).read_text(encoding="utf-8"))
        r |= {"validaciones": validaciones, "cuadre": detalle,
              "libro": {"hojas": ["Cómo leer", HOJA_HIP, HOJA_DATOS, HOJA_PROD] + [e["hoja"] for e in ESCENARIOS.values()]
                                 + [HOJA_ESC, HOJA_PLANT],
                        "clases": [c for c, _ in clases], "revision_vigente": d["revision"],
                        "activos_amortizados": [a["activo"] for a in d["activos"]]}}
        fallan = [k for k, v in validaciones.items() if not v]
        if fallan:
            # Un libro que no cuadra no se deja: se quita también el de una ejecución anterior
            if destino.exists():
                destino.unlink()
            codigo = 2
            r["resultado"] = {"estado": "ERROR", "riesgo": "alto",
                              "resumen": f"El libro no pasa: {', '.join(fallan)}. No se deja ningún libro.",
                              "siguiente": "revisar el script"}
        else:
            shutil.copyfile(recalculado, destino)
            totales = "; ".join(f"{ESCENARIOS[e]['hoja']}, {eur(t['libro'])}" for e, t in detalle["totales"].items())
            r["resultado"] = {"estado": "OK", "riesgo": "bajo",
                              "resumen": f"Libro con fórmulas vivas recalculado por LibreOffice: las "
                                         f"{detalle['celdas_comparadas']} celdas cuadran con indicadores.json al "
                                         f"céntimo. Totales: {totales}.",
                              "siguiente": "la segunda vía en Power BI"}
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
    finally:
        for carpeta in (tmp, perfil):
            if carpeta.exists():
                shutil.rmtree(carpeta, ignore_errors=True)
    r["resultado"]["artefactos"] = [f"informes/{NOMBRE}.xlsx", f"informes/{NOMBRE}.json"]
    r["segundos"] = round(time.perf_counter() - inicio, 3)
    informes.mkdir(parents=True, exist_ok=True)
    (informes / f"{NOMBRE}.json").write_text(json.dumps(limpio(r), ensure_ascii=False, indent=2, allow_nan=False),
                                             encoding="utf-8")
    print(f"{r['resultado']['estado']}: {r['resultado']['resumen']}")
    print(f"Intérprete: {sys.executable}; segundos: {r['segundos']}")
    return codigo


if __name__ == "__main__":
    argumentos = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    argumentos.add_argument("--caso", default=str(Path(__file__).resolve().parents[1]),
                            help="carpeta del caso (por defecto, la de este script)")
    sys.exit(ejecutar(Path(argumentos.parse_args().caso)))
