"""Informe ejecutivo de la Central Nuclear Meridiana: dos páginas y un anexo para el equipo directivo, en HTML A4
y en PDF.

Sigue assets/07_patron_informe_ejecutivo.md. El texto es el aprobado por la persona responsable el 04/12/2026, versión 3
(docs/metodo/informe_ejecutivo_texto.md); aquí solo se ponen sus cifras, leídas de informes/indicadores.json
y de informes/presupuesto_2026.json, y se comprueba cada frase que nombra un sentido o un grupo con exigir(). Al final,
cada cifra del texto aprobado tiene que salir en el HTML: si el texto y el informe se separan, el script para.

Depende de: informes/indicadores.json (scripts/06_indicadores.py) e informes/presupuesto_2026.json
(scripts/07_presupuesto_excel.py), cada uno más nuevo que su script; y de data/processed/hechos_extracto.parquet
(scripts/04_transformacion_datos.py), del que sale lo que el extracto lleva de activaciones.
Deja: informes/informe_ejecutivo.html, informes/informe_ejecutivo.pdf e informes/informe_ejecutivo.json.

Uso:
    python -W error scripts/08_informe_ejecutivo.py
Sale con 0 si todo cuadra y con 1 si para.
"""

import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

# =====================================================================================================================
# 0 · Configuración
# =====================================================================================================================

CASO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CASO / "assets"))
import graficos as g  # noqa: E402  (pieza común: el número a la española)

INFORMES = CASO / "informes"
RUTA_IND = INFORMES / "indicadores.json"
RUTA_PRES = INFORMES / "presupuesto_2026.json"
RUTA_EXTRACTO = CASO / "data" / "processed" / "hechos_extracto.parquet"
CL_ACTIVACION = "CL30"      # los apuntes que pasan el coste de un proyecto a su activo (reglas, apartado 4)
SCRIPT_06 = CASO / "scripts" / "06_indicadores.py"
SCRIPT_07 = CASO / "scripts" / "07_presupuesto_excel.py"
RUTA_TEXTO = CASO / "docs" / "metodo" / "informe_ejecutivo_texto.md"
RUTA_HTML = INFORMES / "informe_ejecutivo.html"
RUTA_PDF = INFORMES / "informe_ejecutivo.pdf"
RUTA_JSON = INFORMES / "informe_ejecutivo.json"
EDGE = next((Path(os.environ[v]) / "Microsoft" / "Edge" / "Application" / "msedge.exe"
             for v in ("ProgramFiles(x86)", "ProgramFiles") if v in os.environ
             and (Path(os.environ[v]) / "Microsoft" / "Edge" / "Application" / "msedge.exe").exists()), None)

# Topes de palabras por apartado (patrón 07, §1)
TOPES = {"resumen": 300, "encontrado": 400, "limites": 100, "recomendaciones": 200, "anexo": 500}

# Palabras del método y formas que no salen en el texto (patrón 07, §2.4; reglas de escritura del caso)
JERGA = ["suceso", "entidad", "cosecha", "régimen", "validación", "eficiencia", ", y ", " sino ", "—", "–"]

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]


class Parada(Exception):
    """El script para a propósito: una cifra no cuadra, un apartado no cabe o una frase dice más que su cifra."""


# =====================================================================================================================
# 1 · Guardias
# =====================================================================================================================

def exigir(condicion, frase):
    """Para si la frase del informe no la sostiene la cifra."""
    if not condicion:
        raise Parada(f"la frase «{frase}» no la sostienen las cifras")


def sin_jerga(texto):
    """Para si el texto lleva una palabra del método o una forma vetada."""
    plano = re.sub(r"<[^>]+>", " ", texto)
    malas = [p for p in JERGA if p in plano.lower()]
    if malas:
        raise Parada(f"palabras vetadas en el texto: {malas}")


def palabras(html):
    """Palabras de un trozo de HTML, sin contar las etiquetas."""
    return len(re.sub(r"<[^>]+>", " ", html).split())


def contar_y_topar(apartados, topes):
    """Cuenta las palabras de cada apartado y para si alguno pasa de su tope. Devuelve el recuento."""
    cuenta = {k: palabras(v) for k, v in apartados.items()}
    pasan = {k: (n, topes[k]) for k, n in cuenta.items() if n > topes[k]}
    if pasan:
        raise Parada(f"apartados que pasan de su tope (palabras, tope): {pasan}")
    return cuenta


def comprobar_paginas(textos_por_pagina):
    """El PDF no pasa de tres páginas y el anexo empieza en la tercera (patrón 07, §7.1). Devuelve la página del anexo."""
    if len(textos_por_pagina) > 3:
        raise Parada(f"el PDF tiene {len(textos_por_pagina)} páginas; el tope es tres")
    con_anexo = [i + 1 for i, t in enumerate(textos_por_pagina) if "Anexo: trabajo realizado" in t]
    if con_anexo != [len(textos_por_pagina)] or con_anexo[0] < 3:
        raise Parada(f"el anexo tiene que empezar en la tercera página y está en {con_anexo}")
    return con_anexo[0]


def cifras_del_texto_en_informe(texto_md, html):
    """Para si una cifra con miles o decimales del texto aprobado no sale en el informe (el texto manda sobre el script)."""
    plano = re.sub(r"<[^>]+>", " ", html).replace("\u00a0", " ")
    cifras = re.findall(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+,\d+", texto_md)
    faltan = [c for c in cifras if not re.search(rf"(?<![\d.,]){re.escape(c)}(?![\d]|[.,]\d)", plano)]
    if faltan:
        raise Parada(f"cifras del texto aprobado que no salen en el informe: {faltan}")
    return len(cifras)


def vinetas_partidas(textos_por_pagina, html):
    """Viñetas del HTML que no caben enteras en una sola página del PDF. Una viñeta partida entre páginas junta dos
    palabras al copiar el texto del PDF («Sin lasdesviaciones»)."""
    def plano(t):
        """Texto sin etiquetas ni saltos. Las negritas se quitan sin dejar espacio: «<b>cifra</b>.» es «cifra.» en el PDF."""
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"</?b>", "", t)).replace(" ", " ")).strip()
    paginas = [plano(t) for t in textos_por_pagina]
    # Solo las viñetas sin otra lista dentro: la de las consultas lleva una sublista y se mira cada una de sus viñetas
    vinetas = [plano(v) for v in re.findall(r"<li>((?:(?!<li>|<ul>|<ol>).)*?)</li>", html, flags=re.S)]
    return [v[:60] for v in vinetas if v and not any(v in pg for pg in paginas)]


def buscar_si_escritos(codigo):
    """Líneas que escriben una comprobación con su sí puesto a mano."""
    patron = re.compile(r"[\"'][a-z_]+_ok[\"']\s*:\s*True\b")
    return [linea.strip() for linea in codigo.splitlines() if patron.search(linea)]


# =====================================================================================================================
# 2 · Lectura de las cifras
# =====================================================================================================================

def cifra(P, pid, nombre):
    """El valor de una cifra del JSON por su nombre; para si no está."""
    for c in P[pid]["cifras"]:
        if c["nombre"] == nombre:
            return c["valor"]
    raise Parada(f"{pid} no trae la cifra «{nombre}»")


def eur(x):
    """Euros sin decimales, como se enseñan los importes grandes a la dirección (reglas de salida)."""
    return g.numero(x, 0, " €")


def num(x, decimales=0):
    """Un número a la española, sin unidad."""
    return g.numero(x, decimales)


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


def activaciones_del_extracto(total_extracto):
    """Lo que el extracto lleva de activaciones; para si el extracto de data/processed/ no suma lo de la pregunta 1."""
    import pandas as pd
    ext = pd.read_parquet(RUTA_EXTRACTO, columns=["clase_coste", "importe"])
    exigir(abs(float(ext["importe"].sum()) - total_extracto) < 0.005, "el extracto suma lo que dice la pregunta 1")
    return float(ext.loc[ext["clase_coste"] == CL_ACTIVACION, "importe"].sum())


def leer():
    """Las dos fuentes del informe; paran si no tienen la misma fecha de datos."""
    j = leer_json(RUTA_IND, SCRIPT_06)
    pres = leer_json(RUTA_PRES, SCRIPT_07)
    if pres["fecha_datos"] != j["fecha_datos"]:
        raise Parada(f"fecha_datos distinta: {j['fecha_datos']} y {pres['fecha_datos']}")
    return j, {q["id"]: q for q in j["preguntas"]}, pres


# =====================================================================================================================
# 3 · El texto aprobado, con sus cifras y sus comprobaciones
# =====================================================================================================================

def apartados(j, P, pres):
    """Los apartados del informe en HTML. Cada frase que afirma un sentido o un grupo lleva su exigir()."""
    anio = int(j["fecha_datos"][:4])

    # --- Periodo del informe: los meses del extracto (pregunta 1) ---
    meses = sorted(m["mes"] for m in P["P1"]["detalle"]["meses"])
    m0, m1 = meses[0], meses[-1]
    periodo = (f"{MESES[int(m0[5:7]) - 1]} de {m0[:4]} a {MESES[int(m1[5:7]) - 1]} de {m1[:4]}")
    # La fecha del informe es la de referencia de las reglas (apartado de fechas): «hoy» se cuenta desde ella
    situacion = dt.date.fromisoformat(j["fecha_datos"]).strftime("%d/%m/%Y")
    cierre = f"{MESES[int(m1[5:7]) - 1]} de {m1[:4]}"
    n_meses = int(cifra(P, "P1", "meses"))
    exigir(cifra(P, "P1", "meses_cerrados") == n_meses, "los meses quedan cerrados y cuadrados con SAP")
    comp = P["P1"]["detalle"]["por_comprobacion"]
    n_comprob = len(comp)
    todos = [k for k, v in comp.items() if v["pasan"] == n_meses]
    exigir(n_comprob == 6 and len(todos) == 3 and all(v["fallan"] == 0 and v["pasan"] + v["no_aplica"] == n_meses
                                                      for v in comp.values()),
           "hay seis comprobaciones: tres se pasan todos los meses y las otras tres, en los meses en que se aplican")

    # --- La recarga (pregunta 4) ---
    desv_rec = cifra(P, "P4", "desviacion_recarga")
    dias_r, dias_p = int(cifra(P, "P4", "dias_reales")), int(cifra(P, "P4", "dias_presupuestados"))
    dias_mas = dias_r - dias_p
    exigir(desv_rec > 0 and dias_mas == 7, "la recarga costó de más y duró siete días más de los previstos")
    coste_r, coste_p = cifra(P, "P4", "coste_real_proyecto"), cifra(P, "P4", "presupuesto_proyecto")
    exigir(abs(coste_r - coste_p - desv_rec) < 0.005, "la desviación de la recarga es su coste menos su presupuesto")
    por_dias, por_coste = cifra(P, "P4", "eficiencia"), cifra(P, "P4", "coste_por_dia")
    exigir(abs(por_dias + por_coste - desv_rec) < 0.005, "los días de más y el coste por día suman la desviación")
    dia_p, dia_r = cifra(P, "P4", "coste_dia_presupuestado"), cifra(P, "P4", "coste_dia_real")
    exigir(dia_r > dia_p, "el coste por día subió")
    mwh_no, valor_no = cifra(P, "P4", "energia_no_producida_mwh"), cifra(P, "P4", "valor_energia_no_producida")

    # --- El mantenimiento ordinario de 2025 (pregunta 3) ---
    filas = P["P3"]["detalle"]["filas"]
    mo = [f for f in filas if f["nombre"] == "Mantenimiento ordinario" and f["mes"].startswith(str(anio))]
    exigir(len(mo) == 12 and all(f["desviacion"] > 0 for f in mo),
           "el mantenimiento ordinario se pasó de su presupuesto los doce meses")
    mo_real, mo_pres = sum(f["real"] for f in mo), sum(f["presupuesto"] for f in mo)
    mo_pct = 100 * (mo_real - mo_pres) / mo_pres
    n_pasan, n_comb = int(cifra(P, "P3", "pasan_umbral")), int(cifra(P, "P3", "combinaciones"))
    mo_pasan = sum(1 for f in P["P3"]["detalle"]["pasan"] if f["nombre"] == "Mantenimiento ordinario")
    exigir(mo_pasan == 12, "doce de las desviaciones que pasan el umbral son del mantenimiento ordinario")
    exigir(int(cifra(P, "P3", "al_centro")) + int(cifra(P, "P3", "con_la_recarga")) == n_pasan,
           "las que pasan el umbral se piden a su centro o van con la recarga")
    real3, pres3 = cifra(P, "P3", "real"), cifra(P, "P3", "presupuesto")
    al_centro = [f for f in P["P3"]["detalle"]["pasan"] if not f["con_la_recarga"]]
    otra = [f for f in al_centro if f["nombre"] != "Mantenimiento ordinario"]
    exigir(len(al_centro) == 13 and len(otra) == 1 and otra[0]["nombre"] == "Impuesto sobre el valor de la producción"
           and otra[0]["mes"] == f"{anio}-05", "se piden a su centro doce de mantenimiento y una del impuesto del 7 %, en mayo")

    # --- Lo que depende de la gestión ---
    pct_gest = cifra(P, "VALOR", "pct_gestion")
    total_ss, depende = cifra(P, "VALOR", "total_sin_signo"), cifra(P, "VALOR", "depende")
    exigir(abs(100 * depende / total_ss - pct_gest) < 1e-6,
           "la cifra que mide valor es lo que depende de la central entre la desviación sin signo")
    exigir(abs(real3 - pres3) < total_ss / 5, "la desviación neta es pequeña frente a la suma sin signo")
    vol, rango = cifra(P, "VALOR", "volumen"), cifra(P, "VALOR", "pct_gestion_rango")
    tipos = P["VALOR"]["detalle"]["por_tipo"]
    exigir(abs(total_ss - depende - vol - tipos["precio_no_depende"] - tipos["fijos_no_depende"]) < 0.01,
           "el resto viene de producir una cantidad distinta de la prevista y del impuesto del 7 %")
    exigir(rango < pct_gest, "sin las desviaciones pequeñas de los fijos, la parte de la gestión baja")
    # Los días de más de la recarga, en neto (R5): su coste y el gasto que no se hizo tienen signos contrarios
    coste_dias, ahorro_dias = tipos["recarga_eficiencia_con_signo"], tipos["volumen_dias_de_mas_con_signo"]
    exigir(coste_dias > 0 > ahorro_dias, "el coste de los días de más se compensa con lo que no se gastó al no producir")
    # El puente del presupuesto al real: el volumen y lo que queda de cada grupo, desde las 156 filas
    puente = {"volumen": sum(f["flexible"] - f["presupuesto"] for f in filas)}
    for grupo in ("variable", "escalonado", "fijo"):
        puente[grupo] = sum(f["real"] - f["flexible"] for f in filas if f["grupo"] == grupo)
    exigir(abs(sum(puente.values()) - (real3 - pres3)) < 0.01, "el puente suma la desviación neta")
    exigir(puente["volumen"] < 0 and puente["variable"] > 0 and puente["escalonado"] > 0 and puente["fijo"] > 0,
           "producir menos bajó el gasto; el precio, la recarga y los fijos lo subieron")
    exigir(abs(puente["escalonado"] - desv_rec / 2) < 0.01, "la recarga añade la mitad de su desviación, la que va a gasto")

    # --- El coste del MWh (pregunta 5) ---
    c24, c25 = cifra(P, "P5", "coste_mwh_2024"), cifra(P, "P5", "coste_mwh_2025")
    sub, sub_gasto, sub_prod = (cifra(P, "P5", "subida_coste_mwh"), cifra(P, "P5", "subida_por_gastar"),
                                cifra(P, "P5", "subida_por_producir"))
    exigir(c25 > c24 and abs(c25 - c24 - sub) < 1e-6, "el MWh subió de 2024 a 2025")
    exigir(sub_gasto > 0 and sub_prod > 0, "el MWh sube por las dos vías")
    mwh24, mwh25 = P["P5"]["detalle"]["por_anio"]["2024"]["mwh"], P["P5"]["detalle"]["por_anio"]["2025"]["mwh"]
    exigir(mwh25 < mwh24, "la central produjo menos que en 2024")
    sub_enresa = cifra(P, "P5", "subida_parte_enresa")
    exigir(abs(sub_enresa + cifra(P, "P5", "subida_parte_resto") - sub) < 1e-6, "Enresa y el resto suman la subida")
    en24, en25 = cifra(P, "P5", "enresa_mwh_2024"), cifra(P, "P5", "enresa_mwh_2025")
    exigir(abs(en25 - en24 - sub_enresa) < 0.01 and sub_enresa < sub_gasto,
           "Enresa sube por MWh sin depender de lo producido: su parte va dentro de gastar más")
    tarifa = P["P5"]["detalle"]["tarifa_enresa_en_su_anio"]
    exigir(en25 > en24 and tarifa["desde"].startswith("2024-07") and tarifa["despues"] > tarifa["antes"],
           "Enresa sube por el cambio de tarifa de julio de 2024")

    # --- El presupuesto de 2026 (pregunta 6 y el libro de Excel) ---
    tot = pres["cuadre"]["totales"]
    base, prorroga = tot["base"]["libro"], tot["prorroga"]["libro"]
    sin_imp = tot["prorroga_sin_ivpee"]["libro"] if "prorroga_sin_ivpee" in tot else cifra(P, "P6", "total_prorroga_sin_ivpee")
    exigir(abs(base - cifra(P, "P6", "total_base")) < 0.01, "el total base del libro es el de la pregunta 6")
    dif = cifra(P, "P6", "diferencia_base")
    exigir(dif > 0, "el presupuesto de 2026 del caso supera al de la plantilla")
    mo26, mo26_pl = cifra(P, "P6", "mantenimiento_ordinario_base"), cifra(P, "P6", "mantenimiento_ordinario_plantilla")
    exigir(mo26 - mo26_pl > dif / 2, "casi toda la diferencia es de mantenimiento")
    mwh26 = cifra(P, "P6", "mwh_2026")
    celdas = pres["cuadre"]["celdas_comparadas"]
    # Qué cambia entre escenarios, partida a partida: la prórroga solo mueve la amortización (no sale de caja)
    esc = {}
    for f in P["P6"]["detalle"]["por_clase"]:
        esc.setdefault(f["nombre"], {}).setdefault(f["escenario"], 0.0)
        esc[f["nombre"]][f["escenario"]] += f["importe"]
    cambia = {n: v["base"] - v["prorroga"] for n, v in esc.items() if abs(v["base"] - v["prorroga"]) > 0.005}
    exigir(len(cambia) == 1 and next(iter(cambia)).startswith("Amortización") and abs(sum(cambia.values()) - (base - prorroga)) < 0.01,
           "toda la diferencia entre el base y la prórroga es amortización")
    exigir(celdas == pres["cuadre"]["celdas_esperadas"] and not pres["cuadre"]["distintas"],
           "las celdas del presupuesto cuadran")

    # --- Proyectos y amortización (pregunta 2) ---
    elem, con_saldo = int(cifra(P, "P2", "elementos_mes")), int(cifra(P, "P2", "elementos_mes_con_saldo"))
    exigir(con_saldo == 0, "ningún proyecto queda con saldo")
    exigir(int(cifra(P, "P2", "pares_contable_distinta")) == 0, "la amortización cuadra con la tabla fiscal")
    sub_aj = cifra(P, "P2", "subida_ajuste_prorrateo")
    exigir(sub_aj > 0, "el ajuste fiscal sube con el prorrateo por meses")
    n_cifras = sum(len(q["cifras"]) for q in j["preguntas"])
    total_ext = cifra(P, "P1", "total_extracto")
    activ = activaciones_del_extracto(total_ext)
    exigir(0 < activ < total_ext, "el extracto lleva gasto y activaciones")

    A = {}
    A["titulo"] = (
        f"<h1>El presupuesto de {anio + 1} necesita {g.numero(dif / 1e6, 1)} millones más que la plantilla del "
        "presupuesto sobre todo por el mantenimiento ordinario</h1>"
        f"<p>Informe para el equipo directivo · datos de {periodo} · cierre de {cierre} · situación a {situacion}</p>")
    A["resumen"] = (
        "<h2>Resumen ejecutivo</h2><ul>"
        f"<li>La recarga de {anio} costó <b>{eur(desv_rec)} de más (desfavorable)</b>. Duró {dias_r} días, siete más de "
        "los previstos.</li>"
        f"<li>El mantenimiento ordinario se pasó de su presupuesto <b>los doce meses de {anio}</b>: "
        f"{eur(mo_real - mo_pres)} de más (desfavorable).</li>"
        f"<li>El <b>{g.numero(pct_gest, 1, ' %')}</b> de la desviación de {anio}, sumada sin signo, depende de la "
        "gestión de la central. El resto viene de producir una cantidad distinta de la prevista y del impuesto del 7 %, "
        "que sigue al precio de la energía.</li>"
        f"<li>El MWh costó <b>{g.numero(c25, 2, ' €')} en {anio}</b>, {g.numero(sub, 2, ' €')} más que en {anio - 1}. "
        f"De esa subida, {g.numero(sub_gasto, 2, ' €')} vienen de gastar más; la tarifa de Enresa pone "
        f"{g.numero(sub_enresa, 2, ' €')} de ellos.</li>"
        f"<li>El presupuesto de {anio + 1} que proponemos, en el escenario base, es de <b>{eur(base)}</b>. Supera en "
        f"{eur(dif)} al de la plantilla del presupuesto.</li>"
        f"<li>Los {n_meses} meses de {anio - 1} y {anio} quedan <b>cerrados y cuadrados con SAP</b>.</li></ul>"
        "<p>Se pide a la dirección económico-financiera que decida cuatro acciones:</p><ol>"
        "<li>Pedir a mantenimiento el plan de su gasto ordinario.</li>"
        f"<li>Aprobar el presupuesto de {anio + 1} con ese plan.</li>"
        "<li>Presupuestar la próxima recarga con los días reales.</li>"
        "<li>Adoptar el cierre mensual con los ficheros de SAP.</li></ol>")
    A["encontrado"] = (
        "<h2>Conclusiones y recomendaciones</h2><h3>Lo que hemos encontrado</h3><ul>"
        f"<li><b>Del presupuesto al real.</b> La central gastó {eur(real3)} frente a {eur(pres3)} presupuestados, "
        f"{eur(real3 - pres3)} más:<ul>"
        f"<li>producir menos de lo previsto bajó el gasto que sigue a los MWh en {eur(-puente['volumen'])};</li>"
        f"<li>el precio de la energía subió el impuesto del 7 % en {eur(puente['variable'])};</li>"
        f"<li>la recarga añadió {eur(puente['escalonado'])}, la mitad de su desviación que va a gasto;</li>"
        f"<li>los gastos fijos añadieron {eur(puente['fijo'])}.</li></ul></li>"
        f"<li><b>La recarga se alargó una semana.</b> Su proyecto costó {eur(coste_r)} frente a {eur(coste_p)}. Los "
        f"siete días de más explican {eur(por_dias)}. Otros {eur(por_coste)} vienen del coste por día: se "
        f"presupuestaron {eur(dia_p)} y fueron {eur(dia_r)}. Esos días no se produjeron {num(mwh_no)} MWh, que valían {eur(valor_no)} a precio de mercado: se "
        "dan aparte y no suman a la desviación de gasto.</li>"
        f"<li><b>El sobrecoste del mantenimiento es de todo el año.</b> Doce de las {n_pasan} desviaciones de {anio} que "
        f"pasan el umbral de explicación son suyas. Gastó {eur(mo_real)} frente a {eur(mo_pres)}. Es un "
        f"{g.numero(mo_pct, 1, ' %')} más.</li>"
        "<li><b>La desviación neta es pequeña, pero tapa movimientos grandes.</b> Sumadas sin signo, las "
        f"desviaciones suman {eur(total_ss)}; de ellas, {eur(depende)} dependen de la central. Los días de "
        f"más de la recarga cuentan una sola vez, porque su coste de {eur(coste_dias)} se compensa con los "
        f"{eur(-ahorro_dias)} que no se gastaron al no producir. Las desviaciones de producir una cantidad distinta de "
        f"la prevista suman {eur(vol)}. Sin las desviaciones pequeñas de los gastos fijos, las que no pasan el umbral, "
        f"la parte de la gestión baja al {g.numero(rango, 1, ' %')}.</li>"
        f"<li><b>El MWh sube por las dos vías.</b> La central produjo {num(mwh25)} MWh, menos que los {num(mwh24)} de "
        f"{anio - 1}. Gastar más explica {g.numero(sub_gasto, 2, ' €')} de la subida y producir menos, el "
        f"resto. Dentro de gastar más está la tarifa de Enresa: pasó de "
        f"{num(en24, 2)} a {num(en25, 2)} € por MWh con el cambio de julio de 2024.</li>"
        f"<li><b>El presupuesto de {anio + 1} parte del real de {anio}.</b> El mantenimiento ordinario queda en "
        f"{eur(mo26)} frente a {eur(mo26_pl)} de la plantilla del presupuesto. {anio + 1} no tiene recarga; se prevén "
        f"{num(mwh26)} MWh.</li>"
        "<li><b>El cierre se hace con los ficheros que llegan.</b> Hay seis comprobaciones: tres se pasan todos los meses "
        "y las otras tres, en los meses en que se aplican. Ningún proyecto queda con saldo y la amortización contable "
        "coincide con la tabla fiscal.</li></ul>")
    A["limites"] = (
        "<h3>Límites</h3><ul>"
        "<li>Los datos no dicen por qué se alargó la recarga: se toma como causa propia.</li>"
        "<li>Los datos dan el mismo coste cada día de parada: no se puede separar el efecto de los trabajos del de "
        "los días.</li>"
        f"<li>El precio de la energía de {anio + 1} es el de la plantilla del presupuesto; si cambia, cambia el impuesto "
        "del 7 %.</li>"
        "<li>El reparto del gasto entre centros y el de la recarga, mitad gasto y mitad activo, son supuestos.</li>"
        "<li>Python y Power BI dan cada cifra igual: eso prueba que se reproduce, no que el método sea el único "
        "posible.</li></ul>")
    A["recomendaciones"] = (
        "<h3>Recomendaciones</h3><p>Las cuatro las decide la dirección económico-financiera, que pidió el trabajo. "
        "Los plazos no constan en el briefing: "
        "quedan pendientes.</p><ol>"
        f"<li><b>Pedir a mantenimiento el plan de su gasto ordinario.</b> Que explique el exceso de {anio} y si seguirá "
        f"en {anio + 1}. Lo ejecuta el jefe de mantenimiento. Sale de los doce meses sobre "
        "el umbral.</li>"
        f"<li><b>Aprobar el presupuesto de {anio + 1} con ese plan.</b> Tomar los {eur(base)} del escenario base en "
        "lugar de la plantilla del presupuesto, ajustados a lo que diga el plan. Lo ejecuta "
        f"la dirección económico-financiera. Sale de los {eur(dif)} de diferencia.</li>"
        f"<li><b>Presupuestar la próxima recarga con los días reales.</b> Revisar los {dias_p} días previstos y el "
        "coste por día antes de presupuestarla. Lo ejecuta el jefe de mantenimiento. Sale "
        f"de los {eur(por_dias)} de los días de más.</li>"
        "<li><b>Adoptar el cierre mensual con los ficheros de SAP.</b> Cerrar cada mes con los ficheros que llegan, sin "
        "trabajo a mano. Lo ejecuta control de "
        f"gestión. Sale de los {n_meses} meses cerrados.</li></ol>")
    A["anexo"] = (
        "<h2>Anexo: trabajo realizado</h2><ul>"
        f"<li><b>Tablas:</b> los {n_meses} extractos mensuales de SAP, de {periodo}, con "
        f"{num(cifra(P, 'P1', 'apuntes_extracto'))} apuntes y sus maestros; la plantilla del presupuesto de {anio} y de "
        f"{anio + 1}; la operación mensual de la planta; la tabla de amortización fiscal.</li>"
        "<li><b>Pasos:</b> reconocimiento de los datos; calidad, sin correcciones, porque ninguna alerta cambiaba una "
        "respuesta; modelo de datos en Power BI, con Power Query; las mismas tablas en Python; las seis preguntas en "
        f"Python y en Power BI, con {n_cifras} cifras cuadradas al céntimo; el presupuesto de {anio + 1} en Excel con "
        f"fórmulas, con {num(celdas)} celdas cuadradas.</li>"
        "<li><b>Términos:</b> la recarga es la parada para cambiar el combustible, cada 18 meses. La plantilla del "
        "presupuesto es la hoja de Excel con la que la central presupuesta cada año, un mes por columna. El escenario "
        "base supone el cierre de la central en 2029 y el impuesto del 7 %. El presupuesto flexible ajusta el gasto que "
        "sigue a la producción a los MWh producidos. Enresa, la empresa pública de los residuos radiactivos, cobra por "
        "cada MWh. Una desviación pasa el umbral de explicación si supera a la vez el 5 % del presupuesto flexible y "
        "100.000 €.</li>"
        "<li><b>Consultas:</b><ul>"
        f"<li>¿Cuadra cada mes con SAP? Sí, los {n_meses}. El extracto suma {eur(total_ext)}: "
        f"{eur(total_ext - activ)} de gasto y {eur(activ)} de activaciones.</li>"
        f"<li>¿Están liquidados los proyectos? Sí: {con_saldo} de {elem} combinaciones de elemento y mes con saldo a fin "
        "de mes.</li>"
        f"<li>¿Cuántas desviaciones de {anio} pasan el umbral? {n_pasan} de {n_comb}. Se piden a su centro "
        f"{len(al_centro)}: doce de mantenimiento y una del impuesto del 7 %, en mayo. Las otras "
        f"{int(cifra(P, 'P3', 'con_la_recarga'))} van con la recarga.</li>"
        f"<li>¿Cambia el ajuste fiscal con el prorrateo por meses? Sube {g.numero(sub_aj, 2, ' €')}, pendiente de tres "
        "puntos fiscales abiertos.</li>"
        f"<li>¿Cuánto cuesta {anio + 1} en los otros escenarios? Prórroga, {eur(prorroga)}: toda la diferencia con el "
        f"base es amortización, que no sale de caja. Prórroga sin el impuesto del 7 %, {eur(sin_imp)}.</li></ul></li>"
        "<li><b>De dónde sale cada cifra:</b> informes/indicadores.json, con su segunda vía en Power BI (tabla de "
        f"comprobaciones), e informes/presupuesto_{anio + 1}.xlsx.</li>"
        "<li><b>Fuente externa:</b> [1] Organismo Internacional de Energía Atómica, glosario de PRIS: la energía "
        "perdida por alargar una parada programada está bajo el control de la dirección de la planta. Por eso los días "
        "de más cuentan como gestión.</li></ul>")
    return A


# =====================================================================================================================
# 4 · HTML y PDF
# =====================================================================================================================

ESTILO = """@page { size: A4; margin: 20mm; }
body { background: #ffffff; color: #0b0b0b; font-family: "Segoe UI", sans-serif; font-size: 11pt; line-height: 1.4; }
h1 { font-size: 18pt; font-weight: bold; } h2 { font-size: 14pt; font-weight: bold; } h3 { font-size: 12pt; font-weight: bold; }
ul { list-style: disc; } ol { list-style: decimal; } ul ul { list-style: circle; }
li { break-inside: avoid; }
.anexo { break-before: page; }"""


def montar_html(A):
    """El documento A4: el anexo, en página nueva."""
    cuerpo = "".join(v for k, v in A.items() if k != "anexo")
    return (f'<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Informe ejecutivo · Central Nuclear '
            f"Meridiana</title><style>{ESTILO}</style></head><body>{cuerpo}<section class=\"anexo\">{A['anexo']}"
            "</section></body></html>")


def imprimir_pdf():
    """Imprime el HTML a PDF con Edge sin ventana y espera a que el PDF exista y deje de crecer (patrón 07, §6)."""
    if RUTA_PDF.exists():
        RUTA_PDF.unlink()
    subprocess.run([str(EDGE), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={RUTA_PDF}", RUTA_HTML.resolve().as_uri()], check=False, capture_output=True)
    anterior = -1
    for _ in range(60):
        if RUTA_PDF.exists() and RUTA_PDF.stat().st_size == anterior and anterior > 0:
            return
        anterior = RUTA_PDF.stat().st_size if RUTA_PDF.exists() else -1
        time.sleep(0.5)
    raise Parada("Edge no dejó el PDF")


def textos_pdf():
    """El texto de cada página del PDF, con pypdf."""
    from pypdf import PdfReader
    return [p.extract_text() or "" for p in PdfReader(str(RUTA_PDF)).pages]


# =====================================================================================================================
# 5 · Ejecución
# =====================================================================================================================

def principal():
    """Lee, monta, comprueba, imprime y deja el JSON de lo comprobado. Devuelve el código de salida."""
    try:
        j, P, pres = leer()
        A = apartados(j, P, pres)
        texto = "".join(A.values())
        sin_jerga(texto)
        # El texto aprobado manda: cada cifra suya tiene que salir en el informe
        md = RUTA_TEXTO.read_text(encoding="utf-8").split("---", 2)[2]
        n_texto = cifras_del_texto_en_informe(md, texto)
        cuenta = contar_y_topar({k: v for k, v in A.items() if k in TOPES}, TOPES)
        cuenta["resumen"] += palabras(A["titulo"])
        contar_y_topar({"resumen": "x " * cuenta["resumen"]}, TOPES)
        RUTA_HTML.write_text(montar_html(A), encoding="utf-8")
        imprimir_pdf()
        paginas = textos_pdf()
        pagina_anexo = comprobar_paginas(paginas)
        partidas = vinetas_partidas(paginas, RUTA_HTML.read_text(encoding="utf-8"))
        if partidas:
            raise Parada(f"viñetas partidas entre dos páginas del PDF: {partidas}")
        salida = {"fecha_datos": j["fecha_datos"], "fecha_ejecucion": dt.datetime.now().replace(microsecond=0).isoformat(),
                  "palabras": cuenta, "topes": TOPES, "paginas": len(paginas), "pagina_del_anexo": pagina_anexo,
                  "cifras_del_texto_comprobadas": n_texto,
                  "artefactos": ["informes/informe_ejecutivo.html", "informes/informe_ejecutivo.pdf"], "estado": "OK"}
        RUTA_JSON.write_text(json.dumps(salida, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"OK: {len(paginas)} páginas, anexo en la {pagina_anexo}; palabras {cuenta}; {n_texto} cifras del texto")
        return 0
    except Parada as e:
        print(f"PARADO: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(principal())
