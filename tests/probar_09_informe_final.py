"""Pruebas de scripts/09_informe_final.py.

Parte A, siempre, con datos pequeños escritos aquí, sin leer informes/ ni data/:
- exigir() para con una condición falsa y deja pasar una cierta;
- una cifra que no está en el JSON para el script;
- la guardia de jerga para con una forma vetada fuera del anexo y la deja pasar dentro del anexo;
- la guardia de títulos para con un código de centro o de clase suelto en un título;
- el CSV de los gráficos sale con punto y coma, coma decimal y marca de UTF-8;
- el script no lleva ninguna comprobación con un sí escrito a mano.
Parte B, con --datos: las cifras del texto aprobado (docs/metodo/informe_final_texto.md) salen en el
HTML, rehechas aquí desde las filas de informes/indicadores.json por otro camino; 11 páginas sin el anexo; cuatro
decisiones, las mismas acciones del informe ejecutivo; ninguna nota para la persona responsable en el HTML.

Uso:
    python -W error tests/probar_09_informe_final.py           # parte A
    python -W error tests/probar_09_informe_final.py --datos   # parte A y parte B
Sale con 0 si todo pasa y con 1 si algo falla.
"""

import html as html_mod
import importlib.util
import json
import re
import sys
import tempfile
from pathlib import Path

CASO = Path(__file__).resolve().parents[1]
SCRIPT = CASO / "scripts" / "09_informe_final.py"
CON_DATOS = "--datos" in sys.argv[1:]
FALLOS = []


def comprobar(condicion, caso):
    """Apunta un caso que falla y lo imprime."""
    if not condicion:
        FALLOS.append(caso)
        print("FALLA:", caso)


def cargar():
    """Carga el script como módulo, sin ejecutar su bloque principal."""
    spec = importlib.util.spec_from_file_location("informe_final_bajo_prueba", SCRIPT)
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


def es(x):
    """Euros sin decimales con punto de miles, como los escribe el informe; el menos, como signo tipográfico."""
    return f"{round(x):,}".replace(",", ".").replace("-", "−") + " €"


def parte_a(m):
    """Las guardias del script, cada una con su caso en rojo y su control."""
    comprobar(para(m, m.exigir, 1 > 2, "uno mayor que dos"), "A1 exigir para con una condición falsa")
    comprobar(not para(m, m.exigir, 2 > 1, "dos mayor que uno"), "A1 exigir deja pasar una condición cierta")
    P = {"P9": {"cifras": [{"nombre": "x", "valor": 1.0}]}}
    comprobar(para(m, m.cifra, P, "P9", "y"), "A2 una cifra que no está en el JSON para el script")
    comprobar(m.cifra(P, "P9", "x") == 1.0, "A2 una cifra que está se lee del JSON")
    fuera = '<section id="p2"><p>Se pide esto, y se aprueba</p></section><section id="p13"><p>a, y b</p></section>'
    comprobar(para(m, m.sin_jerga, fuera, {"p13"}), "A3 una «, y» fuera del anexo para el script")
    dentro = '<section id="p2"><p>Texto limpio.</p></section><section id="p13"><p>a, y b</p></section>'
    comprobar(not para(m, m.sin_jerga, dentro, {"p13"}), "A3 el anexo queda fuera de la guardia")
    comprobar(para(m, m.sin_jerga, '<section id="p3"><p>El centro MANT se pasa.</p></section>', set()),
              "A3 un código de centro fuera del anexo para el script")
    comprobar(para(m, m.titulos_claros, ["MANT se pasa los doce meses"]), "A4 un código de centro en un título para")
    comprobar(para(m, m.titulos_claros, ["La CL07 sube en 2025"]), "A4 un código de clase en un título para")
    comprobar(not para(m, m.titulos_claros, ["El mantenimiento ordinario se pasó de su presupuesto los doce meses de 2025"]),
              "A4 un título claro pasa")
    with tempfile.TemporaryDirectory() as d:
        ruta = Path(d) / "g.csv"
        m.escribir_csv(ruta, [{"pagina": 2, "grafico": "g", "grupo": "a", "medida": "m", "cifra": 1.5, "unidad": "€"}])
        crudo = ruta.read_bytes()
        comprobar(crudo.startswith(b"\xef\xbb\xbf") and b";1,5;" in crudo, "A5 CSV con marca UTF-8, punto y coma y coma")
    texto = "cabecera 9.999\n# Título\nSon 1.234 € y 5,6 %.\n## Notas para la persona responsable\n7.777 no va"
    comprobar(para(m, m.cifras_del_texto_en_informe, texto, "<p>Son 1.234 € y 5,7 %.</p>"),
              "A7 una cifra del texto aprobado que no sale en el HTML para el script")
    comprobar(not para(m, m.cifras_del_texto_en_informe, texto, "<p>Son 1.234&nbsp;€ y 5,6 %.</p>"),
              "A7 la cabecera y las notas quedan fuera; las cifras que salen pasan")
    codigo = SCRIPT.read_text(encoding="utf-8")
    comprobar(m.buscar_si_escritos('x = {"paginas_ok": True}') != [], "A6 el buscador de síes escritos encuentra uno")
    comprobar(m.buscar_si_escritos(codigo) == [], f"A6 el script no lleva síes escritos: {m.buscar_si_escritos(codigo)}")


def parte_b():
    """Las cifras del HTML, rehechas desde las filas de indicadores.json por otro camino."""
    j = json.loads((CASO / "informes" / "indicadores.json").read_text(encoding="utf-8"))
    P = {q["id"]: q for q in j["preguntas"]}
    crudo = (CASO / "informes" / "informe_final.html").read_text(encoding="utf-8")
    html = html_mod.unescape(re.sub(r"<[^>]+>", " ", crudo)).replace(" ", " ").replace(" ", " ")
    html = re.sub(r"\s+", " ", html)
    sal = json.loads((CASO / "informes" / "informe_final.json").read_text(encoding="utf-8"))
    comprobar(sal.get("fecha_datos") == j["fecha_datos"], "B0 la misma fecha_datos que indicadores.json")
    det4 = P["P4"]
    c4 = {x["nombre"]: x["valor"] for x in det4["cifras"]}
    # B1 · La recarga: días de más por el coste por día presupuestado y días reales por la diferencia de coste por día
    por_dias = (c4["dias_reales"] - c4["dias_presupuestados"]) * c4["coste_dia_presupuestado"]
    por_coste = c4["dias_reales"] * (c4["coste_dia_real"] - c4["coste_dia_presupuestado"])
    comprobar(es(por_dias + por_coste) in html and es(por_dias) in html and es(por_coste) in html,
              f"B1 la recarga, {es(por_dias + por_coste)}, partida en días y coste por día, sale en el HTML")
    # B2 · El mantenimiento ordinario: real menos flexible de sus doce meses, sumado desde las combinaciones
    pasan = P["P3"]["detalle"]["pasan"]
    mo = [f for f in pasan if f["nombre"] == "Mantenimiento ordinario"]
    real_mo = sum(f["real"] for f in mo)
    comprobar(len(mo) == 12 and es(real_mo) in html and es(real_mo - sum(f["flexible"] for f in mo)) in html,
              f"B2 el mantenimiento ordinario, {es(real_mo)} y su exceso, salen en el HTML")
    # B3 · Las combinaciones que pasan el umbral, contadas fila a fila
    al_centro = sum(1 for f in pasan if not f["con_la_recarga"])
    comprobar(f"{al_centro} de las {len(pasan)} desviaciones" in html,
              f"B3 «{al_centro} de las {len(pasan)} desviaciones» sale en el HTML")
    # B4 · La cifra que mide valor, rehecha con la suma de los tipos que dependen sobre el total; los días de más de la
    # recarga, en neto (R5): su coste menos el gasto que no se hizo al no producir
    t = P["VALOR"]["detalle"]["por_tipo"]
    neto = abs(t["recarga_eficiencia_con_signo"] + t["volumen_dias_de_mas_con_signo"])
    dep = neto + t["precio_depende"] + t["fijos_depende"] + t["recarga_coste_por_dia"]
    total = dep + t["volumen"] + t["precio_no_depende"] + t["fijos_no_depende"]
    pct = f"{100 * dep / total:.1f}".replace(".", ",") + " %"
    comprobar(f"El {pct} de la desviación de 2025" in html, f"B4 la cifra que mide valor, {pct}, sale en el HTML")
    comprobar(es(dep) in html and es(total) in html, "B4 lo que depende y el total sin signo salen en el HTML")
    # B5 · El presupuesto de 2026 de cada escenario, sumado desde sus filas por mes
    filas = j["presupuesto_2026"]["filas"]
    for esc in ("base", "prorroga", "prorroga_sin_ivpee"):
        caso = sum(f["importe"] for f in filas if f["escenario"] == esc)
        plantilla = sum(f["plantilla"] for f in filas if f["escenario"] == esc)
        comprobar(es(caso).replace(" €", "") in html and es(plantilla).replace(" €", "") in html,
                  f"B5 el escenario {esc}, {es(caso)} frente a {es(plantilla)}, sale en el HTML")
    # B6 · El coste del MWh, con el gasto y los MWh del año
    anio = P["P5"]["detalle"]["por_anio"]
    c24, c25 = (anio[a]["gasto"] / anio[a]["mwh"] for a in ("2024", "2025"))
    comprobar(f"{c25 - c24:.2f}".replace(".", ",") + " € más" in html, "B6 la subida del MWh sale en el HTML")
    # B7 · La subida del ajuste fiscal, sumada por revisión y año
    sub = sum(f["subida"] for f in P["P2"]["detalle"]["subida_por_revision_y_anio"])
    comprobar(f"{sub:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + " €" in html,
              "B7 la subida del ajuste fiscal sale en el HTML con sus céntimos")
    # B8 · Forma: once páginas sin el anexo, cuatro decisiones con las mismas acciones del ejecutivo
    comprobar(sal["paginas_sin_anexo"] == 11, f"B8 once páginas sin el anexo: {sal['paginas_sin_anexo']}")
    comprobar(sal["decisiones"] == 4 and "Cuatro decisiones" in html, "B8 cuatro decisiones")
    ejecutivo = (CASO / "informes" / "informe_ejecutivo.html").read_text(encoding="utf-8")
    for accion in ("Aprobar el presupuesto de 2026 con ese plan", "Pedir a mantenimiento el plan de su gasto ordinario",
                   "Presupuestar la próxima recarga con los días reales", "Adoptar el cierre mensual con los ficheros de SAP"):
        comprobar(accion in ejecutivo and accion in html, f"B8 «{accion}» está en los dos informes")
    comprobar((CASO / "informes" / "informe_final_graficos.csv").exists(), "B8 el CSV de los gráficos existe")
    # B9 · Las notas del texto aprobado no llegan al informe
    for frase in ("Notas para la persona", "no van en el informe", "Revisión externa"):
        comprobar(frase not in html, f"B9 el HTML no dice «{frase}»")
    # B10 · La página 4 dice quién explica el impuesto del 7 % y que no cuenta como gestión (revisión del 03/12)
    comprobar("Lo explica el director de administración, aunque no cuenta como gestión de la central" in html,
              "B10 la página 4 dice que el impuesto del 7 % lo explica administración y no cuenta como gestión")
    # B11 · Fuera de las tablas, favorable y desfavorable se escriben enteras
    sin_tablas = re.sub(r"<table.*?</table>|<svg.*?</svg>|<style.*?</style>|<script.*?</script>", " ", crudo, flags=re.S)
    texto_fd = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", sin_tablas))
    letras = re.findall(r"\((?:F|D)\)", texto_fd)
    comprobar(not letras, f"B11 sin F ni D sueltas fuera de las tablas: {letras[:5]}")
    # B12 · El CSV no lleva ningún cero con signo
    filas_csv = (CASO / "informes" / "informe_final_graficos.csv").read_text(encoding="utf-8-sig").splitlines()[1:]
    comprobar(filas_csv and not any(f.split(";")[4] == "-0" for f in filas_csv), "B12 el CSV tiene filas y ningún «-0»")
    # B13 · Lo que corrigieron los tres lectores del 03/12/2026
    for frase in ("se pasaron de su presupuesto en 2025 y piden cambiar el de 2026",
                  "Desviaciones sumadas sin signo, por partida, centro y mes",
                  "la mitad va a gasto y la otra mitad se activa",
                  "sobre todo porque duró una semana más",
                  "En esos siete días se dejaron de producir",
                  "A sus responsables se les piden",
                  "más en 2025 que en 2024",
                  "es el exceso de 2025",
                  "Si la empresa da otra previsión del precio de la energía de 2026, recalcular el impuesto del 7 %",
                  "Las seis preguntas y la cifra que mide valor",
                  "El umbral de explicación es de 145.833 € cada mes",
                  "Diferencia, €/MWh"):
        comprobar(frase in html, f"B13 el HTML dice «{frase}»")
    for frase in ("antes de aprobar el presupuesto", "La energía de los días de más", "Esos siete días no se produjeron",
                  "Al centro se le piden", "Las siete preguntas"):
        comprobar(frase not in html, f"B13 el HTML ya no dice «{frase}»")
    comprobar("Revisión" in [re.sub(r"<[^>]+>", "", c).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", crudo)],
              "B13 «Revisión» está entre los términos del anexo")
    comprobar(not any(f.split(";")[3] == "umbral de explicación" for f in filas_csv),
              "B13 la página 3 ya no dibuja el umbral como serie")
    # B14 · La página 4 no cabía (655 px en el navegador): su definición del flexible queda solo en el anexo
    comprobar("mes frente al presupuesto flexible. La central produjo" in html,
              "B14 la página 4 nombra el presupuesto flexible sin definirlo")
    comprobar("que ajusta el gasto que sigue a la producción a los MWh producidos" not in html,
              "B14 la definición del flexible ya no está en la página 4")
    # B15 · La página 4 dice lo mismo que R11 y que la página 5: el volumen de los días de más de la recarga sí se
    # imputa, a su proyecto (revisión final del 04/12/2026)
    comprobar("De esa parte solo se imputa la de esos días, al proyecto de la recarga." in html,
              "B15 la página 4 dice que el volumen de los días de más de la recarga va a su proyecto")
    # B16 · Ningún título lleva una coma que lo parta en dos: lo bloquea la puerta de salida de texto
    titulos = [html_mod.unescape(re.sub(r"<[^>]+>", "", t)).strip() for t in re.findall(r"<h[1-4][^>]*>(.*?)</h[1-4]>", crudo, re.S)]
    partidos = [t for t in titulos if ", " in t]
    comprobar(titulos and not partidos, f"B16 ningún título partido por una coma: {partidos}")
    # B17 · La versión 3 del texto (versión 1.1)
    comprobar("de cada 100" not in html, "B17 la cifra que mide valor ya no se escribe como euros de cada 100")
    comprobar("cuentan una sola vez" in html, "B17 los días de más de la recarga cuentan en neto")
    filas3 = P["P3"]["detalle"]["filas"]
    puente = {"volumen": sum(f["flexible"] - f["presupuesto"] for f in filas3)}
    for grupo in ("variable", "escalonado", "fijo"):
        puente[grupo] = sum(f["real"] - f["flexible"] for f in filas3 if f["grupo"] == grupo)
    comprobar(abs(sum(puente.values()) - sum(f["real"] - f["presupuesto"] for f in filas3)) < 0.01,
              "B17 el puente suma la desviación neta")
    comprobar("Del presupuesto al real" in html and all(es(x).replace(" €", "") in html for x in puente.values()),
              f"B17 el anexo E lleva el puente con sus cuatro importes: {puente}")
    # La tabla del puente va debajo de su rótulo, antes de F: a un lado quedaba detrás de F (lectura del 04/12)
    sitio_e, sitio_f = html.find("E · Del presupuesto al real"), html.find("F · Comprobaciones")
    comprobar(0 <= sitio_e < html.find("Producir menos de lo previsto: el gasto") < sitio_f,
              "B17 la tabla del puente va entre su rótulo E y el rótulo F")
    orden = ["Pedir a mantenimiento el plan de su gasto ordinario:", "Aprobar el presupuesto de 2026 con ese plan:",
             "Presupuestar la próxima recarga con los días reales, revisando", "Adoptar el cierre mensual con los ficheros de SAP, sin"]
    sitios = [html.find(x) for x in orden]
    comprobar(min(sitios) >= 0 and sitios == sorted(sitios), f"B17 las cuatro decisiones en su orden: {sitios}")
    cabeceras = [re.sub(r"<[^>]+>", "", c).strip() for c in re.findall(r"<th[^>]*>(.*?)</th>", crudo, re.S)]
    comprobar("Decide" in cabeceras and "Ejecuta" in cabeceras, "B17 la tabla de decisiones dice quién decide y quién ejecuta")
    comprobar("Cuatro decisiones para la dirección económico-financiera" in html and "equipo directivo aprueba" not in html,
              "B17 decide la dirección económico-financiera, que pidió el trabajo")
    c4b = {x["nombre"]: x["valor"] for x in P["P4"]["cifras"]}
    perdida = c4b["valor_energia_no_producida"] - t["volumen_dias_de_mas"] + c4b["eficiencia"]
    comprobar(f"unos {perdida / 1e6:.1f}".replace(".", ",") + " millones" in html,
              f"B17 la página 2 da lo que los días de más costaron a los socios, {perdida:,.2f}")
    comprobar("Ocho límites" in html and "una norma posterior puede cambiarlo" in html
              and "no traen errores sembrados" in html and "mismo coste cada día de parada" in html,
              "B17 los límites nuevos")
    for frase in ("sus días presupuestados no constan", "Las fuentes no dan el tipo", "datos personales"):
        comprobar(frase not in html, f"B17 el HTML ya no dice «{frase}»")
    # Versión 1.1: la pestaña propia, la causa del volumen y Enresa dentro de gastar más
    comprobar("<title>Informe final · Central Nuclear Meridiana</title>" in crudo, "B17 el informe final tiene su pestaña propia")
    comprobar("frente a 7.128.000 presupuestados, por los días de más de la recarga" in html and "Por eso el gasto" not in html,
              "B17 la página 4 dice la causa del volumen en lugar de «por eso»")
    c5 = {x["nombre"]: x["valor"] for x in P["P5"]["cifras"]}
    enresa = f"{c5['enresa_mwh_2025'] - c5['enresa_mwh_2024']:.2f}".replace(".", ",")
    gastar = f"{c5['subida_por_gastar']:.2f}".replace(".", ",")
    comprobar(f"Son {enresa} € de los {gastar} € de gastar más" in html,
              f"B17 la página 6 dice cuánto de gastar más es la tarifa de Enresa: {enresa} de {gastar}")
    # Las activaciones, sumadas aquí desde los extractos de data/raw: otra fuente que la del script
    import csv as csv_mod
    activ = 0.0
    for ruta in sorted((CASO / "data" / "raw").glob("extracto_*.csv")):
        with open(ruta, encoding="utf-8", newline="") as fh:
            activ += sum(float(r["importe"]) for r in csv_mod.DictReader(fh) if r["clase_coste"] == "CL30")
    comprobar(activ > 0 and f"De ellos, {es(activ)} son activaciones" in html,
              f"B17 la página 8 separa las activaciones del extracto, {es(activ)}")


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
