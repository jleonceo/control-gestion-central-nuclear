"""Pruebas de scripts/08_informe_ejecutivo.py.

Parte A, siempre, con datos pequeños escritos aquí, sin leer informes/ ni data/:
- el contador de palabras para si un apartado pasa de su tope (patrón 07, §1) y no para si cabe;
- la guardia de jerga para con una palabra del método o con «, y», y deja pasar un texto limpio;
- exigir() para cuando una frase dice algo que la cifra no sostiene;
- buscar una cifra que no está en el JSON para el script;
- el HTML lleva el anexo en página nueva, la hoja A4 y ninguna lista sin marca;
- la comprobación del PDF da rojo con cuatro páginas y con el anexo en la página 2, y verde con tres y el anexo en la 3;
- la guardia del texto aprobado para si una cifra del texto no sale en el informe, y pasa si sale;
- el script no lleva ninguna comprobación con un sí escrito a mano.
Parte B, con --datos: el informe montado. Cada cifra del texto aprobado (docs/metodo/informe_ejecutivo_texto.md)
sale en el HTML, y las que más pesan se rehacen aquí por otro camino: las tablas de detalle de indicadores.json en lugar
de sus cifras resumidas, el extracto de SAP de data/processed/ y el JSON del presupuesto de 2026.

Uso:
    python -W error tests/probar_08_informe_ejecutivo.py           # parte A
    python -W error tests/probar_08_informe_ejecutivo.py --datos   # parte A y parte B
Sale con 0 si todo pasa y con 1 si algo falla.
"""

import importlib.util
import json
import re
import sys
from pathlib import Path

CASO = Path(__file__).resolve().parents[1]
SCRIPT = CASO / "scripts" / "08_informe_ejecutivo.py"
CON_DATOS = "--datos" in sys.argv[1:]
FALLOS = []


def comprobar(condicion, caso):
    """Apunta un caso que falla y lo imprime."""
    if not condicion:
        FALLOS.append(caso)
        print("FALLA:", caso)


def cargar():
    """Carga el script como módulo, sin ejecutar su bloque principal."""
    spec = importlib.util.spec_from_file_location("informe_ejecutivo_bajo_prueba", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def para(m, f, *a):
    """True si la función para el script (lanza m.Parada)."""
    try:
        f(*a)
    except m.Parada:
        return True
    return False


def eur(x):
    """Euros sin decimales con punto de miles, como los escribe el informe."""
    return f"{round(x):,}".replace(",", ".") + " €"


# =====================================================================================================================
# Parte A · las guardias, con datos escritos aquí
# =====================================================================================================================

def parte_a(m):
    """Las guardias del script, cada una con su caso en rojo y su control."""
    comprobar(para(m, m.contar_y_topar, {"resumen": "<p>uno dos tres</p>"}, {"resumen": 2}),
              "A1 un apartado que pasa de su tope para el script")
    comprobar(not para(m, m.contar_y_topar, {"resumen": "<p>uno <b>dos</b> tres</p>"}, {"resumen": 3}),
              "A1 un apartado que cabe no para; las etiquetas no cuentan como palabras")
    comprobar(para(m, m.sin_jerga, "Cada suceso se cuenta"), "A2 una palabra del método para el script")
    comprobar(para(m, m.sin_jerga, "Se pide esto, y se aprueba"), "A2 una «, y» para el script")
    comprobar(not para(m, m.sin_jerga, "La recarga costó más de lo previsto (desfavorable)."), "A2 un texto limpio no para")
    comprobar(para(m, m.exigir, 1 > 2, "uno mayor que dos"), "A3 exigir para con una condición falsa")
    comprobar(not para(m, m.exigir, 2 > 1, "dos mayor que uno"), "A3 exigir deja pasar una condición cierta")
    P = {"P4": {"cifras": [{"nombre": "x", "valor": 1.0}]}}
    comprobar(para(m, m.cifra, P, "P4", "y"), "A4 una cifra que no está en el JSON para el script")
    comprobar(m.cifra(P, "P4", "x") == 1.0, "A4 una cifra que está se lee del JSON")
    html = m.montar_html({"titulo": "<h1>T</h1>", "anexo": "<h2>Anexo: trabajo realizado</h2><ul><li>a</li></ul>"})
    comprobar("size: A4" in html and "break-before: page" in html and "list-style: none" not in html,
              "A5 el HTML es A4, el anexo va en página nueva y las listas llevan marca")
    comprobar(para(m, m.comprobar_paginas, ["a", "b", "c", "Anexo: trabajo realizado"]), "A6 cuatro páginas paran el script")
    comprobar(para(m, m.comprobar_paginas, ["a", "Anexo: trabajo realizado", "c"]), "A6 el anexo en la página 2 para el script")
    comprobar(not para(m, m.comprobar_paginas, ["a", "b", "Anexo: trabajo realizado"]),
              "A6 tres páginas con el anexo en la tercera pasan")
    # El texto aprobado: una cifra suya que el informe no lleva para el script
    comprobar(para(m, m.cifras_del_texto_en_informe, "costó **4.480.000 €** en 42 días", "<p>costó 4.480.001 € en 42 días</p>"),
              "A7 una cifra del texto aprobado que no sale en el informe para el script")
    comprobar(not para(m, m.cifras_del_texto_en_informe, "costó **4.480.000 €** en 42 días",
                       "<p>costó <b>4.480.000 €</b> en 42 días</p>"),
              "A7 las cifras del texto aprobado que salen en el informe pasan")
    # A9 · Una viñeta partida entre páginas junta dos palabras al copiar el PDF («Sin lasdesviaciones»)
    html9 = "<ul><li>Sin las <b>desviaciones</b> pequeñas.</li><li>Otra viñeta.</li></ul>"
    comprobar(m.vinetas_partidas(["Sin las\ndesviaciones pequeñas.", "Otra viñeta."], html9) == [],
              "A9 cada viñeta entera en una página pasa, aunque cambie de línea")
    comprobar(m.vinetas_partidas(["Sin las", "desviaciones pequeñas. Otra viñeta."], html9) != [],
              "A9 una viñeta partida entre dos páginas para el script")
    comprobar("break-inside: avoid" in m.montar_html({"titulo": "", "anexo": ""}), "A9 el estilo no deja partir las viñetas")
    codigo = SCRIPT.read_text(encoding="utf-8")
    comprobar(m.buscar_si_escritos('x = {"paginas_ok": True}') != [], "A8 el buscador de síes escritos encuentra uno")
    comprobar(m.buscar_si_escritos(codigo) == [], f"A8 el script no lleva síes escritos: {m.buscar_si_escritos(codigo)}")


# =====================================================================================================================
# Parte B · el informe montado, con sus cifras rehechas por otro camino
# =====================================================================================================================

def parte_b():
    """Las cifras del HTML, rehechas desde las tablas de detalle, el extracto de SAP y el JSON del presupuesto."""
    import pandas as pd
    j = json.loads((CASO / "informes" / "indicadores.json").read_text(encoding="utf-8"))
    P = {q["id"]: q for q in j["preguntas"]}
    pres = json.loads((CASO / "informes" / "presupuesto_2026.json").read_text(encoding="utf-8"))
    html = (CASO / "informes" / "informe_ejecutivo.html").read_text(encoding="utf-8").replace(" ", " ")
    sal = json.loads((CASO / "informes" / "informe_ejecutivo.json").read_text(encoding="utf-8"))
    comprobar(sal.get("fecha_datos") == j["fecha_datos"], "B0 la misma fecha_datos que indicadores.json")

    # B1 · La recarga: coste real menos presupuesto del proyecto, y los días de más por su coste presupuestado
    r = {c["nombre"]: c["valor"] for c in P["P4"]["cifras"]}
    comprobar(eur(r["coste_real_proyecto"] - r["presupuesto_proyecto"]) in html, "B1 la desviación de la recarga sale en el HTML")
    dias = r["dias_reales"] - r["dias_presupuestados"]
    comprobar(eur(dias * r["coste_dia_presupuestado"]) in html and dias == 7 and "siete días de más" in html,
              f"B1 los {dias} días de más por su coste presupuestado salen en el HTML")

    # B2 · El mantenimiento ordinario de 2025, desde el extracto de SAP (otra fuente) y su presupuesto en la tabla de filas
    e = pd.read_parquet(CASO / "data" / "processed" / "hechos_extracto.parquet")
    real_sap = float(e[(e["clase_coste"] == "CL08") & (e["ejercicio"] == 2025)]["importe"].sum())
    filas = pd.DataFrame(P["P3"]["detalle"]["filas"])
    mo = filas[filas["clase_coste"] == "CL08"]
    comprobar(eur(real_sap) in html and eur(real_sap - mo["presupuesto"].sum()) in html,
              f"B2 el mantenimiento ordinario de 2025 desde SAP, {eur(real_sap)}, y su exceso salen en el HTML")
    comprobar(len(mo) == 12 and bool((mo["desviacion"] > 0).all()), "B2 los doce meses de 2025 por encima de su presupuesto")
    comprobar(f"Doce de las {int(filas['pasa_umbral'].sum())} desviaciones" in html
              and int(mo["pasa_umbral"].sum()) == 12, "B2 doce de las que pasan el umbral son de mantenimiento")

    # B3 · El recuento del umbral, desde la tabla de filas
    comprobar(f"{int(filas['pasa_umbral'].sum())} de {len(filas)}" in html, "B3 el recuento del umbral sale en el anexo")

    # B4 · El presupuesto de 2026, desde el JSON del Excel y no desde indicadores.json
    tot = pres["cuadre"]["totales"]
    comprobar(eur(tot["base"]["libro"]) in html and eur(tot["prorroga"]["libro"]) in html,
              "B4 los totales del presupuesto de 2026 salen en el HTML, leídos del libro de Excel")
    comprobar(f"{pres['cuadre']['celdas_comparadas']:,}".replace(",", ".") + " celdas" in html,
              "B4 las celdas cuadradas del Excel salen en el anexo")

    # B5 · Las 70 cifras cuadradas en Power BI son todas las cifras de indicadores.json
    n = sum(len(q["cifras"]) for q in j["preguntas"])
    comprobar(f"{n} cifras cuadradas" in html, f"B5 el anexo dice {n} cifras cuadradas")

    # B6 · Cada cifra del texto aprobado sale en el HTML
    texto = (CASO / "docs" / "metodo" / "informe_ejecutivo_texto.md").read_text(encoding="utf-8").split("---", 2)[2]
    faltan = [c for c in re.findall(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+,\d+", texto) if c not in html]
    comprobar(not faltan, f"B6 las cifras del texto aprobado salen en el HTML; faltan: {faltan}")

    # B7 · Fuera de las tablas no quedan F ni D sueltas
    plano = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<style.*?</style>", " ", html, flags=re.S)))
    comprobar(not re.findall(r"\((?:F|D)\)", plano), "B7 sin F ni D sueltas")
    # B10 · Las correcciones de los dos lectores: ninguna vuelve atrás sin que salte
    v = {c["nombre"]: c["valor"] for c in P["VALOR"]["cifras"]}
    comprobar(eur(v["volumen"]) in html and f"{v['pct_gestion_rango']:.1f} %".replace(".", ",") in html,
              "B10 la cifra de gestión va con el volumen al lado y con su rango (R5)")
    comprobar("producir menos o de tarifas que fija la norma" not in html, "B10 sin la frase falsa del resto")
    comprobar("Cada mes pasa seis comprobaciones" not in html and "tres se pasan todos los meses" in html,
              "B10 las comprobaciones, tres en todos los meses y tres donde se aplican")
    comprobar("combinaciones de elemento y mes" in html and "de activaciones" in html,
              "B10 el anexo dice de qué son los 168 y separa el gasto de las activaciones en el extracto")
    comprobar("doce de mantenimiento y una del impuesto del 7 %" in html, "B10 el anexo explica las 13 que van a su centro")
    comprobar("5 % del presupuesto flexible" in html and "Dentro de lo segundo está la tarifa de Enresa" in html,
              "B10 el umbral dice sobre qué se mide y Enresa va dentro de gastar más, no como otra subida")
    comprobar(" del caso" not in plano and "plantilla del presupuesto es la hoja de Excel" in html
              and "El escenario base supone" in html, "B10 sin «del caso»; la plantilla y el escenario base, definidos")
    situ = j["fecha_datos"][8:10] + "/" + j["fecha_datos"][5:7] + "/" + j["fecha_datos"][:4]
    comprobar(f"situación a {situ}" in html and "emitido el" not in html,
              "B11 la fecha del informe es la de referencia de las reglas, no la de emisión")
    comprobar("cierre de diciembre de 2025" in html, "B12 el subtítulo lleva la fecha de cierre (patrón 07, §3)")
    comprobar("toda la diferencia con el base es amortización" in html, "B12 el anexo dice que la prórroga solo mueve la amortización")
    comprobar(sal["paginas"] <= 3 and sal["pagina_del_anexo"] == 3, f"B8 páginas: {sal['paginas']}, anexo en {sal['pagina_del_anexo']}")
    comprobar(all(v <= sal["topes"][k] for k, v in sal["palabras"].items()), f"B9 palabras dentro de sus topes: {sal['palabras']}")
    # B17 · La versión 3 del texto (versión 1.1)
    pct = v["pct_gestion"]
    comprobar(f"{pct:.1f} %".replace(".", ",") in html and "de cada 100 €" not in html,
              "B17 la cifra que mide valor se escribe como porcentaje")
    comprobar("cuentan una sola vez" in html, "B17 los días de más de la recarga cuentan en neto")
    # El puente del presupuesto al real, rehecho aquí desde las filas: el volumen y lo que queda por grupo
    puente = {"volumen": float((filas["flexible"] - filas["presupuesto"]).sum())}
    for grupo, sub in filas.groupby("grupo"):
        puente[grupo] = float((sub["real"] - sub["flexible"]).sum())
    comprobar(abs(sum(puente.values()) - float((filas["real"] - filas["presupuesto"]).sum())) < 0.01,
              "B17 el puente suma la desviación neta")
    comprobar("Del presupuesto al real" in html and all(eur(abs(x)) in html for x in puente.values()),
              f"B17 el puente del presupuesto al real sale con sus cuatro importes: {puente}")
    recos = html[html.find("<h3>Recomendaciones</h3>"):]
    comprobar(0 <= recos.find("Pedir a mantenimiento") < recos.find("Aprobar el presupuesto"),
              "B17 primero se pide el plan a mantenimiento y después se aprueba el presupuesto")
    comprobar("Las cuatro las decide la dirección económico-financiera" in recos and recos.count("Lo ejecuta") == 4
              and "plazo pendiente" not in recos,
              "B17 cada recomendación dice quién decide y quién ejecuta")
    comprobar("mismo coste cada día de parada" in html and "se reproduce" in html,
              "B17 los límites nuevos: el coste por día igual y las dos vías")
    comprobar("Datos personales" not in html, "B17 sin la línea de datos personales")

    # B13 · Ningún título lleva una coma que lo parta en dos: lo bloquea la puerta de salida de texto
    titulos = [re.sub(r"<[^>]+>", "", t).strip() for t in re.findall(r"<h[1-4][^>]*>(.*?)</h[1-4]>", html, re.S)]
    partidos = [t for t in titulos if ", " in t]
    comprobar(titulos and not partidos, f"B13 ningún título partido por una coma: {partidos}")


if __name__ == "__main__":
    if not SCRIPT.exists():
        print("FALLA: no existe", SCRIPT)
        sys.exit(1)
    mod = cargar()
    parte_a(mod)
    if CON_DATOS:
        parte_b()
    print(f"{len(FALLOS)} casos fallan" if FALLOS else "todas las pruebas pasan")
    sys.exit(1 if FALLOS else 0)
