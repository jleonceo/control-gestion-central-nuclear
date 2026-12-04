"""Prueba de scripts/06_indicadores.py, las seis preguntas del caso y la cifra que mide valor.

La prueba escribe un caso pequeño en tests/tmp_indicadores/ (se crea al empezar y se borra al terminar). No lee ningún
informe ni documento vivo del caso: las tablas, los ficheros del extracto, el JSON de la transformación y el del
exploratorio que necesita el script se escriben aquí, con el estado que se prueba.

Partes:

1. El código del script: ninguna comprobación ni validación con su resultado escrito a mano y ningún otro script del caso importado.
2. El caso pequeño, con el script cargado como módulo (es el único script del caso que se importa; su trabajo va dentro
   de `if __name__ == "__main__":`). Las cifras que se esperan se calculan aquí con bucles sencillos sobre los apuntes
   que genera la prueba, sin usar ninguna función del script.
3. Los casos que TIENEN que salir en rojo, uno por cada fila de los planteamientos y el de la cifra que mide valor. Los
   que son un fallo de cálculo se provocan con una copia del script que lo lleva (un mutante); los que son un fallo de
   los datos, con una variante del caso pequeño. La misma revisión que pasa con el script bueno tiene que fallar:
   - P1: un mes al que le falta un apunte frente a su fichero de SAP; un mes sin la dozava del CSN;
   - P2: una revisión con dos meses en servicio que toma el 3 % del año entero (mutante); una revisión anterior que no
     se da de baja el mes de la recarga (variante);
   - P3: el umbral aplicado frente al presupuesto estático (mutante); el mantenimiento en parada de octubre pedido al
     centro (mutante);
   - P4: los días contados hasta el primer día de marcha, que dan uno de más (mutante); la energía que no se produjo
     sumada a la desviación (mutante);
   - P5: marzo de 2024 con un coste por MWh de cero o infinito (mutante); el coste del año como media de los meses
     (mutante); la subida partida en el orden al revés del de R4 (mutante, reglas 1.9);
   - P6: el año repartido entre doce (mutante); la operación y el mantenimiento sobre el presupuesto de 2025
     (mutante); una fórmula que cambia de un escenario a otro (mutante);
   - cifra que mide valor: el signo quitado por año en lugar de por mes (mutante); el volumen de los días de más de la
     recarga fuera de la gestión, como antes de las reglas 1.8 (mutante); el rango que quita los fijos bajo el umbral
     solo de lo que depende y deja el total entero (mutante, reglas 1.9).
   Y un control que no debe disparar: con los datos buenos, la comprobación de que ningún apunte de gasto va sin
   objeto queda en verde; con un apunte de gasto sin centro ni elemento, dispara.
3 bis. El aviso del informe cuando los dos repartos de la subida del MWh redondean igual: sale con tres decimales
   cuando pasa y no sale cuando no (03/12/2026).
4. El script ejecutado de verdad (proceso aparte, -W error, --caso) sobre el caso pequeño: el JSON y el informe, el
   informe con sus apartados en orden, sin NaN, con fecha_datos y sin pregunta pendiente sobre el fin del servicio
   de una revisión (R9 lo fija en el mes de la baja); y dos paradas
   (transformación en ERROR; huella distinta de la de transformación).
4 bis. El cierre de noviembre (reglas 1.10, §5): el caso pequeño cortado en noviembre de 2025 da 23 meses cerrados, la
   conciliación fiscal solo de 2024, la subida del MWh con los mismos meses de los dos años y el presupuesto de 2026 sin
   calcular; y con un extracto de 2026 el script para.
5. Con --datos: el JSON real frente a una segunda vía que no usa pandas para sumar (Decimal sobre los CSV de
   data/raw/ y numpy o bucles sobre las tablas de data/processed/ leídas con pyarrow): el total de los 24 extractos, el
   ajuste fiscal con prorrateo, las combinaciones sobre el umbral, la desviación de la recarga, el coste por MWh de 2025,
   la cifra que mide valor y el total del presupuesto de 2026 de cada escenario. Además, las cifras aprobadas de
   tests/cifras_de_referencia.json que el script repite y las huellas de las tablas de entrada.

Sale con 0 si todo pasa y con 1 si algo falla; imprime cada caso que falla.
Uso:
    python -W error tests/probar_06_indicadores.py [--datos]
"""

import csv
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

# Cargar el script como módulo no deja ficheros .pyc en scripts/__pycache__/: la prueba no escribe fuera de su carpeta
sys.dont_write_bytecode = True

# =====================================================================================================================
# 1. Rutas y utilidades
# =====================================================================================================================

CASO = Path(__file__).resolve().parents[1]
SCRIPT = CASO / "scripts" / "06_indicadores.py"
TMP = CASO / "tests" / "tmp_indicadores"
APARTADOS = ["Las preguntas y su planteamiento", "Pregunta 1", "Pregunta 2", "Pregunta 3", "Pregunta 4", "Pregunta 5",
             "Pregunta 6", "La cifra que mide valor", "Lo que no saca conclusión", "Validaciones",
             "Parámetros usados", "Datos personales", "Límites"]
TABLAS = ["calendario", "dim_activo", "dim_centro_coste", "dim_clase_coste", "dim_elemento_pep",
          "hechos_amortizacion_fiscal", "hechos_extracto", "hechos_operacion", "hechos_presupuesto_gasto",
          "hechos_presupuesto_proyectos"]

FALLOS = []


def comprobar(condicion, caso):
    """Apunta el caso si la condición no se cumple; sigue para ver todos los fallos a la vez."""
    if not condicion:
        FALLOS.append(caso)
        print(f"FALLA: {caso}")


def huella(ruta):
    """Huella SHA-256 de un fichero."""
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def cargar(ruta, nombre):
    """Carga un fichero de Python como módulo sin ejecutar su bloque principal."""
    especificacion = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(especificacion)
    especificacion.loader.exec_module(modulo)
    # Un mutante vive en tests/tmp_indicadores/: los parámetros, los del caso
    modulo.PARAMETROS = CASO / "data" / "parametros"
    return modulo


def cerca(a, b, tolerancia=0.005):
    """Dos importes iguales al céntimo: la diferencia no llega a medio céntimo."""
    return a is not None and b is not None and abs(float(a) - float(b)) < tolerancia


def pregunta(r, pid):
    """La pregunta del JSON con ese identificador."""
    return next(p for p in r["preguntas"] if p["id"] == pid)


def cifra(r, pid, nombre):
    """El valor de una cifra de una pregunta, por su nombre."""
    return next(c["valor"] for c in pregunta(r, pid)["cifras"] if c["nombre"] == nombre)


def propia(r, pid, nombre):
    """El resultado de una comprobación propia de una pregunta."""
    return pregunta(r, pid)["comprobaciones_propias"][nombre]


# =====================================================================================================================
# 2. El caso pequeño
# =====================================================================================================================

# 2.1 Las mismas reglas que el script, escritas aquí a mano para calcular lo esperado sin usar su código
TARIFA_ENRESA_1S2024, TARIFA_ENRESA = 7.9002, 10.2564
TARIFA_ECOTASA, TARIFA_COMBUSTIBLE, TIPO_IMPUESTO = 6.65, 6.1, 0.07
MESES = [(a, m) for a in (2024, 2025) for m in range(1, 13)]
PARADA = {(2024, 3): 31, (2024, 4): 7, (2025, 9): 16, (2025, 10): 26}
PARADA_PRESUPUESTADA = {(2025, 9): 16, (2025, 10): 19}
FACTOR = {(2024, 5): 0.95, (2025, 1): 0.95}
PRECIO = {(2025, 10): 60.0}
PRECIO_2026 = 55.0
# El impuesto del combustible gastado del presupuesto es el último del extracto del caso pequeño (3.000.000 € al mes)
CSN_2026, IMPUESTO_COMBUSTIBLE_MES, CUOTA_REV2025 = 5299683.90, 3000000.0, 659166.67
CLASES = [("CL01", "Prestación a Enresa", "variable", "tributos"), ("CL02", "Ecotasa", "variable", "tributos"),
          ("CL03", "Impuesto sobre el valor de la producción", "variable", "tributos"),
          ("CL04", "Combustible consumido", "variable", "combustible"),
          ("CL05", "Impuesto sobre el combustible gastado", "escalonado", "tributos"),
          ("CL06", "Tasa del CSN", "fijo", "tributos"), ("CL07", "Personal", "fijo", "operacion_mantenimiento"),
          ("CL08", "Mantenimiento ordinario", "fijo", "operacion_mantenimiento"),
          ("CL09", "Servicios y seguros", "fijo", "operacion_mantenimiento"),
          ("CL10", "Trabajos de la recarga", "proyecto", None),
          ("CL11", "Mantenimiento en parada", "escalonado", "operacion_mantenimiento"),
          ("CL12", "Amortización de la instalación y las inversiones", "fijo", "amortizacion"),
          ("CL13", "Amortización de la revisión", "fijo", "amortizacion"),
          ("CL14", "Baja de la revisión anterior", "escalonado", "amortizacion"),
          ("CL15", "Inversión", "proyecto", None), ("CL20", "Liquidación", "proyecto", None),
          ("CL30", "Activación", "balance", None)]
CENTRO = {"CL01": "ESTR", "CL02": "ESTR", "CL03": "ESTR", "CL04": "OPER", "CL05": "ESTR", "CL06": "ESTR",
          "CL07": "OPER", "CL08": "MANT", "CL09": "ESTR", "CL11": "MANT", "CL12": "ESTR", "CL13": "ESTR",
          "CL14": "ESTR"}


def horas(a, m, parada):
    """Horas del mes sin los días de parada."""
    return (monthrange(a, m)[1] - parada.get((a, m), 0)) * 24


def mwh_real(a, m):
    """MWh brutos del mes del caso pequeño: 1.000 MW por las horas sin parada por su factor."""
    return 1000 * horas(a, m, PARADA) * FACTOR.get((a, m), 0.9)


def mwh_presupuestados(a, m):
    """MWh presupuestados: 1.000 MW por las horas sin la parada presupuestada por 0,90."""
    return 1000 * horas(a, m, PARADA_PRESUPUESTADA) * 0.9


def generar(variante=None):
    """Los apuntes del caso pequeño. Variantes: sin_csn, sin_baja, sin_objeto."""
    apuntes = []

    def nuevo(a, m, clase, importe, centro=None, elemento=None, activo=None, documento=None, liquidado=None, dia=None):
        n = len(apuntes) + 1
        apuntes.append({"id_apunte": n, "documento": documento or f"49{n:08d}",
                        "fecha_contabilizacion": date(a, m, dia or monthrange(a, m)[1]), "clase_coste": clase,
                        "centro_coste": centro, "elemento_pep": elemento, "activo": activo,
                        "importe": round(importe, 2), "fichero": f"extracto_{a}{m:02d}.csv",
                        "elemento_pep_liquidado": liquidado})

    def liquidar(a, m, elemento, importe, receptor):
        """Cargo del proyecto, su liquidación y lo que recibe el receptor, en el mismo documento."""
        nuevo(a, m, "CL10" if elemento.startswith("REC") else "CL15", importe, elemento=elemento, dia=15)
        documento = f"LQ{a}{m:02d}{elemento}"
        nuevo(a, m, "CL20", -importe, elemento=elemento, documento=documento)
        if receptor == "MANT":
            nuevo(a, m, "CL11", importe, centro="MANT", documento=documento, liquidado=elemento)
        else:
            nuevo(a, m, "CL30", importe, activo=receptor, documento=documento)

    for a, m in MESES:
        mwh = mwh_real(a, m)
        if mwh > 0:
            enresa = TARIFA_ENRESA_1S2024 if (a, m) < (2024, 7) else TARIFA_ENRESA
            nuevo(a, m, "CL01", enresa * mwh, centro="ESTR")
            nuevo(a, m, "CL02", TARIFA_ECOTASA * mwh, centro="ESTR")
            nuevo(a, m, "CL03", TIPO_IMPUESTO * mwh * PRECIO.get((a, m), 50.0) + (300000 if (a, m) == (2025, 5)
                                                                                      else 0), centro="ESTR")
            nuevo(a, m, "CL04", TARIFA_COMBUSTIBLE * mwh, centro="OPER")
        nuevo(a, m, "CL05", 3000000, centro="ESTR")
        if not (variante == "sin_csn" and (a, m) == (2025, 2)):
            nuevo(a, m, "CL06", 400000, centro="ESTR")
        nuevo(a, m, "CL07", 3100000 if (a, m) == (2025, 3) else 3000000, centro="OPER", dia=20)
        # Diciembre de 2025 queda 100.000 € por debajo: compensa los meses de más, para que el signo quitado por año
        # se distinga del quitado por mes (sin pasar el umbral, que exige más del 5 % y más de 100.000 €)
        nuevo(a, m, "CL08", 2000000 if a == 2024 else (2200000 if m <= 3 else (1900000 if m == 12 else 2050000)),
              centro="MANT", dia=20)
        nuevo(a, m, "CL09", 900000 if (a, m) == (2025, 6) else 1000000, centro="ESTR", dia=20)
        if variante == "sin_objeto" and (a, m) == (2025, 4):
            nuevo(a, m, "CL09", 1000, dia=21)
        nuevo(a, m, "CL12", 5833333.37 if m == 12 else 5833333.33, centro="ESTR", activo="INST")
        nuevo(a, m, "CL12", 1375000, centro="ESTR", activo="INVPRE")
        if a == 2025:
            nuevo(a, m, "CL12", 500000, centro="ESTR", activo="INV2024")
        # Las revisiones: la de 2022 hasta la recarga de 2024; la de 2024 hasta la de 2025; la de 2025 desde noviembre
        if (a, m) in ((2024, 1), (2024, 2)):
            nuevo(a, m, "CL13", 534722.22, centro="ESTR", activo="REV2022")
        if (a, m) == (2024, 3):
            nuevo(a, m, "CL14", 1069444.48, centro="ESTR", activo="REV2022")
        if (2024, 5) <= (a, m) <= (2025, 8):
            nuevo(a, m, "CL13", 591111.11, centro="ESTR", activo="REV2024")
        if (a, m) == (2025, 9):
            if variante == "sin_baja":
                nuevo(a, m, "CL13", 591111.11, centro="ESTR", activo="REV2024")
            else:
                nuevo(a, m, "CL14", 1182222.24, centro="ESTR", activo="REV2024")
        if variante == "sin_baja" and (a, m) == (2025, 10):
            nuevo(a, m, "CL14", 591111.13, centro="ESTR", activo="REV2024")
        if (a, m) >= (2025, 11):
            nuevo(a, m, "CL13", CUOTA_REV2025, centro="ESTR", activo="REV2025")
        # Las dos recargas y las inversiones, cada una con su liquidación
        recarga = {(2024, 3): 8680000, (2024, 4): 1960000, (2025, 9): 4520000, (2025, 10): 7345000}
        if (a, m) in recarga:
            liquidar(a, m, f"REC{a}-MANT", recarga[(a, m)], "MANT")
            liquidar(a, m, f"REC{a}-REV", recarga[(a, m)], f"REV{a}")
        liquidar(a, m, f"INV{a}-01", 2500000, f"INV{a}")
    return apuntes


def presupuesto_gasto():
    """El presupuesto de gasto de 2025 (base) y la plantilla de 2026 en sus tres escenarios, un mes por fila."""
    filas = []
    for m in range(1, 13):
        mp = mwh_presupuestados(2025, m)
        valores = {"CL01": TARIFA_ENRESA * mp, "CL02": TARIFA_ECOTASA * mp, "CL03": TIPO_IMPUESTO * mp * 50.0,
                   "CL04": TARIFA_COMBUSTIBLE * mp, "CL05": 3000000, "CL06": 400000, "CL07": 3000000,
                   "CL08": 2000000, "CL09": 1000000, "CL11": {9: 4400000, 10: 5225000}.get(m, 0),
                   "CL12": 7708333.37 if m == 12 else 7708333.33,
                   "CL13": 591111.11 if m <= 8 else (534722.22 if m >= 11 else 0),
                   "CL14": 1182222.24 if m == 9 else 0}
        filas += [{"escenario": "base", "clase_coste": c, "centro_coste": CENTRO[c], "fecha_mes": date(2025, m, 1),
                   "importe": round(v, 2)} for c, v in valores.items()]
    for escenario in ("base", "prorroga", "prorroga_sin_ivpee"):
        for m in range(1, 13):
            mp = 1000 * horas(2026, m, {}) * 0.9
            amort = (8333333.37 if m == 12 else 8333333.33) if escenario == "base" else (
                3703703.74 if m == 12 else 3703703.70)
            valores = {"CL01": TARIFA_ENRESA * mp, "CL02": TARIFA_ECOTASA * mp,
                       "CL03": 0 if escenario == "prorroga_sin_ivpee" else TIPO_IMPUESTO * mp * PRECIO_2026,
                       "CL04": TARIFA_COMBUSTIBLE * mp, "CL05": IMPUESTO_COMBUSTIBLE_MES,
                       "CL06": 441640.27 if m == 12 else 441640.33, "CL07": 3060000, "CL08": 2040000,
                       "CL09": 1020000, "CL11": 0, "CL12": amort, "CL13": CUOTA_REV2025, "CL14": 0}
            filas += [{"escenario": escenario, "clase_coste": c, "centro_coste": CENTRO[c],
                       "fecha_mes": date(2026, m, 1), "importe": round(v, 2)} for c, v in valores.items()]
    return pd.DataFrame(filas)


def tablas_pequenas(apuntes, corte=None):
    """Las diez tablas de data/processed/ del caso pequeño; con `corte` (año, mes), la entrega de ese mes."""
    meses = [x for x in MESES if corte is None or x <= corte]
    t = {}
    t["hechos_extracto"] = pd.DataFrame(apuntes)
    t["hechos_operacion"] = pd.DataFrame([{
        "mes": date(a, m, 1), "dias_parada": PARADA.get((a, m), 0), "horas_disponibles": horas(a, m, PARADA),
        "factor_carga": FACTOR.get((a, m), 0.9), "mwh_brutos": mwh_real(a, m),
        "precio_eur_mwh": PRECIO.get((a, m), 50.0), "valor_energia": round(mwh_real(a, m) * PRECIO.get((a, m), 50.0),
                                                                           2)} for a, m in meses])
    t["hechos_presupuesto_gasto"] = presupuesto_gasto()
    proyectos = []
    for elemento, proyecto, anio, valores in [
            ("REC2025-MANT", "REC2025", 2025, {9: 4400000, 10: 5225000}),
            ("REC2025-REV", "REC2025", 2025, {9: 4400000, 10: 5225000}),
            ("INV2025-01", "INV2025", 2025, {m: 2500000 for m in range(1, 13)}),
            ("INV2026-01", "INV2026", 2026, {m: 2500000 for m in range(1, 13)})]:
        proyectos += [{"proyecto": proyecto, "elemento_pep": elemento, "fecha_mes": date(anio, m, 1),
                       "importe": float(valores.get(m, 0))} for m in range(1, 13)]
    t["hechos_presupuesto_proyectos"] = pd.DataFrame(proyectos)
    t["hechos_amortizacion_fiscal"] = pd.DataFrame([
        {"activo": a, "ejercicio": e, "contable": c, "fiscal_maxima": fm, "fiscal": min(c, fm), "ajuste": round(
            c - min(c, fm), 2), "fecha_ejercicio": date(e, 12, 31)}
        for a, e, c, fm in [("INST", 2024, 70000000.00, 72000000.0), ("INST", 2025, 70000000.00, 72000000.0),
                            ("INV2024", 2024, 0.0, 900000.0), ("INV2024", 2025, 6000000.0, 900000.0),
                            ("INV2025", 2025, 0.0, 900000.0), ("INVPRE", 2024, 16500000.0, 9000000.0),
                            ("INVPRE", 2025, 16500000.0, 9000000.0), ("REV2022", 2024, 1069444.44, 288750.0),
                            ("REV2024", 2024, 4728888.88, 319200.0), ("REV2024", 2025, 4728888.88, 319200.0),
                            ("REV2025", 2025, 1318333.34, 355950.0)]])
    t["dim_clase_coste"] = pd.DataFrame([{"clase_coste": c, "nombre": n, "grupo": g, "componente_mwh": k}
                                         for c, n, g, k in CLASES])
    t["dim_centro_coste"] = pd.DataFrame([
        {"centro_coste": "OPER", "nombre": "Operación", "responsable": "Jefe de operación"},
        {"centro_coste": "MANT", "nombre": "Mantenimiento", "responsable": "Jefe de mantenimiento"},
        {"centro_coste": "ESTR", "nombre": "Estructura y servicios", "responsable": "Director de administración"}])
    elementos = [("REC2024-MANT", "MANT", 50, "REC2024", "Recarga de 2024", "recarga", "2024-02-01", "2024-04-30",
                  20900000.0),
                 ("REC2024-REV", "activo en curso", 50, "REC2024", "Recarga de 2024", "recarga", "2024-02-01",
                  "2024-04-30", 20900000.0),
                 ("REC2025-MANT", "MANT", 50, "REC2025", "Recarga de 2025", "recarga", "2025-08-01", "2025-10-31",
                  19250000.0),
                 ("REC2025-REV", "activo en curso", 50, "REC2025", "Recarga de 2025", "recarga", "2025-08-01",
                  "2025-10-31", 19250000.0),
                 ("INV2024-01", "activo en curso", 100, "INV2024", "Inversión de 2024", "inversion", "2024-01-01",
                  "2024-12-31", 30000000.0),
                 ("INV2025-01", "activo en curso", 100, "INV2025", "Inversión de 2025", "inversion", "2025-01-01",
                  "2025-12-31", 30000000.0),
                 ("INV2026-01", "activo en curso", 100, "INV2026", "Inversión de 2026", "inversion", "2026-01-01",
                  "2026-12-31", 30000000.0)]
    t["dim_elemento_pep"] = pd.DataFrame([
        {"elemento_pep": e, "receptor": r, "porcentaje": p, "proyecto": pr, "nombre_proyecto": n,
         "tipo_proyecto": tp, "fecha_liberacion": date.fromisoformat(fl), "fecha_fin": date.fromisoformat(ff),
         "presupuesto_vida_proyecto": pv} for e, r, p, pr, n, tp, fl, ff, pv in elementos])
    t["dim_elemento_pep"]["porcentaje"] = t["dim_elemento_pep"]["porcentaje"].astype("Int64")
    nan = float("nan")
    t["dim_activo"] = pd.DataFrame([
        {"activo": a, "clase": c, "fecha_alta": date.fromisoformat(al), "coste": co, "pendiente_1_1_2024": pe,
         "fecha_fin_amortizacion": date.fromisoformat(ff), "fiscal_acumulada_1_1_2024": fa}
        for a, c, al, co, pe, ff, fa in [
            ("INST", "instalacion", "1988-01-01", 2400000000.0, 420000000.0, "2029-12-31", 1980000000.0),
            ("INVPRE", "inversion", "2018-12-31", 300000000.0, 99000000.0, "2029-12-31", 201000000.0),
            ("INV2024", "inversion", "2024-12-31", 30000000.0, nan, "2029-12-31", nan),
            ("INV2025", "inversion", "2025-12-31", 30000000.0, nan, "2029-12-31", nan),
            ("REV2022", "revision", "2022-10-31", 9625000.0, 2138888.92, "2024-04-30", 7486111.08),
            ("REV2024", "revision", "2024-04-30", 10640000.0, nan, "2025-10-31", nan),
            ("REV2025", "revision", "2025-10-31", 11865000.0, nan, "2027-04-30", nan)]])
    dias = pd.date_range("2024-01-01", "2026-12-31", freq="D")
    # El mes cerrado llega hasta la fecha de referencia (reglas 1.10, §5): el corte o, sin corte, diciembre de 2025
    hasta = pd.Timestamp("2026-01-01") if corte is None else pd.Timestamp(date(*corte, 1)) + pd.offsets.MonthBegin(1)
    t["calendario"] = pd.DataFrame({"fecha": dias.date, "anio": dias.year, "mes": dias.month,
                                    "primer_dia_mes": [date(d.year, d.month, 1) for d in dias],
                                    "mes_cerrado": dias < hasta})
    return t


def escribir_caso(carpeta, variante=None, quitar_del_procesado=None, estado_transformacion="OK",
                  huella_distinta=False, corte=None, extra_raw=None):
    """Escribe el caso pequeño: tablas, ficheros de SAP y los dos JSON de la fase anterior. Con `corte` (año, mes), la
    entrega de ese mes: sin los apuntes, la operación ni el fichero de SAP de los meses siguientes. `extra_raw` añade a
    data/raw/ ficheros vacíos con esos nombres."""
    if carpeta.exists():
        shutil.rmtree(carpeta)
    (carpeta / "data" / "processed").mkdir(parents=True)
    (carpeta / "data" / "raw").mkdir(parents=True)
    (carpeta / "informes").mkdir(parents=True)
    apuntes = [x for x in generar(variante) if corte is None
               or (x["fecha_contabilizacion"].year, x["fecha_contabilizacion"].month) <= corte]
    for nombre in extra_raw or []:
        (carpeta / "data" / "raw" / nombre).write_text("id_apunte,fecha_contabilizacion,clase_coste,importe\n",
                                                       encoding="utf-8")
    # Los ficheros de SAP llevan todos los apuntes; el procesado puede perder uno (rojo de la pregunta 1)
    for a, m in [x for x in MESES if corte is None or x <= corte]:
        nombre = f"extracto_{a}{m:02d}.csv"
        with open(carpeta / "data" / "raw" / nombre, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["id_apunte", "fecha_contabilizacion", "clase_coste", "importe"])
            for x in apuntes:
                if x["fichero"] == nombre:
                    w.writerow([x["id_apunte"], x["fecha_contabilizacion"].isoformat(), x["clase_coste"],
                                f"{x['importe']:.2f}"])
    procesados = [x for x in apuntes if x["id_apunte"] != quitar_del_procesado]
    tablas = tablas_pequenas(procesados, corte)
    salidas = []
    for nombre, tabla in tablas.items():
        ruta = carpeta / "data" / "processed" / f"{nombre}.parquet"
        tabla.to_parquet(ruta, index=False)
        salidas.append({"tabla": nombre, "sha256": "0" * 64 if huella_distinta else huella(ruta)})
    (carpeta / "informes" / "transformacion-datos.json").write_text(json.dumps(
        {"resultado": {"estado": estado_transformacion}, "salidas": salidas}), encoding="utf-8")
    (carpeta / "informes" / "analisis-exploratorio__real_presupuesto_2025.json").write_text(json.dumps(
        {"resultado": {"estado": "OK"}}), encoding="utf-8")
    return apuntes


# =====================================================================================================================
# 3. Lo que se espera en el caso pequeño, calculado con bucles sobre los apuntes
# =====================================================================================================================

def esperado(apuntes):
    """Las cifras del caso pequeño que la revisión compara con el script."""
    e = {"total": sum(Decimal(f"{x['importe']:.2f}") for x in apuntes)}
    gasto = {}
    for x in apuntes:
        if x["centro_coste"] is not None:
            f = x["fecha_contabilizacion"]
            gasto[(x["clase_coste"], f.year, f.month)] = gasto.get((x["clase_coste"], f.year, f.month), 0.0) + x[
                "importe"]
    # Pregunta 5: el coste por MWh del año, con el gasto de marzo de 2024 en el acumulado
    g_q = {}
    for anio in (2024, 2025):
        g = sum(v for (c, a, m), v in gasto.items() if a == anio)
        g_q[anio] = (g, sum(mwh_real(anio, m) for m in range(1, 13)))
        e[f"coste_mwh_{anio}"] = g / g_q[anio][1]
    # La subida partida en el orden de R4 (reglas 1.9, apartado 6): producir distinto con el gasto de 2024; gastar
    # distinto con los MWh de 2025
    (g0, q0), (g1, q1) = g_q[2024], g_q[2025]
    e["subida_por_producir"] = g0 / q1 - g0 / q0
    e["subida_por_gastar"] = (g1 - g0) / q1
    # Pregunta 3 y cifra que mide valor: cada desviación sin signo por clase, centro y mes de 2025
    presupuesto = {(r["clase_coste"], r["fecha_mes"].month): r["importe"] for r in
                   presupuesto_gasto().to_dict("records") if r["fecha_mes"].year == 2025}
    depende = no_depende = volumen = dias_de_mas = dias_de_mas_con_signo = bajo_umbral = 0.0
    for (clase, m), pres in presupuesto.items():
        real = gasto.get((clase, 2025, m), 0.0)
        if clase in ("CL01", "CL02", "CL03", "CL04"):
            tarifa = {"CL01": TARIFA_ENRESA, "CL02": TARIFA_ECOTASA, "CL04": TARIFA_COMBUSTIBLE}.get(clase)
            flexible = (tarifa * mwh_real(2025, m) if tarifa else pres / mwh_presupuestados(2025, m) *
                        mwh_real(2025, m))
            # R5 (reglas 1.8): el volumen de los días de parada de más de la recarga depende de la gestión. Son los
            # MWh de esos días a 0,90, por la tarifa o, en el impuesto, por el 7 % y el precio presupuestado del mes
            de_mas = max(0, PARADA.get((2025, m), 0) - PARADA_PRESUPUESTADA.get((2025, m), 0))
            por_mwh = tarifa if tarifa else pres / mwh_presupuestados(2025, m)
            parte = -por_mwh * de_mas * 24 * 1000 * 0.9
            dias_de_mas += abs(parte)
            dias_de_mas_con_signo += parte
            volumen += abs(flexible - pres - parte)
            if clase == "CL04":
                depende += abs(real - flexible)
            else:
                no_depende += abs(real - flexible)
        elif clase == "CL11" or (clase == "CL13" and m >= 11):
            continue
        elif clase in ("CL05", "CL06"):
            no_depende += abs(real - pres)
        else:
            depende += abs(real - pres)
            # El rango (R5, reglas 1.9): los fijos que dependen y no pasan el umbral de R1
            if not (abs(real - pres) > 0.05 * abs(pres) and abs(real - pres) > 100000):
                bajo_umbral += abs(real - pres)
    # R5 (reglas 1.11): la eficiencia y el volumen de los días de más tienen la misma causa: van en neto y sin signo
    depende += abs(3850000 + dias_de_mas_con_signo) + 630000
    e["volumen"] = volumen
    e["volumen_dias_de_mas"] = dias_de_mas
    e["pct_gestion"] = 100 * depende / (depende + no_depende + volumen)
    e["pct_gestion_rango"] = 100 * (depende - bajo_umbral) / (depende + no_depende + volumen - bajo_umbral)
    # Pregunta 6: el factor de carga real de los 24 meses y el total de cada escenario por la fórmula del año
    factor = sum(mwh_real(a, m) for a, m in MESES) / (1000 * sum(horas(a, m, PARADA) for a, m in MESES))
    mwh_2026 = 1000 * factor * sum(horas(2026, m, {}) for m in range(1, 13))
    om = 1.02 * sum(v for (c, a, m), v in gasto.items() if a == 2025 and c in ("CL07", "CL08", "CL09"))
    comun = ((TARIFA_ENRESA + TARIFA_ECOTASA + TARIFA_COMBUSTIBLE) * mwh_2026 + om + CSN_2026
             + 12 * IMPUESTO_COMBUSTIBLE_MES + 12 * CUOTA_REV2025)
    pendiente = (420e6 - 140e6) + (99e6 - 33e6) + (30e6 - 6e6) + 30e6
    impuesto = TIPO_IMPUESTO * PRECIO_2026 * mwh_2026
    e["factor"] = factor
    e["total_base"] = comun + impuesto + pendiente / 4
    e["total_prorroga"] = comun + impuesto + pendiente / 9
    e["total_prorroga_sin_ivpee"] = comun + pendiente / 9
    return e


def revisar(r, e):
    """Lo que tiene que dar el script en el caso pequeño. Devuelve la lista de lo que no da."""
    malos = []

    def ver(condicion, texto):
        if not condicion:
            malos.append(texto)

    # Pregunta 1: los 24 meses cerrados y el total cuadrado con los ficheros
    ver(cifra(r, "P1", "meses_cerrados") == 24, f"P1 meses cerrados {cifra(r, 'P1', 'meses_cerrados')} y no 24")
    ver(cerca(cifra(r, "P1", "total_extracto"), e["total"]), "P1 total del extracto")
    ver(propia(r, "P1", "ningun_apunte_de_gasto_sin_objeto"), "P1 hay un apunte de gasto sin objeto")
    # Pregunta 2: ningún saldo y el ajuste con prorrateo hasta el mes de la baja
    ver(cifra(r, "P2", "elementos_mes_con_saldo") == 0, "P2 elementos con saldo")
    ver(cifra(r, "P2", "elementos_mes") == 168, "P2 elementos y meses distintos de 168")
    ver(cifra(r, "P2", "pares_contable_distinta") == 0, "P2 contable distinta de la tabla")
    ver(cerca(cifra(r, "P2", "subida_ajuste_prorrateo"), 699387.50), "P2 subida del ajuste con prorrateo")
    fila = next(x for x in pregunta(r, "P2")["detalle"]["por_activo_anio"] if x["activo"] == "REV2025")
    ver(cerca(fila["fiscal_prorrateo"], 59325.0), "P2 la revisión de 2025 toma más de dos meses del 3 %")
    ver(propia(r, "P2", "revision_anterior_de_baja_en_su_recarga"), "P2 revisión anterior sin baja en su recarga")
    # Pregunta 3: las siete combinaciones, cuatro al centro y tres con la recarga
    ver(cifra(r, "P3", "pasan_umbral") == 7, f"P3 pasan {cifra(r, 'P3', 'pasan_umbral')} y no 7")
    ver(cifra(r, "P3", "al_centro") == 4, f"P3 al centro {cifra(r, 'P3', 'al_centro')} y no 4")
    ver(cifra(r, "P3", "con_la_recarga") == 3, "P3 con la recarga distinto de 3")
    ver(cerca(cifra(r, "P3", "precio_impuesto_7"), 375600.0), "P3 precio del impuesto del 7 %")
    ver(pregunta(r, "P3")["detalle"]["al_centro_por_responsable"] == {"Director de administración": 1,
                                                                      "Jefe de mantenimiento": 3},
        "P3 reparto por responsable")
    ver(propia(r, "P3", "volumen_mas_precio_da_la_total"), "P3 volumen más precio no da la total")
    # Pregunta 4: la recarga de 2025, con la energía aparte
    ver(cerca(cifra(r, "P4", "desviacion_recarga"), 4480000.0), "P4 desviación de la recarga")
    ver(cerca(cifra(r, "P4", "eficiencia"), 3850000.0), "P4 eficiencia")
    ver(cerca(cifra(r, "P4", "coste_por_dia"), 630000.0), "P4 coste por día")
    ver(cifra(r, "P4", "dias_reales") == 42, "P4 días reales distintos de 42")
    ver(cerca(cifra(r, "P4", "energia_no_producida_mwh"), 151200.0), "P4 energía no producida")
    ver(cerca(cifra(r, "P4", "valor_energia_no_producida"), 9072000.0), "P4 valor de la energía no producida")
    ver(propia(r, "P4", "dias_de_la_parada_fechada_igual_a_la_operacion"), "P4 días fechados frente a la operación")
    # Pregunta 5: el coste del año con los totales y marzo de 2024 sin cifra mensual
    ver(cerca(cifra(r, "P5", "coste_mwh_2024"), e["coste_mwh_2024"], 1e-9), "P5 coste por MWh de 2024")
    ver(cerca(cifra(r, "P5", "coste_mwh_2025"), e["coste_mwh_2025"], 1e-9), "P5 coste por MWh de 2025")
    marzo = next(x for x in pregunta(r, "P5")["detalle"]["meses"] if x["mes"] == "2024-03")
    ver(marzo["coste_mwh"] is None, f"P5 marzo de 2024 con coste por MWh {marzo['coste_mwh']}")
    for nombre in ("subida_por_producir", "subida_por_gastar"):
        ver(any(c["nombre"] == nombre for c in pregunta(r, "P5")["cifras"]) and cerca(
            cifra(r, "P5", nombre), e[nombre], 1e-9), f"P5 {nombre}")
    # Pregunta 6: el factor de carga real, cada escenario y sus tres comprobaciones
    ver(cerca(cifra(r, "P6", "factor_carga"), e["factor"], 1e-12), "P6 factor de carga")
    for escenario in ("base", "prorroga", "prorroga_sin_ivpee"):
        ver(cerca(cifra(r, "P6", f"total_{escenario}"), e[f"total_{escenario}"]), f"P6 total {escenario}")
    for nombre in ("reparto_por_horas_del_mes", "om_sobre_el_real_de_2025", "solo_cambian_las_entradas_del_escenario"):
        ver(propia(r, "P6", nombre), f"P6 {nombre}")
    # La cifra que mide valor, con el signo quitado por mes, y la desviación de volumen al lado
    ver(cerca(cifra(r, "VALOR", "pct_gestion"), e["pct_gestion"], 1e-9),
        f"VALOR {cifra(r, 'VALOR', 'pct_gestion')} y no {e['pct_gestion']}")
    ver(cerca(cifra(r, "VALOR", "volumen"), e["volumen"]), "VALOR volumen")
    ver(any(c["nombre"] == "volumen_dias_de_mas" for c in pregunta(r, "VALOR")["cifras"]) and cerca(
        cifra(r, "VALOR", "volumen_dias_de_mas"), e["volumen_dias_de_mas"]), "VALOR volumen de los días de más")
    ver(any(c["nombre"] == "pct_gestion_rango" for c in pregunta(r, "VALOR")["cifras"]) and cerca(
        cifra(r, "VALOR", "pct_gestion_rango"), e["pct_gestion_rango"], 1e-9), "VALOR rango sin los fijos bajo el umbral")
    # Las validaciones del método que no se pueden calcular sin escribir: ninguna en falso
    ver(all(v is not False for v in r["validaciones_calculo"].values()), "validaciones del cálculo en falso")
    return malos


# =====================================================================================================================
# 4. Las partes de la prueba
# =====================================================================================================================

def probar_codigo():
    """El script existe, no lleva comprobaciones con su resultado escrito y no importa otros scripts del caso."""
    comprobar(SCRIPT.exists(), f"no existe {SCRIPT.relative_to(CASO)}")
    if not SCRIPT.exists():
        return False
    codigo = SCRIPT.read_text(encoding="utf-8")
    escritas = re.findall(r'"[^"\n]+"\s*:\s*(?:True|False)\b|\[\s*"[^"\n]+"\s*\]\s*=\s*(?:True|False)\b', codigo)
    comprobar(not escritas, f"comprobaciones con el resultado escrito: {escritas[:3]}")
    importa = re.findall(r"^\s*(?:import|from)\s+(\S*(?:0[1-5]_|scripts)\S*)", codigo, re.M)
    comprobar(not importa, f"importa otros scripts del caso: {importa}")
    comprobar("if __name__ == \"__main__\":" in codigo, "el trabajo no está dentro de __main__")
    return True


def calcular_sobre(modulo, carpeta):
    """Lee el caso de esa carpeta y calcula con el módulo dado, sin escribir nada, a la fecha de cierre que dan sus
    extractos (reglas 1.10, §5)."""
    tablas, sumas, _ = modulo.leer_entradas(carpeta)
    return modulo.calcular(tablas, sumas, modulo.fecha_cierre.fecha_de_cierre(carpeta / "data" / "raw"))


def probar_calculo(modulo):
    """El caso pequeño bueno da lo esperado y el control no dispara."""
    apuntes = escribir_caso(TMP / "bueno")
    r = calcular_sobre(modulo, TMP / "bueno")
    malos = revisar(r, esperado(apuntes))
    for m in malos:
        comprobar(False, f"caso pequeño: {m}")
    # Las dos ejecuciones seguidas dan lo mismo
    comprobar(json.dumps(r, sort_keys=True, default=str) == json.dumps(calcular_sobre(modulo, TMP / "bueno"),
                                                                      sort_keys=True, default=str),
              "dos ejecuciones seguidas no dan lo mismo")
    return r


MUTANTES = {
    "P2 la revisión toma el 3 % del año entero": [
        ("maxima = coste * coeficiente_maximo * meses / 12", "maxima = coste * coeficiente_maximo")],
    "P3 el umbral frente al presupuesto estático": [
        ('t["desviacion_flexible"].abs() > UMBRAL_PCT * t["flexible"].abs()',
         't["desviacion"].abs() > UMBRAL_PCT * t["presupuesto"].abs()'),
        ('t["desviacion_flexible"].abs() > UMBRAL_EUR', 't["desviacion"].abs() > UMBRAL_EUR')],
    "P3 el mantenimiento en parada pedido al centro": [
        ('(t["clase_coste"] == CL_MANT_PARADA) | revision_de_la_recarga', "revision_de_la_recarga")],
    "P4 los días hasta el primer día de marcha": [
        ('fin = ultimo["mes"].to_timestamp().date() + timedelta(days=int(ultimo["dias_parada"]) - 1)',
         'fin = ultimo["mes"].to_timestamp().date() + timedelta(days=int(ultimo["dias_parada"]))')],
    "P4 la energía sumada a la desviación": [
        ("desviacion = eficiencia + coste_dia", "desviacion = eficiencia + coste_dia + valor_energia")],
    "P5 marzo de 2024 con cero o infinito": [
        ('"coste_mwh": gasto / mwh if mwh > 0 else None', '"coste_mwh": gasto / mwh if mwh >= 0 else None')],
    "P5 el año como media de los meses": [
        ("coste_anio = gasto_anio / mwh_anio",
         'coste_anio = float(np.mean([x["coste_mwh"] for x in meses_anio if x["coste_mwh"] is not None]))')],
    "P6 el año repartido entre doce": [
        ("importe = TARIFAS[clase] * mwh[i]", "importe = TARIFAS[clase] * sum(mwh) / 12")],
    "P6 la operación y el mantenimiento sobre el presupuesto de 2025": [
        ("importe = real_om[(clase, mes)] * SUBIDA_OM", "importe = pres_om[(clase, mes)] * SUBIDA_OM")],
    "P6 una fórmula que cambia de un escenario a otro": [
        ("importe = real_om[(clase, mes)] * SUBIDA_OM",
         'importe = real_om[(clase, mes)] * (SUBIDA_OM if escenario == "base" else 1.03)')],
    "VALOR el signo quitado por año": [
        ('NIVEL_SIN_SIGNO = ("clase_coste", "centro_coste", "mes")',
         'NIVEL_SIN_SIGNO = ("clase_coste", "centro_coste")')],
    "VALOR el volumen de los días de más fuera de la gestión": [
        ('dias_neto = abs(tipos["recarga_eficiencia_con_signo"] + tipos["volumen_dias_de_mas_con_signo"])',
         'dias_neto = tipos["recarga_eficiencia"]')],
    "VALOR los días de más contados dos veces": [
        ('dias_neto = abs(tipos["recarga_eficiencia_con_signo"] + tipos["volumen_dias_de_mas_con_signo"])',
         'dias_neto = tipos["recarga_eficiencia"] + tipos["volumen_dias_de_mas"]')],
    "P5 la subida partida en el orden al revés": [
        ('subida_por_producir = primero["gasto"] / ultimo["mwh"] - primero["coste_mwh"]',
         'subida_por_producir = ultimo["coste_mwh"] - ultimo["gasto"] / primero["mwh"]')],
    "VALOR el rango que deja el total entero": [
        ("rango = 100 * (depende - bajo_umbral) / (total - bajo_umbral)",
         "rango = 100 * (depende - bajo_umbral) / total")],
}


def probar_rojos(modulo):
    """Cada mutante y cada variante de los datos tiene que hacer fallar la revisión."""
    codigo = SCRIPT.read_text(encoding="utf-8")
    apuntes = generar()
    e = esperado(apuntes)
    for nombre, cambios in MUTANTES.items():
        texto = codigo
        for viejo, nuevo in cambios:
            comprobar(texto.count(viejo) == 1, f"mutante «{nombre}»: el texto a cambiar no está una sola vez")
            texto = texto.replace(viejo, nuevo)
        ruta = TMP / f"mutante_{len(nombre)}_{abs(hash(nombre)) % 10000}.py"
        ruta.write_text(texto, encoding="utf-8")
        try:
            malos = revisar(calcular_sobre(cargar(ruta, "mutante"), TMP / "bueno"), e)
        except (FileNotFoundError, ImportError, SyntaxError) as error:
            # Un mutante que no llega a ejecutarse no prueba nada: es un fallo de la prueba, no un rojo cazado
            comprobar(False, f"el mutante «{nombre}» no se pudo ejecutar: {type(error).__name__}: {error}")
            malos = []
        except Exception as error:      # un mutante que revienta al calcular también queda cazado
            malos = [f"{type(error).__name__}"]
        comprobar(bool(malos), f"el mutante «{nombre}» pasa la revisión: no está cazado")
        print(f"  rojo cazado · {nombre}: {malos[0] if malos else 'NO'}")
    # Las variantes de los datos: la revisión que pasa con los datos buenos falla con ellas
    marzo_2025 = next(x["id_apunte"] for x in apuntes if x["clase_coste"] == "CL08"
                      and x["fecha_contabilizacion"] == date(2025, 3, 20))
    variantes = {"P1 un mes al que le falta un apunte": {"quitar_del_procesado": marzo_2025},
                 "P1 un mes sin la dozava del CSN": {"variante": "sin_csn"},
                 "P2 una revisión anterior que no se da de baja el mes de la recarga": {"variante": "sin_baja"},
                 "control: un apunte de gasto sin objeto": {"variante": "sin_objeto"}}
    for nombre, opciones in variantes.items():
        carpeta = TMP / "variante"
        escribir_caso(carpeta, **opciones)
        r = calcular_sobre(modulo, carpeta)
        malos = revisar(r, e)
        comprobar(bool(malos), f"la variante «{nombre}» pasa la revisión: no está cazada")
        print(f"  rojo cazado · {nombre}: {malos[0] if malos else 'NO'}")
        if nombre.startswith("P1"):
            comprobar(cifra(r, "P1", "meses_cerrados") == 23, f"«{nombre}»: no deja 23 meses cerrados")
    # La comprobación de que la recarga no se cuenta dos veces tiene que poder dar rojo: con la recarga contada también
    # en los fijos que dependen de la gestión, sale en falso (antes estaba escrita de forma que no podía fallar)
    codigo_doble = codigo.replace('~variable & ~fuera & ~t["clase_coste"].isin(FIJOS_NO_DEPENDEN)',
                                  '~variable & ~t["clase_coste"].isin(FIJOS_NO_DEPENDEN)')
    comprobar(codigo_doble != codigo, "no está el texto que cuenta los fijos sin la recarga")
    ruta = TMP / "mutante_recarga_dos_veces.py"
    ruta.write_text(codigo_doble, encoding="utf-8")
    r = calcular_sobre(cargar(ruta, "mutante"), TMP / "bueno")
    comprobar(propia(r, "VALOR", "la_recarga_no_se_cuenta_dos_veces") is False,
              "la comprobación de la recarga contada dos veces no da rojo con la recarga en los fijos")
    print(f"  rojo cazado · la recarga contada dos veces: "
          f"{propia(r, 'VALOR', 'la_recarga_no_se_cuenta_dos_veces')}")
    # El control que no debe disparar con los datos buenos sí dispara con el apunte sin objeto
    escribir_caso(TMP / "variante", variante="sin_objeto")
    r = calcular_sobre(modulo, TMP / "variante")
    comprobar(propia(r, "P1", "ningun_apunte_de_gasto_sin_objeto") is False,
              "el control de apuntes sin objeto no dispara con uno sin objeto")


def probar_aviso_repartos(modulo):
    """Los dos repartos de la subida del MWh (por partidas y por causa) pueden redondear igual: el informe lo avisa con
    tres decimales solo cuando pasa (03/12/2026). Las cifras de cada caso se escriben aquí, no se leen del JSON."""
    funcion = getattr(modulo, "aviso_repartos_iguales", None)
    comprobar(funcion is not None, "falta la función aviso_repartos_iguales en el script")
    if funcion is None:
        return
    # Las cifras reales del 03/12: Enresa 1,037 y producir menos 1,036 redondean las dos a 1,04
    texto = funcion(1.0372526308276644, 2.4132876881716374, 1.035569425514403, 2.414970893484891)
    comprobar("1,037 €" in texto and "1,036 €" in texto and "casualidad" in texto,
              f"con los dos repartos iguales al redondear no da el aviso con tres decimales: «{texto}»")
    comprobar(", y " not in texto, "el aviso lleva «, y»")
    # Repartos que no se parecen: ningún aviso
    comprobar(funcion(0.5, 2.95, 1.04, 2.41) == "", "da el aviso con dos repartos que no redondean igual")
    # Iguales al tercer decimal pero no al segundo por un redondeo frontera: 1,045 y 1,044 dan 1,05 y 1,04, sin aviso
    comprobar(funcion(1.045, 2.405, 1.044, 2.406) == "", "da el aviso con dos repartos que redondean distinto")


CORTE_NOVIEMBRE = (2025, 11)


def probar_cierre_a_mitad_de_anio(modulo):
    """El cierre de noviembre de 2025 (reglas 1.10, §5): la fecha sale del último extracto; lo anual espera a diciembre.

    - 23 meses cerrados, los del calendario hasta el 30/11/2025;
    - la conciliación con la amortización fiscal solo mira 2024, el único año cerrado, y no da ningún par distinto;
    - la subida del coste por MWh compara enero a noviembre de los dos años, calculada aquí con bucles;
    - el presupuesto de 2026 no se calcula: va sin cifras, con su motivo y sin filas;
    - el script ejecutado deja fecha_datos 2025-11-30 y su informe;
    - con un extracto de 2026 en data/raw/, para: el ciclo de 2026 necesita su presupuesto y sus paradas.
    """
    carpeta = TMP / "noviembre"
    escribir_caso(carpeta, corte=CORTE_NOVIEMBRE)
    fc = getattr(modulo, "fecha_cierre", None)
    comprobar(fc is not None, "el script no usa el módulo fecha_cierre")
    if fc is None:
        return
    comprobar(fc.fecha_de_cierre(carpeta / "data" / "raw") == date(2025, 11, 30), "noviembre: la fecha no es el 30/11")
    try:
        r = calcular_sobre(modulo, carpeta)
    except Exception as error:      # un cálculo que revienta con noviembre también es rojo
        comprobar(False, f"noviembre: el cálculo falla con {type(error).__name__}: {error}")
        return
    comprobar(cifra(r, "P1", "meses_cerrados") == 23, f"noviembre: {cifra(r, 'P1', 'meses_cerrados')} meses cerrados")
    anios = sorted({x["anio"] for x in pregunta(r, "P2")["detalle"]["por_activo_anio"]})
    comprobar(anios == [2024], f"noviembre: la conciliación fiscal mira {anios} y no solo 2024")
    comprobar(cifra(r, "P2", "pares_contable_distinta") == 0, "noviembre: pares de amortización distintos")
    comprobar(propia(r, "P2", "amortizacion_del_extracto_igual_a_la_tabla"),
              "noviembre: la amortización de 2025, a medias, se compara con la tabla fiscal del año")
    # La subida con los mismos meses de los dos años, enero a noviembre, con bucles sobre los apuntes
    apuntes = [x for x in generar() if (x["fecha_contabilizacion"].year, x["fecha_contabilizacion"].month)
               <= CORTE_NOVIEMBRE]
    coste = {}
    for anio in (2024, 2025):
        gasto = sum(x["importe"] for x in apuntes if x["centro_coste"] is not None
                    and x["fecha_contabilizacion"].year == anio and x["fecha_contabilizacion"].month <= 11)
        coste[anio] = gasto / sum(mwh_real(anio, m) for m in range(1, 12))
    comprobar(cerca(cifra(r, "P5", "subida_coste_mwh"), coste[2025] - coste[2024], 1e-9),
              f"noviembre: subida {cifra(r, 'P5', 'subida_coste_mwh')} y no {coste[2025] - coste[2024]} con los "
              "mismos meses")
    p6 = pregunta(r, "P6")
    comprobar(all(x["valor"] is None for x in p6["cifras"]) and bool(p6.get("sin_calcular")),
              "noviembre: el presupuesto de 2026 se calcula sin el año cerrado")
    comprobar(r["presupuesto_2026"]["filas"] == [], "noviembre: deja filas del presupuesto de 2026")
    comprobar(all(v is not False for v in r["validaciones_calculo"].values()), "noviembre: validaciones en falso")
    # El script ejecutado de verdad
    p = ejecutar(carpeta)
    comprobar(p.returncode == 0, f"noviembre: la ejecución sale con {p.returncode}: {(p.stdout + p.stderr)[-600:]}")
    ruta = carpeta / "informes" / "indicadores.json"
    if ruta.exists():
        d = json.loads(ruta.read_text(encoding="utf-8"))
        comprobar(d.get("fecha_datos") == "2025-11-30", f"noviembre: fecha_datos {d.get('fecha_datos')}")
        md = (carpeta / "informes" / "indicadores.md").read_text(encoding="utf-8")
        comprobar("## Pregunta 6" in md and ", y " not in md, "noviembre: el informe sin la pregunta 6 o con «, y»")
    # Un extracto de 2026: el ciclo de 2026 no está preparado, así que para
    escribir_caso(TMP / "parada", extra_raw=["extracto_202601.csv"])
    p = ejecutar(TMP / "parada")
    d = json.loads((TMP / "parada" / "informes" / "indicadores.json").read_text(encoding="utf-8"))
    comprobar(p.returncode == 1 and d["resultado"]["estado"] == "PARADO", "no para con un extracto de 2026")


def ejecutar(carpeta):
    """Ejecuta el script en un proceso aparte, con -W error, sobre esa carpeta."""
    return subprocess.run([sys.executable, "-W", "error", str(SCRIPT), "--caso", str(carpeta)],
                          capture_output=True, text=True, encoding="utf-8")


def probar_ejecucion():
    """El script ejecutado de verdad deja su JSON y su informe; y para cuando la fase anterior no vale."""
    escribir_caso(TMP / "bueno")
    p = ejecutar(TMP / "bueno")
    comprobar(p.returncode == 0, f"la ejecución sobre el caso pequeño sale con {p.returncode}: {p.stderr[-800:]}")
    ruta_json, ruta_md = TMP / "bueno" / "informes" / "indicadores.json", TMP / "bueno" / "informes" / "indicadores.md"
    comprobar(ruta_json.exists() and ruta_md.exists(), "falta el JSON o el informe")
    if ruta_json.exists() and ruta_md.exists():
        texto = ruta_json.read_text(encoding="utf-8")
        comprobar("NaN" not in texto and "Infinity" not in texto, "el JSON lleva NaN o Infinity")
        d = json.loads(texto)
        comprobar(d.get("fecha_datos") == "2025-12-31", "el JSON no lleva fecha_datos 2025-12-31")
        comprobar(d["resultado"]["estado"] in ("OK", "AVISO"), f"estado {d['resultado']['estado']}")
        comprobar(all(v is not False for v in d["validaciones"].values()), "alguna validación en falso")
        # R9 (reglas 1.7) fija el mes de la baja como fin del servicio: no queda ninguna pregunta pendiente
        comprobar(not any(x["id"] == "P-01" for x in d["pendientes"]),
                  "abre la pregunta P-01 sobre el fin del servicio, que R9 ya contesta")
        p2 = next(p for p in d["preguntas"] if p["id"] == "P2")
        comprobar(p2["estado"] == "OK", f"la pregunta 2 sale en {p2['estado']} y no en OK")
        comprobar("lectura_hasta_el_fin_de_amortizacion" in p2["detalle"],
                  "falta la otra lectura del ajuste en el detalle de la pregunta 2")
        md = ruta_md.read_text(encoding="utf-8")
        comprobar("pregunta para la persona responsable" not in md,
                  "el informe deja una pregunta para la persona responsable sobre el fin del servicio")
        posiciones = [md.find(f"## {a}") for a in APARTADOS]
        comprobar(all(x >= 0 for x in posiciones) and posiciones == sorted(posiciones),
                  f"apartados del informe que faltan o desordenados: "
                  f"{[a for a, x in zip(APARTADOS, posiciones) if x < 0]}")
        comprobar(", y " not in md, "el informe lleva «, y»")
        # La cifra que mide valor es una suma sin signo: el informe da al lado la desviación neta
        comprobar("desviación neta" in md, "el informe no da la desviación neta al lado de la cifra que mide valor")
    for nombre, opciones in {"transformación en ERROR": {"estado_transformacion": "ERROR"},
                             "huella distinta": {"huella_distinta": True}}.items():
        escribir_caso(TMP / "parada", **opciones)
        p = ejecutar(TMP / "parada")
        d = json.loads((TMP / "parada" / "informes" / "indicadores.json").read_text(encoding="utf-8"))
        comprobar(p.returncode == 1 and d["resultado"]["estado"] == "PARADO", f"no para con {nombre}")


# =====================================================================================================================
# 5. Con --datos: el JSON real frente a una segunda vía sin pandas para sumar
# =====================================================================================================================

def leer(nombre):
    """Una tabla de data/processed/ como lista de diccionarios, con pyarrow."""
    return pq.read_table(CASO / "data" / "processed" / f"{nombre}.parquet").to_pylist()


def probar_real():
    """Rehace las cifras del JSON real por otro camino y las compara."""
    d = json.loads((CASO / "informes" / "indicadores.json").read_text(encoding="utf-8"))
    comprobar(d["resultado"]["estado"] in ("OK", "AVISO"), f"el JSON real está en {d['resultado']['estado']}")
    # La tabla de la cifra que mide valor en indicadores.md suma su total, y la cifra va como porcentaje (D3 y D4)
    md = (CASO / "informes" / "indicadores.md").read_text(encoding="utf-8")
    bloque = md[md.find("| Tipo de desviación, sin signo |"):]
    filas_md = [x for x in bloque.split("\n")[2:] if x.startswith("|")]
    euros = [Decimal(x.rsplit("|", 2)[1].strip().replace("€", "").strip().replace(".", "").replace(",", "."))
             for x in filas_md if not x.startswith("| Total")]
    total_md = next((x for x in filas_md if x.startswith("| Total")), "")
    total = next(c["valor"] for p in d["preguntas"] if p["id"] == "VALOR" for c in p["cifras"] if c["nombre"] == "total_sin_signo")
    comprobar(euros and abs(sum(euros) - Decimal(str(round(total)))) <= len(euros),
              f"indicadores.md: las filas de la tabla de la cifra que mide valor suman {sum(euros)} y el total es {round(total)}")
    comprobar("de cada 100" not in md, "indicadores.md escribe la cifra que mide valor como «€ de cada 100» y no como porcentaje")
    trans = json.loads((CASO / "informes" / "transformacion-datos.json").read_text(encoding="utf-8"))
    suyas = {s["tabla"]: s["sha256"] for s in trans["salidas"]}
    for t in TABLAS:
        comprobar(huella(CASO / "data" / "processed" / f"{t}.parquet") == suyas[t], f"huella distinta de {t}")
    vias = []

    def via(nombre, json_valor, segunda, tolerancia=0.005):
        vias.append(nombre)
        comprobar(cerca(json_valor, segunda, tolerancia), f"--datos {nombre}: JSON {json_valor} y otra vía {segunda}")
        print(f"  {nombre}: JSON {json_valor} · otra vía {segunda}")

    # 5.1 El total de los 24 extractos, con Decimal sobre los CSV de SAP de data/raw/
    total = Decimal(0)
    ficheros = sorted((CASO / "data" / "raw").glob("extracto_*.csv"))
    for f in ficheros:
        with open(f, encoding="utf-8", newline="") as h:
            total += sum(Decimal(x["importe"]) for x in csv.DictReader(h))
    comprobar(len(ficheros) == 24, f"{len(ficheros)} ficheros de SAP")
    via("total de los 24 extractos", cifra(d, "P1", "total_extracto"), total)
    referencia = json.loads((CASO / "tests" / "cifras_de_referencia.json").read_text(encoding="utf-8"))
    comprobar(Decimal(referencia["extracto"]["suma_importe"]) == total, "el total no es el de las cifras de referencia")

    ext = leer("hechos_extracto")
    activos = {a["activo"]: a for a in leer("dim_activo")}
    # 5.2 El ajuste fiscal con prorrateo: meses desde el siguiente al alta hasta el de la baja (CL14) o el fin
    baja = {x["activo"]: x["fecha_contabilizacion"] for x in ext if x["clase_coste"] == "CL14"}
    contable = {}
    for x in ext:
        if x["clase_coste"] in ("CL12", "CL13"):
            k = (x["activo"], x["fecha_contabilizacion"].year)
            contable[k] = contable.get(k, Decimal(0)) + Decimal(f"{x['importe']:.2f}")
    subida = Decimal(0)
    fiscal_tabla = sorted(leer("hechos_amortizacion_fiscal"), key=lambda x: (x["activo"], x["ejercicio"]))
    acumulada = {}
    for fila in fiscal_tabla:
        a = activos[fila["activo"]]
        if fila["activo"] not in acumulada:
            pend = a["pendiente_1_1_2024"]
            previa_c = Decimal(f"{a['coste']:.2f}") - Decimal(f"{pend:.2f}") if pend == pend and pend is not None \
                else Decimal(0)
            fa = a["fiscal_acumulada_1_1_2024"]
            previa_f = Decimal(f"{fa:.2f}") if fa == fa and fa is not None else Decimal(0)
            acumulada[fila["activo"]] = [previa_c, previa_f]
        alta, fin = a["fecha_alta"], baja.get(fila["activo"], a["fecha_fin_amortizacion"])
        meses = sum(1 for m in range(1, 13) if (alta.year, alta.month) < (fila["ejercicio"], m) <= (fin.year, fin.month))
        c = contable.get((fila["activo"], fila["ejercicio"]), Decimal(0))
        acumulada[fila["activo"]][0] += c
        maxima = Decimal(f"{a['coste']:.2f}") * Decimal("0.03") * meses / 12
        fiscal = max(Decimal(0), min(c, maxima, acumulada[fila["activo"]][0] - acumulada[fila["activo"]][1]))
        acumulada[fila["activo"]][1] += fiscal
        subida += Decimal(f"{fila['fiscal']:.2f}") - fiscal
    via("subida del ajuste fiscal con prorrateo", cifra(d, "P2", "subida_ajuste_prorrateo"), subida)

    # 5.3 Las combinaciones sobre el umbral, con numpy: real por clase, centro y mes de 2025 sumado con np.add.at
    oper = {(x["mes"].year, x["mes"].month): x for x in leer("hechos_operacion")}
    pres = [x for x in leer("hechos_presupuesto_gasto") if x["fecha_mes"].year == 2025]
    claves = {(x["clase_coste"], x["centro_coste"], x["fecha_mes"].month): i for i, x in enumerate(pres)}
    real = np.zeros(len(pres))
    indices = [claves[(x["clase_coste"], x["centro_coste"], x["fecha_contabilizacion"].month)] for x in ext
               if x["centro_coste"] is not None and x["fecha_contabilizacion"].year == 2025]
    importes = [x["importe"] for x in ext if x["centro_coste"] is not None and x["fecha_contabilizacion"].year == 2025]
    np.add.at(real, np.array(indices), np.array(importes))
    presupuesto = np.array([x["importe"] for x in pres])
    clase = np.array([x["clase_coste"] for x in pres])
    mes = np.array([x["fecha_mes"].month for x in pres])
    mwh = np.array([oper[(2025, m)]["mwh_brutos"] for m in mes])
    parada_pres = {9: 16, 10: 19}
    mwh_pres = np.array([1000 * (monthrange(2025, m)[1] - parada_pres.get(m, 0)) * 24 * 0.9 for m in mes])
    tarifa = np.array([{"CL01": 10.2564, "CL02": 6.65, "CL04": 6.1}.get(c, 0.0) for c in clase])
    flexible = np.where(tarifa > 0, tarifa * mwh, np.where(clase == "CL03", presupuesto / np.where(
        mwh_pres > 0, mwh_pres, 1) * mwh, presupuesto))
    desviacion = real - flexible
    pasan = (np.abs(desviacion) > 0.05 * np.abs(flexible)) & (np.abs(desviacion) > 100000)
    via("combinaciones sobre el umbral", cifra(d, "P3", "pasan_umbral"), int(pasan.sum()), 0.5)
    via("precio del impuesto del 7 %", cifra(d, "P3", "precio_impuesto_7"), float(desviacion[clase == "CL03"].sum()))

    # 5.4 La desviación de la recarga de 2025: sus cargos menos el presupuesto de su proyecto, días de la operación
    elementos = {x["elemento_pep"]: x for x in leer("dim_elemento_pep")}
    coste = sum(Decimal(f"{x['importe']:.2f}") for x in ext if x["clase_coste"] == "CL10" and
                elementos[x["elemento_pep"]]["proyecto"] == "REC2025")
    presupuesto_rec = Decimal(f"{elementos['REC2025-MANT']['presupuesto_vida_proyecto']:.2f}")
    via("desviación de la recarga", cifra(d, "P4", "desviacion_recarga"), coste - presupuesto_rec)
    dias = sum(oper[(2025, m)]["dias_parada"] for m in range(1, 13))
    por_dia = presupuesto_rec / 35
    via("eficiencia de la recarga", cifra(d, "P4", "eficiencia"), (dias - 35) * por_dia)

    # 5.5 El coste por MWh de 2025: el gasto de los centros entre los MWh del año
    gasto_2025 = float(sum(importes))
    mwh_2025 = sum(oper[(2025, m)]["mwh_brutos"] for m in range(1, 13))
    via("coste por MWh de 2025", cifra(d, "P5", "coste_mwh_2025"), gasto_2025 / mwh_2025, 1e-9)
    # La subida en el orden de R4 (reglas 1.9): gastar distinto, con los MWh de 2025, desde los apuntes de los dos años
    gasto_2024 = float(sum(x["importe"] for x in ext if x["centro_coste"] is not None
                           and x["fecha_contabilizacion"].year == 2024))
    via("subida del MWh por gastar distinto", cifra(d, "P5", "subida_por_gastar"), (gasto_2025 - gasto_2024) / mwh_2025,
        1e-9)

    # 5.6 La cifra que mide valor, con numpy sobre las mismas filas: cada tipo sin signo por clase, centro y mes
    variable = tarifa > 0
    variable |= clase == "CL03"
    revision_recarga = (clase == "CL13") & np.isin(mes, [m for m in range(1, 13) if any(
        x["clase_coste"] == "CL13" and x["activo"] == "REV2025" and x["fecha_contabilizacion"] == date(
            2025, m, monthrange(2025, m)[1]) for x in ext)])
    fuera = (clase == "CL11") | revision_recarga
    # R5 (reglas 1.8): el volumen de los días de más de la recarga, con los días de parada de la operación de cada mes
    de_mas = np.array([max(0, oper[(2025, m)]["dias_parada"] - parada_pres.get(m, 0)) for m in mes])
    por_mwh = np.where(tarifa > 0, tarifa, np.where(clase == "CL03", presupuesto / np.where(mwh_pres > 0, mwh_pres, 1),
                                                    0))
    parte = np.where(variable, -por_mwh * de_mas * 24 * 1000 * 0.9, 0)
    dias_de_mas = float(np.abs(parte).sum())
    volumen = float(np.abs(np.where(variable, flexible - presupuesto - parte, 0)).sum())
    depende = float(np.abs(np.where(clase == "CL04", real - flexible, 0)).sum())
    fijos = ~variable & ~fuera & ~np.isin(clase, ["CL05", "CL06"])
    depende += float(np.abs(np.where(fijos, real - presupuesto, 0)).sum())
    # R5 (reglas 1.11): la eficiencia con su signo más el volumen de los días de más con el suyo, y la suma sin signo
    depende += abs(float((dias - 35) * por_dia) + float(parte.sum()))
    depende += abs(float(coste - presupuesto_rec - (dias - 35) * por_dia))
    no_depende = float(np.abs(np.where(variable & (clase != "CL04"), real - flexible, 0)).sum())
    no_depende += float(np.abs(np.where(np.isin(clase, ["CL05", "CL06"]), real - presupuesto, 0)).sum())
    via("cifra que mide valor (por cada 100 €)", cifra(d, "VALOR", "pct_gestion"),
        100 * depende / (depende + no_depende + volumen), 1e-9)
    via("desviación de volumen sin signo", cifra(d, "VALOR", "volumen"), volumen)
    via("volumen de los días de más de la recarga", cifra(d, "VALOR", "volumen_dias_de_mas"), dias_de_mas)
    # El rango (reglas 1.9): sin los fijos que dependen y no pasan el umbral, de lo que depende y del total
    bajo = float(np.abs(np.where(fijos & ~pasan, real - presupuesto, 0)).sum())
    via("rango de la cifra que mide valor", cifra(d, "VALOR", "pct_gestion_rango"),
        100 * (depende - bajo) / (depende + no_depende + volumen - bajo), 1e-9)

    # 5.7 El total del presupuesto de 2026 de cada escenario, con la fórmula del año en lugar de mes a mes
    horas_24 = sum(x["horas_disponibles"] for x in oper.values())
    factor = sum(x["mwh_brutos"] for x in oper.values()) / (1000 * horas_24)
    mwh_2026 = np.array([1000 * monthrange(2026, m)[1] * 24 * factor for m in range(1, 13)])
    plantilla = [x for x in leer("hechos_presupuesto_gasto") if x["fecha_mes"].year == 2026]
    impuesto = np.array([next(x["importe"] for x in plantilla if x["escenario"] == "base" and
                              x["clase_coste"] == "CL03" and x["fecha_mes"].month == m) for m in range(1, 13)])
    precio = impuesto / 0.07 / np.array([1000 * monthrange(2026, m)[1] * 24 * 0.9 for m in range(1, 13)])
    om = 1.02 * sum(x["importe"] for x in ext if x["centro_coste"] is not None and x["fecha_contabilizacion"].year
                    == 2025 and x["clase_coste"] in ("CL07", "CL08", "CL09"))
    cuota_rev = next(x["importe"] for x in ext if x["clase_coste"] == "CL13" and x["activo"] == "REV2025")
    amortizado = {}
    for x in ext:
        if x["clase_coste"] == "CL12":
            amortizado[x["activo"]] = amortizado.get(x["activo"], 0.0) + x["importe"]
    pendiente = 0.0
    for a in activos.values():
        if a["clase"] in ("instalacion", "inversion"):
            inicio = a["pendiente_1_1_2024"] if a["pendiente_1_1_2024"] == a["pendiente_1_1_2024"] and \
                a["pendiente_1_1_2024"] is not None else a["coste"]
            pendiente += inicio - amortizado.get(a["activo"], 0.0)
    comun = (10.2564 + 6.65 + 6.1) * mwh_2026.sum() + om + 5299683.90 + 12 * 3250421.05 + 12 * cuota_rev
    for escenario, anios, con_impuesto in [("base", 4, 1), ("prorroga", 9, 1), ("prorroga_sin_ivpee", 9, 0)]:
        total_2026 = comun + pendiente / anios + con_impuesto * float((0.07 * mwh_2026 * precio).sum())
        via(f"total del presupuesto de 2026, {escenario}", cifra(d, "P6", f"total_{escenario}"), total_2026)
        plantilla_total = sum(x["importe"] for x in plantilla if x["escenario"] == escenario)
        via(f"total de la plantilla, {escenario}", cifra(d, "P6", f"plantilla_{escenario}"), plantilla_total)
    comprobar(len(vias) >= 12, "la segunda vía no recorre todas las cifras de control")


# =====================================================================================================================
# 6. Principal
# =====================================================================================================================

if __name__ == "__main__":
    print(f"Intérprete: {sys.executable}")
    try:
        if TMP.exists():
            shutil.rmtree(TMP)
        TMP.mkdir(parents=True)
        if probar_codigo():
            modulo = cargar(SCRIPT, "indicadores")
            print("Caso pequeño:")
            probar_calculo(modulo)
            print("Casos que tienen que salir en rojo:")
            probar_rojos(modulo)
            print("Aviso de los dos repartos de la subida:")
            probar_aviso_repartos(modulo)
            print("Ejecución de verdad:")
            probar_ejecucion()
            print("Cierre de noviembre:")
            probar_cierre_a_mitad_de_anio(modulo)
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
