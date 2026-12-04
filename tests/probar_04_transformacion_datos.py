"""Prueba de scripts/04_transformacion_datos.py.

El script no se importa: se ejecuta como proceso aparte, con el Python del caso y -W error, sobre un caso pequeño que
esta prueba escribe en tests/tmp_transformacion/ (se crea al empezar y se borra al terminar). Así ninguna línea del
script se ejecuta al cargar esta prueba.

Partes:

1. El código del script: ninguna comprobación con su resultado escrito a mano y
   ningún script del caso importado.
2. El caso pequeño limpio: estado OK, las diez tablas, las columnas nuevas, el Calendario, el registro con sus cuatro
   fichas y una segunda ejecución que no añade fichas.
3. Los casos que TIENEN que salir en rojo o con aviso:
   - la huella de un fichero de entrada distinta de la de calidad-datos.json;
   - un apunte a un centro con una clase sin componente;
   - un presupuesto con una columna «total» además de los doce meses;
   - dos liquidaciones con el mismo documento (crecen las filas del cruce 5);
   - un elemento con un proyecto que no está en proyectos (sin pareja, contado);
   - un importe con tres decimales, que cambia la suma del presupuesto al pasarlo a filas;
   - un apunte CL11 sin liquidación en su documento;
   - el diseño sin aprobar y la calidad en PARADO;
   - una exclusión que no sale igual que en modelado-datos.json;
   - una clase de coste sin regla de componente;
   - un manifiesto que declara otro corte que el último extracto.
   La fecha de cierre del caso pequeño es la de su último extracto, el 28/02/2025 (reglas de negocio 1.10, §5): el
   Calendario y las exclusiones se cuentan a esa fecha.
4. Con --datos: el JSON real contra tests/cifras_de_referencia.json (clave «transformacion») y una segunda vía que
   rehace las cifras desde los CSV de data/raw/ con el módulo csv y Decimal, sin pandas, y las compara con los Parquet
   de data/processed/ leídos con pyarrow. De dónde parte cada vía: la primera, de los Parquet y el JSON que deja el
   script (pandas); la segunda, de data/raw/ leído como texto. Las exclusiones se comparan con informes/modelado-datos.json.

Sale con 0 si todo pasa y con 1 si algo falla; imprime cada caso que falla.
Uso:
    python -W error tests/probar_04_transformacion_datos.py [--datos]
"""

import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path

import pyarrow.parquet as pq

# =====================================================================================================================
# 1. Rutas y utilidades
# =====================================================================================================================

CASO = Path(__file__).resolve().parents[1]
SCRIPT = CASO / "scripts" / "04_transformacion_datos.py"
TMP = CASO / "tests" / "tmp_transformacion"
RAW = CASO / "data" / "raw"
PROCESSED = CASO / "data" / "processed"
REFERENCIA = CASO / "tests" / "cifras_de_referencia.json"
JSON_REAL = CASO / "informes" / "transformacion-datos.json"
MD_REAL = CASO / "informes" / "transformacion-datos.md"
CALIDAD_REAL = CASO / "informes" / "calidad-datos.json"
MODELADO_REAL = CASO / "informes" / "modelado-datos.json"
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
TABLAS = ["dim_clase_coste", "dim_centro_coste", "dim_elemento_pep", "dim_activo", "hechos_extracto",
          "hechos_presupuesto_gasto", "hechos_presupuesto_proyectos", "hechos_operacion",
          "hechos_amortizacion_fiscal", "calendario"]

FALLOS = []


def comprobar(condicion, caso):
    """Apunta el caso si la condición no se cumple; sigue para ver todos los fallos a la vez."""
    if not condicion:
        FALLOS.append(caso)
        print(f"FALLA: {caso}")


def escribir_csv(ruta, cabecera, filas):
    """Escribe un CSV en UTF-8 sin BOM, como los de data/raw/."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cabecera)
        w.writerows(filas)


def leer_csv(ruta):
    """Lee un CSV como lista de diccionarios de texto, sin pandas."""
    with open(ruta, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def huella(ruta):
    """Huella SHA-256 de un fichero."""
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def parquet(carpeta, tabla):
    """Las filas de un Parquet como lista de diccionarios, leídas con pyarrow (sin pandas)."""
    ruta = carpeta / f"{tabla}.parquet"
    return pq.read_table(ruta).to_pylist() if ruta.exists() else None


# =====================================================================================================================
# 2. El caso pequeño
# =====================================================================================================================

CAB_EXTRACTO = ["id_apunte", "sociedad", "area_costes", "ejercicio", "periodo", "documento", "posicion",
                "fecha_contabilizacion", "clase_coste", "centro_coste", "elemento_pep", "proyecto", "activo", "texto",
                "importe", "moneda", "origen"]


def apunte(i, mes, doc, pos, dia, clase, centro="", elemento="", proyecto="", activo="", importe="100.00",
           origen="factura"):
    """Una fila del extracto del caso pequeño."""
    return [str(i), "MER1", "MER0", mes[:4], str(int(mes[4:])), doc, str(pos), f"{mes[:4]}-{mes[4:]}-{dia}", clase,
            centro, elemento, proyecto, activo, "texto", importe, "EUR", origen]


def tablas_limpias():
    """Las doce tablas del caso pequeño, como (cabecera, filas)."""
    ene = [
        apunte(1, "202501", "D1", 1, "10", "CL01", centro="OPER", importe="500.00", origen="devengo"),
        apunte(2, "202501", "D2", 1, "31", "CL12", centro="ESTR", activo="INST", importe="80.00",
               origen="amortizacion"),
        apunte(3, "202501", "D3", 1, "15", "CL15", elemento="INV2025-01", proyecto="INV2025", importe="300.00"),
        apunte(4, "202501", "D4", 1, "31", "CL20", elemento="INV2025-01", proyecto="INV2025", importe="-300.00",
               origen="liquidacion"),
        apunte(5, "202501", "D5", 1, "31", "CL30", activo="INV2025", importe="300.00", origen="activacion"),
    ]
    feb = [
        apunte(6, "202502", "D6", 1, "10", "CL10", elemento="REC2025-MANT", proyecto="REC2025", importe="200.00"),
        apunte(7, "202502", "D7", 1, "28", "CL20", elemento="REC2025-MANT", proyecto="REC2025", importe="-200.00",
               origen="liquidacion"),
        apunte(8, "202502", "D7", 2, "28", "CL11", centro="MANT", importe="200.00", origen="liquidacion"),
        apunte(9, "202502", "D7", 3, "28", "CL08", centro="MANT", importe="50.00"),
        apunte(11, "202502", "D10", 1, "28", "CL04", centro="OPER", importe="40.00", origen="devengo"),
    ]
    clases = [("CL01", "Prestación a Enresa", "variable", "si"), ("CL04", "Combustible consumido", "variable", "no"),
              ("CL08", "Mantenimiento ordinario", "fijo", "no"), ("CL10", "Trabajos de la recarga", "proyecto", "no"),
              ("CL11", "Mantenimiento en parada", "escalonado", "no"),
              ("CL12", "Amortización de la instalación y las inversiones", "fijo", "no"),
              ("CL15", "Inversión", "proyecto", "no"), ("CL20", "Liquidación", "proyecto", "no"),
              ("CL30", "Activación", "balance", "no")]
    return {
        "jerarquia_centros": (["nodo", "nodo_padre", "nombre", "tipo"],
                              [["MERIDIANA", "", "Central", "raiz"], ["EXPL", "MERIDIANA", "Explotación", "nodo"],
                               ["ESTRN", "MERIDIANA", "Estructura", "nodo"], ["OPER", "EXPL", "Operación", "centro"],
                               ["MANT", "EXPL", "Mantenimiento", "centro"],
                               ["ESTR", "ESTRN", "Estructura y servicios", "centro"]]),
        "centros_coste": (["centro_coste", "nombre", "nodo_padre", "responsable", "valido_desde", "valido_hasta",
                           "centro_beneficio"],
                          [["OPER", "Operación", "EXPL", "Jefe de operación", "1988-01-01", "9999-12-31", "MERIDIANA"],
                           ["MANT", "Mantenimiento", "EXPL", "Jefe de mantenimiento", "1988-01-01", "9999-12-31",
                            "MERIDIANA"],
                           ["ESTR", "Estructura", "ESTRN", "Director", "1988-01-01", "9999-12-31", "MERIDIANA"]]),
        "clases_coste": (["clase_coste", "nombre", "grupo", "tributo", "inductor"],
                         [[c, n, g, t, "x"] for c, n, g, t in clases]),
        "proyectos": (["proyecto", "nombre", "tipo", "estado", "fecha_liberacion", "fecha_fin", "presupuesto"],
                      [["REC2025", "Recarga", "recarga", "cerrado", "2025-02-01", "2025-02-28", "200.00"],
                       ["INV2025", "Inversión 2025", "inversion", "cerrado", "2025-01-01", "2025-12-31", "300.00"],
                       ["INV2026", "Inversión 2026", "inversion", "creado", "2026-01-01", "2026-12-31", "60.00"]]),
        "elementos_pep": (["elemento_pep", "proyecto", "nombre", "receptor", "porcentaje"],
                          [["REC2025-MANT", "REC2025", "Mant", "MANT", "50"],
                           ["REC2025-REV", "REC2025", "Rev", "activo en curso", "50"],
                           ["INV2025-01", "INV2025", "Inv", "activo en curso", "100"],
                           ["INV2026-01", "INV2026", "Inv", "activo en curso", "100"]]),
        "activos_fijos": (["activo", "nombre", "clase", "fecha_alta", "coste", "pendiente_1_1_2024",
                           "fecha_fin_amortizacion", "fiscal_acumulada_1_1_2024"],
                          [["INST", "Instalación", "instalacion", "1988-01-01", "1000.00", "500.00", "2029-12-31",
                            "400.00"],
                           ["INV2025", "Inversión", "inversion", "2025-12-31", "300.00", "", "2029-12-31", ""]]),
        "amortizacion_fiscal": (["activo", "ejercicio", "contable", "fiscal_maxima", "fiscal", "ajuste"],
                                [["INST", "2025", "160.00", "30.00", "30.00", "130.00"]]),
        "operacion_mensual": (["mes", "dias_parada", "horas_disponibles", "factor_carga", "mwh_brutos",
                               "precio_eur_mwh", "valor_energia"],
                              [["2025-01-01", "0", "744", "0.9000", "669600.125", "60.00", "40176007.50"],
                               ["2025-02-01", "28", "0", "0.9000", "0.000", "55.00", "0.00"]]),
        "presupuesto_gasto_2025": (["escenario", "clase_coste", "centro_coste"] + MESES,
                                   [["base", "CL01", "OPER"] + ["10.00"] * 12,
                                    ["base", "CL08", "MANT"] + ["2.50"] * 12]),
        "presupuesto_gasto_2026": (["escenario", "clase_coste", "centro_coste"] + MESES,
                                   [["base", "CL01", "OPER"] + ["10.00"] * 12,
                                    ["prorroga", "CL01", "OPER"] + ["11.00"] * 12]),
        "presupuesto_proyectos": (["proyecto", "elemento_pep"] + MESES,
                                  [["REC2025", "REC2025-MANT", "0.00", "200.00"] + ["0.00"] * 10,
                                   ["INV2026", "INV2026-01"] + ["5.00"] * 12]),
        "extracto_202501": (CAB_EXTRACTO, ene),
        "extracto_202502": (CAB_EXTRACTO, feb),
    }


PLAN_CRUCES = [
    {"orden": 1, "fase": "transformacion", "partida": "centros_coste", "se_une": "jerarquia_centros",
     "clave_partida": ["nodo_padre"], "clave_une": ["nodo"], "cardinalidad": "N:1", "tipo_cruce": "left"},
    {"orden": 2, "fase": "transformacion", "partida": "resultado del cruce 1", "se_une": "jerarquia_centros",
     "clave_partida": ["nodo_padre del nodo"], "clave_une": ["nodo"], "cardinalidad": "N:1", "tipo_cruce": "left"},
    {"orden": 3, "fase": "transformacion", "partida": "elementos_pep", "se_une": "proyectos",
     "clave_partida": ["proyecto"], "clave_une": ["proyecto"], "cardinalidad": "N:1", "tipo_cruce": "left"},
    {"orden": 4, "fase": "transformacion", "partida": "presupuesto_proyectos pasado a filas", "se_une": "proyectos",
     "clave_partida": ["proyecto"], "clave_une": ["proyecto"], "cardinalidad": "N:1", "tipo_cruce": "left"},
    {"orden": 5, "fase": "transformacion", "partida": "extracto",
     "se_une": "liquidaciones de los documentos con mantenimiento en parada", "clave_partida": ["documento"],
     "clave_une": ["documento"], "cardinalidad": "N:1", "tipo_cruce": "left"},
    {"orden": 6, "fase": "analisis", "partida": "presupuesto de gasto de 2025 pasado a filas", "se_une": "real",
     "clave_partida": ["clase_coste", "centro_coste", "mes"], "clave_une": ["clase_coste", "centro_coste", "mes"],
     "cardinalidad": "1:1", "tipo_cruce": "left"},
]

# Las exclusiones del caso pequeño, calculadas a mano sobre las tablas de arriba. Sus extractos llegan hasta febrero
# de 2025, así que la fecha de cierre es el 28/02/2025 (reglas de negocio 1.10, §5): los meses sin real son de marzo de
# 2025 en adelante. EX-01: 2 filas × 10 meses de 2025 (125,00 €) y las 24 de 2026 (252,00 €). EX-05: 14 meses
# cerrados, de enero de 2024 a febrero de 2025; INST se amortiza solo en enero de 2025 (13) e INV2025 ninguno (14)
FECHA_PEQUENO = "2025-02-28"
EXCLUSIONES = [
    {"id": "EX-01", "que_sale": "meses sin real", "registros": 44, "importe": "377.00"},
    {"id": "EX-02", "que_sale": "apuntes a centros sin presupuesto", "registros": 0, "importe": "0.00"},
    {"id": "EX-03", "que_sale": "meses sin MWh", "meses": ["2025-02"], "registros": 3, "importe": "290.00"},
    {"id": "EX-04", "que_sale": "apuntes sin centro", "registros": 5, "importe": "300.00"},
    {"id": "EX-05", "que_sale": "pares de activo y mes cerrado sin amortización", "registros": 27},
    {"id": "EX-06", "que_sale": "proyectos sin apuntes", "proyectos": ["INV2026"], "registros": 1,
     "importe": "60.00"},
]


def modelado(estado="OK", aprobado=True, exclusiones=None):
    """El JSON del diseño del caso pequeño, con el estado que se prueba escrito en la copia (error 31)."""
    return {"metodo": "modelado-datos", "fecha_datos": FECHA_PEQUENO,
            "resultado": {"estado": estado}, "aprobado": {"aprobado": aprobado, "fecha": "2026-12-01", "quien": "P"},
            "calendario": {"desde": "2024-01-01", "hasta": "2026-12-31"},
            "plan_cruces": PLAN_CRUCES, "exclusiones": exclusiones if exclusiones is not None else EXCLUSIONES}


def montar_caso(cambios=None, estado_calidad="AVISO", json_modelado=None, despues=None):
    """Escribe el caso pequeño en tests/tmp_transformacion/.

    `cambios` modifica las tablas antes de escribirlas; `despues` toca data/raw/ después de calcular las huellas de
    calidad-datos.json, para el caso de la huella distinta.
    """
    if TMP.exists():
        shutil.rmtree(TMP)
    t = tablas_limpias()
    if cambios:
        cambios(t)
    for nombre, (cab, filas) in t.items():
        escribir_csv(TMP / "data" / "raw" / f"{nombre}.csv", cab, filas)
    entradas = [{"ruta": f"data/raw/{p.name}", "sha256": huella(p)} for p in sorted((TMP / "data" / "raw").glob("*.csv"))]
    (TMP / "informes").mkdir(parents=True, exist_ok=True)
    (TMP / "informes" / "calidad-datos.json").write_text(
        json.dumps({"metodo": "calidad-datos", "resultado": {"estado": estado_calidad}, "entradas": entradas}),
        encoding="utf-8")
    (TMP / "informes" / "modelado-datos.json").write_text(json.dumps(json_modelado or modelado()), encoding="utf-8")
    if despues:
        despues()


def ejecutar():
    """Ejecuta el script sobre el caso pequeño y devuelve (código de salida, JSON o None, salida de error)."""
    entorno = dict(os.environ, PYTHONUTF8="1")
    r = subprocess.run([sys.executable, "-W", "error", str(SCRIPT), "--caso", str(TMP)], capture_output=True,
                       text=True, encoding="utf-8", env=entorno, timeout=150)
    ruta = TMP / "informes" / "transformacion-datos.json"
    datos = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None
    return r.returncode, datos, r.stderr


def estado(d):
    """El estado del JSON, o None si no hay JSON."""
    return d["resultado"]["estado"] if d else None


def resumen(d):
    """El resumen y los fallos del JSON, para los mensajes."""
    if not d:
        return "sin JSON"
    fallos = [v["validacion"] for v in d.get("validaciones", []) if v["resultado"] == "falla"]
    return f"{d['resultado']['resumen']} | fallos: {fallos}"


def cruce(d, orden):
    """La entrada de un cruce del JSON."""
    return next((c for c in d.get("cruces", []) if c["orden"] == orden), None) if d else None


def fichas(registro):
    """Los números de ficha del registro de transformaciones."""
    return re.findall(r"^## (R-\d{3})", registro.read_text(encoding="utf-8"), re.M) if registro.exists() else []


# =====================================================================================================================
# 3. Parte 1: el código del script
# =====================================================================================================================

def probar_codigo():
    """Busca en el script resultados de comprobación puestos a mano (error 24) e importaciones de otros scripts."""
    if not SCRIPT.exists():
        comprobar(False, "no existe scripts/04_transformacion_datos.py")
        return
    codigo = SCRIPT.read_text(encoding="utf-8")
    claves = r"(coincide|cumple|cuadra|hecho|formato_igual|iguales|iguales_que_calidad|pasa)"
    for patron in [rf'"{claves}"\s*:\s*(True|False)\b', rf'\b{claves}\s*=\s*(True|False)\b',
                   r'"resultado"\s*:\s*"(pasa|falla)"\s*[,}]']:
        encontrados = re.findall(patron, codigo)
        comprobar(not encontrados, f"comprobación con el resultado escrito a mano: {encontrados}")
    comprobar(not re.search(r"import_module|exec_module|runpy|^from scripts|^import scripts", codigo, re.M),
              "el script importa otro script del caso")


# =====================================================================================================================
# 4. Parte 2: el caso pequeño limpio
# =====================================================================================================================

def probar_caso_limpio():
    """El caso limpio pasa entero: diez tablas, columnas nuevas, Calendario y registro."""
    montar_caso()
    codigo, d, err = ejecutar()
    comprobar(codigo == 0, f"caso limpio: el script sale con {codigo}; {err[-600:]}")
    if d is None:
        comprobar(False, "caso limpio: no hay JSON")
        return
    comprobar(estado(d) == "OK", f"caso limpio: estado {estado(d)}; {resumen(d)}")
    comprobar(d["fecha_datos"] == FECHA_PEQUENO, f"caso limpio: fecha_datos {d['fecha_datos']} y no la del último "
                                                 f"extracto, {FECHA_PEQUENO}")
    comprobar(d["particion"] is None and d["pendiente_modelo"] == [], "caso limpio: partición null y sin modelo")
    comprobar(sorted(s["tabla"] for s in d["salidas"]) == sorted(TABLAS), "caso limpio: las diez salidas")
    comprobar(all(s.get("que_es_una_fila") for s in d["salidas"]), "caso limpio: cada salida dice qué es una fila")
    comprobar(len(d["cruces"]) == 5 and all(c["hecho"] for c in d["cruces"]), "caso limpio: los cinco cruces hechos")
    comprobar(all(v["resultado"] == "pasa" for v in d["validaciones"]), f"caso limpio: {resumen(d)}")
    texto = (TMP / "informes" / "transformacion-datos.json").read_text(encoding="utf-8")
    comprobar("NaN" not in texto and "Infinity" not in texto, "caso limpio: el JSON lleva NaN o Infinity")
    md = TMP / "informes" / "transformacion-datos.md"
    md_texto = md.read_text(encoding="utf-8") if md.exists() else ""
    comprobar("Datos personales" in md_texto and "Registro de exclusiones" in md_texto,
              "caso limpio: el informe no tiene «Datos personales» o «Registro de exclusiones»")
    proc = TMP / "data" / "processed"
    for t in TABLAS:
        comprobar((proc / f"{t}.parquet").exists(), f"caso limpio: falta {t}.parquet")

    # componente_mwh: la CL20 queda vacía sin parar; las clases con regla, su componente
    clases = {f["clase_coste"]: f["componente_mwh"] for f in parquet(proc, "dim_clase_coste") or []}
    comprobar(clases.get("CL20", "x") is None and clases.get("CL10", "x") is None,
              f"CL20 y CL10 tienen que quedar con componente vacío: {clases}")
    comprobar(clases.get("CL04") == "combustible" and clases.get("CL01") == "tributos"
              and clases.get("CL11") == "operacion_mantenimiento" and clases.get("CL12") == "amortizacion",
              f"componentes del caso pequeño: {clases}")
    comp = d["cifras"]["componente_mwh"]
    comprobar(comp.get("operacion_mantenimiento") == {"apuntes": 2, "importe": "250.00"}
              and comp.get("tributos") == {"apuntes": 1, "importe": "500.00"},
              f"sumas por componente del caso pequeño: {comp}")

    # dim_centro_coste: el árbol aplanado
    centros = {f["centro_coste"]: f for f in parquet(proc, "dim_centro_coste") or []}
    comprobar(centros.get("OPER", {}).get("nodo") == "EXPL" and centros.get("ESTR", {}).get("nodo") == "ESTRN"
              and all(c.get("raiz") == "MERIDIANA" for c in centros.values()) and "nodo_padre" not in
              centros.get("OPER", {}), f"árbol aplanado del caso pequeño: {centros.get('OPER')}")

    # Una celda vacía de texto queda vacía (nulo), no como texto vacío
    ext = {f["id_apunte"]: f for f in parquet(proc, "hechos_extracto") or []}
    comprobar(ext.get(3, {}).get("centro_coste", "x") is None,
              f"centro_coste vacío del apunte 3 tiene que ser nulo: {ext.get(3, {}).get('centro_coste')!r}")
    comprobar("proyecto" not in ext.get(3, {}), "hechos_extracto no puede llevar la columna proyecto")
    comprobar(ext.get(1, {}).get("fichero") == "extracto_202501.csv", "fichero del apunte 1")

    # elemento_pep_liquidado: CL11 con liquidación lleno; lo que no es CL11, vacío aunque comparta documento
    comprobar(ext.get(8, {}).get("elemento_pep_liquidado") == "REC2025-MANT",
              f"el CL11 del documento D7 tiene que recibir REC2025-MANT: {ext.get(8, {}).get('elemento_pep_liquidado')}")
    comprobar(ext.get(9, {}).get("elemento_pep_liquidado", "x") is None,
              "un CL08 del documento con liquidación tiene que quedar vacío")
    comprobar(ext.get(7, {}).get("elemento_pep_liquidado", "x") is None,
              "la propia liquidación (CL20) tiene que quedar vacía")

    # fecha_mes del presupuesto de proyectos: el año de la liberación de su proyecto
    pp = parquet(proc, "hechos_presupuesto_proyectos") or []
    anios = defaultdict(set)
    for f in pp:
        anios[f["proyecto"]].add(f["fecha_mes"].year)
    comprobar(anios.get("REC2025") == {2025} and anios.get("INV2026") == {2026},
              f"años de fecha_mes por proyecto: {dict(anios)}")
    pg = parquet(proc, "hechos_presupuesto_gasto") or []
    comprobar(len(pg) == 48 and {f["fecha_mes"].year for f in pg} == {2025, 2026}
              and "mes" not in (pg[0] if pg else {}), f"presupuesto de gasto: {len(pg)} filas")

    # Calendario: cerrado hasta la fecha de cierre, el 28/02/2025; abierto desde el 01/03/2025
    cal = {f["fecha"]: f for f in parquet(proc, "calendario") or []}
    comprobar(cal.get(date(2025, 2, 28), {}).get("mes_cerrado") is True
              and cal.get(date(2025, 3, 1), {}).get("mes_cerrado") is False and len(cal) == 1096,
              "Calendario: 28/02/2025 cerrado y 01/03/2025 abierto, 1.096 días")
    fiscal = parquet(proc, "hechos_amortizacion_fiscal") or [{}]
    comprobar(fiscal[0].get("fecha_ejercicio") == date(2025, 12, 31), "fecha_ejercicio del 2025")

    # Exclusiones iguales que las del diseño del caso pequeño
    comprobar(all(x["coincide"] for x in d["exclusiones"]) and len(d["exclusiones"]) == 6,
              f"exclusiones del caso pequeño: {[(x['id'], x['registros'], x['registros_modelado']) for x in d['exclusiones']]}")

    # El registro: cuatro fichas la primera vez y ninguna más al volver a ejecutar sin cambiar reglas
    registro = TMP / "docs" / "modelo" / "registro-transformaciones.md"
    comprobar(fichas(registro) == ["R-001", "R-002", "R-003", "R-004"], f"fichas del registro: {fichas(registro)}")
    codigo2, d2, err2 = ejecutar()
    comprobar(codigo2 == 0 and estado(d2) == "OK", f"segunda ejecución: {codigo2} {err2[-300:]}")
    comprobar(fichas(registro) == ["R-001", "R-002", "R-003", "R-004"],
              f"la segunda ejecución sin cambiar reglas no puede añadir fichas: {fichas(registro)}")
    comprobar(d2 is not None and [t["ficha"] for t in d2["transformaciones"]] == [t["ficha"] for t in d["transformaciones"]],
              "la segunda ejecución tiene que citar las mismas fichas")


# =====================================================================================================================
# 5. Parte 3: los casos que tienen que salir en rojo o con aviso
# =====================================================================================================================

def sin_parquet():
    """Ningún Parquet en la carpeta de salida del caso pequeño."""
    return not list((TMP / "data" / "processed").glob("*.parquet"))


def probar_canarios():
    """Cada canario: el código de salida, el estado y su cifra."""
    # La huella de un fichero de entrada distinta de la de calidad-datos.json
    def tocar():
        ruta = TMP / "data" / "raw" / "clases_coste.csv"
        ruta.write_text(ruta.read_text(encoding="utf-8") + "CL99,Otra,fijo,no,x\n", encoding="utf-8")
    montar_caso(despues=tocar)
    codigo, d, _ = ejecutar()
    comprobar(codigo == 1 and estado(d) == "PARADO" and sin_parquet() and "huella" in resumen(d),
              f"huella distinta: tiene que parar sin tablas; sale {codigo}, {resumen(d)}")

    # Un apunte a un centro con una clase sin componente
    def cl10_a_centro(t):
        t["extracto_202502"][1].append(apunte(20, "202502", "D20", 1, "15", "CL10", centro="OPER"))
    montar_caso(cl10_a_centro)
    codigo, d, _ = ejecutar()
    comprobar(codigo == 1 and estado(d) == "PARADO" and sin_parquet(),
              f"apunte CL10 a un centro: tiene que parar; sale {codigo}, {resumen(d)}")

    # Un presupuesto con una columna «total»
    def con_total(t):
        cab, filas = t["presupuesto_gasto_2025"]
        t["presupuesto_gasto_2025"] = (cab + ["total"], [f + ["120.00"] for f in filas])
    montar_caso(con_total)
    codigo, d, _ = ejecutar()
    comprobar(codigo == 1 and estado(d) == "PARADO" and "total" in resumen(d) and sin_parquet(),
              f"columna total en el presupuesto: tiene que parar; sale {codigo}, {resumen(d)}")

    # Dos liquidaciones con el mismo documento: crecen las filas del cruce 5
    def dos_liquidaciones(t):
        t["extracto_202502"][1].append(apunte(12, "202502", "D7", 4, "28", "CL20", elemento="REC2025-REV",
                                              proyecto="REC2025", importe="-1.00", origen="liquidacion"))
    montar_caso(dos_liquidaciones)
    codigo, d, _ = ejecutar()
    c5 = cruce(d, 5)
    comprobar(codigo == 1 and estado(d) == "PARADO" and c5 is not None and c5["hecho"] is False
              and c5["filas_despues"] is not None and c5["filas_despues"] > c5["filas_antes"] and sin_parquet(),
              f"dos liquidaciones en un documento: tiene que parar con filas de más; sale {codigo}, {c5}")

    # Un elemento con un proyecto que no está en proyectos: sin pareja y contado
    def huerfano(t):
        t["elementos_pep"][1].append(["X-01", "NOEXISTE", "Otro", "MANT", "100"])
    montar_caso(huerfano)
    codigo, d, _ = ejecutar()
    c3 = cruce(d, 3)
    comprobar(codigo == 0 and estado(d) == "AVISO" and c3 is not None and c3["huerfanas_partida"]["filas"] == 1
              and len(d["pendientes"]) >= 1,
              f"elemento sin proyecto: tiene que contarse con aviso; sale {codigo}, {c3 and c3['huerfanas_partida']}")

    # Un importe con tres decimales: la suma cambia al pasar a filas
    def tres_decimales(t):
        t["presupuesto_gasto_2026"][1][0][3] = "10.005"
    montar_caso(tres_decimales)
    codigo, d, _ = ejecutar()
    comprobar(codigo == 1 and estado(d) == "PARADO" and sin_parquet(),
              f"suma del presupuesto que cambia al pasarla a filas: tiene que parar; sale {codigo}, {resumen(d)}")

    # Un CL11 sin liquidación en su documento: vacío y con aviso (reglas de negocio §5, regla 5)
    def cl11_sola(t):
        t["extracto_202502"][1].append(apunte(10, "202502", "D9", 1, "28", "CL11", centro="MANT", importe="70.00"))
    montar_caso(cl11_sola)
    codigo, d, _ = ejecutar()
    ext = {f["id_apunte"]: f for f in parquet(TMP / "data" / "processed", "hechos_extracto") or []}
    comprobar(codigo == 0 and estado(d) == "AVISO" and ext.get(10, {}).get("elemento_pep_liquidado", "x") is None
              and ext.get(8, {}).get("elemento_pep_liquidado") == "REC2025-MANT",
              f"CL11 sin liquidación: vacío y con aviso; sale {codigo}, {estado(d)}")

    # Un manifiesto que declara otro corte que el último extracto: la entrega no es la de los ficheros, así que para
    def manifiesto_de_otro_corte():
        (TMP / "data" / "raw" / "manifest.json").write_text(json.dumps({"corte": "2025-12-31"}), encoding="utf-8")
    montar_caso(despues=manifiesto_de_otro_corte)
    codigo, d, _ = ejecutar()
    comprobar(codigo == 1 and estado(d) == "PARADO" and sin_parquet() and "corte" in resumen(d),
              f"manifiesto con otro corte: tiene que parar sin tablas; sale {codigo}, {resumen(d)}")

    # El diseño sin aprobar y la calidad en PARADO
    montar_caso(json_modelado=modelado(aprobado=False))
    codigo, d, _ = ejecutar()
    comprobar(codigo == 1 and estado(d) == "PARADO" and sin_parquet(), f"diseño sin aprobar: sale {codigo}")
    montar_caso(json_modelado=modelado(estado="AVISO"))
    codigo, d, _ = ejecutar()
    comprobar(codigo == 1 and estado(d) == "PARADO", f"diseño en AVISO: sale {codigo}")
    montar_caso(estado_calidad="PARADO")
    codigo, d, _ = ejecutar()
    comprobar(codigo == 1 and estado(d) == "PARADO" and sin_parquet(), f"calidad en PARADO: sale {codigo}")

    # Una exclusión que no sale igual que en el diseño: aviso con las dos cifras
    otras = json.loads(json.dumps(EXCLUSIONES))
    otras[3]["registros"] = 6
    montar_caso(json_modelado=modelado(exclusiones=otras))
    codigo, d, _ = ejecutar()
    ex4 = next((x for x in (d or {}).get("exclusiones", []) if x["id"] == "EX-04"), None)
    comprobar(codigo == 0 and estado(d) == "AVISO" and ex4 is not None and ex4["registros"] == 5
              and ex4["registros_modelado"] == 6 and ex4["coincide"] is False,
              f"exclusión distinta del diseño: aviso con las dos cifras; sale {codigo}, {ex4}")

    # Una clase de coste sin regla de componente: aviso y pendiente
    def clase_nueva(t):
        t["clases_coste"][1].append(["CL99", "Otra", "fijo", "no", "x"])
    montar_caso(clase_nueva)
    codigo, d, _ = ejecutar()
    comprobar(codigo == 0 and estado(d) == "AVISO" and any("CL99" in json.dumps(p, ensure_ascii=False)
                                                           for p in d["pendientes"]),
              f"clase sin regla de componente: aviso y pendiente; sale {codigo}, {d and d['pendientes']}")


# =====================================================================================================================
# 6. Parte 4 (--datos): el JSON real contra la referencia y contra data/raw/ por otra vía
# =====================================================================================================================

def centimos(texto, decimales=2):
    """Un importe de texto en unidades enteras (céntimos o milésimas), sin redondear."""
    return int(Decimal(texto).scaleb(decimales))


def texto_de(unidades, decimales=2):
    """Unas unidades enteras escritas como importe con sus decimales."""
    return str(Decimal(unidades).scaleb(-decimales).quantize(Decimal(1).scaleb(-decimales)))


def componente_segunda_via(clase):
    """El componente del coste por MWh desde los atributos y nombres de la clase (reglas de negocio §4 y §6), sin el diccionario
    de códigos del script."""
    if clase["grupo"] in ("proyecto", "balance"):
        return None
    if clase["tributo"] == "si":
        return "tributos"
    if clase["nombre"].startswith("Combustible"):
        return "combustible"
    if clase["nombre"].startswith("Amortización") or clase["nombre"].startswith("Baja de la revisión"):
        return "amortizacion"
    if clase["nombre"] in ("Personal", "Mantenimiento ordinario", "Mantenimiento en parada", "Servicios y seguros"):
        return "operacion_mantenimiento"
    return "SIN_REGLA"


def segunda_via():
    """Rehace las cifras desde data/raw/ con el módulo csv y Decimal, sin pandas ni el script."""
    t = {p.stem: leer_csv(p) for p in RAW.glob("*.csv") if not p.stem.startswith("extracto_")}
    ficheros = sorted(RAW.glob("extracto_*.csv"))
    ext = [a for p in ficheros for a in leer_csv(p)]
    v = {}
    comp = {c["clase_coste"]: componente_segunda_via(c) for c in t["clases_coste"]}
    v["dimensiones"] = {
        "dim_clase_coste": {"filas": len(t["clases_coste"]),
                            "componente_vacio": sorted(k for k, c in comp.items() if c is None)},
        "dim_centro_coste": {"filas": len(t["centros_coste"])},
        "dim_elemento_pep": {"filas": len(t["elementos_pep"]),
                             "sin_proyecto": sum(1 for e in t["elementos_pep"]
                                                 if e["proyecto"] not in {p["proyecto"] for p in t["proyectos"]})},
        "dim_activo": {"filas": len(t["activos_fijos"]),
                       "coste": texto_de(sum(centimos(a["coste"]) for a in t["activos_fijos"]))}}
    padre = {j["nodo"]: j["nodo_padre"] for j in t["jerarquia_centros"]}
    v["dimensiones"]["dim_centro_coste"]["arbol"] = {c["centro_coste"]: [c["nodo_padre"], padre[c["nodo_padre"]]]
                                                     for c in t["centros_coste"]}
    liquidado = {}
    for a in ext:
        if a["clase_coste"] == "CL11":
            liq = [x["elemento_pep"] for x in ext if x["documento"] == a["documento"] and x["clase_coste"] == "CL20"]
            if liq:
                liquidado[a["documento"]] = liq[0]
    v["hechos_extracto"] = {"ficheros": len(ficheros), "filas": len(ext),
                            "importe": texto_de(sum(centimos(a["importe"]) for a in ext)),
                            "vacios": {c: sum(1 for a in ext if a[c] == "") for c in ("centro_coste", "elemento_pep",
                                                                                     "activo")},
                            "elemento_pep_liquidado": dict(sorted(liquidado.items()))}
    centros = [a for a in ext if a["centro_coste"]]
    v["apuntes_a_centros"] = {"apuntes": len(centros), "importe": texto_de(sum(centimos(a["importe"]) for a in centros))}
    por_comp = defaultdict(lambda: [0, 0])
    for a in centros:
        por_comp[comp.get(a["clase_coste"], "SIN_REGLA")][0] += 1
        por_comp[comp.get(a["clase_coste"], "SIN_REGLA")][1] += centimos(a["importe"])
    v["componente_mwh"] = {k: {"apuntes": n, "importe": texto_de(s)} for k, (n, s) in sorted(por_comp.items(),
                                                                                         key=lambda x: str(x[0]))}
    pg = {"2025": t["presupuesto_gasto_2025"], "2026": t["presupuesto_gasto_2026"]}
    esc = defaultdict(lambda: defaultdict(int))
    for a, x in pg.items():
        for f in x:
            esc[a][f["escenario"]] += sum(centimos(f[m]) for m in MESES)
    v["hechos_presupuesto_gasto"] = {
        "filas": sum(len(x) * 12 for x in pg.values()),
        "por_anio": {a: {"filas": len(x) * 12, "importe": texto_de(sum(centimos(f[m]) for f in x for m in MESES))}
                     for a, x in pg.items()},
        "escenarios_por_anio": {a: {k: texto_de(s) for k, s in sorted(e.items())} for a, e in sorted(esc.items())}}
    lib = {p["proyecto"]: int(p["fecha_liberacion"][:4]) for p in t["proyectos"]}
    pp = t["presupuesto_proyectos"]
    v["hechos_presupuesto_proyectos"] = {"filas": len(pp) * 12,
                                         "importe": texto_de(sum(centimos(f[m]) for f in pp for m in MESES)),
                                         "anio_por_proyecto": {f["proyecto"]: lib[f["proyecto"]] for f in pp}}
    op = t["operacion_mensual"]
    v["hechos_operacion"] = {"filas": len(op), "mwh_brutos": texto_de(sum(centimos(f["mwh_brutos"], 3) for f in op), 3),
                             "valor_energia": texto_de(sum(centimos(f["valor_energia"]) for f in op)),
                             "dias_parada": sum(int(f["dias_parada"]) for f in op)}
    af = t["amortizacion_fiscal"]
    v["hechos_amortizacion_fiscal"] = {"filas": len(af), **{c: texto_de(sum(centimos(f[c]) for f in af))
                                                            for c in ("contable", "fiscal", "ajuste")}}
    desde, hasta, ref = date(2024, 1, 1), date(2026, 12, 31), date(2025, 12, 31)
    dias = [date.fromordinal(o) for o in range(desde.toordinal(), hasta.toordinal() + 1)]
    v["calendario"] = {"dias": len(dias), "meses": len({(d.year, d.month) for d in dias}),
                       "dias_meses_cerrados": sum(1 for d in dias if (d.year, d.month) <= (ref.year, ref.month)),
                       "desde": desde.isoformat(), "hasta": hasta.isoformat()}
    return v


def desde_parquet():
    """Las mismas cifras leídas de los Parquet de data/processed/ con pyarrow (la salida del script)."""
    p = {t: parquet(PROCESSED, t) for t in TABLAS}
    if any(x is None for x in p.values()):
        return None
    c100 = lambda x: round(x * 100)     # noqa: E731  importe guardado en euros, de vuelta a céntimos
    comp = {f["clase_coste"]: f["componente_mwh"] for f in p["dim_clase_coste"]}
    ext = p["hechos_extracto"]
    centros = [a for a in ext if a["centro_coste"] is not None]
    por_comp = defaultdict(lambda: [0, 0])
    for a in centros:
        por_comp[comp[a["clase_coste"]]][0] += 1
        por_comp[comp[a["clase_coste"]]][1] += c100(a["importe"])
    pg = p["hechos_presupuesto_gasto"]
    esc = defaultdict(lambda: defaultdict(int))
    for f in pg:
        esc[str(f["fecha_mes"].year)][f["escenario"]] += c100(f["importe"])
    anios = {}
    for f in p["hechos_presupuesto_proyectos"]:
        anios.setdefault(f["proyecto"], set()).add(f["fecha_mes"].year)
    cal = p["calendario"]
    return {
        "dimensiones": {
            "dim_clase_coste": {"filas": len(p["dim_clase_coste"]),
                                "componente_vacio": sorted(k for k, c in comp.items() if c is None)},
            "dim_centro_coste": {"filas": len(p["dim_centro_coste"]),
                                 "arbol": {c["centro_coste"]: [c["nodo"], c["raiz"]] for c in p["dim_centro_coste"]}},
            "dim_elemento_pep": {"filas": len(p["dim_elemento_pep"]),
                                 "sin_proyecto": sum(1 for e in p["dim_elemento_pep"] if e["nombre_proyecto"] is None)},
            "dim_activo": {"filas": len(p["dim_activo"]),
                           "coste": texto_de(sum(c100(a["coste"]) for a in p["dim_activo"]))}},
        "hechos_extracto": {"ficheros": len({a["fichero"] for a in ext}), "filas": len(ext),
                            "importe": texto_de(sum(c100(a["importe"]) for a in ext)),
                            "vacios": {c: sum(1 for a in ext if a[c] is None) for c in ("centro_coste", "elemento_pep",
                                                                                      "activo")},
                            "elemento_pep_liquidado": dict(sorted((a["documento"], a["elemento_pep_liquidado"])
                                                                  for a in ext if a["elemento_pep_liquidado"]))},
        "apuntes_a_centros": {"apuntes": len(centros), "importe": texto_de(sum(c100(a["importe"]) for a in centros))},
        "componente_mwh": {k: {"apuntes": n, "importe": texto_de(s)} for k, (n, s) in sorted(por_comp.items(),
                                                                                         key=lambda x: str(x[0]))},
        "hechos_presupuesto_gasto": {
            "filas": len(pg),
            "por_anio": {str(a): {"filas": sum(1 for f in pg if f["fecha_mes"].year == a),
                                  "importe": texto_de(sum(c100(f["importe"]) for f in pg if f["fecha_mes"].year == a))}
                         for a in (2025, 2026)},
            "escenarios_por_anio": {a: {k: texto_de(s) for k, s in sorted(e.items())}
                                    for a, e in sorted(esc.items())}},
        "hechos_presupuesto_proyectos": {
            "filas": len(p["hechos_presupuesto_proyectos"]),
            "importe": texto_de(sum(c100(f["importe"]) for f in p["hechos_presupuesto_proyectos"])),
            "anio_por_proyecto": {k: (min(a) if len(a) == 1 else sorted(a)) for k, a in anios.items()}},
        "hechos_operacion": {"filas": len(p["hechos_operacion"]),
                             "mwh_brutos": texto_de(sum(round(f["mwh_brutos"] * 1000) for f in p["hechos_operacion"]), 3),
                             "valor_energia": texto_de(sum(c100(f["valor_energia"]) for f in p["hechos_operacion"])),
                             "dias_parada": sum(f["dias_parada"] for f in p["hechos_operacion"])},
        "hechos_amortizacion_fiscal": {"filas": len(p["hechos_amortizacion_fiscal"]),
                                       **{c: texto_de(sum(c100(f[c]) for f in p["hechos_amortizacion_fiscal"]))
                                          for c in ("contable", "fiscal", "ajuste")}},
        "calendario": {"dias": len(cal), "meses": len({f["primer_dia_mes"] for f in cal}),
                       "dias_meses_cerrados": sum(1 for f in cal if f["mes_cerrado"]),
                       "desde": min(f["fecha"] for f in cal).isoformat(), "hasta": max(f["fecha"] for f in cal).isoformat()}}


def comparar(nombre, a, b, ruta=""):
    """Compara dos diccionarios de cifras clave a clave y apunta cada diferencia con las dos cifras."""
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            comparar(nombre, a.get(k), b.get(k), f"{ruta}.{k}")
        return
    comprobar(a == b, f"{nombre}{ruta}: {a!r} frente a {b!r}")


def probar_real():
    """El JSON real contra la referencia, la segunda vía contra la referencia y contra los Parquet."""
    if not JSON_REAL.exists() or not REFERENCIA.exists():
        comprobar(False, "falta el JSON real de transformación o la referencia")
        return
    d = json.loads(JSON_REAL.read_text(encoding="utf-8"))
    ref = json.loads(REFERENCIA.read_text(encoding="utf-8"))
    comprobar("transformacion" in ref, "la referencia no tiene la clave «transformacion»")
    r = {k: v for k, v in ref.get("transformacion", {}).items() if k != "origen"}
    comprobar(bool(ref.get("transformacion", {}).get("origen")), "la referencia de transformación no dice su origen")
    print("Vía 1: informes/transformacion-datos.json y data/processed/*.parquet, que deja el script con pandas.")
    print("Vía 2: data/raw/*.csv leídos como texto con el módulo csv y sumados con Decimal, sin pandas.")
    v = segunda_via()
    comparar("JSON frente a referencia", d.get("cifras", {}), r)
    comparar("segunda vía frente a referencia", v, r)
    pq_cifras = desde_parquet()
    comprobar(pq_cifras is not None, "faltan Parquet en data/processed/")
    if pq_cifras is not None:
        comparar("Parquet frente a segunda vía", pq_cifras, v)

    # Las exclusiones del código frente a las del diseño
    mod = json.loads(MODELADO_REAL.read_text(encoding="utf-8"))
    suyas = {x["id"]: x for x in mod["exclusiones"]}
    for x in d["exclusiones"]:
        comprobar(x["registros"] == suyas[x["id"]]["registros"] and x.get("importe") == suyas[x["id"]].get("importe"),
                  f"exclusión {x['id']}: {x['registros']} y {x.get('importe')} frente a "
                  f"{suyas[x['id']]['registros']} y {suyas[x['id']].get('importe')}")

    # Estado, fecha de los datos, huellas y validaciones
    comprobar(d["resultado"]["estado"] == "OK", f"estado del JSON real: {d['resultado']['estado']}")
    comprobar(d["fecha_datos"] == "2025-12-31", "fecha_datos del JSON real")
    comprobar(all(x["resultado"] == "pasa" for x in d["validaciones"]), f"validaciones del JSON real: {resumen(d)}")
    calidad = json.loads(CALIDAD_REAL.read_text(encoding="utf-8"))
    comprobar(len(calidad["entradas"]) == 35, "calidad-datos.json tiene que traer 35 entradas")
    for e in calidad["entradas"]:
        comprobar(huella(CASO / e["ruta"]) == e["sha256"], f"huella cambiada: {e['ruta']}")
    for s in d["salidas"]:
        comprobar(huella(CASO / s["ruta"]) == s["sha256"], f"huella de la salida distinta de la del JSON: {s['ruta']}")
    comprobar(MD_REAL.exists(), "falta informes/transformacion-datos.md")


# =====================================================================================================================
# 7. Ejecución
# =====================================================================================================================

if __name__ == "__main__":
    print(f"Intérprete: {sys.executable}")
    try:
        probar_codigo()
        if SCRIPT.exists():
            probar_caso_limpio()
            probar_canarios()
        else:
            comprobar(False, "sin script no se puede probar ningún caso pequeño")
        if "--datos" in sys.argv:
            probar_real()
    finally:
        if TMP.exists():
            shutil.rmtree(TMP)
    if FALLOS:
        print(f"\n{len(FALLOS)} caso(s) fallan")
        sys.exit(1)
    print("Todas las comprobaciones pasan")
    sys.exit(0)
