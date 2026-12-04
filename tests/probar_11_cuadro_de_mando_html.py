"""Prueba de scripts/11_cuadro_de_mando_html.py: el cuadro de mando en un solo HTML.

Qué prueba:
- A1 · el script se carga sin ejecutarse (su trabajo va dentro de __main__).
- A2 · `resumen()` con datos pequeños hechos a mano: el gasto, el presupuesto, la desviación solo de los meses con
  presupuesto, los filtros de centro, partida y mes, las desviaciones frente al flexible, el coste por MWh y la recarga.
- A3 · `resumen()` con los datos del caso y los filtros de partida (año 2025, todo lo demás «Todos») da las cifras de
  informes/indicadores.json: es la segunda vía, porque indicadores.json sale de scripts/06 y no de este script.
- A4 · `comprobar_orden()` para si una entrada es más vieja que el script que la crea.
- A5 · el HTML escrito: cuatro pestañas, de 3 a 4 cifras y como mucho dos gráficos en cada una, unas 60 palabras.
- A6 · el navegador: Chrome sin ventana abre el HTML con varios filtros y cada cifra de arriba (data-valor) es la que
  calcula `resumen()` en Python con los mismos filtros.
- A7 · ninguna comprobación del script lleva su resultado escrito (True o «sí»): se calculan.
- A8 · los tres retoques del 04/12/2026, en el navegador: un filtro en gris dice al pasar el ratón en qué pestañas se
  usa; el eje de los euros escribe los millones como «M€»; la etiqueta emergente lleva sombra.

Uso: python -W error tests/probar_11_cuadro_de_mando_html.py
Sale con 0 si todo pasa y con 1 si falla algo, y dice qué.
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import quote

CASO = Path(__file__).resolve().parents[1]
SCRIPT = CASO / "scripts" / "11_cuadro_de_mando_html.py"
HTML = CASO / "informes" / "cuadro_de_mando.html"
RUTA_IND = CASO / "informes" / "indicadores.json"
# El navegador sin ventana: Chrome si está instalado. El 04/12/2026, Edge sin ventana no devolvía nada en este equipo,
# ni con una página mínima (dos procesos de Edge abiertos se quedaban con la llamada); Chrome sí dibujaba el cuadro.
_PROGRAMAS = [Path(os.environ[v]) for v in ("ProgramFiles", "ProgramFiles(x86)") if v in os.environ]
_NAVEGADORES = [p / "Google" / "Chrome" / "Application" / "chrome.exe" for p in _PROGRAMAS] + \
               [p / "Microsoft" / "Edge" / "Application" / "msedge.exe" for p in _PROGRAMAS]
EDGE = next((p for p in _NAVEGADORES if p.exists()), Path("msedge.exe"))
CENTIMO = 0.005
FALLOS = []


def comprobar(condicion, caso):
    """Apunta un caso que falla."""
    if not condicion:
        FALLOS.append(caso)
        print("FALLA:", caso)


def cerca(a, b, tol=CENTIMO):
    """Dos cifras iguales al céntimo; dos vacíos también lo son."""
    if a is None or b is None:
        return a is None and b is None
    return abs(float(a) - float(b)) <= tol


def cargar():
    """El script como módulo, sin ejecutar su trabajo."""
    spec = importlib.util.spec_from_file_location("cuadro_html", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# =====================================================================================================================
# A2 · datos pequeños, con el resultado calculado a mano
# =====================================================================================================================

def datos_pequenos():
    """Dos meses de 2025, dos centros, dos partidas, una recarga; enero sin presupuesto en Operación."""
    return {
        "gasto": [[2025, 1, "Operación", "Personal", 100.0], [2025, 1, "Mantenimiento", "Personal", 50.0],
                  [2025, 2, "Operación", "Personal", 120.0], [2025, 2, "Operación", "Ecotasa", 30.0],
                  [2024, 2, "Operación", "Personal", 999.0]],
        "presupuesto": [[2025, 1, "Mantenimiento", "Personal", 40.0], [2025, 2, "Operación", "Personal", 100.0],
                        [2025, 2, "Operación", "Ecotasa", 30.0]],
        "desv": [[2025, 1, "Mantenimiento", "Personal", 50.0, 40.0, 10.0, 0, 0, "Jefe de mantenimiento"],
                 [2025, 2, "Operación", "Personal", 120.0, 100.0, 20.0, 1, 0, "Jefe de operación"],
                 [2025, 2, "Operación", "Ecotasa", 30.0, 30.0, 0.0, 1, 1, "Jefe de operación"]],
        "oper": [[2025, 1, 1000.0, 744.0, 0, 900.0], [2025, 2, 500.0, 672.0, 10, 600.0],
                 [2024, 2, 800.0, 696.0, 0, None]],
        "recarga": [["Recarga de 2025", "Inspección", 2025, 2, 70.0], ["Recarga de 2025", "Mantenimiento", 2025, 2, 30.0],
                    ["Recarga de 2024", "Inspección", 2024, 2, 55.0]],
        "recarga_presu": [["Recarga de 2025", "Inspección", 2025, 2, 50.0],
                          ["Recarga de 2025", "Mantenimiento", 2025, 2, 30.0]],
    }


def probar_pequenos(m):
    d = datos_pequenos()
    base = {"anio": 2025, "mes": "Todos", "centro": "Todos", "partida": "Todos", "proyecto": "Recarga de 2025"}
    r = m.resumen(d, base)
    # Gasto: 100 + 50 + 120 + 30 = 300; presupuesto 170; los dos meses tienen presupuesto: desviación 130
    comprobar(cerca(r["gasto"]["real"], 300), "A2 gasto real de 2025 = 300")
    comprobar(cerca(r["gasto"]["presupuesto"], 170), "A2 presupuesto de 2025 = 170")
    comprobar(cerca(r["gasto"]["desviacion"], 130), "A2 desviación = 300 − 170")
    comprobar(cerca(r["gasto"]["ejecucion"], 300 / 170, 1e-9), "A2 ejecución = 300 / 170")
    # Centro Operación: enero no tiene presupuesto, así que su real (100) no entra en la desviación
    r = m.resumen(d, base | {"centro": "Operación"})
    comprobar(cerca(r["gasto"]["real"], 250), "A2 real de Operación = 250")
    comprobar(cerca(r["gasto"]["desviacion"], 150 - 130), "A2 desviación de Operación solo con febrero = 20")
    # Sin ningún mes con presupuesto, la desviación es vacía, no cero
    r = m.resumen(d, base | {"anio": 2024})
    comprobar(r["gasto"]["desviacion"] is None, "A2 sin presupuesto la desviación es vacía")
    # Desviaciones frente al flexible: 30 en total; 2 pasan el umbral; 1 se pide a su responsable
    r = m.resumen(d, base)
    comprobar(cerca(r["desviaciones"]["desviacion_flexible"], 30), "A2 desviación frente al flexible = 30")
    comprobar(r["desviaciones"]["combinaciones"] == 3, "A2 combinaciones = 3")
    comprobar(r["desviaciones"]["pasan"] == 2, "A2 pasan el umbral = 2")
    comprobar(r["desviaciones"]["a_responsable"] == 1, "A2 se piden a su responsable = 1")
    r = m.resumen(d, base | {"partida": "Ecotasa"})
    comprobar(r["desviaciones"]["pasan"] == 1 and r["desviaciones"]["a_responsable"] == 0,
              "A2 el filtro de partida llega a las desviaciones")
    # Producción: 1500 MWh, 1500 presupuestados, factor 1500 / (1000 × 1416), coste 300 / 1500
    r = m.resumen(d, base)
    comprobar(cerca(r["produccion"]["mwh"], 1500), "A2 MWh producidos = 1500")
    comprobar(cerca(r["produccion"]["mwh_presupuestados"], 1500), "A2 MWh presupuestados = 1500")
    comprobar(cerca(r["produccion"]["factor"], 1500 / 1416000, 1e-12), "A2 factor de carga")
    comprobar(cerca(r["produccion"]["coste_mwh"], 0.2, 1e-9), "A2 coste por MWh = 300 / 1500")
    # Recarga de 2025: coste 100, presupuesto 80, desviación 20; días de parada de 2025: 10
    comprobar(cerca(r["recarga"]["coste"], 100), "A2 coste de la recarga = 100")
    comprobar(cerca(r["recarga"]["presupuesto"], 80), "A2 presupuesto de la recarga = 80")
    comprobar(cerca(r["recarga"]["desviacion"], 20), "A2 desviación de la recarga = 20")
    comprobar(r["recarga"]["dias"] == 10, "A2 días de parada = 10")
    # La recarga de 2024 no tiene presupuesto: presupuesto y desviación vacíos
    r = m.resumen(d, base | {"anio": 2024, "proyecto": "Recarga de 2024"})
    comprobar(r["recarga"]["presupuesto"] is None and r["recarga"]["desviacion"] is None,
              "A2 la recarga sin presupuesto no tiene desviación")
    # El mes filtra todas las pestañas que tienen tiempo
    r = m.resumen(d, base | {"mes": 1})
    comprobar(cerca(r["gasto"]["real"], 150) and cerca(r["produccion"]["mwh"], 1000), "A2 el filtro de mes")


# =====================================================================================================================
# A3 · datos del caso contra indicadores.json (segunda vía)
# =====================================================================================================================

def cifra(ind, pregunta, nombre):
    """Una cifra de indicadores.json por su pregunta y su nombre."""
    p = next(x for x in ind["preguntas"] if x["id"] == pregunta)
    return next(c["valor"] for c in p["cifras"] if c["nombre"] == nombre)


def probar_caso(m):
    ind = json.loads(RUTA_IND.read_text(encoding="utf-8"))
    d = m.preparar_datos()
    r = m.resumen(d, m.filtros_de_partida(d))
    comprobar(cerca(r["gasto"]["real"], cifra(ind, "P3", "real")), "A3 gasto real de 2025 = P3 real")
    comprobar(cerca(r["gasto"]["presupuesto"], cifra(ind, "P3", "presupuesto")), "A3 presupuesto = P3 presupuesto")
    comprobar(r["desviaciones"]["combinaciones"] == cifra(ind, "P3", "combinaciones"), "A3 combinaciones = P3")
    comprobar(r["desviaciones"]["pasan"] == cifra(ind, "P3", "pasan_umbral"), "A3 pasan el umbral = P3")
    comprobar(r["desviaciones"]["a_responsable"] == cifra(ind, "P3", "al_centro"), "A3 al centro = P3")
    comprobar(cerca(r["produccion"]["coste_mwh"], cifra(ind, "P5", "coste_mwh_2025"), 0.005),
              "A3 coste por MWh de 2025 = P5")
    comprobar(cerca(r["recarga"]["coste"], cifra(ind, "P4", "coste_real_proyecto")), "A3 coste de la recarga = P4")
    comprobar(cerca(r["recarga"]["presupuesto"], cifra(ind, "P4", "presupuesto_proyecto")), "A3 presupuesto recarga = P4")
    comprobar(cerca(r["recarga"]["desviacion"], cifra(ind, "P4", "desviacion_recarga")), "A3 desviación recarga = P4")
    comprobar(r["recarga"]["dias"] == cifra(ind, "P4", "dias_reales"), "A3 días de parada = P4 días reales")
    r24 = m.resumen(d, m.filtros_de_partida(d) | {"anio": 2024})
    comprobar(cerca(r24["produccion"]["coste_mwh"], cifra(ind, "P5", "coste_mwh_2024"), 0.005),
              "A3 coste por MWh de 2024 = P5")


# =====================================================================================================================
# A4 · la parada por entradas viejas
# =====================================================================================================================

def probar_orden(m):
    with tempfile.TemporaryDirectory() as t:
        nuevo, viejo = Path(t) / "script.py", Path(t) / "salida.json"
        viejo.write_text("{}", encoding="utf-8")
        nuevo.write_text("# creador", encoding="utf-8")
        hace_un_rato = time.time() - 3600
        os.utime(viejo, (hace_un_rato, hace_un_rato))
        try:
            m.comprobar_orden([(viejo, nuevo)])
            comprobar(False, "A4 comprobar_orden no paró con una entrada más vieja que su script")
        except m.Parada:
            pass
        os.utime(viejo, None)
        try:
            m.comprobar_orden([(viejo, nuevo)])
        except m.Parada:
            comprobar(False, "A4 comprobar_orden paró con una entrada al día")


# =====================================================================================================================
# A5 · el HTML escrito
# =====================================================================================================================

def pestanas_del_html(texto):
    """Cada pestaña del HTML: su identificador y su bloque."""
    return dict(re.findall(r'<section class="pestana" id="p-([a-z]+)"(.*?)</section>', texto, re.S))


def probar_html(m):
    comprobar(HTML.exists(), "A5 existe informes/cuadro_de_mando.html")
    if not HTML.exists():
        return
    texto = HTML.read_text(encoding="utf-8")
    comprobar("http://" not in texto and "https://" not in texto, "A5 el HTML no carga nada de internet")
    bloques = pestanas_del_html(texto)
    comprobar(list(bloques) == ["gasto", "desviaciones", "produccion", "recarga"], "A5 las cuatro pestañas en su orden")
    for nombre, b in bloques.items():
        n = len(re.findall(r'class="cifra"', b))
        comprobar(3 <= n <= 4, f"A5 {nombre}: de 3 a 4 cifras arriba ({n})")
        g = len(re.findall(r'class="grafico"', b))
        comprobar(g <= 2, f"A5 {nombre}: como mucho dos gráficos ({g})")
        # Las etiquetas de las cifras de arriba no cuentan (patrón 06, §7)
        sin_cifras = re.sub(r'<div class="cifras">.*?<!--fin-cifras-->', " ", b, flags=re.S)
        palabras = re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+", re.sub(r"<[^>]+>", " ", sin_cifras))
        comprobar(len(palabras) <= 60, f"A5 {nombre}: unas 60 palabras como mucho ({len(palabras)})")


# =====================================================================================================================
# A6 · el navegador contra Python
# =====================================================================================================================

def dom(estado, perfil):
    """El DOM ya dibujado por el navegador sin ventana, con el estado en la dirección."""
    url = HTML.as_uri() + "#" + "&".join(f"{k}={quote(str(v))}" for k, v in estado.items())
    salida = subprocess.run([str(EDGE), "--headless=new", "--disable-gpu", "--no-first-run",
                             f"--user-data-dir={perfil}", "--virtual-time-budget=4000", "--dump-dom", url],
                            capture_output=True, timeout=120, encoding="utf-8", errors="replace")
    return salida.stdout


def valor(documento, ident):
    """La cifra exacta que dejó el JavaScript en data-valor, o None si está vacía o no está."""
    m = re.search(rf'id="{re.escape(ident)}"[^>]*data-valor="([^"]*)"', documento)
    if not m or m.group(1) in ("", "null"):
        return None
    return float(m.group(1))


def probar_navegador(m):
    if not EDGE.exists():
        comprobar(False, f"A6 no está el navegador en {EDGE}")
        return
    if not HTML.exists():
        return
    d = m.preparar_datos()
    estados = [
        {},
        {"pestana": "gasto", "anio": 2025, "centro": "Mantenimiento"},
        {"pestana": "gasto", "anio": 2025, "mes": 10, "partida": "Mantenimiento en parada"},
        {"pestana": "desviaciones", "anio": 2025, "partida": "Mantenimiento ordinario"},
        {"pestana": "produccion", "anio": 2024},
        {"pestana": "recarga", "anio": 2024, "proyecto": "Recarga de 2024"},
        {"pestana": "recarga", "anio": 2025, "mes": 10},
    ]
    perfil = Path(tempfile.mkdtemp(prefix="edge_c71_"))
    try:
        for estado in estados:
            filtros = m.filtros_de_partida(d) | {k: v for k, v in estado.items() if k != "pestana"}
            esperado = m.resumen(d, filtros)
            doc = dom(estado, perfil)
            comprobar('id="listo"' in doc, f"A6 el JavaScript terminó de dibujar con {estado}")
            for pestana, cifras in esperado.items():
                for nombre, v in cifras.items():
                    if isinstance(v, (int, float)) or v is None:
                        visto = valor(doc, f"c-{pestana}-{nombre}")
                        comprobar(cerca(visto, v, 1e-6 if isinstance(v, float) and abs(v) < 10 else CENTIMO),
                                  f"A6 {estado} · {pestana}.{nombre}: navegador {visto}, Python {v}")
    finally:
        shutil.rmtree(perfil, ignore_errors=True)


# =====================================================================================================================
# A8 · los tres retoques del 04/12/2026
# =====================================================================================================================

def ayuda_del_filtro(documento, etiqueta):
    """El texto al pasar el ratón por la etiqueta de un filtro, o None si no lleva."""
    m = re.search(rf'<label([^>]*)>{re.escape(etiqueta)}<select', documento)
    if not m:
        return "sin etiqueta"
    t = re.search(r'data-tip="([^"]*)"', m.group(1))
    return t.group(1) if t else None


def probar_retoques():
    if not HTML.exists() or not EDGE.exists():
        comprobar(False, "A8 falta el HTML o el navegador")
        return
    texto = HTML.read_text(encoding="utf-8")
    tip = re.search(r"#tip\{([^}]*)\}", texto)
    comprobar(tip is not None and "box-shadow" in tip.group(1), "A8 la etiqueta emergente lleva sombra")
    comprobar("mill." not in texto, "A8 ningún «mill.» en el HTML")
    deshabilitado = re.search(r"\.filtros select:disabled\{([^}]*)\}", texto)
    comprobar(deshabilitado is not None and "pointer-events:none" in deshabilitado.group(1),
              "A8 un filtro en gris deja pasar el ratón a su etiqueta")
    perfil = Path(tempfile.mkdtemp(prefix="nav_c71_"))
    try:
        gasto = dom({"pestana": "gasto"}, perfil)
        comprobar(ayuda_del_filtro(gasto, "Proyecto") == "Este filtro solo se usa en La recarga.",
                  f"A8 en El gasto, el filtro Proyecto dice dónde se usa: {ayuda_del_filtro(gasto, 'Proyecto')!r}")
        comprobar(ayuda_del_filtro(gasto, "Año") is None, "A8 un filtro activo no lleva ayuda")
        # El eje en euros se mira en el gráfico de la recarga: el primero del gasto es el puente desde la versión 1.1
        recarga_eje = dom({"pestana": "recarga"}, perfil)
        eje = re.search(r'id="g-recarga-1".*?</svg>', recarga_eje, re.S)
        comprobar(eje is not None and " M€<" in eje.group(0), "A8 el eje de los euros escribe los millones como «M€»")
        # A9 · Versión 1.1: el puente dibujado con sus cuatro pasos y la recarga partida
        puente = re.search(r'id="g-gasto-1".*?</svg>', gasto, re.S)
        comprobar(puente is not None and len(re.findall(r"<rect[^>]*data-tip=", puente.group(0))) == 4
                  and "Producir distinto de lo previsto" in puente.group(0), "A9 el gasto dibuja el puente con sus cuatro pasos")
        comprobar("Días previstos" in recarga_eje and "Días de más (€)" in recarga_eje,
                  "A9 la recarga da los días presupuestados y reales y el reparto de su desviación")
        produccion = dom({"pestana": "produccion"}, perfil)
        eje = re.search(r'id="g-produccion-1".*?</svg>', produccion, re.S)
        comprobar(eje is not None and "M€" not in eje.group(0), "A8 el eje de los MWh no lleva «M€»")
        recarga = dom({"pestana": "recarga"}, perfil)
        comprobar(ayuda_del_filtro(recarga, "Proyecto") is None, "A8 en La recarga, el filtro Proyecto no lleva ayuda")
        comprobar(ayuda_del_filtro(recarga, "Partida") == "Este filtro solo se usa en El gasto, Las desviaciones y "
                  "Producción y coste por MWh.",
                  f"A8 en La recarga, el filtro Partida dice dónde se usa: {ayuda_del_filtro(recarga, 'Partida')!r}")
    finally:
        shutil.rmtree(perfil, ignore_errors=True)


def probar_fase4(m):
    """A9 · Versión 1.1: colores, puente, etiqueta y nota de la recarga."""
    d = datos_pequenos()
    for r, pres, grupo in zip(d["desv"], (45.0, 90.0, 30.0), ("fijo", "fijo", "variable")):
        r += [pres, grupo]
    base = {"anio": 2025, "mes": "Todos", "centro": "Todos", "partida": "Todos", "proyecto": "Recarga de 2025"}
    pu = dict(m.puente(d, base))
    # Producir distinto: 40 − 45 + 100 − 90 + 30 − 30 = 5; frente al flexible, los fijos 10 + 20 y la variable 0
    comprobar(cerca(pu["Producir distinto de lo previsto"], 5) and cerca(pu["Gastos fijos"], 30)
              and cerca(pu["Precio de las partidas que siguen a los MWh"], 0), f"A9 el puente con datos pequeños: {pu}")
    comprobar(cerca(sum(pu.values()), 200 - 165), "A9 los cuatro pasos suman el real menos el presupuesto")
    if not HTML.exists():
        return
    texto = HTML.read_text(encoding="utf-8")
    comprobar("AZUL='#2a78d6'" in texto and "[[a[i],AZUL,nA,0]" in texto and "Gris oscuro" not in texto,
              "A9 la serie en azul y el presupuesto en gris, como en las reglas de salida")
    comprobar(".num.bien{color:#1baf7a}" in texto, "A9 una cifra favorable va en verde")
    b = pestanas_del_html(texto)
    comprobar("sin producir distinto" in b["desviaciones"], "A9 la desviación frente al flexible dice qué no lleva")
    # El rótulo largo salía cortado en la tarjeta (04/12): el corto, como en Power BI, y la nota lo explica entero
    comprobar("Desviación sin producir distinto (€)" in b["desviaciones"]
              and "Desviación frente al flexible (€; sin el efecto" not in b["desviaciones"],
              "A9 el rótulo de la tarjeta del flexible es el corto de Power BI")
    comprobar("no repartido por meses" in b["recarga"] and "no tiene presupuesto" not in b["recarga"],
              "A9 la nota de la recarga dice que la anterior sí tiene presupuesto, sin repartir por meses")
    comprobar("Del presupuesto al real" in b["gasto"], "A9 el gasto lleva el puente del presupuesto al real")


# =====================================================================================================================
# A7 · ninguna comprobación escrita con su resultado
# =====================================================================================================================

def probar_sin_resultados_escritos():
    codigo = SCRIPT.read_text(encoding="utf-8")
    comprobar(not re.search(r'"(coincide|cuadra|ok|pasa)\w*"\s*:\s*(True|"sí")', codigo),
              "A7 una comprobación lleva su resultado escrito en el código")


if __name__ == "__main__":
    if not SCRIPT.exists():
        print("FALLA: A1 no existe scripts/11_cuadro_de_mando_html.py")
        sys.exit(1)
    modulo = cargar()
    probar_pequenos(modulo)
    probar_caso(modulo)
    probar_orden(modulo)
    probar_html(modulo)
    probar_navegador(modulo)
    probar_retoques()
    probar_fase4(modulo)
    probar_sin_resultados_escritos()
    if FALLOS:
        print(f"\n{len(FALLOS)} casos fallan")
        sys.exit(1)
    print("Todo pasa")
    sys.exit(0)
