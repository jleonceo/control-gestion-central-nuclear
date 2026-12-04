"""Prueba de scripts/07_presupuesto_excel.py, el presupuesto de 2026 en Excel con fórmulas vivas.

La prueba escribe un caso pequeño en tests/tmp_07/ (se crea al empezar y se borra al terminar): las tablas de
data/processed/ que lee el script, el JSON de la transformación con sus huellas y un indicadores.json cuyo presupuesto
de 2026 se calcula aquí con bucles sencillos, sin ninguna función del script. No lee ningún documento vivo del caso.

Partes:

1. El código del script: ninguna comprobación con su resultado escrito a mano,
   ningún otro script del caso importado y el trabajo dentro de `if __name__ == "__main__":`.
2. El caso pequeño ejecutado de verdad (proceso aparte, -W error, --caso): el Excel existe con sus hojas, cada celda de
   mes de las tres hojas de escenario lleva una fórmula, las tres hojas llevan las mismas fórmulas, cada fila dice cómo
   se calcula y cómo se mueve. Los valores que deja LibreOffice al recalcular son los que se calculan aquí.
   La forma que se entiende (03/12/2026): una hoja «Cómo leer»; el concepto en la primera columna,
   sin códigos (el código va en la columna E); las clases agrupadas en combustible, tributos, operación y
   mantenimiento y amortización, cada grupo con su subtotal; el total de la central igual a la suma de las clases y de
   los subtotales; el coste por MWh igual al total entre los MWh; la hoja de escenarios con el total de cada uno.
   Un apunte de personal sin centro de coste no entra en la operación y el mantenimiento (control que no debe
   disparar: si entrara, los valores no cuadrarían).
3. Los casos que TIENEN que salir en rojo: el script no puede terminar en OK con ninguno.
   - el año repartido entre doce en Enresa (mutante del script): no cuadra con indicadores.json;
   - una fórmula distinta en la hoja de la prórroga, con el mismo valor (mutante): no son las mismas fórmulas;
   - una celda de mes con el número escrito en lugar de su fórmula (mutante): no todas las celdas son fórmulas;
   - LibreOffice en una ruta que no existe (mutante): para, sin dar nada por cuadrado;
   - un importe de indicadores.json con un euro de más (variante de los datos): no cuadra;
   - indicadores.json en ERROR (variante): para.
4. Con --datos: el JSON real del script en OK y, como segunda vía, el total de cada escenario sumado con Decimal sobre
   los valores del Excel entregado frente a los totales de la pregunta 6 de indicadores.json.

Sale con 0 si todo pasa y con 1 si algo falla; imprime cada caso que falla.
Uso:
    python -W error tests/probar_07_presupuesto_excel.py [--datos]
"""

import hashlib
import json
import re
import shutil
import subprocess
import sys
from calendar import monthrange
from datetime import date
from decimal import Decimal
from pathlib import Path

import openpyxl
import pandas as pd

sys.dont_write_bytecode = True

# =====================================================================================================================
# 1. Rutas y utilidades
# =====================================================================================================================

CASO = Path(__file__).resolve().parents[1]
SCRIPT = CASO / "scripts" / "07_presupuesto_excel.py"
# Nombres cortos a propósito: el script crea dentro el perfil de LibreOffice, que no admite rutas largas
TMP = CASO / "tests" / "tmp_07"
HOJAS_ESCENARIO = {"base": "4 · Base", "prorroga": "5 · Prórroga", "prorroga_sin_ivpee": "6 · Prórroga sin impuesto"}
HOJAS_FIJAS = {"Cómo leer", "1 · Hipótesis", "2 · Datos de partida", "3 · Producción 2026", "7 · Escenarios",
               "8 · Plantilla que llega"}
GRUPOS = {"Combustible": ["CL04"], "Tributos": ["CL01", "CL02", "CL03", "CL05", "CL06"],
          "Operación y mantenimiento": ["CL07", "CL08", "CL09", "CL11"], "Amortización": ["CL12", "CL13", "CL14"]}
TITULO_COMPARACION = "¿En qué cambia frente a la plantilla que llega?"
COLUMNAS_MES = "FGHIJKLMNOPQ"
FALLOS = []


def comprobar(condicion, caso):
    """Apunta el caso si la condición no se cumple; sigue para ver todos los fallos a la vez."""
    if not condicion:
        FALLOS.append(caso)
        print(f"FALLA: {caso}")


def huella(ruta):
    """Huella SHA-256 de un fichero."""
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


# =====================================================================================================================
# 2. El caso pequeño y lo que se espera de él, calculado con bucles
# =====================================================================================================================

MESES_REAL = [(a, m) for a in (2024, 2025) for m in range(1, 13)]
PARADA = {(2024, 3): 31, (2024, 4): 7, (2025, 9): 16, (2025, 10): 26}
FACTOR = {(2024, 5): 0.95, (2025, 1): 0.95}
CLASES = [("CL01", "Prestación a Enresa", "ESTR"), ("CL02", "Ecotasa", "ESTR"),
          ("CL03", "Impuesto sobre el valor de la producción", "ESTR"), ("CL04", "Combustible consumido", "OPER"),
          ("CL05", "Impuesto sobre el combustible gastado", "ESTR"), ("CL06", "Tasa del CSN", "ESTR"),
          ("CL07", "Personal", "OPER"), ("CL08", "Mantenimiento ordinario", "MANT"),
          ("CL09", "Servicios y seguros", "ESTR"), ("CL11", "Mantenimiento en parada", "MANT"),
          ("CL12", "Amortización de la instalación y las inversiones", "ESTR"),
          ("CL13", "Amortización de la revisión", "ESTR"), ("CL14", "Baja de la revisión anterior", "ESTR")]
PRECIO_PLANTILLA = [55.0 + m for m in range(1, 13)]
# Las tarifas del caso pequeño, como las trae data/parametros/tarifas.csv (la de Enresa cambia el 01/07/2024)
TARIFAS_CSV = ("clase_coste,nombre,desde,eur_mwh\nCL01,Prestación a Enresa,2024-01-01,7.9002\n"
               "CL01,Prestación a Enresa,2024-07-01,10.2564\nCL02,Ecotasa,2024-01-01,6.65\n"
               "CL04,Combustible consumido,2024-01-01,6.1\n")


def horas(a, m):
    """Horas del mes sin los días de parada."""
    return (monthrange(a, m)[1] - PARADA.get((a, m), 0)) * 24


def tablas_pequenas():
    """Las tablas de data/processed/ que lee el script, en pequeño."""
    t = {}
    t["hechos_operacion"] = pd.DataFrame([{
        "mes": date(a, m, 1), "dias_parada": PARADA.get((a, m), 0), "horas_disponibles": horas(a, m),
        "factor_carga": FACTOR.get((a, m), 0.9), "mwh_brutos": 1000 * horas(a, m) * FACTOR.get((a, m), 0.9),
        "precio_eur_mwh": 50.0, "valor_energia": 0.0} for a, m in MESES_REAL])
    apuntes = []

    def nuevo(a, m, clase, importe, centro=None, activo=None, elemento=None):
        apuntes.append({"id_apunte": len(apuntes) + 1, "fecha_contabilizacion": date(a, m, monthrange(a, m)[1]),
                        "clase_coste": clase, "centro_coste": centro, "elemento_pep": elemento, "activo": activo,
                        "importe": importe})

    for a, m in MESES_REAL:
        nuevo(a, m, "CL12", 5000000.0, "ESTR", "INST")
        nuevo(a, m, "CL12", 1000000.0, "ESTR", "INVPRE")
        if a == 2025:
            nuevo(a, m, "CL12", 500000.0, "ESTR", "INV2024")
            nuevo(a, m, "CL07", 3100000.0 if m == 3 else 3000000.0, "OPER")
            nuevo(a, m, "CL08", 2200000.0 if m <= 3 else 2050000.0, "MANT")
            nuevo(a, m, "CL09", 900000.0 if m == 6 else 1000000.0, "ESTR")
            nuevo(a, m, "CL05", 3250421.05, "ESTR")
        if (a, m) >= (2025, 11):
            nuevo(a, m, "CL13", 659166.67, "ESTR", "REV2025")
    # Un apunte de personal sin centro (a un proyecto): no es gasto de la operación y no entra (control)
    nuevo(2025, 4, "CL07", 999.0, None, None, "INV2025-01")
    t["hechos_extracto"] = pd.DataFrame(apuntes)
    nan = float("nan")
    t["dim_activo"] = pd.DataFrame([
        {"activo": a, "nombre": a, "clase": c, "fecha_alta": date.fromisoformat(al), "coste": co,
         "pendiente_1_1_2024": pe, "fecha_fin_amortizacion": date.fromisoformat(ff), "fiscal_acumulada_1_1_2024": nan}
        for a, c, al, co, pe, ff in [
            ("INST", "instalacion", "1988-01-01", 2400000000.0, 420000000.0, "2029-12-31"),
            ("INVPRE", "inversion", "2018-12-31", 300000000.0, 99000000.0, "2029-12-31"),
            ("INV2024", "inversion", "2024-12-31", 30000000.0, nan, "2029-12-31"),
            ("INV2025", "inversion", "2025-12-31", 30000000.0, nan, "2029-12-31"),
            ("INV2026", "inversion", "2026-12-31", 30000000.0, nan, "2029-12-31"),
            ("REV2024", "revision", "2024-04-30", 10640000.0, nan, "2025-10-31"),
            ("REV2025", "revision", "2025-10-31", 11865000.0, nan, "2027-04-30")]])
    t["dim_clase_coste"] = pd.DataFrame([{"clase_coste": c, "nombre": n} for c, n, _ in CLASES])
    filas = []
    for e in HOJAS_ESCENARIO:
        for c, _, centro in CLASES:
            for m in range(1, 13):
                h = monthrange(2026, m)[1] * 24
                valor = {"CL03": 0.0 if e == "prorroga_sin_ivpee" else 0.07 * 1000 * h * 0.9 * PRECIO_PLANTILLA[m - 1],
                         "CL08": 2975000.0}.get(c, 1000000.0 + 1000 * m)
                filas.append({"escenario": e, "clase_coste": c, "centro_coste": centro, "fecha_mes": date(2026, m, 1),
                              "importe": round(valor, 2)})
    t["hechos_presupuesto_gasto"] = pd.DataFrame(filas)
    return t


def esperado(plantilla):
    """El presupuesto de 2026 del caso pequeño, por escenario, clase y mes, con bucles y las reglas de R10."""
    factor = sum(1000 * horas(a, m) * FACTOR.get((a, m), 0.9) for a, m in MESES_REAL) / (
        1000 * sum(horas(a, m) for a, m in MESES_REAL))
    real_om = {("CL07", m): 3100000.0 if m == 3 else 3000000.0 for m in range(1, 13)}
    real_om |= {("CL08", m): 2200000.0 if m <= 3 else 2050000.0 for m in range(1, 13)}
    real_om |= {("CL09", m): 900000.0 if m == 6 else 1000000.0 for m in range(1, 13)}
    # Lo pendiente al 1 de enero de 2026: INST 420 - 120; INVPRE 99 - 24; INV2024 30 - 6; INV2025 30 (millones)
    pendiente = 300e6 + 75e6 + 24e6 + 30e6
    anios = {"base": 4, "prorroga": 9, "prorroga_sin_ivpee": 9}
    salida = {}
    for e in HOJAS_ESCENARIO:
        for c, _, centro in CLASES:
            for m in range(1, 13):
                h = monthrange(2026, m)[1] * 24
                mwh = 1000 * h * factor
                precio = plantilla[("base", "CL03", m)] / 0.07 / (1000 * h * 0.9)
                valor = {"CL01": 10.2564 * mwh, "CL02": 6.65 * mwh, "CL04": 6.1 * mwh,
                         "CL03": 0.0 if e == "prorroga_sin_ivpee" else 0.07 * mwh * precio,
                         "CL05": 3250421.05, "CL06": 5299683.90 / 12, "CL11": 0.0, "CL14": 0.0,
                         "CL12": pendiente / anios[e] / 12, "CL13": 659166.67}.get(c)
                if c in ("CL07", "CL08", "CL09"):
                    valor = real_om[(c, m)] * 1.02
                salida[(e, c, m)] = (valor, centro)
    return salida, factor


def escribir_caso(carpeta, estado_indicadores="OK", euro_de_mas=False, enero_2026=False):
    """Escribe el caso pequeño: tablas, transformación con huellas e indicadores.json con lo esperado."""
    if carpeta.exists():
        shutil.rmtree(carpeta)
    (carpeta / "data" / "processed").mkdir(parents=True)
    (carpeta / "informes").mkdir(parents=True)
    (carpeta / "data" / "parametros").mkdir(parents=True)
    (carpeta / "data" / "parametros" / "tarifas.csv").write_text(TARIFAS_CSV, encoding="utf-8")
    shutil.copytree(CASO / "assets", carpeta / "assets", ignore=shutil.ignore_patterns("__pycache__"))
    tablas = tablas_pequenas()
    salidas = []
    for nombre, tabla in tablas.items():
        ruta = carpeta / "data" / "processed" / f"{nombre}.parquet"
        tabla.to_parquet(ruta, index=False)
        salidas.append({"tabla": nombre, "sha256": huella(ruta)})
    (carpeta / "informes" / "transformacion-datos.json").write_text(json.dumps(
        {"resultado": {"estado": "OK"}, "salidas": salidas}), encoding="utf-8")
    p = tablas["hechos_presupuesto_gasto"]
    plantilla = {(e, c, f.month): v for e, c, f, v in zip(p["escenario"], p["clase_coste"], p["fecha_mes"], p["importe"])}
    valores, factor = esperado(plantilla)
    filas = [{"escenario": e, "clase_coste": c, "centro_coste": centro, "mes": f"2026-{m:02d}", "importe": v,
              "plantilla": plantilla[(e, c, m)], "diferencia": v - plantilla[(e, c, m)]}
             for (e, c, m), (v, centro) in valores.items()]
    if euro_de_mas:
        filas[5]["importe"] += 1.0
    totales = {e: sum(x["importe"] for x in filas if x["escenario"] == e) for e in HOJAS_ESCENARIO}
    cifras = [{"nombre": "factor_carga", "valor": factor}] + [
        {"nombre": f"total_{e}", "valor": v} for e, v in totales.items()]
    p6 = {"id": "P6", "cifras": cifras, "detalle": {"cuota_revision": 659166.67}}
    if enero_2026:
        # Un cierre de enero: el presupuesto del año siguiente va vacío y con su motivo, como lo deja el script 06
        p6 = {"id": "P6", "cifras": [{"nombre": x["nombre"], "valor": None} for x in cifras],
              "sin_calcular": "el presupuesto de 2027 solo se calcula al cerrar diciembre", "detalle": {}}
    (carpeta / "informes" / "indicadores.json").write_text(json.dumps({
        "fecha_datos": "2026-01-31" if enero_2026 else "2025-12-31", "resultado": {"estado": estado_indicadores},
        "preguntas": [p6], "presupuesto_2026": {"filas": [] if enero_2026 else filas}}), encoding="utf-8")
    return {(x["escenario"], x["clase_coste"], int(x["mes"][5:])): x["importe"] for x in filas}


# =====================================================================================================================
# 3. Las partes de la prueba
# =====================================================================================================================

def probar_codigo():
    """El script existe, no lleva comprobaciones con su resultado escrito y no importa otros scripts del caso."""
    comprobar(SCRIPT.exists(), f"no existe {SCRIPT.relative_to(CASO)}")
    if not SCRIPT.exists():
        return False
    codigo = SCRIPT.read_text(encoding="utf-8")
    escritas = re.findall(r'"[^"\n]+"\s*:\s*(?:True|False)\b|\[\s*"[^"\n]+"\s*\]\s*=\s*(?:True|False)\b', codigo)
    comprobar(not escritas, f"comprobaciones con el resultado escrito: {escritas[:3]}")
    importa = re.findall(r"^\s*(?:import|from)\s+(\S*(?:0[1-6]_|scripts)\S*)", codigo, re.M)
    comprobar(not importa, f"importa otros scripts del caso: {importa}")
    comprobar("if __name__ == \"__main__\":" in codigo, "el trabajo no está dentro de __main__")
    comprobar("10.2564" not in codigo and "6.65" not in codigo, "las tarifas siguen escritas en el script")
    comprobar("3250421.05" not in codigo, "el impuesto del combustible gastado sigue tecleado en el script")
    return True


def ejecutar(script, carpeta):
    """Ejecuta un script en un proceso aparte, con -W error, sobre esa carpeta."""
    return subprocess.run([sys.executable, "-W", "error", str(script), "--caso", str(carpeta)],
                          capture_output=True, text=True, encoding="utf-8", timeout=600)


def estado_de(carpeta, con_motivo=False):
    """El estado que deja el script en su JSON, o None si no lo deja; con su motivo, para ver por qué cae."""
    ruta = carpeta / "informes" / "presupuesto_2026.json"
    if not ruta.exists():
        return None
    resultado = json.loads(ruta.read_text(encoding="utf-8"))["resultado"]
    return f"{resultado['estado']} ({resultado['resumen'][:110]})" if con_motivo else resultado["estado"]


def probar_bueno():
    """El caso pequeño bueno: el Excel, sus fórmulas y sus valores."""
    carpeta = TMP / "b"
    esperados = escribir_caso(carpeta)
    p = ejecutar(SCRIPT, carpeta)
    comprobar(p.returncode == 0, f"el caso bueno sale con {p.returncode}: {p.stdout[-600:]} {p.stderr[-600:]}")
    comprobar(estado_de(carpeta) == "OK", f"el caso bueno queda en {estado_de(carpeta)} y no en OK")
    ruta = carpeta / "informes" / "presupuesto_2026.xlsx"
    comprobar(ruta.exists(), "falta informes/presupuesto_2026.xlsx")
    if not ruta.exists():
        return
    formulas = openpyxl.load_workbook(ruta)
    valores = openpyxl.load_workbook(ruta, data_only=True)
    comprobar(set(HOJAS_ESCENARIO.values()) | HOJAS_FIJAS <= set(formulas.sheetnames),
              f"faltan hojas: {formulas.sheetnames}")
    textos = {}
    for e, hoja in HOJAS_ESCENARIO.items():
        if hoja not in formulas.sheetnames:
            continue
        wf, wv = formulas[hoja], valores[hoja]
        # La clase sale en tres bloques (caso, plantilla y diferencia): cuenta la primera fila, la del caso. El código
        # va en la columna E; la columna A dice el concepto y no lleva ningún código
        filas, etiquetas = {}, {}
        for r in range(1, wf.max_row + 1):
            filas.setdefault(wf.cell(r, 5).value, r)
            etiquetas.setdefault(wf.cell(r, 1).value, r)
        codigos_en_a = [r for r in range(1, wf.max_row + 1) if re.fullmatch(r"CL\d\d", str(wf.cell(r, 1).value))]
        comprobar(not codigos_en_a, f"{hoja}: la columna A lleva códigos en las filas {codigos_en_a[:3]}")
        cuerpo = []
        for c, _, _ in CLASES:
            r = filas.get(c)
            comprobar(r is not None, f"{hoja}: falta la fila de {c}")
            if r is None:
                continue
            comprobar(bool(wf.cell(r, 2).value) and bool(wf.cell(r, 3).value),
                      f"{hoja} {c}: sin cómo se calcula o cómo se mueve")
            for i, col in enumerate(COLUMNAS_MES):
                f = wf[f"{col}{r}"].value
                comprobar(isinstance(f, str) and f.startswith("="), f"{hoja} {c} {col}: no es una fórmula ({f})")
                v = wv[f"{col}{r}"].value
                comprobar(isinstance(v, (int, float)) and abs(v - esperados[(e, c, i + 1)]) < 0.005,
                          f"{hoja} {c} mes {i + 1}: {v} y se espera {esperados[(e, c, i + 1)]}")
                cuerpo.append(f)
        textos[e] = cuerpo
        # Los subtotales de cada grupo, el total de la central y el coste por MWh, mes a mes
        total = etiquetas.get("Total gasto de la central")
        mwh = etiquetas.get("MWh del mes")
        coste = etiquetas.get("Coste por MWh (€/MWh)")
        comprobar(None not in (total, mwh, coste), f"{hoja}: falta el total, los MWh o el coste por MWh")
        if None in (total, mwh, coste):
            continue
        for i, col in enumerate(COLUMNAS_MES):
            suma_clases = sum(esperados[(e, c, i + 1)] for c, _, _ in CLASES)
            comprobar(abs(wv[f"{col}{total}"].value - suma_clases) < 0.005, f"{hoja} mes {i + 1}: el total no es la suma")
            subtotales = 0.0
            for grupo, clases in GRUPOS.items():
                r = etiquetas.get(f"Subtotal · {grupo}")
                comprobar(r is not None, f"{hoja}: falta el subtotal de {grupo}")
                if r is not None:
                    v = wv[f"{col}{r}"].value
                    comprobar(abs(v - sum(esperados[(e, c, i + 1)] for c in clases)) < 0.005,
                              f"{hoja} mes {i + 1}: el subtotal de {grupo} no es la suma de sus clases")
                    subtotales += v
            comprobar(abs(subtotales - suma_clases) < 0.005, f"{hoja} mes {i + 1}: los subtotales no suman el total")
            comprobar(abs(wv[f"{col}{coste}"].value - suma_clases / wv[f"{col}{mwh}"].value) < 1e-6,
                      f"{hoja} mes {i + 1}: el coste por MWh no es el total entre los MWh")
        comprobar(TITULO_COMPARACION in etiquetas, f"{hoja}: falta el bloque de la comparación con la plantilla")
    comprobar(len(set(map(tuple, textos.values()))) == 1, "las tres hojas de escenario no llevan las mismas fórmulas")
    # La hoja de escenarios: el total de cada uno, igual al de su hoja
    if "7 · Escenarios" in valores.sheetnames:
        we = valores["7 · Escenarios"]
        fila = next((r for r in range(1, we.max_row + 1) if we.cell(r, 1).value == "Total gasto de la central"), None)
        comprobar(fila is not None, "7 · Escenarios: falta el total de la central")
        if fila is not None:
            for k, e in enumerate(HOJAS_ESCENARIO):
                v = we.cell(fila, 3 + k).value
                suma = sum(esperados[(e, c, m)] for c, _, _ in CLASES for m in range(1, 13))
                comprobar(isinstance(v, (int, float)) and abs(v - suma) < 0.005,
                          f"7 · Escenarios: el total de {e} es {v} y se espera {suma}")
    # D8: la cuota de la revisión, el impuesto del combustible y el tipo del impuesto del 7 %, como fórmulas
    def celda(libro, nombre):
        """La celda de un nombre definido del libro, o None si el nombre no existe."""
        if nombre not in libro.defined_names:
            return None
        hoja, ref = next(libro.defined_names[nombre].destinations)
        return libro[hoja][ref.replace("$", "")]
    cuota, coste = celda(formulas, "Cuota_revision"), celda(valores, "Coste_revision")
    comprobar(cuota is not None and str(cuota.value).startswith("=") and "Coste_revision" in str(cuota.value)
              and "Meses_revision" in str(cuota.value), f"la cuota de la revisión no es una fórmula: "
                                                        f"{None if cuota is None else cuota.value}")
    comprobar(coste is not None and coste.value == 11865000.0, "falta el coste de la revisión, 11.865.000 €")
    comb, comb_f = celda(valores, "Impuesto_combustible_mes"), celda(formulas, "Impuesto_combustible_mes")
    comprobar(comb is not None and comb.value == 3250421.05,
              f"el impuesto del combustible gastado no da 3.250.421,05 €: {None if comb is None else comb.value}")
    comprobar(comb_f is not None and all(n in str(comb_f.value) for n in ("Elementos_recarga", "Impuesto_eur_kg")),
              f"el impuesto del combustible gastado no sale de sus kilos: {None if comb_f is None else comb_f.value}")
    tipos = None
    if "Tipo_impuesto_7_mes" in formulas.defined_names:
        hoja, ref = next(formulas.defined_names["Tipo_impuesto_7_mes"].destinations)
        tipos = [c.value for fila in valores[hoja][ref.replace("$", "")] for c in fila]
    comprobar(tipos == [0.07] * 12, f"el impuesto del 7 % no lleva un tipo por mes: {tipos}")
    if HOJAS_ESCENARIO["base"] in formulas.sheetnames:
        wb = formulas[HOJAS_ESCENARIO["base"]]
        r3 = next((r for r in range(1, wb.max_row + 1) if wb.cell(r, 5).value == "CL03"), None)
        comprobar(r3 is not None and "Tipo_impuesto_7_mes" in str(wb[f"F{r3}"].value),
                  f"el impuesto del 7 % no usa el tipo de su mes: {None if r3 is None else wb[f'F{r3}'].value}")
    # La primera hoja explica qué es el libro
    if "Cómo leer" in valores.sheetnames:
        texto = " ".join(str(c.value) for f in valores["Cómo leer"].iter_rows() for c in f if c.value)
        comprobar("no vende" in texto, "Cómo leer: no dice por qué el presupuesto es solo de gasto")


# Los mutantes: (texto que se cambia, texto nuevo); cada texto tiene que estar una sola vez en el script
MUTANTES = {
    "el año repartido entre doce en Enresa": [
        ('"CL01": f"=Tarifa_Enresa*{PROD}{col}${FILA_MWH}"',
         '"CL01": f"=Tarifa_Enresa*SUM({PROD}$F${FILA_MWH}:$Q${FILA_MWH})/12"')],
    "una fórmula distinta en la prórroga con el mismo valor": [
        ("hoja.cell(fila, columna, formula_de(clase, letra))",
         'hoja.cell(fila, columna, formula_de(clase, letra) + ("*1" if escenario == "prorroga" else ""))')],
    "una celda de mes con el número escrito": [
        ('"CL05": "=Impuesto_combustible_mes"', '"CL05": 3250421.05')],
    "LibreOffice en una ruta que no existe": [
        ('SOFFICE = next(', 'SOFFICE = Path("no_existe") / "soffice.exe" or next(')],
}


def probar_rojos():
    """Cada mutante y cada variante de los datos deja el script fuera de OK."""
    codigo = SCRIPT.read_text(encoding="utf-8")
    for nombre, cambios in MUTANTES.items():
        carpeta = TMP / "m"
        escribir_caso(carpeta)
        texto = codigo
        for viejo, nuevo in cambios:
            comprobar(texto.count(viejo) == 1, f"mutante «{nombre}»: el texto a cambiar no está una sola vez")
            texto = texto.replace(viejo, nuevo)
        (carpeta / "scripts").mkdir()
        ruta = carpeta / "scripts" / SCRIPT.name
        ruta.write_text(texto, encoding="utf-8")
        ejecutar(ruta, carpeta)
        estado = estado_de(carpeta)
        comprobar(estado not in ("OK", None), f"el mutante «{nombre}» termina en {estado}: no está cazado")
        # Un mutante que revienta no prueba que la comprobación lo vea: cuenta como no cazado
        motivo = estado_de(carpeta, con_motivo=True) or ""
        comprobar("Fallo técnico" not in motivo, f"el mutante «{nombre}» revienta en lugar de caer: {motivo}")
        print(f"  rojo cazado · {nombre}: {motivo}")
    for nombre, opciones in {"un importe de indicadores.json con un euro de más": {"euro_de_mas": True},
                             "indicadores.json en ERROR": {"estado_indicadores": "ERROR"},
                             "un cierre de enero de 2026": {"enero_2026": True}}.items():
        carpeta = TMP / "v"
        escribir_caso(carpeta, **opciones)
        ejecutar(SCRIPT, carpeta)
        estado = estado_de(carpeta)
        comprobar(estado not in ("OK", None), f"la variante «{nombre}» termina en {estado}: no está cazada")
        if opciones.get("enero_2026"):
            motivo = estado_de(carpeta, con_motivo=True) or ""
            comprobar(motivo.startswith("PARADO") and "al cerrar diciembre" in motivo,
                      f"el cierre de enero no para con su motivo: {motivo}")
        print(f"  rojo cazado · {nombre}: {estado_de(carpeta, con_motivo=True)}")


def probar_real():
    """El JSON real en OK y el total de cada escenario sumado con Decimal sobre el Excel entregado."""
    d = json.loads((CASO / "informes" / "presupuesto_2026.json").read_text(encoding="utf-8"))
    comprobar(d["resultado"]["estado"] == "OK", f"el JSON real está en {d['resultado']['estado']}")
    ind = json.loads((CASO / "informes" / "indicadores.json").read_text(encoding="utf-8"))
    p6 = next(p for p in ind["preguntas"] if p["id"] == "P6")
    totales = {c["nombre"]: c["valor"] for c in p6["cifras"]}
    libro = openpyxl.load_workbook(CASO / "informes" / "presupuesto_2026.xlsx", data_only=True)
    for e, hoja in HOJAS_ESCENARIO.items():
        ws = libro[hoja]
        # Solo el primer bloque, el del caso: las filas con código en la columna E hasta la comparación con la plantilla
        suma = Decimal(0)
        for r in range(1, ws.max_row + 1):
            if ws.cell(r, 1).value == TITULO_COMPARACION:
                break
            if re.fullmatch(r"CL\d\d", str(ws.cell(r, 5).value)):
                suma += sum(Decimal(repr(float(ws[f"{col}{r}"].value))) for col in COLUMNAS_MES)
        comprobar(abs(float(suma) - totales[f"total_{e}"]) < 0.005,
                  f"--datos {e}: Excel {float(suma)} e indicadores.json {totales[f'total_{e}']}")
        print(f"  {e}: Excel {float(suma):.2f} · indicadores.json {totales[f'total_{e}']:.2f}")


# =====================================================================================================================
# 4. Principal
# =====================================================================================================================

if __name__ == "__main__":
    print(f"Intérprete: {sys.executable}")
    try:
        if TMP.exists():
            shutil.rmtree(TMP)
        TMP.mkdir(parents=True)
        if probar_codigo():
            print("Caso pequeño:")
            probar_bueno()
            print("Casos que tienen que salir en rojo:")
            probar_rojos()
            if "--datos" in sys.argv:
                print("Datos reales:")
                probar_real()
    finally:
        if TMP.exists():
            shutil.rmtree(TMP)
    if FALLOS:
        print(f"ROJO: {len(FALLOS)} casos fallan")
        sys.exit(1)
    print("VERDE: todas las comprobaciones pasan")
    sys.exit(0)
