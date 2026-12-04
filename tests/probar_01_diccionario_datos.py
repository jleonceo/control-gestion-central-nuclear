"""Prueba de scripts/01_diccionario_datos.py.

Dos partes:

1. Funciones y ejecución completa sobre un caso pequeño escrito aquí mismo, en tests/tmp_diccionario/ (se crea y se
   borra). Cada canario es un dato que el script TIENE que marcar: si no lo marca, la prueba falla. La configuración
   del caso toma la fecha de los datos del último extracto (reglas de negocio 1.10, §5): con extractos hasta noviembre
   de 2025 tiene que dar el 30/11/2025.
2. Las cifras de control de tests/cifras_de_referencia.json contra el JSON del diccionario y, por una segunda vía, contra
   los CSV de data/raw/ leídos con el módulo csv y Decimal (otra lectura y otra suma que las del script, que usa pandas).
   data/raw/ solo se lee.

Sale con 0 si todo pasa y con 1 si algo falla; imprime cada caso que falla.
Se ejecuta con el Python del entorno creado con environment_congelado.yml y -W error:
    python -W error tests/probar_01_diccionario_datos.py
"""

import csv
import hashlib
import importlib.util
import json
import re
import shutil
import sys
from decimal import Decimal
from pathlib import Path

import pandas as pd

# =====================================================================================================================
# 1. Rutas y utilidades de la prueba
# =====================================================================================================================

CASO = Path(__file__).resolve().parents[1]
SCRIPT = CASO / "scripts" / "01_diccionario_datos.py"
TMP = CASO / "tests" / "tmp_diccionario"
REFERENCIA = CASO / "tests" / "cifras_de_referencia.json"
JSON_REAL = CASO / "docs" / "fuentes" / "diccionario-datos-origen.json"
MD_REAL = CASO / "docs" / "fuentes" / "diccionario-datos-origen.md"
RAW = CASO / "data" / "raw"

FALLOS = []


def comprobar(condicion, caso):
    """Apunta el caso si la condición no se cumple; no corta la prueba para ver todos los fallos a la vez."""
    if not condicion:
        FALLOS.append(caso)
        print(f"FALLA: {caso}")


def cargar_script():
    """Carga el script como módulo sin ejecutar su __main__."""
    spec = importlib.util.spec_from_file_location("diccionario_datos", SCRIPT)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def sha256(ruta):
    """Huella SHA-256 de un fichero, calculada aquí y no con la función del script."""
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


# =====================================================================================================================
# 2. El caso pequeño: una tabla con un canario por cada regla del script
# =====================================================================================================================

# Diccionario de la organización del caso pequeño: documenta una columna que no llega (`fantasma`) y no documenta
# `sobra`; declara decimal2 en `importe`, donde llega un valor con un decimal.
DICC_MINI = """# Diccionario mínimo

## `mini`

Una venta por fila.

Clave primaria: `id`. Filas: 6.

| Columna | Tipo | Qué es | Relación |
|---|---|---|---|
| `id` | entero | número de la venta |  |
| `estado` | texto | abierto o cerrado |  |
| `importe` | decimal2 | importe en euros |  |
| `fecha` | fecha | fecha de la venta |  |
| `padre` | texto | venta de la que cuelga; vacío en la primera |  |
| `vacia` | texto | columna sin datos |  |
| `correo` | texto | contacto |  |
| `fantasma` | texto | columna documentada que no llega |  |
"""

# Canarios: `importe` trae 2.5 (un decimal, contra decimal2) y un 0.00 sin significado documentado; `estado` trae
# «pendiente», fuera del dominio documentado; `padre` está vacío en dos filas y el documento lo permite solo en la
# primera; `vacia` no tiene nada; `correo` trae un correo electrónico; `sobra` no está documentada.
CSV_MINI = (
    "id,estado,importe,fecha,padre,vacia,correo,sobra\n"
    "1,abierto,10.00,2025-01-31,,,,x\n"
    "2,abierto,2.5,2025-02-28,1,,,x\n"
    "3,cerrado,0.00,2025-03-31,1,,,x\n"
    "4,cerrado,7.25,2025-04-30,,,ana@ejemplo.es,x\n"
    "5,abierto,8.00,2025-05-31,4,,,x\n"
    "6,pendiente,9.00,2025-06-30,5,,,x\n"
)


def config_mini(raiz):
    """Configuración del caso pequeño con las mismas claves que la del script."""
    return {
        "raiz": raiz,
        "raw": "raw",
        "diccionario_org": "raw/diccionario.md",
        "manifiesto": "raw/manifest.json",
        "schema_ini": "raw/schema.ini",
        "proteccion": "fuentes/proteccion-datos.json",
        "salida_json": "fuentes/diccionario-datos-origen.json",
        "salida_md": "fuentes/diccionario-datos-origen.md",
        "script": "scripts/01_diccionario_datos.py",
        "fecha_datos": "2025-12-31",
        "tablas": [{"tabla": "mini", "patron": "mini.csv", "doc": "mini", "varios_ficheros": False}],
        "roles": {"mini.id": "identificador", "mini.estado": "categorica", "mini.importe": "magnitud",
                  "mini.fecha": "fecha", "mini.padre": "clave", "mini.vacia": "texto_libre",
                  "mini.correo": "texto_libre", "mini.sobra": "categorica"},
        "dominios": {"mini.estado": (["abierto", "cerrado"], "declarado")},
        "vacios": {"mini.padre": {"texto": "vacío solo en la primera venta", "procedencia": "declarado",
                                  "esperado": lambda d: d["id"].eq("1")}},
        "magnitudes": {"mini.importe": {"cero": None, "sin_fila": ("la tabla no tiene periodos", "medido"),
                                        "cero_explicado": None}},
        "significados": {},
        "no_se_puede_saber": {},
        "comprobaciones": [],
        "filtros": [],
        "lecturas": {},
        "max_lista": 15,
        "rara_pct": 0.025,
        "rara_n": 5,
    }


def montar_caso_mini():
    """Crea tests/tmp_diccionario/ con la tabla, su diccionario y su manifiesto; devuelve la raíz."""
    if TMP.exists():
        shutil.rmtree(TMP)
    raw = TMP / "raw"
    raw.mkdir(parents=True)
    (TMP / "fuentes").mkdir()
    (raw / "mini.csv").write_bytes(b"\xef\xbb\xbf" + CSV_MINI.encode("utf-8"))   # con BOM: tiene que verse
    (raw / "diccionario.md").write_text(DICC_MINI, encoding="utf-8")
    manifiesto = {"filas": {"mini": 6}, "huellas_sha256": {"mini": sha256(raw / "mini.csv")}}
    (raw / "manifest.json").write_text(json.dumps(manifiesto), encoding="utf-8")
    return TMP


# =====================================================================================================================
# 3. Las funciones, una a una
# =====================================================================================================================

def probar_funciones(m):
    """Cada función con un caso que pasa y uno que tiene que marcar."""
    # Codificación: con BOM, utf-8-sig; sin BOM, utf-8; con un byte de cp1252, cp1252 y un aviso
    TMP.mkdir(parents=True, exist_ok=True)
    f1, f2, f3 = TMP / "bom.csv", TMP / "plano.csv", TMP / "ansi.csv"
    f1.write_bytes(b"\xef\xbb\xbfa,b\n1,2\n")
    f2.write_bytes(b"a,b\n1,2\n")
    f3.write_bytes(b"a,b\ncaf\xe9,2\n")
    comprobar(m.detectar_codificacion(f1)[0] == "utf-8-sig", "codificación con BOM")
    comprobar(m.detectar_codificacion(f2)[0] == "utf-8", "codificación utf-8")
    cod3, avisos3 = m.detectar_codificacion(f3)
    comprobar(cod3 == "cp1252" and len(avisos3) == 1, "codificación cp1252 con aviso")

    # Separador
    comprobar(m.detectar_separador("a;b;c") == ";", "separador punto y coma")
    comprobar(m.detectar_separador("a,b,c") == ",", "separador coma")

    # Formato declarado: decimal2 exige dos decimales; el canario 2.5 y el texto x tienen que salir
    comprobar(m.formato_incumplido(pd.Series(["1.50", "2.5", "x", ""]), "decimal2") == 2, "formato decimal2")
    comprobar(m.formato_incumplido(pd.Series(["2025-01-31", "31/01/2025"]), "fecha") == 1, "formato fecha")
    comprobar(m.formato_incumplido(pd.Series(["0.8823", "0.88"]), "decimal4") == 1, "formato decimal4")

    # Conversión al tipo: el vacío pasa a nulo; lo que no convierte se cuenta
    tipada, no_conv = m.convertir(pd.Series(["1", "", "a"]), "entero")
    comprobar(int(tipada.isna().sum()) == 2 and no_conv == 1, "conversión a entero")

    # Categorías raras: b es rara; una columna constante no tiene raras
    raras = m.categorias_raras(pd.Series(["a"] * 50 + ["b"] * 2), 0.025, 5)
    comprobar([r["categoria"] for r in raras] == ["b"], "categoría rara")
    comprobar(m.categorias_raras(pd.Series(["a"] * 3), 0.025, 5) == [], "columna constante sin raras")

    # Variantes que colapsan al normalizar
    comprobar(m.variantes_que_colapsan(pd.Series(["Base", "base ", "otra"])) == [["Base", "base "]], "variantes")

    # La clase la manda lo peor
    comprobar(m.peor_clase(["resuelto", "no_se_puede_saber"]) == "no_se_puede_saber", "peor clase 1")
    comprobar(m.peor_clase(["no_se_puede_saber", "decision_de_negocio"]) == "decision_de_negocio", "peor clase 2")
    comprobar(m.peor_clase([]) == "resuelto", "peor clase vacía")

    # Columnas documentadas frente a columnas que llegan
    contr = m.comparar_columnas("t", ["a", "b", "c"], ["a", "c", "d"])
    comprobar(sorted(c["columna"] for c in contr) == ["b", "d"], "columnas documentadas y no documentadas")

    # Datos personales en claro
    comprobar(m.buscar_datos_personales(pd.Series(["", "ana@ejemplo.es"])) == {"correo electrónico": 1},
              "correo electrónico detectado")
    comprobar(m.buscar_datos_personales(pd.Series(["4900000068", "Servicios 03/2024 factura 1"])) == {},
              "un número de documento de SAP no es un teléfono")


# =====================================================================================================================
# 4. La ejecución completa sobre el caso pequeño
# =====================================================================================================================

def probar_ejecucion(m):
    """Construye el diccionario del caso pequeño y comprueba que cada canario sale marcado."""
    raiz = montar_caso_mini()
    huella_antes = sha256(raiz / "raw" / "mini.csv")
    resultado = m.construir(config_mini(raiz))
    comprobar(sha256(raiz / "raw" / "mini.csv") == huella_antes, "el caso pequeño no toca sus datos")

    js = json.loads((raiz / "fuentes" / "diccionario-datos-origen.json").read_text(encoding="utf-8"))
    md = (raiz / "fuentes" / "diccionario-datos-origen.md").read_text(encoding="utf-8")
    comprobar(js == json.loads(json.dumps(resultado, default=str)), "el JSON es lo que devuelve construir")
    comprobar(js["fecha_ejecucion"] in md, "el Markdown sale de la misma ejecución")
    comprobar(js["fecha_datos"] == "2025-12-31", "fecha_datos")

    tabla = js["tablas"][0]
    campos = {c["columna"]: c for c in tabla["campos"]}
    comprobar(tabla["lectura"]["codificacion"] == "utf-8-sig", "lectura con BOM registrada")
    comprobar(tabla["filas"] == 6 and tabla["columnas"] == 8, "filas y columnas del caso pequeño")
    comprobar(tabla["clave_unica"] is True, "clave única medida")
    comprobar(set(campos) == {"id", "estado", "importe", "fecha", "padre", "vacia", "correo", "sobra"},
              "todas las columnas con ficha")

    # Canarios de clase
    comprobar(campos["vacia"]["clase"] == "no_se_puede_saber", "columna vacía: no se puede saber")
    comprobar(campos["importe"]["clase"] == "decision_de_negocio", "cero sin significado: decisión de negocio")
    comprobar(campos["estado"]["clase"] == "decision_de_negocio", "dominio desbordado: decisión de negocio")
    comprobar(campos["padre"]["clase"] == "decision_de_negocio", "vacío fuera de lo documentado: decisión")
    comprobar(campos["fecha"]["clase"] == "resuelto", "fecha limpia: resuelta")
    comprobar(campos["importe"]["vacios"] == 0 and campos["padre"]["vacios"] == 2, "vacíos contados")

    # Canarios de contradicción con el diccionario de la organización
    textos = " ".join(c["columna"] + " " + c["que_dicen_los_datos"] for c in js["contradicciones"])
    comprobar("fantasma" in textos and "sobra" in textos, "columnas documentadas y no documentadas, listadas")
    comprobar(any(c["columna"] == "importe" and "formato" in c["que_dicen_los_datos"] for c in js["contradicciones"]),
              "el decimal con un solo decimal sale como contradicción")
    comprobar(any(c["columna"] == "estado" for c in js["contradicciones"]), "el dominio desbordado, contradicción")

    # Canario de dato personal: la ejecución para y no enseña ningún valor
    comprobar(js["resultado"]["estado"] == "PARADO", "un correo en claro para la ejecución")
    comprobar(campos["correo"]["rol"] == "dato_personal" and campos["correo"]["valores"] is None,
              "el dato personal sin valores")
    comprobar("ana@ejemplo.es" not in json.dumps(js, ensure_ascii=False) and "ana@ejemplo.es" not in md,
              "el correo no aparece en ninguna salida")

    # Pendientes: cada columna de decisión de negocio tiene su pendiente con más de una lectura
    decisiones = {c["columna"] for c in tabla["campos"] if c["clase"] == "decision_de_negocio"}
    pend = {p["columna"]: p for p in js["pendientes"]}
    comprobar(decisiones <= set(pend), "cada decisión de negocio llega a pendientes")
    comprobar(all(len(p["opciones"]) >= 2 for p in js["pendientes"]), "cada pendiente con al menos dos lecturas")

    # Las validaciones del script se calculan: con este caso, la de datos personales tiene que salir en rojo
    val = {v["comprobacion"]: v for v in js["validacion"]}
    comprobar(val["ninguna columna de datos personales muestra valores"]["cumple"] is True, "validación de valores")
    comprobar(val["no hay datos personales en claro"]["cumple"] is False, "validación de datos personales en rojo")


def probar_fecha_de_cierre(m):
    """La configuración del caso toma la fecha de los datos del último extracto de data/raw/ (reglas de negocio 1.10,
    §5), no de un valor escrito: con los extractos hasta noviembre de 2025, la fecha es el 30/11/2025."""
    carpeta = TMP / "caso_noviembre"
    raw = carpeta / "data" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    for nombre in ("extracto_202510.csv", "extracto_202511.csv"):
        (raw / nombre).write_text("id_apunte,importe\n1,1.00\n", encoding="utf-8")
    caso_del_script = m.CASO
    try:
        m.CASO = carpeta
        fecha = m.config_por_defecto()["fecha_datos"]
    finally:
        m.CASO = caso_del_script
    comprobar(fecha == "2025-11-30", f"la fecha de los datos es {fecha} y no la del último extracto, 2025-11-30")


# =====================================================================================================================
# 5. El código del script: ninguna validación con su resultado escrito
# =====================================================================================================================

def probar_codigo():
    """Busca en el script resultados de comprobación escritos a mano."""
    codigo = SCRIPT.read_text(encoding="utf-8")
    puestos = re.findall(r'"(?:cumple|coincide|clave_unica|ok)"\s*:\s*(?:True|False)', codigo)
    comprobar(not puestos, f"validaciones con su resultado escrito: {puestos}")
    comprobar('if __name__ == "__main__":' in codigo, "el trabajo del script va dentro de __main__")
    comprobar("errors=\"replace\"" not in codigo and "errors='replace'" not in codigo, "nunca errors=replace")


# =====================================================================================================================
# 6. Las cifras de control, contra el JSON y por una segunda vía
# =====================================================================================================================

def comparar_con_referencia(js, ref):
    """Devuelve la lista de cifras del JSON que no coinciden con la referencia."""
    distintas = []
    tablas = {t["tabla"]: t for t in js["tablas"]}
    entradas = {Path(e["ruta"]).stem: e for e in js["entradas"]}
    for nombre, r in ref["tablas"].items():
        t = tablas.get(nombre)
        if t is None:
            distintas.append(f"{nombre}: no está en el JSON")
            continue
        if (t["filas"], t["columnas"]) != (r["filas"], r["columnas"]):
            distintas.append(f"{nombre}: {t['filas']} filas y {t['columnas']} columnas")
        if entradas.get(nombre, {}).get("sha256") != r["sha256"]:
            distintas.append(f"{nombre}: huella distinta")
    ex = tablas.get("extracto", {})
    r_ex = ref["extracto"]
    if ex.get("filas") != r_ex["filas"] or len(ex.get("lectura", {}).get("ficheros", [])) != r_ex["ficheros"]:
        distintas.append("extracto: filas o ficheros")
    if ex.get("columnas_origen") != r_ex["columnas"]:
        distintas.append(f"extracto: {ex.get('columnas_origen')} columnas de origen")
    if Decimal(str(ex.get("lectura", {}).get("suma_importe"))) != Decimal(r_ex["suma_importe"]):
        distintas.append(f"extracto: suma {ex.get('lectura', {}).get('suma_importe')}")
    if js.get("filas_total") != ref["filas_total"]:
        distintas.append(f"filas en total: {js.get('filas_total')}")
    return distintas


def segunda_via():
    """Filas, suma y huella de cada fichero del extracto, con csv y Decimal, y las filas de las once tablas."""
    por_fichero = {}
    for ruta in sorted(RAW.glob("extracto_*.csv")):
        with open(ruta, encoding="utf-8", newline="") as f:
            filas = list(csv.DictReader(f))
        por_fichero[ruta.stem] = {"filas": len(filas), "suma": sum(Decimal(r["importe"]) for r in filas),
                                  "sha256": sha256(ruta)}
    otras = {}
    for ruta in sorted(RAW.glob("*.csv")):
        if not ruta.stem.startswith("extracto_"):
            with open(ruta, encoding="utf-8", newline="") as f:
                lector = csv.reader(f)
                cabecera = next(lector)
                otras[ruta.stem] = {"filas": sum(1 for _ in lector), "columnas": len(cabecera)}
    return por_fichero, otras


def probar_cifras_reales():
    """Las cifras del diccionario real frente a la referencia y frente a la segunda vía."""
    if not JSON_REAL.exists():
        comprobar(False, "no existe el JSON del diccionario: ejecuta antes el script")
        return
    js = json.loads(JSON_REAL.read_text(encoding="utf-8"))
    ref = json.loads(REFERENCIA.read_text(encoding="utf-8"))
    md = MD_REAL.read_text(encoding="utf-8")

    distintas = comparar_con_referencia(js, ref)
    comprobar(not distintas, f"cifras de control distintas: {distintas}")

    # Canario de la comparación: un céntimo de más en la referencia tiene que salir como distinto
    mutada = json.loads(json.dumps(ref))
    mutada["extracto"]["suma_importe"] = str(Decimal(ref["extracto"]["suma_importe"]) + Decimal("0.01"))
    comprobar(comparar_con_referencia(js, mutada) != [], "la comparación ve un céntimo de diferencia")

    # Segunda vía: lectura con csv y suma con Decimal, fichero a fichero, contra el JSON y el manifiesto
    por_fichero, otras = segunda_via()
    manifiesto = json.loads((RAW / "manifest.json").read_text(encoding="utf-8"))
    ex = next(t for t in js["tablas"] if t["tabla"] == "extracto")
    del_json = {f["fichero"]: f for f in ex["lectura"]["ficheros"]}
    comprobar(set(del_json) == set(por_fichero) and len(por_fichero) == 24, "los 24 ficheros del extracto")
    for nombre, v in por_fichero.items():
        j = del_json.get(nombre, {})
        comprobar(j.get("filas") == v["filas"] == manifiesto["filas"][nombre], f"{nombre}: filas")
        comprobar(Decimal(str(j.get("suma_importe"))) == v["suma"], f"{nombre}: suma por dos vías")
        comprobar(j.get("sha256") == v["sha256"] == manifiesto["huellas_sha256"][nombre], f"{nombre}: huella")
    total = sum(v["suma"] for v in por_fichero.values())
    comprobar(total == Decimal(ref["extracto"]["suma_importe"]), f"suma del extracto por la segunda vía: {total}")
    for nombre, v in otras.items():
        r = ref["tablas"][nombre]
        comprobar((v["filas"], v["columnas"]) == (r["filas"], r["columnas"]), f"{nombre}: filas por la segunda vía")
    comprobar(sum(v["filas"] for v in otras.values()) + sum(v["filas"] for v in por_fichero.values())
              == ref["filas_total"], "1.047 filas por la segunda vía")

    # El diccionario real: todas las columnas con ficha y clase; el Markdown de la misma ejecución
    for t in js["tablas"]:
        for c in t["campos"]:
            comprobar(c["clase"] in ("resuelto", "no_se_puede_saber", "decision_de_negocio"),
                      f"{t['tabla']}.{c['columna']}: clase")
            comprobar(bool(c["procedencia"]), f"{t['tabla']}.{c['columna']}: procedencia")
    comprobar(js["fecha_ejecucion"] in md, "el Markdown real sale de la misma ejecución que el JSON")
    comprobar(js["fecha_datos"] == "2025-12-31", "fecha_datos del diccionario real")
    comprobar(all(v["cumple"] for v in js["validacion"]), "las validaciones del diccionario real")


# =====================================================================================================================
# 7. Ejecución
# =====================================================================================================================

if __name__ == "__main__":
    print(sys.executable)
    try:
        modulo = cargar_script()
    except (FileNotFoundError, OSError) as e:
        print(f"FALLA: no se puede cargar el script: {e}")
        sys.exit(1)
    try:
        probar_funciones(modulo)
        probar_ejecucion(modulo)
        probar_fecha_de_cierre(modulo)
        probar_codigo()
    finally:
        if TMP.exists():
            shutil.rmtree(TMP)
    probar_cifras_reales()
    print(f"casos que fallan: {len(FALLOS)}")
    sys.exit(1 if FALLOS else 0)
