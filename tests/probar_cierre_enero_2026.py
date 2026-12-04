"""Prueba del cambio de año (versión 1.1): el cierre de enero de 2026 sin tocar el código.

Sobre una copia del caso en una carpeta temporal se añade la entrega de enero de 2026: su extracto de SAP, su fila de
la operación y el manifiesto con el corte del 31/01/2026. data/raw/ del caso solo se lee.

La entrega de enero de 2026 se construye aquí, a partir de enero de 2025, con lo que cambia en 2026:
- las facturas de personal, mantenimiento ordinario y servicios, y los devengos de Enresa, ecotasa, impuesto del 7 %,
  combustible e impuesto sobre el combustible gastado, iguales que en enero de 2025, con la misma operación;
- la tasa del CSN, con la cuota mensual de 2026 (441.640,33 €);
- la amortización: la de la instalación, las inversiones anteriores y la de 2024, iguales; la de la inversión de 2025,
  nueva (30.000.000 € hasta el 31/12/2029, 625.000 € al mes); la de la revisión, la de la recarga de 2025
  (11.865.000 € en 18 meses, 659.166,67 € al mes);
- la inversión de 2026 todavía sin gasto, así que no hay cargo, liquidación ni activación.

El ciclo es el de la guía del cierre: 01, 02, 03, 04, 06 y 11, con el intérprete del caso y -W error.

Qué tiene que salir:
- E1 · los seis scripts terminan bien y todos sus JSON dicen fecha_datos 2026-01-31;
- E2 · 25 meses cerrados y el total del extracto, rehecho desde los CSV con el módulo csv y Decimal;
- E3 · las desviaciones son las de enero de 2026 frente al presupuesto base de 2026;
- E4 · la recarga va vacía y con su motivo: 2026 no tiene recarga;
- E5 · el presupuesto del año siguiente va vacío y con su motivo: solo se calcula al cerrar diciembre;
- E6 · la subida del coste por MWh compara enero de 2025 con enero de 2026;
- E7 · la cifra que mide valor sale calculada, sin la recarga.

Uso: python -W error tests/probar_cierre_enero_2026.py
Sale con 0 si todo pasa y con 1 si falla algo, y dice qué.
"""
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

CASO = Path(__file__).resolve().parents[1]
CICLO = ["01_diccionario_datos", "02_calidad_datos", "03_modelado_datos", "04_transformacion_datos", "06_indicadores",
         "11_cuadro_de_mando_html"]
JSONS = ["docs/fuentes/diccionario-datos-origen.json", "informes/calidad-datos.json",
         "informes/modelado-datos.json", "informes/transformacion-datos.json", "informes/indicadores.json",
         "informes/cuadro_de_mando_html.json"]
FUERA = {".git", "powerbi", "__pycache__", "_lo"}
CSN_2026_MES = "441640.33"
AMORT_INV2025_MES = "625000.00"
AMORT_REV2025_MES = "659166.67"
FALLOS = []


def comprobar(condicion, caso):
    """Apunta un caso que falla."""
    if not condicion:
        FALLOS.append(caso)
        print("FALLA:", caso)


def copiar_caso(destino):
    """La copia del caso sin lo que no usa el ciclo; los ficheros, con permiso de escritura en la copia."""
    shutil.copytree(CASO, destino, ignore=lambda d, n: [x for x in n if x in FUERA or x.startswith("tmp_")])
    for p in (destino / "data").rglob("*"):
        if p.is_file():
            os.chmod(p, 0o666)


def leer(ruta):
    """Las filas de un CSV, con el fichero cerrado al terminar."""
    with open(ruta, encoding="utf-8", newline="") as h:
        return list(csv.DictReader(h))


def extracto_de_enero_2026(raw):
    """Las filas del extracto de enero de 2026, construidas desde enero de 2025 (ver la cabecera)."""
    with open(raw / "extracto_202501.csv", encoding="utf-8", newline="") as h:
        lector = csv.DictReader(h)
        columnas, filas = lector.fieldnames, list(lector)
    ultimo_id = max(int(x["id_apunte"]) for p in raw.glob("extracto_*.csv") for x in leer(p))
    nuevas = []
    for x in filas:
        if x["clase_coste"] in ("CL15", "CL20", "CL30"):
            continue
        y = dict(x)
        y["ejercicio"], y["periodo"] = "2026", "1"
        y["fecha_contabilizacion"] = "2026" + x["fecha_contabilizacion"][4:]
        y["texto"] = x["texto"].replace("01/2025", "01/2026")
        if x["clase_coste"] == "CL06":
            y["importe"] = CSN_2026_MES
        if x["clase_coste"] == "CL13":
            y["activo"], y["importe"] = "REV2025", AMORT_REV2025_MES
        nuevas.append(y)
    inv = dict(next(x for x in nuevas if x["clase_coste"] == "CL12" and x["activo"] == "INV2024"))
    inv["activo"], inv["importe"] = "INV2025", AMORT_INV2025_MES
    inv["texto"] = inv["texto"].replace("INV2024", "INV2025")
    nuevas.append(inv)
    for i, y in enumerate(nuevas, start=1):
        y["id_apunte"] = str(ultimo_id + i)
        y["documento"] = str(4900002000 + i)
        y["posicion"] = "1"
    return columnas, nuevas


def entrega_de_enero(raw):
    """Añade el extracto de enero de 2026, su fila de la operación y el manifiesto con su corte."""
    columnas, filas = extracto_de_enero_2026(raw)
    destino = raw / "extracto_202601.csv"
    with open(destino, "w", encoding="utf-8", newline="") as h:
        escritor = csv.DictWriter(h, fieldnames=columnas, lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(filas)
    oper = raw / "operacion_mensual.csv"
    lineas = oper.read_text(encoding="utf-8").splitlines(keepends=True)
    enero = next(x for x in lineas if x.startswith("2025-01-01"))
    oper.write_text("".join(lineas) + "2026" + enero[4:], encoding="utf-8")
    m = json.loads((raw / "manifest.json").read_text(encoding="utf-8"))
    m["corte"] = "2026-01-31"
    m["filas"]["extracto_202601"] = len(filas)
    m["huellas_sha256"]["extracto_202601"] = hashlib.sha256(destino.read_bytes()).hexdigest()
    m["filas"]["operacion_mensual"] = len(lineas)
    m["huellas_sha256"]["operacion_mensual"] = hashlib.sha256(oper.read_bytes()).hexdigest()
    (raw / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    return filas


def lanzar(copia):
    """El ciclo del cierre en la copia; devuelve el código de salida de cada script y lo que imprimió."""
    env = dict(os.environ, PYTHONUTF8="1")
    salida = {}
    for s in CICLO:
        r = subprocess.run([sys.executable, "-W", "error", str(copia / "scripts" / f"{s}.py")], cwd=copia, env=env,
                           capture_output=True, text=True, encoding="utf-8")
        lineas = (r.stdout + r.stderr).strip().splitlines()
        motivo = [x for x in lineas if "PARADO" in x or "Error" in x or "Parada" in x][-1:] or lineas[-1:] or [""]
        salida[s] = (r.returncode, motivo)
        if r.returncode != 0:
            break
    return salida


def pregunta(ind, pid):
    """La pregunta pid de indicadores.json."""
    return next(q for q in ind["preguntas"] if q["id"] == pid)


def cifra(ind, pid, nombre):
    """El valor de una cifra de una pregunta, o None si no está."""
    return next((c["valor"] for c in pregunta(ind, pid)["cifras"] if c["nombre"] == nombre), None)


def total_de_los_csv(raw):
    """El total de todos los extractos, con el módulo csv y Decimal."""
    return sum(Decimal(x["importe"]) for p in sorted(raw.glob("extracto_*.csv")) for x in leer(p))


def main():
    """El cierre de enero de 2026 en una copia del caso."""
    with tempfile.TemporaryDirectory() as tmp:
        copia = Path(tmp) / "caso"
        copiar_caso(copia)
        raw = copia / "data" / "raw"
        filas_enero = entrega_de_enero(raw)
        salida = lanzar(copia)
        for s, (codigo, ultima) in salida.items():
            comprobar(codigo == 0, f"E1 {s} termina bien: {ultima[0][:200]}")
        if FALLOS:
            return
        for j in JSONS:
            fecha = json.loads((copia / j).read_text(encoding="utf-8")).get("fecha_datos")
            comprobar(fecha == "2026-01-31", f"E1 {j} dice fecha_datos {fecha}")
        ind = json.loads((copia / "informes" / "indicadores.json").read_text(encoding="utf-8"))
        comprobar(cifra(ind, "P1", "meses_cerrados") == 25, f"E2 meses cerrados: {cifra(ind, 'P1', 'meses_cerrados')}")
        total = cifra(ind, "P1", "total_extracto")
        comprobar(total is not None and abs(Decimal(f"{total:.2f}") - total_de_los_csv(raw)) < Decimal("0.005"),
                  "E2 el total del extracto es el de los CSV")
        p3 = pregunta(ind, "P3")
        comprobar(p3["poblacion"]["periodo"] == "2026", f"E3 las desviaciones son de 2026: {p3['poblacion']['periodo']}")
        # Una combinación por cada línea del presupuesto base de 2026, con importe o sin él, como en 2025 (13 × 12)
        combinaciones = cifra(ind, "P3", "combinaciones")
        lineas_enero = [x for x in leer(raw / "presupuesto_gasto_2026.csv") if x["escenario"] == "base"]
        comprobar(combinaciones == len(lineas_enero), f"E3 combinaciones de enero de 2026: {combinaciones} y no "
                                                      f"{len(lineas_enero)}")
        p4 = pregunta(ind, "P4")
        comprobar(not any(c["valor"] is not None for c in p4["cifras"]) and "no tiene recarga" in p4.get(
            "sin_calcular", ""), f"E4 la recarga va vacía y con su motivo: {p4.get('sin_calcular')}")
        p6 = pregunta(ind, "P6")
        comprobar(not any(c["valor"] is not None for c in p6["cifras"]) and "al cerrar diciembre" in p6.get(
            "sin_calcular", ""), f"E5 el presupuesto del año siguiente va vacío y con su motivo: {p6.get('sin_calcular')}")
        p5 = pregunta(ind, "P5")
        comp = p5["detalle"]["comparacion"]
        comprobar(comp["meses"] == [1] and "2025" in comp and "2026" in comp,
                  f"E6 la subida del coste por MWh compara enero de 2025 con enero de 2026: {comp}")
        comprobar(cifra(ind, "VALOR", "pct_gestion") is not None, "E7 la cifra que mide valor sale calculada")


if __name__ == "__main__":
    main()
    print(f"{len(FALLOS)} casos fallan" if FALLOS else "Todo pasa")
    sys.exit(1 if FALLOS else 0)
