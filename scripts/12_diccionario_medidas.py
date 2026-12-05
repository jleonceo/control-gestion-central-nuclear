"""El diccionario de las medidas de Power BI del caso, sacado del modelo sin tocarlo (versión 1.1).

Lee la definición del modelo en powerbi/control_gestion_central_nuclear.SemanticModel/definition/tables/: las medidas de _Medidas.tmdl
con su carpeta, su descripción, su fórmula y su formato; qué cifra de informes/indicadores.json compara cada una en
comprobaciones_indicadores.tmdl; qué medidas usa comprobaciones_cuadro.tmdl. Escribe
docs/modelo/diccionario-medidas.md con una fila de cuadre y una ficha por medida.

La diferencia con Power BI solo se escribe si existe informes/medidas_power_bi_valores.json, con el valor de cada medida
leído de la tabla comprobaciones_indicadores del modelo actualizado. Si no existe, la fila dice «sin medir»: el
diccionario no da por cuadrada ninguna cifra que no se haya medido.

Uso: python -W error scripts/12_diccionario_medidas.py
Prueba: tests/probar_12_diccionario_medidas.py. No escribe nada al importarse.
"""

# =============================================================================
# 1. Configuración
# =============================================================================
import json
import re
from decimal import Decimal
import sys
from datetime import date
from pathlib import Path

CASO = Path(__file__).resolve().parents[1]
TABLAS = CASO / "powerbi" / "control_gestion_central_nuclear.SemanticModel" / "definition" / "tables"
INDICADORES = CASO / "informes" / "indicadores.json"
VALORES_POWER_BI = CASO / "informes" / "medidas_power_bi_valores.json"
SALIDA = CASO / "docs" / "modelo" / "diccionario-medidas.md"

# Una medida empieza en «measure 'Nombre' =»; sus propiedades van con dos tabuladores y su fórmula larga, con tres
MEDIDA = re.compile(r"^\tmeasure '(.+?)' =(.*)$")
PROPIEDAD = re.compile(r"^\t\t(formatString|displayFolder|lineageTag): (.*)$")
CIFRA_JSON = re.compile(r"\s*JSON: (P\d|VALOR) (\w+)\.?\s*$")
REGLA = re.compile(r"\bR\d+\b|reglas \d+\.\d+|§\d+")
FILA_INDICADORES = re.compile(r'\{"(P\d|VALOR)", "(\w+)", "([^"]+)"\}')
FILA_CUADRO = re.compile(r'ROW\("medida", "([^"]+)"')


class DiccionarioMal(Exception):
    """El modelo no deja escribir un diccionario cierto: una comprobación sin su medida o una medida sin carpeta."""


# =============================================================================
# 2. Lectura del modelo
# =============================================================================
def leer_medidas(texto):
    """Las medidas de _Medidas.tmdl, en su orden: nombre, carpeta, descripción, cifra del JSON, fórmula y formato."""
    medidas, descripcion, actual = [], [], None
    for linea in texto.splitlines():
        if linea.startswith("\t/// "):
            descripcion.append(linea[5:].strip())
            continue
        encontrada = MEDIDA.match(linea)
        if encontrada:
            texto_desc = " ".join(descripcion)
            cifra = CIFRA_JSON.search(texto_desc)
            actual = {"nombre": encontrada.group(1),
                      "descripcion": CIFRA_JSON.sub("", texto_desc).strip() if cifra else texto_desc,
                      "cifra_json": (cifra.group(1), cifra.group(2)) if cifra else None,
                      "formula": encontrada.group(2).strip(), "lineas": [], "formato": None, "carpeta": None}
            medidas.append(actual)
            descripcion = []
            continue
        if actual is None:
            continue
        propiedad = PROPIEDAD.match(linea)
        if propiedad:
            clave = {"formatString": "formato", "displayFolder": "carpeta"}.get(propiedad.group(1))
            if clave:
                actual[clave] = propiedad.group(2).strip()
        elif linea.startswith("\t\t\t") and not actual["formula"]:
            actual["lineas"].append(linea[3:])
        elif not linea.strip():
            descripcion = []
    for m in medidas:
        if not m["formula"]:
            m["formula"] = "\n".join(m["lineas"]).rstrip()
        del m["lineas"]
    return medidas


def reglas_citadas(descripcion):
    """Las reglas de negocio que cita una descripción, en su orden y sin repetir."""
    vistas = []
    for r in REGLA.findall(descripcion):
        if r not in vistas:
            vistas.append(r)
    return vistas


def leer_comprobaciones_indicadores(texto):
    """De comprobaciones_indicadores.tmdl: qué cifra del JSON compara cada medida."""
    return {medida: (pregunta, cifra) for pregunta, cifra, medida in FILA_INDICADORES.findall(texto)}


def leer_comprobaciones_cuadro(texto):
    """De comprobaciones_cuadro.tmdl: las medidas que comprueba, en su orden y sin repetir."""
    vistas = []
    for medida in FILA_CUADRO.findall(texto):
        if medida not in vistas:
            vistas.append(medida)
    return vistas


def cifras_python(indicadores):
    """Las cifras de informes/indicadores.json por pregunta y nombre."""
    return {(p["id"], c["nombre"]): c["valor"] for p in indicadores["preguntas"] for c in p["cifras"]}


# =============================================================================
# 3. El diccionario
# =============================================================================
def numero(valor):
    """Un número en formato español, con los decimales que tenga y sin ceros de más."""
    if valor is None:
        return "en blanco"
    if isinstance(valor, bool):
        return "sí" if valor else "no"
    if float(valor) == 0:
        return "0"
    # repr da el decimal más corto que vuelve al mismo float: sin el ruido binario de 975.891.010,7000000477
    entero, _, decimales = format(Decimal(repr(float(valor))), "f").partition(".")
    signo, entero = ("-", entero[1:]) if entero.startswith("-") else ("", entero)
    miles = f"{int(entero):,}".replace(",", ".")
    decimales = decimales.rstrip("0")
    return signo + miles + ("," + decimales if decimales else "")


def diccionario(medidas, mapa, cuadro, python, power_bi, fecha):
    """El texto del diccionario. Para si una comprobación nombra una medida que no existe o si una medida no tiene
    carpeta: el diccionario se ordena por carpetas y cuadra por medidas."""
    nombres = {m["nombre"] for m in medidas}
    # Solo cuenta comprobaciones_indicadores: en comprobaciones_cuadro hay filas que no son una medida, como la de los
    # parámetros del último año
    sueltas = sorted(set(mapa) - nombres)
    if sueltas:
        raise DiccionarioMal(f"comprobaciones con medidas que no están en el modelo: {sueltas}")
    sin_carpeta = [m["nombre"] for m in medidas if not m["carpeta"]]
    if sin_carpeta:
        raise DiccionarioMal(f"medidas sin carpeta: {sin_carpeta}")

    # Las carpetas, en el orden de las preguntas: P1 a P6, la cifra que mide valor y el cuadro de mando
    def orden(c):
        """La posición de una carpeta: las preguntas por su número, después VALOR y al final las demás."""
        if c.startswith("P") and c[1:2].isdigit():
            return (0, int(c[1:2]))
        return (1, 0) if c.startswith("VALOR") else (2, c)
    carpetas = sorted({m["carpeta"] for m in medidas}, key=orden)
    con_json = [m for m in medidas if m["nombre"] in mapa]
    en_cuadro = [m for m in medidas if m["nombre"] in cuadro]

    def fila(m):
        """La fila del cuadre de una medida: su cifra del JSON, la de Python y la diferencia con Power BI."""
        if m["nombre"] not in mapa:
            return f"| {m['nombre']} | {m['carpeta']} | — | — | — |"
        clave = mapa[m["nombre"]]
        valor = python.get(clave)
        if power_bi is None or m["nombre"] not in power_bi:
            diferencia = "sin medir"
        elif valor is None or power_bi[m["nombre"]] is None:
            diferencia = "falta"
        else:
            diferencia = numero(round(float(power_bi[m["nombre"]]) - float(valor), 10))
        return f"| {m['nombre']} | {m['carpeta']} | {clave[0]} {clave[1]} | {numero(valor)} | {diferencia} |"

    def ficha(m):
        """La ficha de una medida: carpeta, qué calcula, regla, cuadre, formato y fórmula."""
        # El nombre va literal entre acentos graves: con coma («P5 Subida, el resto») se leería como un título partido
        partes = [f"### `{m['nombre']}`", "", f"- Carpeta: {m['carpeta']}."]
        partes.append(f"- Qué calcula: {m['descripcion'] or 'sin descripción en el modelo'}")
        reglas = reglas_citadas(m["descripcion"])
        partes.append(f"- Regla: {', '.join(reglas)}." if reglas else "- Regla: no cita ninguna en su descripción.")
        if m["nombre"] in mapa:
            clave = mapa[m["nombre"]]
            partes.append(f"- Cuadre: la cifra {clave[0]} {clave[1]} de Python, {numero(python.get(clave))}; "
                          "su fila en `comprobaciones_indicadores`.")
        if m["nombre"] in cuadro:
            partes.append("- Comprobación del cuadro de mando: tiene fila en `comprobaciones_cuadro`.")
        if m["formato"]:
            partes.append(f"- Formato: `{m['formato']}`.")
        partes += ["- Fórmula:", "", "```", m["formula"], "```", ""]
        return "\n".join(partes)

    medido = ("Las diferencias son las del modelo actualizado y leído el día que dice "
              "`informes/medidas_power_bi_valores.json`." if power_bi is not None else
              "No hay valores leídos de Power BI: la columna de la diferencia dice «sin medir».")
    lineas = [
        "---",
        "titulo: Diccionario de las medidas de Power BI del caso, una por una, con su carpeta, su regla, su fórmula y la cifra de Python con la que cuadran",
        f"estado: generado por scripts/12_diccionario_medidas.py el {fecha} desde el modelo; no se edita a mano",
        f"fecha_documento: {fecha}",
        "dueno: persona responsable del proyecto (decide) · equipo de análisis de datos (mantiene el script)",
        "---",
        "",
        "# Diccionario de las medidas",
        "",
        f"Son {len(medidas)} medidas, en la tabla `_Medidas` del modelo `powerbi/control_gestion_central_nuclear.pbip`, repartidas en "
        f"{len(carpetas)} carpetas. {len(con_json)} rehacen una cifra de `informes/indicadores.json`; "
        f"{len(en_cuadro)} se comprueban además en el cuadro de mando.",
        "",
        "Este documento lo escribe `scripts/12_diccionario_medidas.py` leyendo la definición del modelo, sin abrir Power BI. "
        "Si cambia una medida, se cambia en el modelo y se vuelve a ejecutar el script.",
        "",
        "## Cómo están ordenadas",
        "",
    ]
    for c in carpetas:
        lineas.append(f"- {c}: {sum(1 for m in medidas if m['carpeta'] == c)}.")
    lineas += [
        "",
        "Las medidas de las carpetas P1 a VALOR quitan los filtros de la página y dan siempre la cifra del caso entero, "
        "como Python. Las de «07 Cuadro de mando» respetan los filtros, porque el cuadro se mira por año, mes, centro y "
        "partida.",
        "",
        "## Cómo se comprueban",
        "",
        "La tabla `comprobaciones_indicadores` pone cada medida de las carpetas P1 a VALOR al lado de su cifra de Python, "
        "con una tolerancia que depende de la unidad: medio céntimo en los euros, cero en los recuentos y una millonésima "
        "en los cocientes y los MWh. La tabla `comprobaciones_cuadro` compara las medidas de las tarjetas con una medida "
        f"ya cuadrada o con la misma cifra por otro camino. {medido} La diferencia es la cruda: el valor de Power BI menos "
        "el de Python, sin tolerancia.",
        "",
        "## Las medidas y su cuadre",
        "",
        "| Medida | Carpeta | Cifra del JSON | Python | Diferencia |",
        "|---|---|---|---:|---:|",
    ]
    lineas += [fila(m) for c in carpetas for m in medidas if m["carpeta"] == c]
    lineas += ["", "## Las fichas", ""]
    for c in carpetas:
        lineas += [f"## {c}", ""]
        lineas += [ficha(m) for m in medidas if m["carpeta"] == c]
    return "\n".join(lineas).rstrip() + "\n"


# =============================================================================
# 4. Ejecución
# =============================================================================
if __name__ == "__main__":
    medidas = leer_medidas((TABLAS / "_Medidas.tmdl").read_text(encoding="utf-8"))
    mapa = leer_comprobaciones_indicadores((TABLAS / "comprobaciones_indicadores.tmdl").read_text(encoding="utf-8"))
    cuadro = leer_comprobaciones_cuadro((TABLAS / "comprobaciones_cuadro.tmdl").read_text(encoding="utf-8"))
    indicadores = json.loads(INDICADORES.read_text(encoding="utf-8"))
    power_bi = None
    if VALORES_POWER_BI.exists():
        power_bi = json.loads(VALORES_POWER_BI.read_text(encoding="utf-8"))["valores"]
    try:
        texto = diccionario(medidas, mapa, cuadro, cifras_python(indicadores), power_bi, fecha=date.today().isoformat())
    except DiccionarioMal as error:
        print("PARA:", error)
        sys.exit(1)
    SALIDA.write_text(texto, encoding="utf-8")
    print(f"{len(medidas)} medidas; {len(mapa)} con cifra del JSON; diccionario en {SALIDA.relative_to(CASO)}")
