"""Prueba de scripts/05_analisis_exploratorio.py, el exploratorio del real y el presupuesto de 2025.

La prueba escribe un caso pequeño en tests/tmp_exploratorio/ (se crea al empezar y se borra al terminar). No lee ningún
informe ni documento vivo del caso: las tablas, el JSON de transformación, el de calidad y las reglas que necesita el
script se escriben aquí, con el estado que se prueba.

Partes:

1. El código del script: ninguna comprobación con su resultado escrito a mano y
   ningún otro script del caso importado.
2. El caso pequeño, con el script cargado como módulo (es el único script del caso que se importa; su trabajo va dentro
   de `if __name__ == "__main__":`): las cifras que se esperan, calculadas a mano en esta prueba.
3. Los seis fallos que TIENEN que salir en rojo. Cada uno se provoca con una copia del script que lleva ese fallo (un
   mutante) y la misma revisión que pasa con el script bueno tiene que fallar con el mutante:
   - M1, un apunte a un elemento de proyecto que entra en el real;
   - M2, una activación sin objeto que entra en el real;
   - M3, un apunte de 2024 que entra en 2025;
   - M4, una desviación de cero que sale como favorable;
   - M5, los MWh presupuestados calculados con la parada real en lugar de la presupuestada;
   - M6, los MWh de un mes sumados entre las clases.
   Y un control que no debe disparar: con los datos buenos, la validación de los apuntes con dos objetos queda en
   verde; con un apunte con centro y elemento a la vez, dispara.
4. El script ejecutado de verdad (proceso aparte, -W error, --caso) sobre el caso pequeño: el JSON y el HTML, el HTML
   rehecho solo desde el JSON, los apartados de la plantilla en su orden, las observaciones conservadas entre
   ejecuciones y dos paradas (transformación en ERROR; huella distinta de la de transformación).
5. Con --datos: el JSON real. Segunda vía: el real de cada clase, centro y mes rehecho con numpy desde
   data/processed/hechos_extracto.parquet leído con pyarrow, sumado con np.add.at en céntimos, sin groupby de pandas.
   La primera vía es el JSON que deja el script (pandas, groupby). Además, las cifras de control medidas el
   02/12/2026 y las huellas de las cinco tablas de entrada.

Sale con 0 si todo pasa y con 1 si algo falla; imprime cada caso que falla.
Uso:
    python -W error tests/probar_05_analisis_exploratorio.py [--datos]
"""

import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from calendar import monthrange
from datetime import date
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
SCRIPT = CASO / "scripts" / "05_analisis_exploratorio.py"
TMP = CASO / "tests" / "tmp_exploratorio"
NOMBRE_JSON = "analisis-exploratorio__real_presupuesto_2025.json"
NOMBRE_HTML = "analisis-exploratorio__real_presupuesto_2025.html"
TABLAS = ["hechos_extracto", "hechos_presupuesto_gasto", "hechos_operacion", "dim_clase_coste", "dim_centro_coste"]
APARTADOS = ["Resumen ejecutivo", "Contexto", "Visión general", "Variables numéricas", "Variables categóricas",
             "Análisis temporal", "Frente al objetivo", "Hallazgos principales", "Alertas y limitaciones",
             "Hipótesis y preguntas abiertas", "Observaciones de la persona", "Comprobaciones aplicadas",
             "Parámetros usados", "Datos personales", "Siguiente paso"]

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
    """Carga un fichero .py como módulo sin ejecutar su parte `__main__`."""
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


# =====================================================================================================================
# 2. El caso pequeño
# =====================================================================================================================

def operacion_pequena():
    """La operación de 2024 (un mes, que no tiene que entrar) y de 2025, con la parada real de 16 y 26 días."""
    filas = [{"mes": date(2024, 1, 1), "dias_parada": 0, "horas_disponibles": 744, "factor_carga": 0.9,
              "mwh_brutos": 669600.0, "precio_eur_mwh": 60.0, "valor_energia": 40176000.0}]
    parada_real = {9: 16, 10: 26}
    for m in range(1, 13):
        dias = monthrange(2025, m)[1]
        horas = 24 * (dias - parada_real.get(m, 0))
        factor = 0.8 if m == 6 else 0.9
        mwh = round(1000 * horas * factor, 3)
        filas.append({"mes": date(2025, m, 1), "dias_parada": parada_real.get(m, 0), "horas_disponibles": horas,
                      "factor_carga": factor, "mwh_brutos": mwh, "precio_eur_mwh": 50.0,
                      "valor_energia": round(mwh * 50, 2)})
    df = pd.DataFrame(filas)
    df["dias_parada"] = df["dias_parada"].astype("Int64")
    df["horas_disponibles"] = df["horas_disponibles"].astype("Int64")
    return df


def apunte(i, anio, mes, clase, centro=None, elemento=None, importe=100.0, origen="factura"):
    """Una fila del extracto del caso pequeño, con las columnas del Parquet real."""
    return {"id_apunte": i, "sociedad": "MER1", "area_costes": "MER0", "ejercicio": anio, "periodo": mes,
            "documento": f"49{i:08d}", "posicion": 1, "fecha_contabilizacion": date(anio, mes, 28),
            "clase_coste": clase, "centro_coste": centro, "elemento_pep": elemento, "activo": None,
            "texto": "texto", "importe": importe, "moneda": "EUR", "origen": origen,
            "fichero": f"extracto_{anio}{mes:02d}.csv", "elemento_pep_liquidado": None}


def extracto_pequeno(con_dos_objetos=False):
    """El extracto del caso pequeño.

    Al real de 2025 van:
    - CL01 OPER, un apunte al mes: 900,00 en enero (favorable), 1.000,00 en febrero en tres apuntes de 999,70 + 0,10 +
      0,20 (sin desviación al céntimo; en coma flotante sale 1e-13 por encima) y 1.100,00 de marzo a diciembre;
    - CL07 OPER, 500,00 al mes, con mayo en dos apuntes de 300,00 y 250,00;
    - CL11 MANT, 360,00 en octubre; los otros once meses, sin apuntes.
    Fuera: tres apuntes a un elemento de proyecto (5.000 − 5.000 + 700 = 700,00), una activación de 2.500,00 y dos
    apuntes de 2024 a centros (777,00 + 100,00).
    """
    filas, i = [], 1
    for m in range(1, 13):
        if m == 2:
            for v in (999.70, 0.10, 0.20):
                filas.append(apunte(i, 2025, m, "CL01", "OPER", importe=v, origen="devengo")); i += 1
        else:
            filas.append(apunte(i, 2025, m, "CL01", "OPER", importe=900.0 if m == 1 else 1100.0, origen="devengo"))
            i += 1
        if m == 5:
            for v in (300.0, 250.0):
                filas.append(apunte(i, 2025, m, "CL07", "OPER", importe=v)); i += 1
        else:
            filas.append(apunte(i, 2025, m, "CL07", "OPER", importe=500.0)); i += 1
    filas.append(apunte(i, 2025, 10, "CL11", "MANT", importe=360.0)); i += 1
    filas.append(apunte(i, 2025, 9, "CL10", elemento="REC2025-MANT", importe=5000.0)); i += 1
    filas.append(apunte(i, 2025, 10, "CL20", elemento="REC2025-MANT", importe=-5000.0, origen="liquidacion")); i += 1
    filas.append(apunte(i, 2025, 11, "CL10", elemento="REC2025-MANT", importe=700.0)); i += 1
    filas.append(apunte(i, 2025, 12, "CL30", importe=2500.0, origen="activacion")); i += 1
    filas.append(apunte(i, 2024, 1, "CL01", "OPER", importe=777.0, origen="devengo")); i += 1
    filas.append(apunte(i, 2024, 3, "CL07", "OPER", importe=100.0)); i += 1
    if con_dos_objetos:
        filas.append(apunte(i, 2025, 4, "CL07", "OPER", elemento="REC2025-MANT", importe=10.0)); i += 1
    df = pd.DataFrame(filas)
    for c in ("id_apunte", "ejercicio", "periodo", "posicion"):
        df[c] = df[c].astype("Int64")
    return df


def presupuesto_pequeno():
    """Presupuesto base de 2025 (CL01 OPER 1.000 al mes, CL07 OPER 500 al mes, CL11 MANT 300 solo en octubre) y dos
    filas que no tienen que entrar: una de 2026 en base y otra de 2025 en otro escenario."""
    filas = []
    for m in range(1, 13):
        filas.append({"escenario": "base", "clase_coste": "CL01", "centro_coste": "OPER",
                      "fecha_mes": date(2025, m, 1), "importe": 1000.0})
        filas.append({"escenario": "base", "clase_coste": "CL07", "centro_coste": "OPER",
                      "fecha_mes": date(2025, m, 1), "importe": 500.0})
        filas.append({"escenario": "base", "clase_coste": "CL11", "centro_coste": "MANT",
                      "fecha_mes": date(2025, m, 1), "importe": 300.0 if m == 10 else 0.0})
    filas.append({"escenario": "base", "clase_coste": "CL01", "centro_coste": "OPER", "fecha_mes": date(2026, 1, 1),
                  "importe": 99999.0})
    filas.append({"escenario": "prorroga", "clase_coste": "CL01", "centro_coste": "OPER",
                  "fecha_mes": date(2025, 1, 1), "importe": 88888.0})
    return pd.DataFrame(filas)


def clases_pequenas():
    """Las clases del caso pequeño, con su grupo, tributo y componente."""
    return pd.DataFrame([
        {"clase_coste": "CL01", "nombre": "Prestación a Enresa", "grupo": "variable", "tributo": "si",
         "inductor": "kWh brutos", "componente_mwh": "tributos"},
        {"clase_coste": "CL07", "nombre": "Personal", "grupo": "fijo", "tributo": "no", "inductor": "plantilla",
         "componente_mwh": "operacion_mantenimiento"},
        {"clase_coste": "CL11", "nombre": "Mantenimiento en parada", "grupo": "escalonado", "tributo": "no",
         "inductor": "liquidación del proyecto", "componente_mwh": "operacion_mantenimiento"},
        {"clase_coste": "CL10", "nombre": "Trabajos de la recarga", "grupo": "proyecto", "tributo": "no",
         "inductor": "días de parada", "componente_mwh": None},
        {"clase_coste": "CL20", "nombre": "Liquidación", "grupo": "proyecto", "tributo": "no",
         "inductor": "cierre del mes", "componente_mwh": None},
        {"clase_coste": "CL30", "nombre": "Activación", "grupo": "balance", "tributo": "no",
         "inductor": "liquidación", "componente_mwh": None}])


def centros_pequenos():
    """Los dos centros del caso pequeño."""
    return pd.DataFrame([
        {"centro_coste": "OPER", "nombre": "Operación", "responsable": "Jefe de operación",
         "valido_desde": date(1988, 1, 1), "valido_hasta": date(9999, 12, 31), "centro_beneficio": "MERIDIANA",
         "nodo": "EXPL", "nombre_nodo": "Explotación", "raiz": "MERIDIANA", "nombre_raiz": "Central"},
        {"centro_coste": "MANT", "nombre": "Mantenimiento", "responsable": "Jefe de mantenimiento",
         "valido_desde": date(1988, 1, 1), "valido_hasta": date(9999, 12, 31), "centro_beneficio": "MERIDIANA",
         "nodo": "EXPL", "nombre_nodo": "Explotación", "raiz": "MERIDIANA", "nombre_raiz": "Central"}])


def escribir_caso(carpeta, con_dos_objetos=False, estado_transformacion="OK", huella_distinta=False,
                  parada=("2025-09-15", "2025-10-19")):
    """Escribe el caso pequeño entero: las cinco tablas, el JSON de transformación con sus huellas, el de calidad con
    un problema y unas reglas de negocio sin la tabla «Lo esperable»."""
    if carpeta.exists():
        shutil.rmtree(carpeta)
    proc = carpeta / "data" / "processed"
    proc.mkdir(parents=True)
    tablas = {"hechos_extracto": extracto_pequeno(con_dos_objetos), "hechos_presupuesto_gasto": presupuesto_pequeno(),
              "hechos_operacion": operacion_pequena(), "dim_clase_coste": clases_pequenas(),
              "dim_centro_coste": centros_pequenos()}
    for nombre, df in tablas.items():
        df.to_parquet(proc / f"{nombre}.parquet", index=False)
    salidas = [{"tabla": t, "ruta": f"data/processed/{t}.parquet",
                "sha256": ("0" * 64 if huella_distinta and t == "hechos_operacion"
                           else huella(proc / f"{t}.parquet"))} for t in TABLAS]
    (carpeta / "informes").mkdir()
    (carpeta / "informes" / "transformacion-datos.json").write_text(json.dumps(
        {"resultado": {"estado": estado_transformacion}, "salidas": salidas}, ensure_ascii=False), encoding="utf-8")
    (carpeta / "informes" / "calidad-datos.json").write_text(json.dumps(
        {"resultado": {"estado": "AVISO"}, "problemas": [
            {"id": "C-03", "tabla": "operacion_mensual", "columna": "factor_carga",
             "resultado": "junio de 2025 trae un factor de 0,8000", "observacion": "texto de prueba"}]},
        ensure_ascii=False), encoding="utf-8")
    # La parada presupuestada se lee de data/parametros/, escrita aquí con la del caso pequeño (o la que se pruebe)
    parametros = carpeta / "data" / "parametros"
    parametros.mkdir(parents=True)
    (parametros / "paradas_presupuestadas.csv").write_text(
        f"anio,proyecto,primer_dia,ultimo_dia\n2025,REC2025,{parada[0]},{parada[1]}\n2026,,,\n", encoding="utf-8")
    negocio = carpeta / "docs" / "negocio"
    negocio.mkdir(parents=True)
    (negocio / "reglas-negocio.md").write_text("# Reglas de prueba\n\nSin tabla de lo que cabe esperar.\n",
                                                encoding="utf-8")
    return tablas


# Las cifras del caso pequeño, calculadas a mano (en céntimos)
ESPERADO = {
    "filas": 36, "combinaciones": 3, "sin_apuntes": 11,
    "al_real_apuntes": 12 + 2 + 12 + 1 + 1,           # CL01: 11 meses + 3 apuntes en febrero; CL07: 12 + 1; CL11: 1
    "al_real_c": 1290000 + 605000 + 36000,
    "presupuesto_c": 1200000 + 600000 + 30000,
    "a_proyecto_apuntes": 3, "a_proyecto_c": 70000,
    "activaciones": 1, "activaciones_c": 250000,
    "de_2024": 2, "de_2024_c": 87700,
    "palabras": {"desfavorable": 12, "favorable": 1, "sin desviación": 23},
    "febrero_cl01": "sin desviación",
    "dias_presupuestados": {9: 16, 10: 19},
    "mwh_presupuestado_total": 7128000.0,
    "mwh_presupuestado_octubre": 259200.0,
}


# =====================================================================================================================
# 3. Revisión de lo que calcula el script (la misma para el script bueno y para cada mutante)
# =====================================================================================================================

def revisar(r, operacion):
    """Devuelve la lista de diferencias entre el resultado del script y lo esperado; vacía si todo cuadra."""
    malas = []

    def ver(cond, texto):
        if not cond:
            malas.append(texto)

    p = r["poblacion"]
    ver(p["al_real"]["apuntes"] == ESPERADO["al_real_apuntes"], f"apuntes al real {p['al_real']['apuntes']}")
    ver(round(p["al_real"]["importe"] * 100) == ESPERADO["al_real_c"], f"importe al real {p['al_real']['importe']}")
    fuera = {x["id"]: x for x in p["fuera"]}
    ver(fuera.get("proyecto", {}).get("apuntes") == ESPERADO["a_proyecto_apuntes"], "apuntes a proyecto")
    ver(fuera.get("activacion", {}).get("apuntes") == ESPERADO["activaciones"], "activaciones fuera")
    ver(fuera.get("anio_anterior", {}).get("apuntes") == ESPERADO["de_2024"], "apuntes de 2024 fuera")
    t = r["tabla"]
    ver(t["filas"] == ESPERADO["filas"], f"filas {t['filas']}")
    ver(round(t["real"] * 100) == ESPERADO["al_real_c"], f"real de la tabla {t['real']}")
    ver(round(t["presupuesto"] * 100) == ESPERADO["presupuesto_c"], f"presupuesto {t['presupuesto']}")
    ver(t["sin_apuntes"]["filas"] == ESPERADO["sin_apuntes"], f"sin apuntes {t['sin_apuntes']['filas']}")
    ver(r["desviaciones"]["filas_por_palabra"] == ESPERADO["palabras"],
        f"filas por palabra {r['desviaciones']['filas_por_palabra']}")
    feb = [f for f in r["filas"] if f["clase_coste"] == "CL01" and f["mes"] == 2]
    ver(len(feb) == 1 and feb[0]["palabra"] == ESPERADO["febrero_cl01"] and feb[0]["desviacion"] == 0,
        f"febrero de CL01: {feb}")
    m = {x["mes"]: x for x in r["mwh"]["meses"]}
    ver(all(m[k]["dias_parada_presupuestados"] == v for k, v in ESPERADO["dias_presupuestados"].items()),
        "días de parada presupuestados")
    ver(abs(m[10]["mwh_presupuestados"] - ESPERADO["mwh_presupuestado_octubre"]) < 1e-6,
        f"MWh presupuestados de octubre {m[10]['mwh_presupuestados']}")
    ver(abs(r["mwh"]["total_presupuestado"] - ESPERADO["mwh_presupuestado_total"]) < 1e-6,
        f"MWh presupuestados del año {r['mwh']['total_presupuestado']}")
    op25 = operacion[pd.to_datetime(operacion["mes"]).dt.year == 2025]
    ver(abs(r["mwh"]["total_real"] - float(op25["mwh_brutos"].sum())) < 1e-6,
        f"MWh reales del año {r['mwh']['total_real']} frente a {float(op25['mwh_brutos'].sum())}")
    ver(all(abs(m[int(pd.Timestamp(x).month)]["mwh_brutos"] - y) < 1e-6
            for x, y in zip(op25["mes"], op25["mwh_brutos"])), "MWh reales de cada mes")
    return malas


# Los seis mutantes: el texto que se cambia en el script y por qué tiene que salir en rojo
MUTANTES = [
    ("M1 un apunte a un elemento de proyecto entra en el real",
     'al_real = anio & lleno(ext["centro_coste"])',
     'al_real = anio & (lleno(ext["centro_coste"]) | lleno(ext["elemento_pep"]))'),
    ("M2 una activación sin objeto entra en el real",
     'al_real = anio & lleno(ext["centro_coste"])',
     'al_real = anio & (lleno(ext["centro_coste"]) | (ext["origen"] == "activacion"))'),
    ("M3 un apunte de 2024 entra en 2025",
     'anio = ext["ejercicio"] == ANIO',
     'anio = ext["ejercicio"] >= ANIO - 1'),
    ("M4 una desviación de cero sale como favorable",
     "elif centimos_desviacion < 0:",
     "elif centimos_desviacion <= 0:"),
    ("M5 los MWh presupuestados con la parada real",
     "horas_sin_parada = 24 * (dias_mes - dias_presupuestados)",
     "horas_sin_parada = 24 * (dias_mes - dias_reales)"),
    ("M6 los MWh de un mes sumados entre las clases",
     "return por_mes.first()",
     "return por_mes.sum()"),
]


# =====================================================================================================================
# 4. Las partes de la prueba
# =====================================================================================================================

def probar_codigo():
    """Ninguna comprobación con el resultado escrito a mano y ningún script del caso importado."""
    comprobar(SCRIPT.exists(), f"falta el script {SCRIPT.relative_to(CASO)}")
    if not SCRIPT.exists():
        return
    texto = SCRIPT.read_text(encoding="utf-8")
    puestas = re.findall(r'"(pasa|cumple|coincide)"\s*:\s*(True|False)\b', texto)
    comprobar(not puestas, f"comprobaciones con su resultado escrito a mano: {puestas}")
    importados = re.findall(r"^\s*(?:import|from)\s+\S*0[1-4]_\w+", texto, flags=re.M)
    comprobar(not importados, f"importa otro script del caso: {importados}")
    comprobar('if __name__ == "__main__":' in texto, "el trabajo del script no va dentro de __main__")
    comprobar("date(2025, 9, 15)" not in texto, "la parada presupuestada sigue escrita en el script")
    for nombre, viejo, _ in MUTANTES:
        comprobar(texto.count(viejo) == 1, f"{nombre}: la línea que cambia el mutante aparece "
                                           f"{texto.count(viejo)} veces (tiene que aparecer una)")


def probar_calculo():
    """El script bueno sobre el caso pequeño, cargado como módulo: todo lo esperado y las validaciones en verde."""
    sys.path.insert(0, str(CASO / "assets"))
    modulo = cargar(SCRIPT, "exploratorio_bueno")
    caso = TMP / "limpio"
    tablas = escribir_caso(caso)
    r = modulo.calcular(modulo.leer_tablas(caso)[0])
    malas = revisar(r, tablas["hechos_operacion"])
    comprobar(not malas, f"el script bueno no da lo esperado: {malas}")
    fallidas = [v["validacion"] for v in r["validaciones"] if not v["pasa"]]
    comprobar(not fallidas, f"validaciones en rojo con los datos buenos: {fallidas}")

    # Control que no debe disparar con los datos buenos y sí con un apunte con los dos objetos
    dos = [v for v in r["validaciones"] if "dos objetos" in v["validacion"]]
    comprobar(len(dos) == 1 and dos[0]["pasa"], "la validación de los dos objetos dispara con los datos buenos")
    caso2 = TMP / "dos_objetos"
    escribir_caso(caso2, con_dos_objetos=True)
    r2 = modulo.calcular(modulo.leer_tablas(caso2)[0])
    dos2 = [v for v in r2["validaciones"] if "dos objetos" in v["validacion"]]
    comprobar(len(dos2) == 1 and not dos2[0]["pasa"], "la validación de los dos objetos no dispara con uno")

    # La parada sale de data/parametros/: movida al 20/09, septiembre tiene 11 días presupuestados y no 16
    caso3 = TMP / "otra_parada"
    escribir_caso(caso3, parada=("2025-09-20", "2025-10-19"))
    r3 = modulo.calcular(modulo.leer_tablas(caso3)[0])
    m3 = {x["mes"]: x["dias_parada_presupuestados"] for x in r3["mwh"]["meses"]}
    comprobar(m3.get(9) == 11 and m3.get(10) == 19, f"la parada no sale de data/parametros/: {m3.get(9)}, {m3.get(10)}")
    modulo.leer_tablas(caso)
    return modulo, tablas


def probar_mutantes(tablas):
    """Cada mutante tiene que hacer fallar la revisión; si la pasa, la prueba no ve ese fallo."""
    texto = SCRIPT.read_text(encoding="utf-8")
    caso = TMP / "limpio"
    for k, (nombre, viejo, nuevo) in enumerate(MUTANTES, start=1):
        if texto.count(viejo) != 1:
            comprobar(False, f"{nombre}: no se puede montar el mutante")
            continue
        ruta = TMP / f"mutante_{k}.py"
        ruta.write_text(texto.replace(viejo, nuevo), encoding="utf-8")
        mutante = cargar(ruta, f"exploratorio_mutante_{k}")
        try:
            r = mutante.calcular(mutante.leer_tablas(caso)[0])
            malas = revisar(r, tablas["hechos_operacion"])
        except Exception as error:      # un mutante que revienta también es un rojo, pero se dice
            malas = [f"el mutante revienta: {type(error).__name__}: {error}"]
        comprobar(bool(malas), f"{nombre}: la revisión pasa con el fallo dentro (no lo ve)")
        if malas:
            print(f"rojo esperado, {nombre}: {malas[0]}")


def ejecutar(caso):
    """Ejecuta el script de verdad sobre una carpeta, con el Python del caso y -W error."""
    return subprocess.run([sys.executable, "-W", "error", str(SCRIPT), "--caso", str(caso)], capture_output=True,
                          text=True, encoding="utf-8", env={**__import__("os").environ, "PYTHONUTF8": "1"})


def probar_ejecucion(modulo):
    """El script como proceso: JSON y HTML, el HTML rehecho desde el JSON, la plantilla, las observaciones, paradas."""
    caso = TMP / "limpio"
    r = ejecutar(caso)
    comprobar(r.returncode == 0, f"la ejecución sobre el caso pequeño sale con {r.returncode}: {r.stderr[-800:]}")
    ruta_json, ruta_html = caso / "informes" / NOMBRE_JSON, caso / "informes" / NOMBRE_HTML
    comprobar(ruta_json.exists() and ruta_html.exists(), "faltan el JSON o el HTML")
    if not (ruta_json.exists() and ruta_html.exists()):
        return
    d = json.loads(ruta_json.read_text(encoding="utf-8"))
    html = ruta_html.read_text(encoding="utf-8")
    comprobar(d["fecha_datos"] == "2025-12-31", f"fecha_datos {d['fecha_datos']}")
    comprobar(d["resultado"]["estado"] == "AVISO", f"sin observaciones el estado es AVISO: {d['resultado']['estado']}")
    comprobar(d["observaciones"] == [], "las observaciones empiezan vacías")
    comprobar(all(k in d["entorno"] for k in ("python", "pandas", "numpy", "pyarrow", "matplotlib")),
              "faltan versiones en el entorno")
    comprobar(html == modulo.informe_html(d), "el HTML no sale igual rehecho solo desde el JSON")
    posiciones = [html.find(f">{a}</h2>") for a in APARTADOS]
    comprobar(all(p > 0 for p in posiciones) and posiciones == sorted(posiciones),
              f"los apartados de la plantilla no están todos o no van en su orden: {posiciones}")
    # El texto que lee la persona, sin la hoja de estilos común (sus comentarios no son texto del informe)
    texto = re.sub(r"<[^>]+>", " ", re.sub(r"<style>.*?</style>", " ", html, flags=re.S))
    comprobar(", y " not in texto, "el texto del HTML lleva «, y»")
    comprobar("—" not in html and "–" not in html, "el texto del HTML lleva raya o semirraya")
    comprobar(len(d["comprobaciones"]) == 18, f"comprobaciones: {len(d['comprobaciones'])} de 18")
    c18 = [c for c in d["comprobaciones"] if c["comprobacion"].startswith("18")]
    comprobar(c18 and c18[0]["estado"] == "no_aplica", "la comprobación 18 tiene que salir como no aplica")
    c12 = [c for c in d["comprobaciones"] if c["comprobacion"].startswith("12")]
    comprobar(c12 and c12[0]["estado"] == "no_aplica" and d["frente_al_objetivo"] is None,
              "la comprobación 12 tiene que salir como no aplica")

    # Una observación de la persona que contesta el pendiente se conserva y lo cierra
    obs = {"bloque": "desviaciones", "tipo": "decision", "columnas": ["desviacion"], "texto": "Revisado.",
           "fecha": "2026-12-03", "responde_a": d["pendientes"][0]["id"] if d["pendientes"] else None}
    d["observaciones"] = [obs]
    ruta_json.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    r = ejecutar(caso)
    d2 = json.loads(ruta_json.read_text(encoding="utf-8"))
    comprobar(d2["observaciones"] == [obs], "la segunda ejecución no conserva la observación")
    comprobar(d2["resultado"]["estado"] == "OK" and all(p["respuesta"] for p in d2["pendientes"]),
              f"con el pendiente contestado el estado es OK: {d2['resultado']['estado']}")
    comprobar("Revisado." in ruta_html.read_text(encoding="utf-8"), "el HTML no enseña la observación")

    # Paradas: la transformación en ERROR y una huella distinta de la de la transformación
    for nombre, opciones in (("transformación en ERROR", {"estado_transformacion": "ERROR"}),
                             ("huella distinta", {"huella_distinta": True})):
        caso_p = TMP / "parada"
        escribir_caso(caso_p, **opciones)
        r = ejecutar(caso_p)
        dp = json.loads((caso_p / "informes" / NOMBRE_JSON).read_text(encoding="utf-8")) \
            if (caso_p / "informes" / NOMBRE_JSON).exists() else {}
        comprobar(r.returncode == 1 and dp.get("resultado", {}).get("estado") == "PARADO",
                  f"{nombre}: tiene que parar (sale con {r.returncode})")


# =====================================================================================================================
# 5. Con --datos: el JSON real, la segunda vía con numpy y las cifras de control
# =====================================================================================================================

# Las cifras de control del 02/12/2026, medidas antes de escribir este script
CONTROL = {
    "apuntes_2025": 471, "al_real": 415, "a_proyecto": (42, 0), "activaciones": (14, 4186500000),
    "de_2024": 386, "filas": 156, "combinaciones_con_apuntes": 13, "sin_apuntes": 23,
    "sin_apuntes_por_clase": {"CL11": 10, "CL13": 2, "CL14": 11},
    "real_c": 45734321949, "presupuesto_c": 45545601810, "desviacion_c": 188720139,
    "grupo": {"fijo": 47.4, "variable": 41.3, "escalonado": 11.4},
    "centro": {"ESTR": 70.0, "OPER": 19.1, "MANT": 10.9},
    "clase": {"CL12": 20.2, "CL01": 15.7, "CL02": 10.2, "CL07": 9.8, "CL04": 9.3, "CL05": 8.5, "CL08": 8.3,
              "CL09": 6.6, "CL03": 6.1, "CL11": 2.6, "CL13": 1.3, "CL06": 1.1, "CL14": 0.3},
    "pareto_80": 7, "mes_bajo": (10, 31026241), "mes_alto": (12, 40446096),
    "palabras": {"desfavorable": 54, "favorable": 34, "sin desviación": 68},
    "meses_desfavorables": {("CL08", "MANT"): 12, ("CL01", "ESTR"): 7, ("CL02", "ESTR"): 7, ("CL03", "ESTR"): 7,
                            ("CL09", "ESTR"): 7, ("CL04", "OPER"): 7, ("CL07", "OPER"): 3, ("CL11", "MANT"): 2,
                            ("CL13", "ESTR"): 2, ("CL05", "ESTR"): 0, ("CL06", "ESTR"): 0, ("CL12", "ESTR"): 0,
                            ("CL14", "ESTR"): 0},
    "cl08_pct": 8.57, "mwh_real": 6989844, "mwh_pres": 7128000, "mwh_pct": 98.06,
    "octubre_mwh": (105624, 259200), "factor_junio": 0.8,
    "dias": {9: (16, 16), 10: (26, 19)},
}


def redondeo(x, d):
    """Redondea con la mitad hacia arriba, como Excel."""
    from decimal import ROUND_HALF_UP, Decimal
    return float(Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP))


def probar_real():
    """El JSON real contra la segunda vía con numpy y contra las cifras de control."""
    ruta = CASO / "informes" / NOMBRE_JSON
    comprobar(ruta.exists(), "falta el JSON real del exploratorio")
    if not ruta.exists():
        return
    d = json.loads(ruta.read_text(encoding="utf-8"))
    comprobar(d["resultado"]["estado"] in ("OK", "AVISO"), f"estado del JSON real: {d['resultado']['estado']}")
    comprobar(d["fecha_datos"] == "2025-12-31", "fecha_datos del JSON real")

    # Huellas: las cinco tablas, iguales a las de la transformación y a las que leyó el script
    trans = json.loads((CASO / "informes" / "transformacion-datos.json").read_text(encoding="utf-8"))
    suyas = {s["tabla"]: s["sha256"] for s in trans["salidas"]}
    leidas = {Path(e["ruta"]).stem: e["sha256"] for e in d["entradas"]}
    for t in TABLAS:
        h = huella(CASO / "data" / "processed" / f"{t}.parquet")
        comprobar(h == suyas[t] == leidas.get(t), f"huella de {t}: disco {h[:12]}, transformación "
                                                  f"{suyas[t][:12]}, exploratorio {str(leidas.get(t))[:12]}")

    # Segunda vía: numpy sobre el extracto, con np.add.at en céntimos
    print("Vía 1: el JSON que deja el script (pandas, groupby por clase, centro y mes).")
    print("Vía 2: data/processed/hechos_extracto.parquet leído con pyarrow y sumado con numpy (np.add.at), "
          "sin groupby de pandas.")
    ext = pq.read_table(CASO / "data" / "processed" / "hechos_extracto.parquet",
                        columns=["ejercicio", "periodo", "clase_coste", "centro_coste", "importe"]).to_pydict()
    ejercicio = np.array([-1 if v is None else v for v in ext["ejercicio"]])
    periodo = np.array([0 if v is None else v for v in ext["periodo"]])
    clase = np.array([v or "" for v in ext["clase_coste"]], dtype=object)
    centro = np.array([(v or "").strip() for v in ext["centro_coste"]], dtype=object)
    centimos = np.rint(np.array(ext["importe"], dtype=float) * 100).astype(np.int64)
    al_real = (ejercicio == 2025) & (centro != "")
    filas = d["filas"]
    combos = sorted({(f["clase_coste"], f["centro_coste"]) for f in filas})
    indice = {c: i for i, c in enumerate(combos)}
    pos = np.array([indice.get((a, b), -1) for a, b in zip(clase[al_real], centro[al_real])])
    comprobar((pos >= 0).all(), f"{int((pos < 0).sum())} apuntes al real fuera de las combinaciones del presupuesto")
    acumulado = np.zeros(len(combos) * 12, dtype=np.int64)
    np.add.at(acumulado, pos * 12 + (periodo[al_real] - 1), centimos[al_real])
    distintas = [(f["clase_coste"], f["centro_coste"], f["mes"], f["real"]) for f in filas
                 if acumulado[indice[(f["clase_coste"], f["centro_coste"])] * 12 + f["mes"] - 1]
                 != round(f["real"] * 100)]
    comprobar(not distintas, f"filas cuyo real no coincide al céntimo con numpy: {distintas[:5]}")
    comprobar(int(acumulado.sum()) == CONTROL["real_c"], f"real por numpy {acumulado.sum()} frente al control")
    print(f"Segunda vía: {len(filas)} filas comparadas al céntimo; {len(distintas)} distintas.")

    # Las cifras de control
    p, t = d["poblacion"], d["tabla"]
    fuera = {x["id"]: x for x in p["fuera"]}
    comprobar(p["apuntes_2025"]["apuntes"] == CONTROL["apuntes_2025"], "apuntes de 2025")
    comprobar(p["al_real"]["apuntes"] == CONTROL["al_real"], "apuntes al real")
    comprobar((fuera["proyecto"]["apuntes"], round(fuera["proyecto"]["importe"] * 100)) == CONTROL["a_proyecto"],
              "apuntes a proyectos")
    comprobar((fuera["activacion"]["apuntes"], round(fuera["activacion"]["importe"] * 100))
              == CONTROL["activaciones"], "activaciones")
    comprobar(fuera["anio_anterior"]["apuntes"] == CONTROL["de_2024"], "apuntes de 2024")
    comprobar(t["filas"] == CONTROL["filas"], "filas")
    comprobar(t["combinaciones_con_apuntes"] == CONTROL["combinaciones_con_apuntes"], "combinaciones con apuntes")
    comprobar(t["sin_apuntes"]["filas"] == CONTROL["sin_apuntes"] and t["sin_apuntes"]["con_presupuesto"] == 0,
              "filas sin apuntes")
    comprobar(t["sin_apuntes"]["por_clase"] == CONTROL["sin_apuntes_por_clase"], "filas sin apuntes por clase")
    comprobar(round(t["real"] * 100) == CONTROL["real_c"], f"real {t['real']}")
    comprobar(round(t["presupuesto"] * 100) == CONTROL["presupuesto_c"], f"presupuesto {t['presupuesto']}")
    comprobar(round(t["desviacion"] * 100) == CONTROL["desviacion_c"] and t["palabra"] == "desfavorable",
              f"desviación {t['desviacion']} {t['palabra']}")
    rep = d["reparto"]
    for clave, lista, campo in (("grupo", rep["por_grupo"], "grupo"), ("centro", rep["por_centro"], "centro_coste"),
                                ("clase", rep["por_clase"], "clase_coste")):
        dado = {x[campo]: redondeo(x["parte_pct"], 1) for x in lista}
        comprobar(dado == CONTROL[clave], f"parte del real por {clave}: {dado}")
    comprobar(rep["pareto"]["elementos_80"] == CONTROL["pareto_80"], f"Pareto: {rep['pareto']['elementos_80']}")
    comprobar(rep["pareto"]["negativos"]["elementos"] == 0, "Pareto con negativos")
    rit = d["ritmo"]
    comprobar((rit["mes_mas_bajo"]["mes"], round(rit["mes_mas_bajo"]["real"])) == CONTROL["mes_bajo"], "mes más bajo")
    comprobar((rit["mes_mas_alto"]["mes"], round(rit["mes_mas_alto"]["real"])) == CONTROL["mes_alto"], "mes más alto")
    des = d["desviaciones"]
    comprobar(des["filas_por_palabra"] == CONTROL["palabras"], f"filas por palabra {des['filas_por_palabra']}")
    md = {(c["clase_coste"], c["centro_coste"]): c["meses_desfavorables"] for c in des["combinaciones"]}
    comprobar(md == CONTROL["meses_desfavorables"], f"meses desfavorables {md}")
    cl08 = [c for c in des["combinaciones"] if c["clase_coste"] == "CL08"][0]
    comprobar(redondeo(cl08["desviacion_pct"], 2) == CONTROL["cl08_pct"], f"CL08 {cl08['desviacion_pct']}")
    mw = d["mwh"]
    comprobar(round(mw["total_real"]) == CONTROL["mwh_real"] and round(mw["total_presupuestado"]) == CONTROL["mwh_pres"],
              "MWh del año")
    comprobar(redondeo(mw["real_sobre_presupuestado_pct"], 2) == CONTROL["mwh_pct"], "MWh reales sobre presupuestados")
    m = {x["mes"]: x for x in mw["meses"]}
    comprobar((round(m[10]["mwh_brutos"]), round(m[10]["mwh_presupuestados"])) == CONTROL["octubre_mwh"], "octubre")
    comprobar(mw["factor_mas_bajo"]["mes"] == 6 and mw["factor_mas_bajo"]["factor_carga"] == CONTROL["factor_junio"],
              "factor de carga más bajo")
    for mes, (real, pres) in CONTROL["dias"].items():
        comprobar((m[mes]["dias_parada"], m[mes]["dias_parada_presupuestados"]) == (real, pres), f"días del mes {mes}")


# =====================================================================================================================
# 6. Ejecución
# =====================================================================================================================

if __name__ == "__main__":
    print(f"Intérprete: {sys.executable}")
    try:
        if TMP.exists():
            shutil.rmtree(TMP)
        TMP.mkdir(parents=True)
        probar_codigo()
        if SCRIPT.exists():
            modulo_bueno, tablas_pequenas = probar_calculo()
            probar_mutantes(tablas_pequenas)
            probar_ejecucion(modulo_bueno)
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
