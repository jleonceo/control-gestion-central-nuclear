"""Prueba del cierre que se repite cada mes (guía del cierre; reglas de negocio 1.10, §5): dos cierres simulados.

Sobre una copia del caso en una carpeta temporal se aparta diciembre de 2025, como si la entrega llegara con el corte
de noviembre: sin su extracto, sin su fila de la operación y con el manifiesto que la acompañaría. Se lanza el ciclo
del cierre y después se devuelve diciembre y se lanza otra vez. data/raw/ del caso solo se lee.

El ciclo es el de la guía del cierre: 01, 02, 03, 04, 06 y 11, con el intérprete del caso y -W error.

Qué tiene que salir en el cierre de noviembre:
- N1 · los seis scripts terminan bien y todos sus JSON dicen fecha_datos 2025-11-30;
- N2 · el diagnóstico de calidad no da ningún problema de las reglas del caso que no dé el cierre de diciembre;
- N3 · 23 meses cerrados y el total del extracto, rehecho desde los CSV con el módulo csv y Decimal;
- N4 · la conciliación con la amortización fiscal solo mira 2024 y no da ningún par distinto (lo anual, al cerrar el año);
- N5 · la subida del coste por MWh compara los mismos meses de 2024 y 2025, rehecha desde los CSV;
- N6 · el presupuesto de 2026 no se calcula: sus cifras van vacías con su motivo.

Qué tiene que salir en el cierre de diciembre:
- D1 · las cifras de indicadores.json, iguales una a una a las del caso;
- D2 · lo que cambia de noviembre a diciembre es lo que aporta diciembre: sus apuntes, su importe y sus 13
  combinaciones de partida y centro.

Uso: python -W error tests/probar_cierre_simulado.py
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
MES_APARTADO = "202512"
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


def entrega_de_noviembre(raw):
    """Aparta diciembre: su extracto, su copia en Excel y su fila de la operación; el manifiesto, con su corte."""
    (raw / f"extracto_{MES_APARTADO}.csv").unlink()
    for p in (raw / "excel").glob(f"extracto_{MES_APARTADO}*"):
        p.unlink()
    oper = raw / "operacion_mensual.csv"
    lineas = oper.read_text(encoding="utf-8").splitlines(keepends=True)
    oper.write_text("".join(x for x in lineas if not x.startswith("2025-12-01")), encoding="utf-8")
    m = json.loads((raw / "manifest.json").read_text(encoding="utf-8"))
    m["corte"] = "2025-11-30"
    m["filas"].pop(f"extracto_{MES_APARTADO}")
    m["huellas_sha256"].pop(f"extracto_{MES_APARTADO}")
    m["filas"]["operacion_mensual"] = len(lineas) - 2
    m["huellas_sha256"]["operacion_mensual"] = hashlib.sha256(oper.read_bytes()).hexdigest()
    (raw / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")


def devolver_diciembre(raw):
    """La entrega completa: los ficheros de data/raw/ del caso, tal cual."""
    for p in (CASO / "data" / "raw").rglob("*"):
        if p.is_file():
            destino = raw / p.relative_to(CASO / "data" / "raw")
            shutil.copy2(p, destino)
            os.chmod(destino, 0o666)


def ciclo(copia, etiqueta):
    """Lanza los scripts del cierre en orden; devuelve si todos terminaron bien."""
    entorno = dict(os.environ, PYTHONUTF8="1")
    for s in CICLO:
        r = subprocess.run([sys.executable, "-W", "error", str(copia / "scripts" / f"{s}.py")], cwd=copia,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", env=entorno, timeout=600)
        if r.returncode != 0:
            comprobar(False, f"{etiqueta}: {s} sale con {r.returncode}: {(r.stdout + r.stderr)[-600:]}")
            return False
    return True


def leer(copia, ruta):
    """Un JSON de la copia."""
    return json.loads((copia / ruta).read_text(encoding="utf-8"))


def cifras(ind):
    """Las cifras de indicadores.json por pregunta y nombre."""
    return {(p["id"], c["nombre"]): c["valor"] for p in ind["preguntas"] for c in p["cifras"]}


def problemas_de_reglas(cal):
    """Los problemas del diagnóstico que salen de las reglas del caso (bloque 3.10), por su regla."""
    return sorted(p["columna"] for p in cal["problemas"] if p["bloque"] == "3.10")


def extracto(raw):
    """Los apuntes de los extractos que hay en raw, leídos con el módulo csv."""
    filas = []
    for p in sorted(raw.glob("extracto_*.csv")):
        with open(p, encoding="utf-8", newline="") as f:
            filas += list(csv.DictReader(f))
    return filas


def coste_mwh(raw, anio, meses):
    """Gasto a centros entre MWh de unos meses de un año, desde los CSV: la segunda vía de la subida."""
    gasto = sum(Decimal(a["importe"]) for a in extracto(raw) if a["centro_coste"]
                and int(a["ejercicio"]) == anio and int(a["periodo"]) in meses)
    with open(raw / "operacion_mensual.csv", encoding="utf-8", newline="") as f:
        mwh = sum(Decimal(o["mwh_brutos"]) for o in csv.DictReader(f)
                  if int(o["mes"][:4]) == anio and int(o["mes"][5:7]) in meses)
    return float(gasto / mwh)


def probar_noviembre(copia):
    raw = copia / "data" / "raw"
    for ruta in JSONS:
        comprobar(leer(copia, ruta).get("fecha_datos") == "2025-11-30", f"N1 {ruta}: fecha_datos 2025-11-30")
    real = problemas_de_reglas(json.loads((CASO / "informes" / "calidad-datos.json").read_text(encoding="utf-8")))
    nov = problemas_de_reglas(leer(copia, "informes/calidad-datos.json"))
    comprobar(sorted(set(nov) - set(real)) == [], f"N2 problemas de las reglas que no da diciembre: {sorted(set(nov) - set(real))}")
    ind = leer(copia, "informes/indicadores.json")
    c = cifras(ind)
    ext = extracto(raw)
    comprobar(c[("P1", "meses_cerrados")] == 23, f"N3 meses cerrados: {c[('P1', 'meses_cerrados')]}")
    comprobar(abs(c[("P1", "total_extracto")] - float(sum(Decimal(a["importe"]) for a in ext))) < 0.005,
              "N3 total del extracto, rehecho desde los CSV")
    comprobar(c[("P2", "pares_contable_distinta")] == 0, f"N4 pares distintos: {c[('P2', 'pares_contable_distinta')]}")
    p2 = next(p for p in ind["preguntas"] if p["id"] == "P2")
    anios = sorted({int(f["anio"]) for f in p2["detalle"]["por_activo_anio"]})
    comprobar(anios == [2024], f"N4 la conciliación fiscal mira solo los años cerrados: {anios}")
    meses = list(range(1, 12))
    subida = coste_mwh(raw, 2025, meses) - coste_mwh(raw, 2024, meses)
    comprobar(c[("P5", "subida_coste_mwh")] is not None and abs(c[("P5", "subida_coste_mwh")] - subida) < 1e-6,
              f"N5 subida con los mismos meses: {c[('P5', 'subida_coste_mwh')]} frente a {subida}")
    p6 = next(p for p in ind["preguntas"] if p["id"] == "P6")
    comprobar(all(x["valor"] is None for x in p6["cifras"]) and p6.get("sin_calcular"),
              "N6 el presupuesto de 2026 va vacío y dice por qué")
    comprobar(ind["presupuesto_2026"]["filas"] == [], "N6 sin filas del presupuesto de 2026")
    return c


def probar_diciembre(copia, nov):
    ind = leer(copia, "informes/indicadores.json")
    caso = cifras(json.loads((CASO / "informes" / "indicadores.json").read_text(encoding="utf-8")))
    dic = cifras(ind)
    distintas = [k for k in caso if caso[k] != dic.get(k)]
    comprobar(not distintas and set(caso) == set(dic), f"D1 cifras distintas de las del caso: {distintas[:8]}")
    raw = CASO / "data" / "raw"
    with open(raw / f"extracto_{MES_APARTADO}.csv", encoding="utf-8", newline="") as f:
        mes = list(csv.DictReader(f))
    comprobar(dic[("P1", "apuntes_extracto")] - nov[("P1", "apuntes_extracto")] == len(mes),
              "D2 los apuntes de más son los del extracto de diciembre")
    comprobar(abs(dic[("P1", "total_extracto")] - nov[("P1", "total_extracto")]
                  - float(sum(Decimal(a["importe"]) for a in mes))) < 0.005, "D2 el importe de más es el de diciembre")
    with open(raw / "presupuesto_gasto_2025.csv", encoding="utf-8", newline="") as f:
        combinaciones = sum(1 for _ in csv.DictReader(f))
    comprobar(dic[("P3", "combinaciones")] - nov[("P3", "combinaciones")] == combinaciones,
              f"D2 las combinaciones de más son las {combinaciones} de diciembre")


if __name__ == "__main__":
    temporal = Path(tempfile.mkdtemp(prefix="cierre71_"))
    copia = temporal / "caso"
    try:
        copiar_caso(copia)
        entrega_de_noviembre(copia / "data" / "raw")
        nov = probar_noviembre(copia) if ciclo(copia, "noviembre") else None
        devolver_diciembre(copia / "data" / "raw")
        if ciclo(copia, "diciembre") and nov is not None:
            probar_diciembre(copia, nov)
    finally:
        shutil.rmtree(temporal, ignore_errors=True)
    if FALLOS:
        print(f"\n{len(FALLOS)} casos fallan")
        sys.exit(1)
    print("Todo pasa")
    sys.exit(0)
