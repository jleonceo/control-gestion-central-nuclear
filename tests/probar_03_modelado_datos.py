"""Prueba de scripts/03_modelado_datos.py.

El script no se importa: se ejecuta como proceso aparte, con el Python del caso y -W error, sobre un caso pequeño que
esta prueba escribe en tests/tmp_modelado/ (se crea al empezar y se borra al terminar). Así ninguna línea del script se
ejecuta al cargar esta prueba.

Cinco partes:

1. El caso pequeño limpio: cada clave de grano única, el JSON con estado PARADO y aprobado false, el plan de cruces
   escrito y el informe generado.
2. Los canarios que TIENEN que salir en rojo en el script:
   - una clave de grano repetida en el extracto (dos apuntes con el mismo id_apunte);
   - la pareja documento y posición repetida con id distinto;
   - una clave compuesta repetida en el presupuesto de 2026 (escenario, clase y centro);
   - un apunte con fecha fuera del calendario;
   - un apunte con elemento de proyecto y activo a la vez;
   - un manifiesto que declara otro corte que el último extracto.
   La fecha de cierre del caso pequeño es la de su último extracto, el 28/02/2025 (reglas de negocio 1.10, §5).
3. La aprobación: solo vale la línea fija dentro de «Decisiones de modelado»; la plantilla con <nombre> o la línea en
   otro apartado no aprueban.
4. El código del script: ninguna comprobación con su resultado escrito a mano.
5. El JSON real contra tests/cifras_de_referencia.json (clave "modelado") y, por una segunda vía, contra los CSV de
   data/raw/ leídos con el módulo csv y Decimal: otra lectura y otra suma que las del script, que usa pandas. Las
   huellas de data/raw/ son las de entradas en informes/calidad-datos.json. data/raw/ solo se lee. Las relaciones
   del JSON, iguales a las del modelo de Power BI, leídas de powerbi/.../relationships.tmdl.

Sale con 0 si todo pasa y con 1 si algo falla; imprime cada caso que falla.
Se ejecuta con el Python del entorno creado con environment_congelado.yml y -W error:
    python -W error tests/probar_03_modelado_datos.py
"""

import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path

# =====================================================================================================================
# 1. Rutas y utilidades
# =====================================================================================================================

CASO = Path(__file__).resolve().parents[1]
SCRIPT = CASO / "scripts" / "03_modelado_datos.py"
TMP = CASO / "tests" / "tmp_modelado"
RAW = CASO / "data" / "raw"
REFERENCIA = CASO / "tests" / "cifras_de_referencia.json"
JSON_REAL = CASO / "informes" / "modelado-datos.json"
MD_REAL = CASO / "informes" / "modelado-datos.md"
CALIDAD = CASO / "informes" / "calidad-datos.json"
RELACIONES_PBI = CASO / "powerbi" / "control_gestion_central_nuclear.SemanticModel" / "definition" / "relationships.tmdl"
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]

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
    """Lee un CSV de data/raw/ como lista de diccionarios de texto, sin pandas."""
    with open(ruta, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


# =====================================================================================================================
# 2. El caso pequeño
# =====================================================================================================================

CAB_EXTRACTO = ["id_apunte", "sociedad", "area_costes", "ejercicio", "periodo", "documento", "posicion",
                "fecha_contabilizacion", "clase_coste", "centro_coste", "elemento_pep", "proyecto", "activo", "texto",
                "importe", "moneda", "origen"]

MD_SIN_APROBAR = """# Modelo de datos

## 9. Decisiones de modelado

La persona responsable aprueba con la línea `Aprobado: sí · <nombre> · AAAA-MM-DD`.

## 10. Observaciones y pendientes

Nada.
"""


def apunte(i, mes, doc, pos, dia, clase, centro="", elemento="", proyecto="", activo="", importe="100.00",
           origen="factura"):
    """Una fila del extracto del caso pequeño."""
    return [str(i), "MER1", "MER0", mes[:4], str(int(mes[4:])), doc, str(pos), f"{mes[:4]}-{mes[4:]}-{dia}", clase,
            centro, elemento, proyecto, activo, "texto", importe, "EUR", origen]


def extracto_limpio():
    """Dos meses de extracto: gasto, amortización, cargo a proyecto, liquidación con su mantenimiento en parada,
    activación con el código que es a la vez proyecto y activo."""
    ene = [
        apunte(1, "202501", "D1", 1, "10", "CL01", centro="OPER", importe="500.00", origen="devengo"),
        apunte(2, "202501", "D2", 1, "31", "CL12", centro="OPER", activo="INST", importe="80.00",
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
        apunte(8, "202502", "D7", 2, "28", "CL11", centro="OPER", importe="200.00", origen="liquidacion"),
        apunte(9, "202502", "D8", 1, "28", "CL12", centro="OPER", activo="INST", importe="80.00",
               origen="amortizacion"),
    ]
    return ene, feb


def montar_caso(cambios=None, md=MD_SIN_APROBAR):
    """Escribe el caso pequeño en tests/tmp_modelado/. `cambios` recibe el diccionario de tablas y lo modifica."""
    if TMP.exists():
        shutil.rmtree(TMP)
    ene, feb = extracto_limpio()
    t = {
        "jerarquia_centros": (["nodo", "nodo_padre", "nombre", "tipo"],
                              [["MERIDIANA", "", "Central", "raiz"], ["EXPL", "MERIDIANA", "Explotación", "nodo"],
                               ["OPER", "EXPL", "Operación", "centro"]]),
        "centros_coste": (["centro_coste", "nombre", "nodo_padre", "responsable", "valido_desde", "valido_hasta",
                           "centro_beneficio"],
                          [["OPER", "Operación", "EXPL", "Jefe", "1988-01-01", "9999-12-31", "MERIDIANA"]]),
        "clases_coste": (["clase_coste", "nombre", "grupo", "tributo", "inductor"],
                         [[c, c, g, "no", "x"] for c, g in [("CL01", "variable"), ("CL10", "proyecto"),
                                                            ("CL11", "escalonado"), ("CL12", "fijo"),
                                                            ("CL15", "proyecto"), ("CL20", "proyecto"),
                                                            ("CL30", "balance")]]),
        "proyectos": (["proyecto", "nombre", "tipo", "estado", "fecha_liberacion", "fecha_fin", "presupuesto"],
                      [["REC2025", "Recarga", "recarga", "cerrado", "2025-02-01", "2025-02-28", "200.00"],
                       ["INV2025", "Inversión", "inversion", "cerrado", "2025-01-01", "2025-12-31", "300.00"]]),
        "elementos_pep": (["elemento_pep", "proyecto", "nombre", "receptor", "porcentaje"],
                          [["REC2025-MANT", "REC2025", "Mant", "MANT", "100"],
                           ["INV2025-01", "INV2025", "Inv", "activo en curso", "100"]]),
        "activos_fijos": (["activo", "nombre", "clase", "fecha_alta", "coste", "pendiente_1_1_2024",
                           "fecha_fin_amortizacion", "fiscal_acumulada_1_1_2024"],
                          [["INST", "Instalación", "instalacion", "1988-01-01", "1000.00", "500.00", "2029-12-31",
                            "400.00"],
                           ["INV2025", "Inversión", "inversion", "2025-12-31", "300.00", "", "2029-12-31", ""]]),
        "amortizacion_fiscal": (["activo", "ejercicio", "contable", "fiscal_maxima", "fiscal", "ajuste"],
                                [["INST", "2025", "160.00", "30.00", "30.00", "130.00"]]),
        "operacion_mensual": (["mes", "dias_parada", "horas_disponibles", "factor_carga", "mwh_brutos",
                               "precio_eur_mwh", "valor_energia"],
                              [["2025-01-01", "0", "744", "0.9000", "669600.000", "60.00", "40176000.00"],
                               ["2025-02-01", "28", "0", "0.9000", "0.000", "55.00", "0.00"]]),
        "presupuesto_gasto_2025": (["escenario", "clase_coste", "centro_coste"] + MESES,
                                   [["base", "CL01", "OPER"] + ["10.00"] * 12]),
        "presupuesto_gasto_2026": (["escenario", "clase_coste", "centro_coste"] + MESES,
                                   [["base", "CL01", "OPER"] + ["10.00"] * 12,
                                    ["prorroga", "CL01", "OPER"] + ["11.00"] * 12]),
        "presupuesto_proyectos": (["proyecto", "elemento_pep"] + MESES,
                                  [["REC2025", "REC2025-MANT", "0.00", "200.00"] + ["0.00"] * 10]),
        "extracto_202501": (CAB_EXTRACTO, ene),
        "extracto_202502": (CAB_EXTRACTO, feb),
    }
    if cambios:
        cambios(t)
    for nombre, (cab, filas) in t.items():
        escribir_csv(TMP / "data" / "raw" / f"{nombre}.csv", cab, filas)
    (TMP / "informes").mkdir(parents=True, exist_ok=True)
    (TMP / "docs" / "modelo").mkdir(parents=True, exist_ok=True)
    (TMP / "docs" / "modelo" / "modelo-datos.md").write_text(md, encoding="utf-8")


def ejecutar():
    """Ejecuta el script sobre el caso pequeño y devuelve (código de salida, JSON o None, salida de error)."""
    entorno = dict(os.environ, PYTHONUTF8="1")
    r = subprocess.run([sys.executable, "-W", "error", str(SCRIPT), "--caso", str(TMP)], capture_output=True,
                       text=True, encoding="utf-8", env=entorno, timeout=150)
    ruta = TMP / "informes" / "modelado-datos.json"
    datos = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None
    return r.returncode, datos, r.stderr


def tabla(datos, nombre):
    """La entrada de una tabla en el JSON del script."""
    return next((t for t in datos["tablas"] if t["tabla"] == nombre), None) if datos else None


def fallos_de(datos):
    """Textos de los fallos de validación del JSON."""
    return " | ".join(f["comprobacion"] for f in datos["validacion"]["fallos"]) if datos else ""


# =====================================================================================================================
# 3. Partes 1 a 3: el caso pequeño, los canarios y la aprobación
# =====================================================================================================================

def probar_caso_limpio():
    """El caso limpio pasa entero y deja el JSON en PARADO, sin aprobar."""
    montar_caso()
    codigo, d, err = ejecutar()
    comprobar(codigo == 0, f"caso limpio: el script sale con {codigo}; {err[-400:]}")
    if d is None:
        comprobar(False, "caso limpio: no hay JSON")
        return
    comprobar(all(t["clave_unica"] for t in d["tablas"]), "caso limpio: todas las claves de grano únicas")
    comprobar(d["resultado"]["estado"] == "PARADO", f"caso limpio: estado {d['resultado']['estado']}")
    comprobar(d["aprobado"]["aprobado"] is False, "caso limpio: aprobado tiene que ser false")
    comprobar(len(d["plan_cruces"]) > 0, "caso limpio: plan de cruces vacío")
    # La fecha de cierre es la del último extracto, febrero de 2025 (reglas de negocio 1.10, §5). Los meses sin real
    # son de marzo de 2025 en adelante: EX-01 son las 10 filas de 2025 (100,00 €) y las 24 de 2026 (252,00 €)
    comprobar(d["fecha_datos"] == "2025-02-28", f"caso limpio: fecha_datos {d['fecha_datos']} y no la del último "
                                                "extracto, 2025-02-28")
    c = d["calendario"]
    comprobar(c["meses_cerrados"] == 14 and c["ultimo_mes_cerrado"] == "2025-02" and c["ultimo_periodo_completo"],
              f"caso limpio: calendario cerrado hasta {c['ultimo_mes_cerrado']}, {c['meses_cerrados']} meses")
    ex01 = next(x for x in d["exclusiones"] if x["id"] == "EX-01")
    comprobar(ex01["registros"] == 34 and ex01["importe"] == "352.00",
              f"caso limpio: EX-01 con {ex01['registros']} filas y {ex01['importe']} € y no 34 y 352.00")
    comprobar(d["validacion"]["fallos"] == [], f"caso limpio: fallos {fallos_de(d)}")
    comprobar(tabla(d, "extracto")["filas"] == 9, "caso limpio: 9 apuntes leídos de 2 ficheros")
    comprobar(d["claves_propias"]["mantenimiento_en_parada"]["apuntes"] == 1, "caso limpio: un apunte CL11")
    comprobar(d["claves_propias"]["mantenimiento_en_parada"]["con_su_liquidacion"] == 1,
              "caso limpio: el CL11 encuentra su liquidación por documento")
    comprobar(d["claves_propias"]["codigo_proyecto_y_activo"]["codigos"] == ["INV2025"],
              "caso limpio: INV2025 es a la vez proyecto y activo")
    comprobar(d["claves_propias"]["codigo_proyecto_y_activo"]["apuntes_con_activo_y_elemento"] == 0,
              "caso limpio: ningún apunte con activo y elemento")
    p = {x["tabla"]: x for x in d["power_query"]["paso_a_filas"]}
    comprobar(p["presupuesto_gasto_2026"]["filas_despues"] == 24 and p["presupuesto_gasto_2026"]["suma_cuadra"],
              "caso limpio: presupuesto de 2026 pasado a filas, 24 filas con la misma suma")
    comprobar(p["presupuesto_gasto_2026"].get("suma_por_escenario") == {"base": "120.00", "prorroga": "132.00"},
              f"caso limpio: suma del presupuesto de 2026 por escenario "
              f"{p['presupuesto_gasto_2026'].get('suma_por_escenario')}")
    comprobar(d["calendario"]["desde"] == "2024-01-01" and d["calendario"]["hasta"] == "2026-12-31",
              f"caso limpio: rango del calendario {d['calendario']['desde']} a {d['calendario']['hasta']}")
    texto = (TMP / "informes" / "modelado-datos.json").read_text(encoding="utf-8")
    comprobar("NaN" not in texto and "Infinity" not in texto, "caso limpio: el JSON lleva NaN o Infinity")
    md = TMP / "informes" / "modelado-datos.md"
    comprobar(md.exists() and "Datos personales" in md.read_text(encoding="utf-8"),
              "caso limpio: falta el informe o su apartado «Datos personales»")


def probar_canarios():
    """Cada canario tiene que salir en rojo: código 1 y su fallo en el JSON."""
    def id_repetido(t):
        fila = list(t["extracto_202502"][1][0])
        fila[0] = "1"
        fila[5] = "D9"
        t["extracto_202502"][1].append(fila)
    montar_caso(id_repetido)
    codigo, d, _ = ejecutar()
    comprobar(codigo == 1, f"id_apunte repetido: el script tiene que salir con 1 y sale con {codigo}")
    e = tabla(d, "extracto")
    comprobar(e is not None and e["clave_unica"] is False and e["filas_repetidas"] == 2,
              f"id_apunte repetido: clave del extracto {e and (e['clave_unica'], e['filas_repetidas'])}")
    comprobar("extracto" in fallos_de(d), "id_apunte repetido: el fallo no está en la validación")
    comprobar(d is not None and d["resultado"]["riesgo"] == "alto", "id_apunte repetido: riesgo alto")

    def doc_pos_repetido(t):
        fila = list(t["extracto_202502"][1][0])
        fila[0] = "99"
        t["extracto_202502"][1].append(fila)
    montar_caso(doc_pos_repetido)
    codigo, d, _ = ejecutar()
    comprobar(codigo == 1 and d is not None and d["unicidad_extra"]["documento_posicion"]["filas_repetidas"] == 2,
              "documento y posición repetidos: tiene que salir en rojo con 2 filas")

    def clave_2026_repetida(t):
        t["presupuesto_gasto_2026"][1].append(["base", "CL01", "OPER"] + ["1.00"] * 12)
    montar_caso(clave_2026_repetida)
    codigo, d, _ = ejecutar()
    p = tabla(d, "presupuesto_gasto_2026")
    comprobar(codigo == 1 and p is not None and p["clave_unica"] is False,
              "presupuesto 2026 con escenario, clase y centro repetidos: tiene que salir en rojo")

    def fecha_fuera(t):
        fila = apunte(50, "202502", "D50", 1, "28", "CL01", centro="OPER")
        fila[7] = "2031-02-28"
        t["extracto_202502"][1].append(fila)
    montar_caso(fecha_fuera)
    codigo, d, _ = ejecutar()
    comprobar(codigo == 1 and d is not None and "fecha" in fallos_de(d),
              f"apunte de 2031 en el fichero de febrero de 2025: tiene que salir en rojo; fallos {fallos_de(d)}")

    def activo_y_elemento(t):
        t["extracto_202501"][1][2][12] = "INV2025"
    montar_caso(activo_y_elemento)
    codigo, d, _ = ejecutar()
    comprobar(codigo == 1 and d is not None
              and d["claves_propias"]["codigo_proyecto_y_activo"]["apuntes_con_activo_y_elemento"] == 1,
              "apunte con elemento y activo a la vez: tiene que salir en rojo")

    # Un manifiesto que declara otro corte que el último extracto: no se puede fijar la fecha de cierre
    montar_caso()
    (TMP / "data" / "raw" / "manifest.json").write_text(json.dumps({"corte": "2025-12-31"}), encoding="utf-8")
    codigo, d, err = ejecutar()
    comprobar(codigo == 1 and d is None, f"manifiesto con otro corte: tiene que parar sin JSON; sale {codigo}")


def probar_aprobacion():
    """Solo la línea fija dentro de «Decisiones de modelado» aprueba."""
    aprobado = MD_SIN_APROBAR.replace("## 10.", "Aprobado: sí · Persona responsable · 2026-12-02\n\n## 10.")
    montar_caso(md=aprobado)
    codigo, d, _ = ejecutar()
    comprobar(d is not None and d["aprobado"] == {"aprobado": True, "fecha": "2026-12-02",
                                                   "quien": "Persona responsable"},
              f"aprobación válida no leída: {d and d['aprobado']}")
    comprobar(d is not None and d["resultado"]["estado"] != "PARADO", "aprobado: el estado no puede seguir PARADO")

    plantilla = MD_SIN_APROBAR.replace("## 10.", "Aprobado: sí · <nombre> · AAAA-MM-DD\n\n## 10.")
    montar_caso(md=plantilla)
    _, d, _ = ejecutar()
    comprobar(d is not None and d["aprobado"]["aprobado"] is False, "la plantilla con <nombre> no aprueba")

    fuera = MD_SIN_APROBAR + "\nAprobado: sí · Persona responsable · 2026-12-02\n"
    montar_caso(md=fuera)
    _, d, _ = ejecutar()
    comprobar(d is not None and d["aprobado"]["aprobado"] is False,
              "una línea de aprobación fuera de «Decisiones de modelado» no aprueba")


# =====================================================================================================================
# 4. Parte 4: ninguna comprobación con su resultado escrito a mano
# =====================================================================================================================

def probar_codigo():
    """Busca en el script resultados de comprobación puestos a mano (error 24)."""
    if not SCRIPT.exists():
        comprobar(False, "no existe scripts/03_modelado_datos.py")
        return
    codigo = SCRIPT.read_text(encoding="utf-8")
    for patron in [r'"(cumple|clave_unica|cuadra|suma_cuadra|iguales|mismo_tipo)"\s*:\s*(True|False)\b',
                   r'\b(cumple|clave_unica|cuadra|suma_cuadra|iguales|mismo_tipo)\s*=\s*(True|False)\b']:
        encontrados = re.findall(patron, codigo)
        comprobar(not encontrados, f"comprobación con el resultado escrito a mano: {encontrados}")
    comprobar("import_module" not in codigo and "exec_module" not in codigo,
              "el script importa otro script del caso")


# =====================================================================================================================
# 5. Parte 5: el JSON real contra la referencia y contra data/raw/ por otra vía
# =====================================================================================================================

def segunda_via():
    """Rehace las cifras de control desde los CSV con el módulo csv y Decimal, sin pandas ni el script."""
    t = {p.stem: leer_csv(p) for p in RAW.glob("*.csv") if not p.stem.startswith("extracto_")}
    ext = []
    for p in sorted(RAW.glob("extracto_*.csv")):
        ext += leer_csv(p)
    r = {"filas": {k: len(v) for k, v in t.items()}}
    r["filas"]["extracto"] = len(ext)
    r["documento_posicion_repetidas"] = sum(n for n in Counter((a["documento"], a["posicion"]) for a in ext).values()
                                            if n > 1)
    fechas = sorted(a["fecha_contabilizacion"] for a in ext)
    r["fecha_min"], r["fecha_max"] = fechas[0], fechas[-1]
    r["escenarios_2025"] = sorted({f["escenario"] for f in t["presupuesto_gasto_2025"]})
    r["escenarios_2026"] = sorted({f["escenario"] for f in t["presupuesto_gasto_2026"]})
    r["paso_a_filas"] = {}
    for nombre in ["presupuesto_gasto_2025", "presupuesto_gasto_2026", "presupuesto_proyectos"]:
        filas = t[nombre]
        r["paso_a_filas"][nombre] = {"filas": len(filas) * 12,
                                     "suma": str(sum(Decimal(f[m]) for f in filas for m in MESES))}
    centros = [a for a in ext if a["centro_coste"]]
    a2024 = [a for a in centros if a["fecha_contabilizacion"][:4] == "2024"]
    r["centros_2024"] = {"apuntes": len(a2024), "importe": str(sum(Decimal(a["importe"]) for a in a2024))}
    sin_centro = [a for a in ext if not a["centro_coste"]]
    r["sin_centro"] = {"apuntes": len(sin_centro), "importe": str(sum(Decimal(a["importe"]) for a in sin_centro))}
    meses_sin_mwh = [f["mes"][:7] for f in t["operacion_mensual"] if Decimal(f["mwh_brutos"]) == 0]
    r["meses_sin_mwh"] = meses_sin_mwh
    gasto_mes = [a for a in centros if a["fecha_contabilizacion"][:7] in meses_sin_mwh]
    r["gasto_meses_sin_mwh"] = str(sum(Decimal(a["importe"]) for a in gasto_mes))
    r["presupuesto_2026"] = {"filas": len(t["presupuesto_gasto_2026"]) * 12,
                             "suma": r["paso_a_filas"]["presupuesto_gasto_2026"]["suma"]}
    meses = sorted({a["fecha_contabilizacion"][:7] for a in ext})
    amort = defaultdict(set)
    for a in ext:
        if a["clase_coste"] in ("CL12", "CL13"):
            amort[a["activo"]].add(a["fecha_contabilizacion"][:7])
    r["activo_mes_sin_amortizacion"] = sum(len(meses) - len(amort[f["activo"]]) for f in t["activos_fijos"])
    comunes = sorted({f["proyecto"] for f in t["proyectos"]} & {f["activo"] for f in t["activos_fijos"]})
    r["codigos_proyecto_y_activo"] = comunes
    como_activo = [a for a in ext if a["activo"] in comunes]
    r["apuntes_codigo_como_activo"] = {"apuntes": len(como_activo),
                                       "importe": str(sum(Decimal(a["importe"]) for a in como_activo))}
    r["apuntes_codigo_como_proyecto"] = sum(1 for a in ext if a["proyecto"] in comunes)
    cl11 = [a for a in ext if a["clase_coste"] == "CL11"]
    r["cl11"] = {"apuntes": len(cl11), "importe": str(sum(Decimal(a["importe"]) for a in cl11))}
    dias = (date(2026, 12, 31) - date(2024, 1, 1)).days + 1
    r["calendario_dias"] = dias
    return r


def relaciones_power_bi():
    """Las relaciones del modelo de Power BI, leídas de relationships.tmdl: (id, desde, hacia, claves, activa)."""
    salida = []
    for bloque in RELACIONES_PBI.read_text(encoding="utf-8").split("relationship ")[1:]:
        lineas = [x.strip() for x in bloque.splitlines() if x.strip()]
        campos = dict(x.split(": ", 1) for x in lineas[1:])
        desde, col_desde = campos["fromColumn"].split(".")
        hacia, col_hacia = campos["toColumn"].split(".")
        salida.append((lineas[0], desde, hacia, [col_desde], [col_hacia],
                       "no" if campos.get("isActive") == "false" else "sí"))
    return salida


def probar_real():
    """El JSON real contra la referencia guardada y contra la segunda vía."""
    if not JSON_REAL.exists() or not REFERENCIA.exists():
        comprobar(False, "falta el JSON real de modelado o la referencia")
        return
    d = json.loads(JSON_REAL.read_text(encoding="utf-8"))
    ref = json.loads(REFERENCIA.read_text(encoding="utf-8"))
    comprobar("modelado" in ref, "la referencia no tiene la clave «modelado»")
    m = ref.get("modelado", {})
    comprobar(bool(m.get("origen")), "la referencia de modelado no dice su origen")
    v = segunda_via()

    # Las claves de grano: filas y unicidad, contra la referencia y contra la segunda vía
    filas_json = {x["tabla"]: x["filas"] for x in d["tablas"]}
    for nombre, filas in m.get("filas", {}).items():
        comprobar(filas_json.get(nombre) == filas, f"filas de {nombre}: JSON {filas_json.get(nombre)} y "
                                                    f"referencia {filas}")
        comprobar(v["filas"].get(nombre) == filas, f"filas de {nombre}: segunda vía {v['filas'].get(nombre)}")
    comprobar(sum(filas_json.values()) == m.get("filas_total"), "filas en total")
    comprobar(all(x["clave_unica"] for x in d["tablas"]), "alguna clave de grano repetida en los datos reales")
    comprobar(d["unicidad_extra"]["documento_posicion"]["filas_repetidas"] == v["documento_posicion_repetidas"] == 0,
              "documento y posición: repetidos")
    fe = next(f for f in d["fechas"] if f["tabla"] == "extracto")
    comprobar((fe["minimo"], fe["maximo"]) == (v["fecha_min"], v["fecha_max"]) == tuple(m["extracto_fechas"]),
              f"fechas del extracto {fe['minimo']} a {fe['maximo']}")
    esc = d["escenarios"]
    comprobar(esc["presupuesto_gasto_2025"] == v["escenarios_2025"] == m["escenarios"]["presupuesto_gasto_2025"],
              "escenarios de 2025")
    comprobar(esc["presupuesto_gasto_2026"] == v["escenarios_2026"] == m["escenarios"]["presupuesto_gasto_2026"],
              "escenarios de 2026")

    # Las relaciones del diseño, iguales a las del modelo de Power BI, leídas de su fichero de definición: otra fuente
    # que el script. Desde el 04/12/2026 el modelo no tiene la relación inactiva R06, que ninguna medida usaba
    pbi = relaciones_power_bi()
    comprobar([(r["id"], r["desde"], r["hacia"], r["clave_desde"], r["clave_hacia"], r["activa"])
               for r in d["relaciones"]] == pbi,
              f"las relaciones del JSON no son las del modelo de Power BI: JSON {[r['id'] for r in d['relaciones']]}, "
              f"Power BI {[r[0] for r in pbi]}")

    # El paso a filas, el calendario y las exclusiones
    p = {x["tabla"]: x for x in d["power_query"]["paso_a_filas"]}
    for nombre, esperado in m["paso_a_filas"].items():
        comprobar(p[nombre]["filas_despues"] == esperado["filas"] == v["paso_a_filas"][nombre]["filas"],
                  f"paso a filas de {nombre}: filas")
        comprobar(p[nombre]["suma"] == esperado["suma"] == v["paso_a_filas"][nombre]["suma"],
                  f"paso a filas de {nombre}: suma {p[nombre]['suma']}")
    comprobar(d["calendario"]["dias"] == m["calendario_dias"] == v["calendario_dias"], "días del calendario")
    ex = {x["id"]: x for x in d["exclusiones"]}
    comprobar(ex["EX-02"]["registros"] == m["exclusiones"]["EX-02"] == v["centros_2024"]["apuntes"]
              and ex["EX-02"]["importe"] == v["centros_2024"]["importe"], "2024 fuera de las desviaciones")
    comprobar(ex["EX-03"]["meses"] == m["exclusiones"]["EX-03_meses"] == v["meses_sin_mwh"]
              and ex["EX-03"]["importe"] == v["gasto_meses_sin_mwh"], "meses sin coste por MWh")
    comprobar(ex["EX-01"]["registros"] == m["exclusiones"]["EX-01"] == v["presupuesto_2026"]["filas"]
              and ex["EX-01"]["importe"] == v["presupuesto_2026"]["suma"], "meses de 2026 sin real")
    comprobar(ex["EX-05"]["registros"] == m["exclusiones"]["EX-05"] == v["activo_mes_sin_amortizacion"],
              "pares de activo y mes sin amortización")
    comprobar(ex["EX-04"]["registros"] == m["exclusiones"]["EX-04"] == v["sin_centro"]["apuntes"]
              and ex["EX-04"]["importe"] == v["sin_centro"]["importe"], "apuntes que no van a un centro")

    # Las dos claves propias del caso
    cp = d["claves_propias"]
    comprobar(cp["codigo_proyecto_y_activo"]["codigos"] == v["codigos_proyecto_y_activo"]
              == m["codigo_proyecto_y_activo"]["codigos"], "códigos que son proyecto y activo")
    comprobar(cp["codigo_proyecto_y_activo"]["apuntes_como_activo"] == v["apuntes_codigo_como_activo"]["apuntes"]
              == m["codigo_proyecto_y_activo"]["apuntes_como_activo"], "apuntes de esos códigos como activo")
    comprobar(cp["codigo_proyecto_y_activo"]["apuntes_como_proyecto"] == v["apuntes_codigo_como_proyecto"]
              == m["codigo_proyecto_y_activo"]["apuntes_como_proyecto"], "apuntes de esos códigos como proyecto")
    comprobar(cp["codigo_proyecto_y_activo"]["apuntes_con_activo_y_elemento"] == 0, "activo y elemento a la vez")
    comprobar(cp["mantenimiento_en_parada"]["apuntes"] == v["cl11"]["apuntes"] == m["mantenimiento_en_parada"]
              ["apuntes"] and cp["mantenimiento_en_parada"]["importe"] == v["cl11"]["importe"]
              == m["mantenimiento_en_parada"]["importe"], "mantenimiento en parada")
    comprobar(cp["mantenimiento_en_parada"]["con_su_liquidacion"] == cp["mantenimiento_en_parada"]["apuntes"],
              "mantenimiento en parada sin su liquidación")

    # El estado, la aprobación y las huellas
    # El estado sigue a la aprobación del documento vivo, sin heredarla: sin la
    # línea de aprobación queda PARADO; con ella, OK o AVISO
    esperado = ("OK", "AVISO") if d["aprobado"]["aprobado"] else ("PARADO",)
    comprobar(d["resultado"]["estado"] in esperado,
              f"el estado del JSON real ({d['resultado']['estado']}) no sigue a la aprobación ({d['aprobado']['aprobado']})")
    comprobar(d["validacion"]["fallos"] == [], f"fallos en el JSON real: {fallos_de(d)}")
    calidad = json.loads(CALIDAD.read_text(encoding="utf-8"))
    for e in calidad["entradas"]:
        h = hashlib.sha256((CASO / e["ruta"]).read_bytes()).hexdigest()
        comprobar(h == e["sha256"], f"huella cambiada: {e['ruta']}")
    comprobar(MD_REAL.exists(), "falta informes/modelado-datos.md")


# =====================================================================================================================
# 6. Ejecución
# =====================================================================================================================

if __name__ == "__main__":
    try:
        probar_codigo()
        if SCRIPT.exists():
            probar_caso_limpio()
            probar_canarios()
            probar_aprobacion()
        else:
            comprobar(False, "id_apunte repetido: no hay script que lo detecte")
        probar_real()
    finally:
        if TMP.exists():
            shutil.rmtree(TMP)
    if FALLOS:
        print(f"\n{len(FALLOS)} caso(s) fallan")
        sys.exit(1)
    print("Todas las comprobaciones pasan")
    sys.exit(0)
