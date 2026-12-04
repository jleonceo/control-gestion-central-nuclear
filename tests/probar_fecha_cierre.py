"""Prueba de scripts/fecha_cierre.py: la fecha de cierre sale del último extracto de SAP (reglas de negocio §5, 1.10).

Qué prueba, con carpetas pequeñas escritas en un temporal:
- el último día del último mes con extracto, también en febrero de un año bisiesto;
- los ficheros que no son un extracto mensual (`extracto_202511_copia.csv`, `extracto.csv`) no cuentan;
- el manifiesto: si declara un corte distinto de esa fecha, para; si coincide o no declara corte, sigue;
- sin ningún extracto, para;
- `anio_cerrado`: un año está cerrado si la fecha de cierre es su 31 de diciembre o posterior.

Uso: python -W error tests/probar_fecha_cierre.py
Sale con 0 si todo pasa y con 1 si falla algo, y dice qué.
"""
import importlib.util
import json
import sys
import tempfile
from datetime import date
from pathlib import Path

CASO = Path(__file__).resolve().parents[1]
MODULO = CASO / "scripts" / "fecha_cierre.py"
FALLOS = []


def comprobar(condicion, caso):
    """Apunta un caso que falla."""
    if not condicion:
        FALLOS.append(caso)
        print("FALLA:", caso)


def cargar():
    """El módulo, cargado desde su fichero."""
    spec = importlib.util.spec_from_file_location("fecha_cierre", MODULO)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def carpeta(ficheros, corte=None):
    """Una carpeta raw temporal con ficheros vacíos y, si se pide, un manifiesto con su corte."""
    raw = Path(tempfile.mkdtemp(prefix="fc71_"))
    for f in ficheros:
        (raw / f).write_text("id\n", encoding="utf-8")
    if corte is not False:
        manifiesto = {"nombre": "prueba"} if corte is None else {"nombre": "prueba", "corte": corte}
        (raw / "manifest.json").write_text(json.dumps(manifiesto), encoding="utf-8")
    return raw


def para(m, raw, **opciones):
    """Si fecha_de_cierre para con su error propio."""
    try:
        m.fecha_de_cierre(raw, **opciones)
    except m.FechaDeCierreMal:
        return True
    return False


if __name__ == "__main__":
    if not MODULO.exists():
        print("FALLA: no existe scripts/fecha_cierre.py")
        sys.exit(1)
    m = cargar()
    comprobar(m.fecha_de_cierre(carpeta(["extracto_202510.csv", "extracto_202511.csv"])) == date(2025, 11, 30),
              "el último extracto, noviembre de 2025, da el 30/11/2025")
    comprobar(m.fecha_de_cierre(carpeta(["extracto_202401.csv", "extracto_202402.csv"])) == date(2024, 2, 29),
              "febrero de 2024, bisiesto, da el 29/02/2024")
    comprobar(m.fecha_de_cierre(carpeta(["extracto_202511.csv", "extracto_202512_copia.csv", "extracto.csv"]))
              == date(2025, 11, 30), "un fichero que no es un extracto mensual no cuenta")
    comprobar(m.fecha_de_cierre(carpeta(["extracto_202512.csv"], corte="2025-12-31")) == date(2025, 12, 31),
              "con el manifiesto de acuerdo, sigue")
    comprobar(m.fecha_de_cierre(carpeta(["extracto_202512.csv"], corte=False)) == date(2025, 12, 31),
              "sin manifiesto, sigue")
    comprobar(para(m, carpeta(["extracto_202511.csv"], corte="2025-12-31")),
              "para si el manifiesto declara otro corte que el último extracto")
    comprobar(para(m, carpeta(["presupuesto_gasto_2025.csv"])), "para si no hay ningún extracto")
    # Versión 1.1: un extracto de un mes que no ha terminado, o un mes que falta entre dos, no fija la fecha
    comprobar(para(m, carpeta(["extracto_202512.csv", "extracto_202601.csv"], corte=False), hoy=date(2026, 1, 15)),
              "para si el último extracto es de un mes que todavía no ha terminado")
    comprobar(m.fecha_de_cierre(carpeta(["extracto_202512.csv", "extracto_202601.csv"], corte=False),
                                hoy=date(2026, 2, 1)) == date(2026, 1, 31), "sigue si el mes ya ha terminado")
    comprobar(para(m, carpeta(["extracto_202510.csv", "extracto_202512.csv"], corte=False), hoy=date(2026, 2, 1)),
              "para si falta un mes entre el primer y el último extracto")
    comprobar(m.anio_cerrado(date(2025, 12, 31), 2025) and not m.anio_cerrado(date(2025, 11, 30), 2025)
              and m.anio_cerrado(date(2025, 11, 30), 2024), "un año está cerrado desde su 31 de diciembre")
    if FALLOS:
        print(f"\n{len(FALLOS)} casos fallan")
        sys.exit(1)
    print("Todo pasa")
    sys.exit(0)
