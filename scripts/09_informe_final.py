"""Informe final de la Central Nuclear Meridiana: once páginas y el anexo para el equipo directivo, en HTML.

Sigue assets/05_patron_informe_final.md, por resultados. El texto es el de la versión 3, del 04/12/2026
(docs/metodo/informe_final_texto.md); aquí solo se ponen sus cifras, leídas de
informes/indicadores.json y de informes/presupuesto_2026.json, y se comprueba cada frase que nombra un sentido o un
grupo con exigir(). El informe no calcula cifras nuevas: suma filas de las tablas del JSON cuando el texto lo pide (el
mantenimiento ordinario de 2025, la diferencia entre escenarios). Al final, cada cifra con miles o decimales del texto
aprobado tiene que salir en el HTML: si el texto y el informe se separan, el script para.

Depende de: informes/indicadores.json (scripts/06_indicadores.py) e informes/presupuesto_2026.json
(scripts/07_presupuesto_excel.py), cada uno más nuevo que su script; data/processed/hechos_extracto.parquet, para las
activaciones del extracto; las piezas assets/informe.py y assets/graficos.py,
usadas desde assets/ sin copiarlas.
Deja: informes/informe_final.html, informes/informe_final_graficos.csv e informes/informe_final.json.

Uso:
    python -W error scripts/09_informe_final.py
Sale con 0 si todo cuadra y con 1 si para.
"""

import csv
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

# =====================================================================================================================
# 0 · Configuración
# =====================================================================================================================

CASO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CASO / "assets"))
import graficos as g  # noqa: E402  (pieza común: gráficos y número a la española)
from informe import Informe  # noqa: E402  (pieza común: páginas, panel y cuenta de alto)

INFORMES = CASO / "informes"
RUTA_IND = INFORMES / "indicadores.json"
RUTA_PRES = INFORMES / "presupuesto_2026.json"
SCRIPT_06 = CASO / "scripts" / "06_indicadores.py"
SCRIPT_07 = CASO / "scripts" / "07_presupuesto_excel.py"
RUTA_TEXTO = CASO / "docs" / "metodo" / "informe_final_texto.md"
RUTA_HTML = INFORMES / "informe_final.html"
RUTA_CSV = INFORMES / "informe_final_graficos.csv"
RUTA_JSON = INFORMES / "informe_final.json"
RUTA_EXTRACTO = CASO / "data" / "processed" / "hechos_extracto.parquet"
CL_ACTIVACION = "CL30"      # los apuntes que pasan el coste de un proyecto a su activo (reglas, apartado 4)

# El Python tiene que tener las versiones del entorno congelado del caso, esté donde esté instalado
sys.path.insert(0, str(CASO / "scripts"))
import entorno_del_caso  # noqa: E402

# El título del informe es el del ejecutivo: los dos informes dicen lo mismo a la misma dirección
TITULO = ("El presupuesto de 2026 necesita {millones} millones más que la plantilla del presupuesto sobre todo por el "
          "mantenimiento ordinario")
LECTOR = ("Informe para el equipo directivo · datos de {periodo} · cierre de {cierre} · situación a {situacion}. "
          "Preparado por control de gestión para la dirección económico-financiera. En las tablas, F es favorable y D, desfavorable, por su efecto en el gasto "
          "de la central.")

# La pestaña del navegador: la del ejecutivo dice qué informe es; la del final, también (versión 1.1)
PESTANA = "Informe final · Central Nuclear Meridiana"

# Orden fijo de las páginas que no son anexo: de él salen los números de página que citan otras páginas
CLAVES = ["resumen", "recarga", "mantenimiento", "desviaciones", "gestion", "mwh", "presupuesto", "cierre",
          "proyectos", "limites", "decision"]

CENTROS = ["ESTR", "MANT", "OPER"]
LETRA = {4: "cuatro", 5: "cinco", 6: "seis", 7: "siete", 8: "ocho"}
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre",
         "diciembre"]
MES_CORTO = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]

# Formas y nombres que no salen fuera del anexo (reglas de escritura del caso; patrón 05, §4)
JERGA = [r", y ", r"\bsino\b", "—", "–", r"\beficiencia\b", r"\bflexibiliz", r"\bIVPEE\b", r"\bsuceso\b"]
# Códigos internos: centros, clases de coste, proyectos y cuestiones pendientes
CODIGOS = [rf"\b{c}\b" for c in CENTROS] + [r"\bCL\d{2}\b", r"\bREC\d{4}\b", r"\bREV\d{4}\b", r"\bCP-\d+"]
# Términos fijados con sus sinónimos prohibidos (patrón 05, §4): el de la plantilla y el del umbral
SINONIMOS = [r"\bpresupuesto que llega\b", r"\bversión actual de la plantilla\b", r"\bumbral de materialidad\b"]


class Parada(Exception):
    """El script para a propósito: una cifra no cuadra, una frase dice más que su cifra o una guardia salta."""


# =====================================================================================================================
# 1 · Guardias
# =====================================================================================================================

def exigir(condicion, frase):
    """Para si la frase del informe no la sostiene la cifra."""
    if not condicion:
        raise Parada(f"la frase «{frase}» no la sostienen las cifras")


def sin_jerga(texto_html, excluir):
    """Para si el texto visible fuera del anexo lleva una forma vetada, un código interno o un sinónimo prohibido.

    `excluir` son los id de las páginas del anexo. Se mira lo que se ve, sin estilos, scripts ni comentarios.
    """
    limpio = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", texto_html, flags=re.S)
    limpio = re.sub(r"<!--.*?-->", " ", limpio, flags=re.S)
    encontrados = []
    for ident, cuerpo in re.findall(r'<section id="([^"]+)"[^>]*>(.*?)</section>', limpio, flags=re.S):
        if ident in excluir:
            continue
        visible = html.unescape(re.sub(r"<[^>]+>", " ", cuerpo))
        # Los códigos se buscan con su mayúscula; las formas y los sinónimos, sin distinguirla
        for patron in JERGA + SINONIMOS:
            encontrados += [f"{ident}: «{m.group(0)}»" for m in re.finditer(patron, visible, flags=re.I)]
        for patron in CODIGOS:
            encontrados += [f"{ident}: «{m.group(0)}»" for m in re.finditer(patron, visible)]
    if encontrados:
        raise Parada("jerga o sinónimo fuera del anexo: " + "; ".join(sorted(set(encontrados))))


def titulos_claros(titulos):
    """Para si un título lleva un código de centro, de clase o de proyecto."""
    malos = []
    for t in titulos:
        hallados = [m.group(0) for p in CODIGOS for m in re.finditer(p, t)]
        if hallados:
            malos.append(f"«{t}»: {', '.join(hallados)}")
    if malos:
        raise Parada("título que no entiende un lector sin contexto: " + "; ".join(malos))


def cifras_del_texto_en_informe(texto_md, texto_html):
    """Para si una cifra con miles o decimales del texto aprobado no sale en el informe (el texto manda sobre el script).

    Del texto aprobado cuentan las páginas y el anexo: ni la cabecera ni las notas para la persona responsable.
    """
    cuerpo = texto_md.split("\n# ", 1)[1].split("## Notas para", 1)[0]
    plano = html.unescape(re.sub(r"<[^>]+>", " ", texto_html)).replace("\u00a0", " ")
    cifras = sorted(set(re.findall(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+,\d+", cuerpo)))
    faltan = [c for c in cifras if not re.search(rf"(?<![\d.,]){re.escape(c)}(?![\d]|[.,]\d)", plano)]
    if faltan:
        raise Parada(f"cifras del texto aprobado que no salen en el informe: {faltan}")
    return len(cifras)


def buscar_si_escritos(codigo):
    """Líneas que escriben una comprobación con su sí puesto a mano."""
    patron = re.compile(r"[\"'][a-z_]+_ok[\"']\s*:\s*True\b")
    return [linea.strip() for linea in codigo.splitlines() if patron.search(linea)]


# =====================================================================================================================
# 2 · Lectura y formato
# =====================================================================================================================

def leer_json(ruta, script):
    """Lee un JSON de cifras y comprueba que existe, es más nuevo que el script que lo hace y no está en error."""
    if not ruta.exists():
        raise Parada(f"falta {ruta.relative_to(CASO)}")
    if ruta.stat().st_mtime < script.stat().st_mtime:
        raise Parada(f"{ruta.name} es más viejo que {script.name}: hay que ejecutar ese script antes")
    j = json.loads(ruta.read_text(encoding="utf-8"))
    if j["resultado"]["estado"] not in ("OK", "AVISO"):
        raise Parada(f"{ruta.name} está en {j['resultado']['estado']}")
    return j


def leer():
    """Las dos fuentes del informe; paran si no tienen la misma fecha de datos."""
    j = leer_json(RUTA_IND, SCRIPT_06)
    pres = leer_json(RUTA_PRES, SCRIPT_07)
    if pres["fecha_datos"] != j["fecha_datos"]:
        raise Parada(f"fecha_datos distinta: {j['fecha_datos']} y {pres['fecha_datos']}")
    return j, {q["id"]: q for q in j["preguntas"]}, pres


def activaciones_del_extracto(total_extracto):
    """Lo que el extracto lleva de activaciones; para si el extracto de data/processed/ no suma lo de la pregunta 1."""
    import pandas as pd
    ext = pd.read_parquet(RUTA_EXTRACTO, columns=["clase_coste", "importe"])
    exigir(abs(float(ext["importe"].sum()) - total_extracto) < 0.005, "el extracto suma lo que dice la pregunta 1")
    return float(ext.loc[ext["clase_coste"] == CL_ACTIVACION, "importe"].sum())


def cifra(P, pid, nombre):
    """El valor de una cifra del JSON por su nombre; para si no está."""
    for c in P[pid]["cifras"]:
        if c["nombre"] == nombre:
            return c["valor"]
    raise Parada(f"{pid} no trae la cifra «{nombre}»")


def eur(x, d=0):
    """Euros sin decimales, como se enseñan los importes grandes a la dirección; el euro no se separa de su cifra."""
    return g.numero(x, d, "\u00a0€")


def pct(x, d=1):
    """Porcentaje con un decimal; el espacio antes de la unidad no se parte."""
    return g.numero(x, d, "\u00a0%")


def num(x, d=0):
    """Un número a la española, sin unidad."""
    return g.numero(x, d)


def mes_largo(iso):
    """«2025-08» en «agosto»."""
    return MESES[int(iso[5:7]) - 1]


# =====================================================================================================================
# 3 · Cifras de los gráficos (F3)
# =====================================================================================================================

def apuntar(filas, pagina, grafico, grupo, medida, valor, unidad):
    """Apunta una cifra de un gráfico para el CSV."""
    filas.append({"pagina": pagina, "grafico": grafico, "grupo": grupo, "medida": medida, "cifra": valor,
                  "unidad": unidad})


def escribir_csv(ruta, filas):
    """CSV de las cifras de los gráficos: punto y coma, coma decimal y UTF-8 con marca (patrón 05, §6)."""
    with open(ruta, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["pagina", "grafico", "grupo", "medida", "cifra", "unidad"])
        for fila in filas:
            # Sumar 0.0 tras redondear quita el signo a un cero («-0»)
            valor = f"{round(float(fila['cifra']), 4) + 0.0:.4f}".rstrip("0").rstrip(".").replace(".", ",")
            w.writerow([fila["pagina"], fila["grafico"], fila["grupo"], fila["medida"], valor, fila["unidad"]])


# =====================================================================================================================
# 4 · Las cifras que usan varias páginas, con sus comprobaciones
# =====================================================================================================================

def cifras(j, P):
    """Saca de los JSON lo que usan las páginas y comprueba cada sentido que el texto afirma."""
    c = {"j": j, "P": P, "anio": int(j["fecha_datos"][:4])}
    a = c["anio"]

    # Periodo, cierre y situación: los meses del extracto y la fecha de referencia de las reglas
    meses = sorted(m["mes"] for m in P["P1"]["detalle"]["meses"])
    c["periodo"] = f"{mes_largo(meses[0])} de {meses[0][:4]} a {mes_largo(meses[-1])} de {meses[-1][:4]}"
    c["cierre_mes"] = f"{mes_largo(meses[-1])} de {meses[-1][:4]}"
    c["situacion"] = dt.date.fromisoformat(j["fecha_datos"]).strftime("%d/%m/%Y")
    c["n_meses"] = int(cifra(P, "P1", "meses"))
    exigir(cifra(P, "P1", "meses_cerrados") == c["n_meses"], "los meses quedan cerrados y cuadrados con SAP")

    # La recarga: días de más y coste por día, los dos desfavorables, y su suma es la desviación
    for k in ("desviacion_recarga", "dias_reales", "dias_presupuestados", "coste_real_proyecto", "presupuesto_proyecto",
              "eficiencia", "coste_por_dia", "coste_dia_presupuestado", "coste_dia_real", "energia_no_producida_mwh",
              "valor_energia_no_producida"):
        c[k] = cifra(P, "P4", k)
    c["dias_mas"] = int(c["dias_reales"] - c["dias_presupuestados"])
    exigir(c["dias_mas"] == 7 and c["coste_dia_real"] > c["coste_dia_presupuestado"],
           "duró una semana más y el día costó más de lo presupuestado")
    exigir(abs(c["eficiencia"] + c["coste_por_dia"] - c["desviacion_recarga"]) < 0.01
           and abs(c["coste_real_proyecto"] - c["presupuesto_proyecto"] - c["desviacion_recarga"]) < 0.01,
           "la desviación de la recarga son los días de más y el coste por día")
    # Lo que los días de más costaron a los socios: la energía no producida, menos el gasto que no se hizo al no
    # producir, más el coste de los días de más (D10)
    c["perdida_socios"] = (c["valor_energia_no_producida"] - P["VALOR"]["detalle"]["por_tipo"]["volumen_dias_de_mas"]
                           + c["eficiencia"])
    exigir(0 < c["perdida_socios"] < c["valor_energia_no_producida"],
           "para los socios, los siete días supusieron esa energía, menos el gasto que no se hizo, más su coste")

    # El mantenimiento ordinario: sus doce meses pasan el umbral, todos desfavorables
    pasan = P["P3"]["detalle"]["pasan"]
    mo = sorted((f for f in pasan if f["nombre"] == "Mantenimiento ordinario"), key=lambda f: f["mes"])
    exigir(len(mo) == 12 and all(f["real"] > f["flexible"] for f in mo),
           "el mantenimiento ordinario se pasó de su presupuesto los doce meses")
    c["mo"] = mo
    c["mo_real"] = sum(f["real"] for f in mo)
    c["mo_pres"] = sum(f["flexible"] for f in mo)
    c["mo_exceso"] = c["mo_real"] - c["mo_pres"]
    desv = [f["real"] - f["flexible"] for f in mo]
    c["mo_min"], c["mo_max"] = mo[desv.index(min(desv))], mo[desv.index(max(desv))]

    # Las desviaciones que pasan el umbral: a quién se piden
    c["pasan"] = pasan
    c["n_pasan"], c["n_comb"] = int(cifra(P, "P3", "pasan_umbral")), int(cifra(P, "P3", "combinaciones"))
    c["al_centro"] = [f for f in pasan if not f["con_la_recarga"]]
    c["con_recarga"] = [f for f in pasan if f["con_la_recarga"]]
    exigir(len(pasan) == c["n_pasan"] and len(c["al_centro"]) == int(cifra(P, "P3", "al_centro")),
           "se piden al centro las que no van con la recarga")
    imp = [f for f in c["al_centro"] if f["nombre"] != "Mantenimiento ordinario"]
    exigir(len(imp) == 1 and imp[0]["mes"] == f"{a}-05" and "Impuesto" in imp[0]["nombre"]
           and imp[0]["a_quien"] == "Director de administración",
           "la otra que se pide al centro es la del impuesto del 7 % de mayo, al director de administración")
    c["imp_mayo"] = imp[0]
    exigir(len(c["con_recarga"]) == 3 and {f["mes"] for f in c["con_recarga"]} == {f"{a}-10", f"{a}-11", f"{a}-12"},
           "las tres de la recarga son de octubre a diciembre")
    c["precio_imp"] = cifra(P, "P3", "precio_impuesto_7")
    c["volumen"] = cifra(P, "P3", "volumen")
    c["mwh_real"], c["mwh_pres"] = P["P3"]["detalle"]["mwh"]["real"], P["P3"]["detalle"]["mwh"]["presupuestado"]
    exigir(c["precio_imp"] > 0 and c["volumen"] < 0 and c["mwh_real"] < c["mwh_pres"],
           "el impuesto pagó más por precio (D) y el gasto que sigue a la producción quedó por debajo (F)")
    # Los MWh que se dejaron de producir en los días de más cubren lo que faltó frente al presupuesto
    exigir(c["energia_no_producida_mwh"] >= c["mwh_pres"] - c["mwh_real"],
           "produjo menos de lo presupuestado por los días de más de la recarga")
    # El puente del presupuesto al real: el volumen y lo que queda de cada grupo, desde las filas por partida, centro y mes
    filas3 = P["P3"]["detalle"]["filas"]
    c["puente"] = {"volumen": sum(f["flexible"] - f["presupuesto"] for f in filas3)}
    for grupo in ("variable", "escalonado", "fijo"):
        c["puente"][grupo] = sum(f["real"] - f["flexible"] for f in filas3 if f["grupo"] == grupo)

    # La cifra que mide valor
    for k in ("pct_gestion", "depende", "total_sin_signo", "volumen_dias_de_mas", "pct_gestion_rango"):
        c[k] = cifra(P, "VALOR", k)
    c["vol_no_depende"] = cifra(P, "VALOR", "volumen")
    exigir(abs(100 * c["depende"] / c["total_sin_signo"] - c["pct_gestion"]) < 1e-9,
           "el porcentaje de la desviación sin signo que depende de la gestión")
    exigir(c["pct_gestion_rango"] < c["pct_gestion"], "sin las desviaciones pequeñas de los fijos baja la parte de la gestión")
    c["por_tipo"] = P["VALOR"]["detalle"]["por_tipo"]
    c["real25"], c["pres25"] = cifra(P, "P3", "real"), cifra(P, "P3", "presupuesto")
    c["neta"] = c["real25"] - c["pres25"]
    exigir(c["neta"] > 0, "la central gastó más de lo presupuestado (desviación neta desfavorable)")
    # Los días de más de la recarga, en neto (R5): su coste y el gasto que no se hizo tienen signos contrarios
    c["coste_dias"] = c["por_tipo"]["recarga_eficiencia_con_signo"]
    c["ahorro_dias"] = -c["por_tipo"]["volumen_dias_de_mas_con_signo"]
    exigir(c["coste_dias"] > 0 and c["ahorro_dias"] > 0,
           "el coste de los días de más se compensa con lo que no se gastó al no producir")
    p = c["puente"]
    exigir(abs(sum(p.values()) - c["neta"]) < 0.01, "el puente suma la desviación neta")
    exigir(p["volumen"] < 0 and p["variable"] > 0 and p["escalonado"] > 0 and p["fijo"] > 0,
           "producir menos bajó el gasto; el precio, la recarga y los fijos lo subieron")
    exigir(abs(p["escalonado"] - c["desviacion_recarga"] / 2) < 0.01, "la recarga añade la mitad de su desviación, la que va a gasto")
    # El grupo variable es el precio del impuesto del 7 %: Enresa, ecotasa y combustible solo dejan céntimos de redondeo
    resto = cifra(P, "P3", "precio_enresa_ecotasa") + cifra(P, "P3", "precio_combustible")
    exigir(abs(p["variable"] - c["precio_imp"] - resto) < 0.01 and abs(resto) < 1,
           "el precio de la energía en el impuesto del 7 %")

    # El coste del MWh
    for k in ("coste_mwh_2024", "coste_mwh_2025", "subida_coste_mwh", "subida_por_gastar", "subida_por_producir",
              "enresa_mwh_2024", "enresa_mwh_2025"):
        c[k] = cifra(P, "P5", k)
    anios = P["P5"]["detalle"]["por_anio"]
    c["comp"] = {x: anios[x]["componentes"] for x in ("2024", "2025")}
    exigir(abs(c["subida_por_gastar"] + c["subida_por_producir"] - c["subida_coste_mwh"]) < 1e-9
           and c["subida_por_gastar"] > c["subida_por_producir"] > 0,
           "la subida del MWh es sobre todo por gastar más; el resto, por producir menos")
    exigir(anios["2025"]["mwh"] < anios["2024"]["mwh"], "la central produjo menos en 2025 que en 2024")
    exigir(anios["2024"]["meses_sin_coste"] == ["2024-03"], "marzo de 2024 estuvo entero en parada")
    tarifa = P["P5"]["detalle"]["tarifa_enresa_en_su_anio"]
    exigir(abs(c["enresa_mwh_2025"] - c["enresa_mwh_2024"] - cifra(P, "P5", "subida_parte_enresa")) < 0.01
           and cifra(P, "P5", "subida_parte_enresa") < c["subida_por_gastar"]
           and tarifa["desde"].startswith(f"{a - 1}-07") and tarifa["despues"] > tarifa["antes"],
           "la tarifa de Enresa sube con el cambio de julio y va dentro de gastar más")

    # El presupuesto de 2026, por escenario y por clase, desde las filas mensuales
    tot = P["P6"]["detalle"]["totales"]
    c["tot"] = tot
    exigir(all(tot[e]["diferencia"] > 0 for e in tot), "el presupuesto propuesto supera a la plantilla en los tres escenarios")
    nombres = {f["clase_coste"]: f["nombre"] for f in P["P6"]["detalle"]["por_clase"]}
    filas = j["presupuesto_2026"]["filas"]
    por = {}
    for f in filas:
        por[(f["escenario"], f["clase_coste"])] = por.get((f["escenario"], f["clase_coste"]), 0) + f["importe"]
    cambia = lambda e1, e2: {nombres[k] for (e, k), v in por.items() if e == e1 and abs(v - por[(e2, k)]) > 0.01}
    exigir(cambia("base", "prorroga") <= {"Amortización de la instalación y las inversiones", "Amortización de la revisión"}
           and cambia("prorroga", "prorroga_sin_ivpee") == {"Impuesto sobre el valor de la producción"},
           "entre escenarios solo cambian la amortización y el impuesto del 7 %")
    c["por_clase"] = [f for f in P["P6"]["detalle"]["por_clase"] if f["escenario"] == "base"]
    c["mo26"] = cifra(P, "P6", "mantenimiento_ordinario_base")
    c["mo26_pl"] = cifra(P, "P6", "mantenimiento_ordinario_plantilla")
    exigir(c["mo26"] - c["mo26_pl"] > tot["base"]["diferencia"] / 2, "casi toda la diferencia es de mantenimiento")
    c["pl_bajo_real"] = 100 * (c["mo26_pl"] / c["mo_real"] - 1)
    exigir(c["pl_bajo_real"] < 0, "la plantilla queda por debajo del real de 2025")
    c["mwh26"] = cifra(P, "P6", "mwh_2026")

    # Proyectos y amortización
    c["elem"], c["con_saldo"] = int(cifra(P, "P2", "elementos_mes")), int(cifra(P, "P2", "elementos_mes_con_saldo"))
    c["pares"], c["pares_mal"] = int(cifra(P, "P2", "pares_activo_anio")), int(cifra(P, "P2", "pares_contable_distinta"))
    exigir(c["con_saldo"] == 0 and c["pares_mal"] == 0, "ningún proyecto con saldo y la amortización cuadra")
    c["subida_aj"], c["ajuste_tabla"] = cifra(P, "P2", "subida_ajuste_prorrateo"), cifra(P, "P2", "ajuste_tabla")
    exigir(c["subida_aj"] > 0, "con el prorrateo por meses, el ajuste sube")
    c["por_revision"] = P["P2"]["detalle"]["subida_por_revision_y_anio"]

    # El cierre de cada mes
    c["comprobaciones"] = P["P1"]["detalle"]["por_comprobacion"]
    exigir(all(v["fallan"] == 0 for v in c["comprobaciones"].values()), "ningún mes falla una comprobación")
    exigir(all(v["pasan"] + v["no_aplica"] == c["n_meses"] for v in c["comprobaciones"].values()),
           "cada comprobación pasa o no aplica en cada mes")
    orden = list(c["comprobaciones"].values())
    exigir(len(orden) == 6 and all(v["no_aplica"] == 0 for v in orden[:3]) and all(v["no_aplica"] > 0 for v in orden[3:]),
           "las tres últimas comprobaciones solo se aplican en los meses con el hecho que revisan")
    c["total_extracto"] = cifra(P, "P1", "total_extracto")
    c["activaciones"] = activaciones_del_extracto(c["total_extracto"])
    exigir(0 < c["activaciones"] < c["total_extracto"], "de ellos, una parte son activaciones y el resto es gasto")
    return c


def decisiones(c, pos):
    """Las cuatro decisiones, las del informe ejecutivo en su orden, con quién decide, quién ejecuta y su página.

    Primero se pide el plan a mantenimiento y después se aprueba el presupuesto con él. Decide la dirección
    económico-financiera, que pidió el trabajo (briefing); el plazo no consta en el briefing.
    """
    decide, pendiente = "Dirección económico-financiera", "Pendiente"
    a = c["anio"]
    return [
        [f"Pedir a mantenimiento el plan de su gasto ordinario: que explique el exceso de {a} y si seguirá en {a + 1}",
         decide, "Jefe de mantenimiento", pendiente,
         f"{eur(c['mo_exceso'])} de más, los doce meses sobre el umbral (pág. {pos['mantenimiento']})"],
        [f"Aprobar el presupuesto de {a + 1} con ese plan: {eur(c['tot']['base']['caso'])} en el escenario base, en "
         "lugar de la plantilla del presupuesto", decide, decide, pendiente,
         f"{eur(c['tot']['base']['diferencia'])} más que la plantilla, casi todo de mantenimiento ordinario "
         f"(pág. {pos['presupuesto']})"],
        [f"Presupuestar la próxima recarga con los días reales, revisando los {int(c['dias_presupuestados'])} días "
         "previstos y el coste por día", decide, "Jefe de mantenimiento", pendiente,
         f"{eur(c['eficiencia'])} por los siete días de más (pág. {pos['recarga']})"],
        ["Adoptar el cierre mensual con los ficheros de SAP, sin trabajo a mano", decide, "Control de gestión", pendiente,
         f"{c['n_meses']} meses cerrados y cuadrados (pág. {pos['cierre']})"],
    ]


# =====================================================================================================================
# 5 · Páginas
# =====================================================================================================================

def pagina_resumen(inf, c, pos, filas):
    """Página 1: lo que se decide y el dinero en juego."""
    a = c["anio"]
    # El título no dice que expliquen el gasto de más: de la recarga solo la mitad va a gasto (lectores del 03/12)
    p = inf.pagina(f"La recarga y el mantenimiento ordinario se pasaron de su presupuesto en {a} y piden cambiar el "
                   f"de {a + 1}", "resumen", panel="Resumen")
    p.cifra_clave(eur(c["desviacion_recarga"]), f"de más en la recarga de {a} (desfavorable)",
                  f"{int(c['dias_reales'])} días de parada frente a {int(c['dias_presupuestados'])}")
    p.cifra_clave(eur(c["mo_exceso"]), f"de más en el mantenimiento ordinario de {a} (desfavorable)",
                  "Los doce meses por encima de su presupuesto")
    p.cifra_clave(pct(c["pct_gestion"]), f"de la desviación de {a} depende de la gestión de la central",
                  "Desviaciones sumadas sin signo, por partida, centro y mes")
    p.cifra_clave(eur(c["tot"]["base"]["caso"]), f"de presupuesto de {a + 1} en el escenario base",
                  f"{eur(c['tot']['base']['diferencia'])} más que la plantilla del presupuesto")
    p.apartado("Análisis ejecutivo",
               f"La central gastó en {a} un {pct(100 * c['neta'] / c['pres25'])} más de lo presupuestado; el anexo E "
               "lo parte del presupuesto al real. Esa cifra "
               "neta tapa el sobrecoste del mantenimiento ordinario y el de la recarga, de la que la mitad va a gasto y "
               "la otra mitad se activa. "
               f"La plantilla del presupuesto de {a + 1} parte del presupuesto de mantenimiento ordinario de {a}, que no "
               f"se cumplió ningún mes. Los {c['n_meses']} meses de {a - 1} y {a} quedan cerrados y cuadrados con SAP.")
    p.apartado("Próximo paso", f"Dirección económico-financiera: decidir las {LETRA[len(c['decisiones'])]} acciones de "
                               f"la página {pos['decision']}. La primera es pedir a mantenimiento el plan de su gasto "
                               "ordinario.")
    # La tabla de las siete preguntas va al anexo, como en el modelo aprobado: con el resto no cabe (S3)
    c["siete_preguntas"] = [
        ["1. Cierre de cada mes", f"Los {c['n_meses']} meses cuadran con SAP y pasan las seis comprobaciones",
         "Adoptar el cierre mensual con los ficheros de SAP"],
        ["2. Proyectos y amortización", "Ningún proyecto con saldo; la amortización cuadra; el ajuste fiscal sube "
                                        f"{eur(c['subida_aj'], 2)} con el prorrateo",
         "Ninguna decisión hasta resolver los tres puntos fiscales"],
        [f"3. Desviaciones de {a}", f"{c['n_pasan']} de {c['n_comb']} pasan el umbral; al centro se le piden "
                                    f"{len(c['al_centro'])}", "Pedir a mantenimiento el plan de su gasto ordinario"],
        [f"4. Recarga de {a}", f"{eur(c['desviacion_recarga'])} de más (desfavorable): {eur(c['eficiencia'])} por los "
                               f"días y {eur(c['coste_por_dia'])} por el coste por día",
         "Presupuestar la próxima recarga con los días reales"],
        ["5. Coste del MWh", f"{eur(c['coste_mwh_2024'], 2)} en {a - 1} y {eur(c['coste_mwh_2025'], 2)} en {a}",
         "Ninguna decisión: sirve de referencia"],
        [f"6. Presupuesto de {a + 1}", f"{eur(c['tot']['base']['caso'])} en el escenario base, "
                                       f"{eur(c['tot']['base']['diferencia'])} más que la plantilla",
         f"Aprobar el presupuesto de {a + 1} con el plan de mantenimiento"],
        ["7. Lo que depende de la gestión", f"El {pct(c['pct_gestion'])} de la desviación de {a}, sumada sin signo",
         "Pedir explicaciones solo por esa parte"],
    ]


def pagina_recarga(inf, c, pos, filas):
    """Página 2: la recarga."""
    a = c["anio"]
    # «Sobre todo»: 630.000 € de la desviación vienen del coste por día, no de los días (lectores del 03/12)
    exigir(c["eficiencia"] > c["coste_por_dia"], "la mayor parte de la desviación de la recarga es por los días de más")
    p = inf.pagina(f"La recarga de {a} costó {eur(c['desviacion_recarga'])} más de lo previsto sobre todo porque duró "
                   "una semana más", "resultado", panel="La recarga")
    etiquetas = ["Por los siete días de más", "Por el coste por día"]
    valores = [c["eficiencia"], c["coste_por_dia"]]
    for et, v in zip(etiquetas, valores):
        apuntar(filas, pos["recarga"], "desviación de la recarga", et, "desviación (D)", v, "€")
    svg = g.barras_ordenadas(etiquetas, valores, decimales=0, unidad=" €", ancho=480, ordenar=False,
                             destacar=["Por los siete días de más"], medida="desviación")
    p.apartado("Métricas clave")
    # La tabla da el presupuesto y el real; las dos partes de la desviación van solo en el gráfico (D3, lectores del 03/12)
    p.tabla_con_grafico([f"Recarga de {a}", "Euros"], [
        ["Presupuesto del proyecto", c["presupuesto_proyecto"]],
        ["Coste real del proyecto", c["coste_real_proyecto"]]], c["fuente"], svg, "",
        f"Desviación de la recarga de {a} partida en días de más y coste por día, en euros. Fuente: {c['fuente']}",
        decimales=[0, 0])
    p.apartado("Análisis ejecutivo",
               "La recarga es la parada para cambiar el combustible, cada 18 meses. "
               f"Se presupuestaron {int(c['dias_presupuestados'])} días a {eur(c['coste_dia_presupuestado'])} y fueron "
               f"{int(c['dias_reales'])} días a {eur(c['coste_dia_real'])}. "
               f"En esos siete días se dejaron de producir {num(c['energia_no_producida_mwh'])} MWh, que valían "
               f"{eur(c['valor_energia_no_producida'])} a precio de mercado: no son gasto de la central, que reparte "
               "su energía a coste entre sus socios. "
               f"Para ellos, los siete días supusieron unos {num(c['perdida_socios'] / 1e6, 1)} millones: esa energía, "
               "menos el gasto que no se hizo, más el coste de los días de más.")
    p.apartado("Próximo paso", f"Revisar los {int(c['dias_presupuestados'])} días previstos y el coste por día antes de "
                               "presupuestar la próxima recarga.")


def pagina_mantenimiento(inf, c, pos, filas):
    """Página 3: el mantenimiento ordinario."""
    a = c["anio"]
    p = inf.pagina(f"El mantenimiento ordinario se pasó de su presupuesto los doce meses de {a}", "resultado",
                   panel="El mantenimiento ordinario")
    p.cifra_clave(eur(c["mo_real"]), f"de gasto en mantenimiento ordinario en {a}",
                  f"Frente a {eur(c['mo_pres'])} presupuestados")
    p.cifra_clave(pct(100 * c["mo_exceso"] / c["mo_pres"]), "por encima del presupuesto (desfavorable)", "En el año")
    p.cifra_clave(f"{len(c['mo'])} de 12", "meses pasan el umbral de explicación")
    # El umbral de cada mes: el mayor de los dos topes de R1 (5 % del flexible y 100.000 €), que tienen que pasarse a la vez
    umbral = [max(0.05 * f["flexible"], 100000.0) for f in c["mo"]]
    desv = [f["real"] - f["flexible"] for f in c["mo"]]
    exigir(all(d > u for d, u in zip(desv, umbral)), "los doce meses pasan el umbral de explicación")
    periodos = [MES_CORTO[int(f["mes"][5:7]) - 1] for f in c["mo"]]
    # Columnas desde cero en miles de euros: con la línea, el eje empezaba en 150.000 € y exageraba agosto, y el
    # umbral iba en naranja, que es el color de lo peor (lectores del 03/12). El umbral, en el subtítulo
    exigir(len({round(u) for u in umbral}) == 1, "el umbral de explicación es el mismo cada mes")
    miles = [d / 1000 for d in desv]
    for et, v in zip(periodos, miles):
        apuntar(filas, pos["mantenimiento"], "desviación mensual del mantenimiento ordinario", et, "desviación (D)", v,
                "miles de €")
    p.grafico(g.columnas_tiempo(periodos, miles, decimales=0, alto=230, medida="miles de euros"), "",
              f"Desviación de cada mes de {a} del mantenimiento ordinario frente a su presupuesto, en miles de euros. "
              f"El umbral de explicación es de {eur(umbral[0])} cada mes. Fuente: {c['fuente']}")
    p.apartado("Análisis ejecutivo",
               "El mantenimiento ordinario es un gasto fijo: no depende de cuánto produce la central. "
               f"Su desviación mensual va de {eur(c['mo_min']['real'] - c['mo_min']['flexible'])} en "
               f"{mes_largo(c['mo_min']['mes'])} a {eur(c['mo_max']['real'] - c['mo_max']['flexible'])} en "
               f"{mes_largo(c['mo_max']['mes'])}. "
               # La definición va al final: la primera frase dice lo que supone (lista 08, punto 12)
               "Una desviación pasa el umbral de explicación cuando supera a la vez el 5 % de su presupuesto flexible "
               "y 100.000 €; en un gasto fijo, el flexible es su presupuesto.")
    p.apartado("Próximo paso", f"Pedir al jefe de mantenimiento que explique el exceso de {a} y si seguirá en {a + 1}.")


def pagina_desviaciones(inf, c, pos, filas):
    """Página 4: las desviaciones que pasan el umbral y a quién se piden."""
    a = c["anio"]
    p = inf.pagina(f"A sus responsables se les piden {len(c['al_centro'])} de las {c['n_pasan']} desviaciones de {a} que "
                   "pasan el umbral", "resultado", panel="Las desviaciones")
    n_mo = sum(1 for f in c["al_centro"] if f["nombre"] == "Mantenimiento ordinario")
    filas_t = [["Mantenimiento ordinario, de enero a diciembre", n_mo, "Jefe de mantenimiento"],
               ["Impuesto del 7 %, mayo", 1, c["imp_mayo"]["a_quien"]],
               ["Recarga, de octubre a diciembre", len(c["con_recarga"]), "Se explican en el proyecto de la recarga"]]
    exigir(sum(r[1] for r in filas_t) == c["n_pasan"], "los tres grupos suman las desviaciones que pasan el umbral")
    p.apartado("Métricas clave")
    # Sin gráfico: con él la página no cabe (S3; medido el 03/12, 702 px con el gráfico al lado y 643 sin él), y los
    # importes de los dos grupos grandes ya están en las páginas de la recarga y del mantenimiento ordinario
    p.tabla([f"Desviaciones de {a} que pasan el umbral", "Número", "A quién se piden"], filas_t, c["fuente"],
            totales=["Total", "suma", ""], decimales=[0, 0, 0])
    p.apartado("Análisis ejecutivo",
               # Sin definir el flexible, que ya está en el anexo B: con ella la página medía 655 px en el navegador (S3)
               f"Se revisaron {c['n_comb']} combinaciones de partida, centro y mes frente al presupuesto flexible. "
               # La causa del volumen en lugar de «por eso» (versión 1.1), en cuatro líneas: con
               # cinco la página medía 666 px (S3)
               f"La central produjo {num(c['mwh_real'])} MWh frente a {num(c['mwh_pres'])} presupuestados, por los días "
               f"de más de la recarga. Así, el gasto que sigue a los MWh quedó {eur(-c['volumen'])} por debajo "
               # R11: la de los días de más de la recarga sí se imputa; la página 5 la cuenta como gestión (auditor final)
               "(favorable). De esa parte solo se imputa la de esos días, al proyecto de la recarga. "
               f"El impuesto del 7 % pagó {eur(c['precio_imp'])} más por el precio de la energía (desfavorable). Lo "
               "explica el director de administración, aunque no cuenta como gestión de la central: sigue al precio de "
               "mercado.")
    p.apartado("Próximo paso", "Pedir a cada responsable que explique sus desviaciones; las de la recarga, en su proyecto.")


def pagina_gestion(inf, c, pos, filas):
    """Página 5: la cifra que mide valor."""
    a = c["anio"]
    p = inf.pagina(f"El {pct(c['pct_gestion'])} de la desviación de {a} depende de la gestión de la central",
                   "resultado", panel="Lo que depende de la gestión")
    p.cifra_clave(eur(c["depende"]), "de desviación que depende de la gestión",
                  f"De {eur(c['total_sin_signo'])} en total, sumadas sin signo")
    p.cifra_clave(pct(c["pct_gestion_rango"]), "sin las desviaciones pequeñas de los gastos fijos",
                  "Las que no pasan el umbral")
    p.cifra_clave(eur(c["vol_no_depende"]), "de desviación por producir una cantidad distinta de la prevista, que no "
                                            "depende de la gestión")
    p.cifra_clave(eur(c["neta"]), f"de desviación neta del gasto de {a} (desfavorable)",
                  f"{eur(c['real25'])} frente a {eur(c['pres25'])}")
    t = c["por_tipo"]
    # La recarga va en una barra: sus días de más en neto (R5) y el coste por día
    tipos = [("Recarga, días de más en neto y coste por día, gestión",
              abs(c["coste_dias"] - c["ahorro_dias"]) + t["recarga_coste_por_dia"]),
             ("Gastos fijos, gestión", t["fijos_depende"]),
             ("Producir distinto, no depende", t["volumen"]),
             ("Tarifas y precio de mercado, no depende", t["precio_no_depende"])]
    exigir(abs(sum(v for _, v in tipos) + t["precio_depende"] + t["fijos_no_depende"] - c["total_sin_signo"]) < 0.01
           and abs(t["precio_depende"]) < 0.005 and abs(t["fijos_no_depende"]) < 0.005,
           "los cuatro tipos del gráfico suman el total sin signo")
    for et, v in tipos:
        apuntar(filas, pos["gestion"], "desviación sin signo por tipo", et, "desviación sin signo", v, "€")
    # En naranja, lo que depende de la gestión: es lo que hay que pedir que se explique (lectores del 03/12)
    p.grafico(g.barras_ordenadas([x for x, _ in tipos], [v for _, v in tipos], decimales=0, unidad=" €", ordenar=False,
                                 destacar=[x for x, _ in tipos if x.endswith(", gestión")],
                                 medida="desviación sin signo"), "",
              f"Desviación de {a} sin signo por tipo, en euros, separando lo que depende de la gestión. "
              f"Fuente: {c['fuente']}")
    p.apartado("Análisis ejecutivo",
               "Cada desviación se toma sin signo por partida, centro y mes, para que un mes favorable no tape uno "
               "desfavorable. La cifra mide cuánto se movió el gasto, no cuánto se pasó. "
               # R5 en neto: el coste de los días de más y el gasto que no se hizo tienen la misma causa (D3)
               f"Los días de más de la recarga cuentan una sola vez, porque su coste de {eur(c['coste_dias'])} se compensa "
               f"con los {eur(c['ahorro_dias'])} que no se gastaron al no producir. "
               "Cuentan como gestión: el Organismo Internacional de Energía Atómica pone bajo el control de la planta la "
               "energía perdida por alargar una parada programada.")
    p.apartado("Próximo paso", "Pedir explicaciones solo por la parte que depende de la gestión, con la de producir "
                               "distinto al lado.")


def pagina_mwh(inf, c, pos, filas):
    """Página 6: el coste del MWh."""
    a = c["anio"]
    # Sin gráfico, la tabla va debajo de su rótulo y no a la derecha (columnas=False; lectores del 03/12)
    p = inf.pagina(f"El MWh costó {eur(c['subida_coste_mwh'], 2)} más en {a} que en {a - 1} sobre todo por gastar más",
                   "resultado", columnas=False, panel="El coste del MWh")
    nombres = [("combustible", "Combustible"), ("tributos", "Tributos"),
               ("operacion_mantenimiento", "Operación y mantenimiento"), ("amortizacion", "Amortización")]
    a0, a1 = str(a - 1), str(a)
    # Cada componente con su diferencia, para ver de dónde sale la subida; el total, como fila de total (lectores)
    filas_t = [[et, c["comp"][a0][k], c["comp"][a1][k], c["comp"][a1][k] - c["comp"][a0][k]] for k, et in nombres]
    exigir(all(abs(sum(c["comp"][x].values()) - c[f"coste_mwh_{x}"]) < 1e-9 for x in (a0, a1)),
           "los cuatro componentes suman el coste del MWh")
    p.apartado("Métricas clave")
    # Sin gráfico: dibujaría las mismas cifras de la tabla (D3), y con ella al lado la página no cabe (S3)
    p.tabla(["Coste por MWh", f"{a0}, €/MWh", f"{a1}, €/MWh", "Diferencia, €/MWh"], filas_t, c["fuente"],
            totales=["Total", "suma", "suma", "suma"], decimales=[0, 2, 2, 2])
    p.apartado("Análisis ejecutivo",
               f"Gastar más explica {num(c['subida_por_gastar'], 2)} € de la subida. "
               f"El resto viene de producir menos que en {a0}. "
               "Dentro de gastar más está la tarifa de Enresa, la empresa pública de los residuos radiactivos: pasó de "
               f"{num(c['enresa_mwh_2024'], 2)} a {num(c['enresa_mwh_2025'], 2)} € por MWh con el cambio de julio de {a0}. "
               f"Son {num(c['enresa_mwh_2025'] - c['enresa_mwh_2024'], 2)} € de los {num(c['subida_por_gastar'], 2)} € de "
               "gastar más. "
               f"Marzo de {a0} estuvo entero en parada y no tiene coste por MWh propio.")
    # El coste de 2025 ya está en la tabla: el próximo paso no lo repite (D3)
    p.apartado("Próximo paso", f"Usar el coste por MWh de {a1} como referencia al seguir el de {a + 1}.")


def pagina_presupuesto(inf, c, pos, filas):
    """Página 7: el presupuesto de 2026 en los tres escenarios."""
    a, tot = c["anio"], c["tot"]
    p = inf.pagina(f"El presupuesto de {a + 1} que proponemos supera a la plantilla en los tres escenarios", "resultado",
                   columnas=False, panel=f"El presupuesto de {a + 1}")
    filas_t = [["Base, cierre de la central en 2029", tot["base"]["caso"], tot["base"]["plantilla"],
                tot["base"]["diferencia"]],
               ["Prórroga, cierre en 2034", tot["prorroga"]["caso"], tot["prorroga"]["plantilla"],
                tot["prorroga"]["diferencia"]],
               ["Prórroga sin el impuesto del 7 %", tot["prorroga_sin_ivpee"]["caso"], tot["prorroga_sin_ivpee"]["plantilla"],
                tot["prorroga_sin_ivpee"]["diferencia"]]]
    # «Casi toda la diferencia» es del mantenimiento ordinario: es la partida que más se separa de la plantilla
    mayor = max(c["por_clase"], key=lambda f: abs(f["diferencia"]))
    exigir(mayor["nombre"] == "Mantenimiento ordinario", "el mantenimiento ordinario es la partida que más se separa")
    exigir(abs(c["mo_exceso"] * 1.02 - (c["mo26"] - c["mo26_pl"])) < 0.01,
           "la diferencia de mantenimiento es el exceso de 2025 con un 2 % más")
    p.apartado("Métricas clave")
    # Sin gráfico: con él al lado la página no cabe (S3; medido en el navegador el 03/12, 711 px a 640 de ancho y 684
    # estimados a 480). La partida que pesa, el mantenimiento ordinario, la da el análisis con su cifra
    p.tabla([f"Escenario de {a + 1}", "Propuesto, euros", "Plantilla, euros", "Diferencia, euros"], filas_t, c["fuente"],
            decimales=[0, 0, 0, 0])
    p.apartado("Análisis ejecutivo",
               # La diferencia ya está en la tabla: la frase no la repite (D3)
               f"Casi toda la diferencia del escenario base, {eur(c['mo26'] - c['mo26_pl'])}, es de mantenimiento "
               # Es el exceso de 2025 con el 2 % de R10: el lector creía que eran dos cifras distintas (lectores del 03/12)
               f"ordinario: es el exceso de {a}, {eur(c['mo_exceso'])}, con un 2 % más. "
               f"La plantilla queda un {pct(-c['pl_bajo_real'])} por debajo del real de {a}. "
               f"{a + 1} no tiene recarga y se prevén {num(c['mwh26'])} MWh. "
               "Entre escenarios solo cambian la amortización y el impuesto del 7 %. La amortización no sale de caja.")
    p.apartado("Próximo paso", f"Aprobar el presupuesto de {a + 1} del escenario base con el plan de mantenimiento, en "
                               "lugar de la plantilla.")


def pagina_cierre(inf, c, pos, filas):
    """Página 8: el cierre de cada mes."""
    a = c["anio"]
    p = inf.pagina(f"Los {c['n_meses']} meses de {a - 1} y {a} quedan cerrados y cuadrados con SAP", "resultado",
                   columnas=False, panel="El cierre de cada mes")
    nombres = {"c1_extracto_cuadra_con_sap": "El extracto cuadra con su fichero de SAP",
               "c2_devengos_del_mes": "Están los gastos que se devengan cada mes",
               "c3_gasto_con_objeto": "Ningún gasto va sin centro ni proyecto",
               "c4_recargas_liquidadas": "Las recargas terminadas están liquidadas",
               "c5_baja_de_la_revision_anterior": "La revisión anterior se da de baja en su recarga",
               "c6_inversiones_activadas": "Las inversiones terminadas están activadas"}
    exigir(set(nombres) == set(c["comprobaciones"]), "las seis comprobaciones del cierre")
    filas_t = [[nombres[k], v["pasan"], v["no_aplica"]] for k, v in c["comprobaciones"].items()]
    p.apartado("Métricas clave")
    # Sin gráfico: dibujaría las mismas cifras de la tabla (D3)
    p.tabla(["Comprobación del cierre", "Meses que pasan", "Meses en que no aplica"], filas_t, c["fuente"],
            decimales=[0, 0, 0])
    p.apartado("Análisis ejecutivo",
               f"Ningún mes falla una comprobación. Los {num(cifra(c['P'], 'P1', 'apuntes_extracto'))} apuntes de los "
               f"{c['n_meses']} extractos suman {eur(c['total_extracto'])}, lo mismo que los ficheros de SAP. "
               f"De ellos, {eur(c['activaciones'])} son activaciones y el resto es gasto. "
               "Las tres últimas comprobaciones solo se aplican en los meses con el hecho que revisan: una recarga, la "
               "baja de una revisión o una inversión terminada.")
    p.apartado("Próximo paso", "Cerrar cada mes con los ficheros que llegan, sin trabajo a mano.")


def pagina_proyectos(inf, c, pos, filas):
    """Página 9: proyectos y amortización."""
    p = inf.pagina("Ningún proyecto queda con saldo y la amortización contable está bien registrada", "resultado",
                   panel="Proyectos y amortización")
    p.cifra_clave(f"{c['con_saldo']} de {c['elem']}", "combinaciones de elemento de proyecto y mes quedan con saldo a "
                                                      "fin de mes")
    p.cifra_clave(f"{c['pares'] - c['pares_mal']} de {c['pares']}", "pares de activo y año con la misma "
                                                                     "amortización contable en SAP y en la tabla fiscal")
    p.cifra_clave(eur(c["subida_aj"], 2), f"más de ajuste fiscal en {c['anio'] - 1} y {c['anio']} al prorratear las "
                                          "revisiones por meses", f"Sobre {eur(c['ajuste_tabla'])} de la tabla")
    exigir(abs(sum(f["subida"] for f in c["por_revision"]) - c["subida_aj"]) < 0.01,
           "la subida del ajuste es la suma de sus revisiones")
    etiquetas = [f"Revisión de {f['activo'][3:]}, en {f['anio']}" for f in c["por_revision"]]
    valores = [f["subida"] for f in c["por_revision"]]
    for et, v in zip(etiquetas, valores):
        apuntar(filas, pos["proyectos"], "subida del ajuste fiscal", et, "subida del ajuste", v, "€")
    p.grafico(g.barras_ordenadas(etiquetas, valores, decimales=0, unidad=" €", ordenar=False, medida="subida del ajuste"),
              "", f"Subida del ajuste fiscal por revisión y año, en euros. Fuente: {c['fuente']}")
    p.apartado("Análisis ejecutivo",
               "La amortización fiscal es menor que la contable: la ley limita la deducción al 3 % del coste cada año. "
               "La tabla fiscal aplica ese 3 % del año entero a las revisiones que solo están unos meses en servicio. "
               "Con el prorrateo por meses, el ajuste sube; la tabla no se toca. "
               "La cifra vale mientras sigan sin resolver tres puntos fiscales: si el 3 % vale para las revisiones, si "
               "cabe otro método de la ley y cómo se deduce lo que queda de una revisión al darla de baja.")
    p.apartado("Próximo paso", "Resolver los tres puntos fiscales abiertos antes de usar esta subida.")


def pagina_limites(inf, c, pos, filas):
    """Página 10: los límites que pueden cambiar las decisiones."""
    a = c["anio"]
    filas_t = [
        [f"Presupuesto de {a + 1}: impuesto del 7 %", f"El precio de la energía de {a + 1} es el de la plantilla; si la "
                                                      "empresa da otra previsión, cambia el impuesto"],
        [f"Presupuesto de {a + 1}: impuesto del 7 %", f"El tipo del 7 % es el que fijaba la ley a {c['situacion']}; una "
                                                      "norma posterior puede cambiarlo"],
        ["Próxima recarga", f"Los datos no dicen por qué se alargó la de {a}; se toma como causa propia de la central"],
        ["Próxima recarga", "Los datos dan el mismo coste cada día de parada: no se puede separar el efecto de los "
                            "trabajos del de los días"],
        ["Plan del mantenimiento ordinario", "Son supuestos el reparto del gasto entre centros y el de la recarga entre "
                                             "gasto y activo"],
        ["Ajuste fiscal", f"Tres puntos fiscales abiertos; si cambia uno, cambia la subida de {eur(c['subida_aj'], 2)}"],
        ["Todas", "Python y Power BI dan cada cifra igual: eso prueba que se reproduce, no que el método sea el único "
                  "posible"],
        ["Todas", "Los datos no traen errores sembrados: no se sabe si las comprobaciones del cierre cazarían uno real"],
    ]
    p = inf.pagina(f"{LETRA[len(filas_t)].capitalize()} límites pueden cambiar estas decisiones", "limites",
                   panel="Límites")
    # Con ocho límites, la tabla a 15 px medía 748 px: va a la letra de las tablas de cifras (S3)
    p.tabla(["Decisión a la que afecta", "Límite"], filas_t, c["fuente"], texto=False)
    p.apartado("Análisis ejecutivo",
               "La parte que depende de la gestión puede subir sin que nada mejore: si la central produce lo "
               "presupuestado, toda la desviación pasa a ser de gestión. Por eso va siempre con la de producir distinto "
               "al lado.")
    # Sin «antes de aprobar»: contradecía la primera decisión, que aprueba ya el presupuesto (lectores del 03/12)
    p.apartado("Próximo paso", f"Si la empresa da otra previsión del precio de la energía de {a + 1}, recalcular el "
                               "impuesto del 7 %.")


def pagina_decision(inf, c, pos, filas):
    """Página 11: las decisiones propuestas."""
    n = LETRA[len(c["decisiones"])]
    p = inf.pagina(f"{n.capitalize()} decisiones para la dirección económico-financiera", "decision", panel="Decisiones")
    p.texto(f"La dirección económico-financiera, que pidió el trabajo, decide estas {n}, por este orden. Los plazos no "
            "constan en el briefing.")
    p.tabla(["Decisión", "Decide", "Ejecuta", "Plazo", "Por qué"], c["decisiones"], c["fuente"], texto=False)


def paginas_anexo(inf, c, pos, filas):
    """El anexo: las preguntas, periodos y términos, método, origen de cada cifra, comprobación y fuente externa."""
    a = c["anio"]
    # Son seis preguntas más la cifra que mide valor, no siete preguntas (lectores del 03/12)
    q = inf.pagina("Anexo", "anexo", panel="Las preguntas")
    q.apartado("A · Las seis preguntas y la cifra que mide valor")
    q.tabla(["Pregunta", "Respuesta", "Qué se recomienda"], c["siete_preguntas"], c["fuente"], texto=False)
    t = inf.pagina("Anexo", "anexo", panel="Periodos y términos")
    t.apartado("B · Periodos y términos",
               f"De {c['periodo']}, los {c['n_meses']} meses cerrados. Solo {a} tiene presupuesto de gasto, así que las "
               f"desviaciones son de {a}.")
    t.tabla(["Término", "Definición"], [
        ["Recarga", "La parada para cambiar el combustible, cada 18 meses"],
        ["Revisión", "La parte del coste de la recarga que se activa y se amortiza hasta la recarga siguiente"],
        ["Plantilla del presupuesto", "La hoja de Excel con la que la central presupuesta cada año, un mes por columna"],
        ["Escenario base", "Cierre de la central en 2029 y el impuesto del 7 %"],
        ["Presupuesto flexible", "El presupuesto con el gasto que sigue a la producción ajustado a los MWh producidos"],
        ["Umbral de explicación", "Más del 5 % del presupuesto flexible y más de 100.000 € a la vez"],
        ["Enresa", "La empresa pública de los residuos radiactivos, que cobra por cada MWh"]],
        "reglas de negocio del caso")
    # El método de cada pregunta en palabras de la dirección, sin los códigos de las reglas, que el lector no tiene
    metodo = [
        ["1. Cierre", "Seis comprobaciones por mes: el extracto frente a su fichero de SAP, los gastos que se devengan "
                      "cada mes, el objeto de cada gasto, las recargas liquidadas, la baja de la revisión anterior y las "
                      "inversiones activadas"],
        ["2. Proyectos y amortización", "Saldo de cada elemento de proyecto a fin de mes; amortización del extracto "
                                        "frente a la tabla fiscal; el máximo fiscal prorrateado por los meses en servicio "
                                        "de cada revisión"],
        ["3. Desviaciones", "Real frente al presupuesto flexible por partida, centro y mes; la desviación se parte en "
                            "volumen, precio y gasto de los fijos"],
        ["4. Recarga", "Días de más por el coste por día presupuestado; días reales por la diferencia de coste por día; "
                       "la energía no producida, aparte, al precio real del mes"],
        ["5. Coste del MWh", f"Gasto del año entre los MWh del año, por componente; la parte de la subida que viene de "
                             f"producir menos se mide con el gasto de {a - 1}; la de gastar más, con los MWh de {a}"],
        [f"6. Presupuesto de {a + 1}", f"Lo variable, por MWh y tarifa; la operación y el mantenimiento, el real de cada "
                                       f"mes de {a} con un 2 % más; la amortización, con la fecha de cierre de cada "
                                       "escenario"],
        ["7. Lo que depende de la gestión", "Desviaciones sin signo por partida, centro y mes; dependen las de gasto y "
                                            "la de la recarga, con sus días de más en neto; no dependen las de producir "
                                            "distinto ni las de tarifas fijadas por la norma o el mercado"],
    ]
    m = inf.pagina("Anexo", "anexo", panel="Método")
    m.apartado("C · Cómo se calcula cada pregunta")
    m.tabla(["Pregunta", "Cómo se calcula"], metodo, "planteamientos y reglas de negocio del caso")
    o = inf.pagina("Anexo", "anexo", panel="Origen y comprobación")
    o.apartado("D · Origen de cada cifra")
    f = c["situacion"]
    o.tabla(["Páginas", "Cifra", "De dónde sale", "Fecha de los datos"], [
        [f"pág. 1 a {pos['proyectos']}", "Cada cifra de las seis preguntas y la que mide valor",
         RUTA_IND.relative_to(CASO).as_posix(), f],
        [f"pág. {pos['presupuesto']}", f"Presupuesto de {a + 1} por escenario", RUTA_PRES.relative_to(CASO).as_posix(), f],
        [f"pág. {pos['cierre']}", "Activaciones del extracto", RUTA_EXTRACTO.relative_to(CASO).as_posix(), f],
        ["Gráficos", "Cada cifra de cada gráfico", RUTA_CSV.relative_to(CASO).as_posix(), f]],
        "informes de trabajo del caso", texto=True)
    # El puente del presupuesto al real: los importes en su columna de números (TB2) y el sentido, F o D, en la suya.
    # Va en su propia página del anexo: con el origen de las cifras al lado medía 878 px (S3)
    pu = c["puente"]
    o = inf.pagina("Anexo", "anexo", columnas=False, panel="Del presupuesto al real")
    fd = lambda x: "F" if x < 0 else "D"
    o.apartado("E · Del presupuesto al real")
    o.tabla(["Paso", "Euros", "Sentido"], [
        [f"Presupuesto de {a}", c["pres25"], ""],
        ["Producir menos de lo previsto: el gasto que sigue a los MWh", pu["volumen"], fd(pu["volumen"])],
        ["Precio de la energía en el impuesto del 7 %", pu["variable"], fd(pu["variable"])],
        ["Recarga: la mitad de su desviación, la que va a gasto", pu["escalonado"], fd(pu["escalonado"])],
        ["Gastos fijos, casi todo mantenimiento ordinario", pu["fijo"], fd(pu["fijo"])],
        [f"Real de {a}", c["real25"], ""]], c["fuente"], decimales=[0, 0, 0])
    o.apartado("F · Comprobaciones y fuente externa",
               "Cada cifra se calculó en Python y se comprobó por una segunda vía en Power BI: las 70 cifras coinciden "
               f"al céntimo. El presupuesto de {a + 1} está en Excel con fórmulas, con "
               f"{num(c['celdas_excel'])} celdas cuadradas.",
               "[1] Organismo Internacional de Energía Atómica, glosario de PRIS: la energía perdida por alargar una "
               "parada programada está bajo el control de la dirección de la planta.")


# =====================================================================================================================
# 6 · Montaje y ejecución
# =====================================================================================================================

def construir(j, P, pres):
    """Monta el informe y pasa las guardias: devuelve (HTML, filas del CSV, informe, cifras)."""
    c = cifras(j, P)
    c["fuente"] = f"control de gestión de la Central Nuclear Meridiana, datos a {c['situacion']}"
    exigir(pres["cuadre"]["celdas_comparadas"] == pres["cuadre"]["celdas_esperadas"] and not pres["cuadre"]["distintas"],
           "las celdas del presupuesto en Excel cuadran")
    c["celdas_excel"] = pres["cuadre"]["celdas_comparadas"]
    pos = {k: i + 1 for i, k in enumerate(CLAVES)}
    c["decisiones"] = decisiones(c, pos)
    titulo = TITULO.format(millones=num(c["tot"]["base"]["diferencia"] / 1e6, 1))
    inf = Informe(titulo, LECTOR.format(periodo=c["periodo"], cierre=c["cierre_mes"], situacion=c["situacion"]))
    filas = []
    for funcion in (pagina_resumen, pagina_recarga, pagina_mantenimiento, pagina_desviaciones, pagina_gestion,
                    pagina_mwh, pagina_presupuesto, pagina_cierre, pagina_proyectos, pagina_limites, pagina_decision,
                    paginas_anexo):
        funcion(inf, c, pos, filas)
    reales = [p for p in inf.paginas if p.tipo != "anexo"]
    exigir(len(reales) == len(CLAVES), "las páginas citadas salen de su posición real")
    try:
        texto = inf.html()
    except ValueError as e:
        raise Parada(str(e)) from e
    # La pieza común pone en la pestaña el título del informe; aquí va la propia, sin cambiar la pieza
    pestana = f"<title>{html.escape(titulo, quote=False)}</title>"
    exigir(texto.count(pestana) == 1, "la pestaña del informe final es la suya")
    texto = texto.replace(pestana, f"<title>{html.escape(PESTANA, quote=False)}</title>")
    sin_jerga(texto, {p.id for p in inf.paginas if p.tipo == "anexo"})
    titulos_claros([titulo] + [p.titulo for p in reales])
    c["cifras_del_texto"] = cifras_del_texto_en_informe(RUTA_TEXTO.read_text(encoding="utf-8"), texto)
    return texto, filas, inf, c


def principal():
    """Comprueba el intérprete, monta, escribe y dice cada página con su alto. Devuelve el código de salida."""
    entorno_del_caso.avisar()
    try:
        j, P, pres = leer()
        texto, filas, inf, c = construir(j, P, pres)
    except (Parada, ValueError) as e:
        print(f"PARADO: {e}")
        return 1
    RUTA_HTML.write_text(texto, encoding="utf-8")
    escribir_csv(RUTA_CSV, filas)
    sin_anexo = sum(1 for p in inf.paginas if p.tipo != "anexo")
    salida = {"fecha_datos": j["fecha_datos"], "fecha_ejecucion": dt.datetime.now().replace(microsecond=0).isoformat(),
              "paginas_sin_anexo": sin_anexo, "paginas_anexo": len(inf.paginas) - sin_anexo,
              "decisiones": len(c["decisiones"]), "cifras_de_graficos": len(filas),
              "cifras_del_texto_en_el_html": c["cifras_del_texto"],
              "altos": {p.panel: p.alto() for p in inf.paginas},
              "artefactos": [RUTA_HTML.relative_to(CASO).as_posix(), RUTA_CSV.relative_to(CASO).as_posix()],
              "estado": "OK"}
    RUTA_JSON.write_text(json.dumps(salida, ensure_ascii=False, indent=2), encoding="utf-8")
    for i, p in enumerate(inf.paginas, 1):
        print(f"{i:>2}. {p.tipo:<9} {p.alto():>4} px  {p.titulo}")
    print(f"OK: {sin_anexo} páginas sin el anexo, {len(filas)} cifras en el CSV, {c['cifras_del_texto']} cifras del texto "
          "aprobado en el HTML")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
