"""Pruebas de scripts/10_cuadro_de_mando.py, que escribe las páginas del cuadro de mando en el proyecto de Power BI.

No hablan con Power BI: leen el código del script, el TMDL del modelo y lo que el script escribe en una carpeta
temporal. Que las medidas den las cifras del informe lo comprueba la tabla `comprobaciones_cuadro` del modelo, que se
mira con Power BI abierto.

Cada guardia del script tiene su caso en rojo hecho a mano:
- A1: un texto fijo con un año, un mes o una cifra de miles para el script;
- A2: una tarjeta cuya medida no está en la tabla de comprobaciones para el script;
- A3: una medida que no está en el modelo para el script;
- A4: una página con cinco tarjetas o con tres gráficos para el script;
- A5: unos filtros fuera del orden de lo general a lo concreto paran el script;
- A6: las páginas del caso pasan las guardias con el modelo del caso;
- A7: escribir deja cuatro páginas en su orden, quita la página vacía y no toca nada más del informe;
- A8: el script no lleva ninguna comprobación con un sí escrito a mano.

Uso:
    python -W error tests/probar_10_cuadro_de_mando.py
Sale con 0 si todo pasa y con 1 si algo falla.
"""

import copy
import importlib.util
import json
import shutil
import sys
import tempfile
from pathlib import Path

CASO = Path(__file__).resolve().parents[1]
SCRIPT = CASO / "scripts" / "10_cuadro_de_mando.py"
FALLOS = []


def comprobar(condicion, caso):
    """Apunta un caso que falla y lo imprime."""
    if not condicion:
        FALLOS.append(caso)
        print("FALLA:", caso)


def cargar():
    """Carga el script como módulo, sin ejecutar su bloque principal."""
    spec = importlib.util.spec_from_file_location("cuadro_bajo_prueba", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def faltas(m, paginas, medidas=None, comprobadas=None):
    """Las faltas que encuentran las guardias del script con unas medidas y comprobaciones dadas."""
    medidas = m.medidas_del_modelo(m.TMDL_MEDIDAS) if medidas is None else medidas
    comprobadas = m.medidas_comprobadas(m.TMDL_COMPROBACIONES) if comprobadas is None else comprobadas
    return m.faltas(paginas, medidas, comprobadas)


def buscar(paginas, tipo):
    """El primer visual de un tipo, con su página."""
    for pagina in paginas:
        for v in pagina["visuales"]:
            if v["visual"]["visualType"] == tipo:
                return pagina, v
    raise AssertionError(f"no hay ningún visual {tipo}")


def parte_a(m):
    """Las guardias del script, cada una con su caso en rojo, y la escritura."""
    base = m.paginas()
    medidas = m.medidas_del_modelo(m.TMDL_MEDIDAS)
    comprobadas = m.medidas_comprobadas(m.TMDL_COMPROBACIONES)
    todas = {r for p in base for r in m.medidas_nombradas(p)}

    # A1 · Un texto fijo con un año, un mes o una cifra de miles
    for malo in ("El gasto de 2025", "El gasto de octubre", "Pasan 16 de 156", "Real de 457.343.219 €"):
        p = copy.deepcopy(base)
        _, v = buscar(p, "textbox")
        v["visual"]["objects"]["general"][0]["properties"]["paragraphs"][0]["textRuns"][0]["value"] = malo
        comprobar(any("texto fijo" in f for f in faltas(m, p, todas, todas)), f"A1 «{malo}» en un texto para el script")
    comprobar(m.cifra_escrita("Desviación: real menos presupuesto") is None, "A1 un texto sin cifras pasa")

    # A2 · Una tarjeta cuya medida no está en la tabla de comprobaciones
    p = copy.deepcopy(base)
    _, tarjeta = buscar(p, "cardVisual")
    medida = tarjeta["visual"]["query"]["queryState"]["Data"]["projections"][0]["field"]["Measure"]["Property"]
    comprobar(any("comprobaciones" in f for f in faltas(m, p, todas, todas - {medida})),
              f"A2 la tarjeta de «{medida}» sin su fila de comprobación para el script")

    # A3 · Una medida que no está en el modelo
    comprobar(any("no está en el modelo" in f for f in faltas(m, base, todas - {medida}, todas)),
              f"A3 «{medida}» fuera del modelo para el script")

    # A4 · Cinco tarjetas o tres gráficos en una página
    p = copy.deepcopy(base)
    pagina, tarjeta = buscar(p, "cardVisual")
    for i in range(2):
        otra = copy.deepcopy(tarjeta)
        otra["name"] = otra["name"][:-2] + f"9{i}"
        pagina["visuales"].append(otra)
    comprobar(any("tarjetas" in f for f in faltas(m, p, todas, todas)), "A4 cinco o seis tarjetas en una página paran")
    p = copy.deepcopy(base)
    pagina, grafico = buscar(p, "clusteredColumnChart")
    for i in range(2):
        otro = copy.deepcopy(grafico)
        otro["name"] = otro["name"][:-2] + f"8{i}"
        pagina["visuales"].append(otro)
    comprobar(any("gráficos" in f for f in faltas(m, p, todas, todas)), "A4 tres o más gráficos en una página paran")

    # A5 · Los filtros fuera de orden
    p = copy.deepcopy(base)
    segs = [v for v in p[0]["visuales"] if v["visual"]["visualType"] == "slicer"]
    segs[0]["position"]["x"], segs[-1]["position"]["x"] = segs[-1]["position"]["x"], segs[0]["position"]["x"]
    comprobar(any("filtros" in f for f in faltas(m, p, todas, todas)), "A5 los filtros fuera de orden paran")

    # A6 · Las páginas del caso, con el modelo del caso
    reales = faltas(m, base, medidas, comprobadas)
    comprobar(not reales, f"A6 las páginas del caso pasan las guardias con el modelo: {reales[:4]}")
    comprobar(len(base) == 4 and all(3 <= m.contar(p, "cardVisual") <= 4 for p in base),
              "A6 cuatro páginas con tres o cuatro tarjetas cada una")

    # A7 · La escritura, en una copia del informe
    with tempfile.TemporaryDirectory() as d:
        informe = Path(d) / "modelo.Report"
        shutil.copytree(m.INFORME, informe)
        (informe / "definition" / "pages" / "ReportSection").mkdir(parents=True, exist_ok=True)
        (informe / "definition" / "pages" / "ReportSection" / "page.json").write_text("{}", encoding="utf-8")
        report_antes = (informe / "definition" / "report.json").read_bytes()
        m.escribir(base, informe)
        orden = json.loads((informe / "definition" / "pages" / "pages.json").read_text(encoding="utf-8"))["pageOrder"]
        comprobar(orden == [p["id"] for p in base], f"A7 pages.json trae las cuatro páginas en su orden: {orden}")
        comprobar(not (informe / "definition" / "pages" / "ReportSection").exists(), "A7 la página vacía desaparece")
        comprobar((informe / "definition" / "report.json").read_bytes() == report_antes, "A7 report.json no cambia")
        escritos = sorted(informe.rglob("visual.json"))
        comprobar(len(escritos) == sum(len(p["visuales"]) for p in base), "A7 un visual.json por visual")

    # A9 · Lo que pidieron las revisiones del 03/12, aprobadas al pasarlas
    for p in base:
        anio = [v for v in p["visuales"] if v["visual"]["visualType"] == "slicer"
                and "Calendario.anio" in json.dumps(v["visual"]["query"])][0]
        comprobar("filterConfig" in anio, f"A9 {p['nombre']} se abre con un año elegido: sin él mezcla dos años")
        for v in p["visuales"]:
            if v["visual"]["visualType"] == "slicer":
                cab = v["visual"]["objects"]["header"][0]["properties"]
                comprobar("textSize" in cab and "textSize" in v["visual"]["objects"]["items"][0]["properties"],
                          f"A9 {p['nombre']}: el tamaño del filtro va en textSize, que es la propiedad que lee")
            if v["visual"]["visualType"] == "clusteredBarChart":
                comprobar("maxMarginFactor" in json.dumps(v["visual"]["objects"]["categoryAxis"]),
                          f"A9 {p['nombre']}: el eje de las barras deja sitio a las etiquetas largas")
    usadas = {p["nombre"]: m.medidas_nombradas(p) for p in base}
    comprobar("Gasto real con presupuesto €" in usadas["El gasto"],
              "A9 la tabla por partida compara el real de los mismos meses que el presupuesto")
    comprobar("Coste por MWh acumulado del año €" in usadas["Producción y coste por MWh"]
              and "Coste por MWh €" not in json.dumps([v for v in base[2]["visuales"]
                                                       if v["visual"]["visualType"] == "lineChart"]),
              "A9 la línea del coste por MWh es la acumulada del año (reglas de negocio §6)")
    comprobar({"Días de parada de la recarga", "Color de la desviación de la recarga"} <= usadas["La recarga"],
              "A9 la tabla de la recarga solo trae sus meses y la desviación en naranja si es desfavorable")

    # A11 · Versión 1.1: el puente, a quién se pide, la recarga y los colores
    todo = json.dumps(base, ensure_ascii=False)
    # La serie va en azul (G3) y el presupuesto en gris; naranja y verde, solo las desviaciones
    comprobar("#2a78d6" in todo and not any("Gris oscuro" in t for p in base for v in p["visuales"] for t in m.textos_fijos(v)),
              "A11 la serie en azul y el presupuesto en gris, como en las reglas de salida")
    comprobar("Puente del presupuesto al real €" in usadas["El gasto"] and "pasos_puente" in json.dumps(base[0]),
              "A11 la página 1 lleva el puente del presupuesto al real")
    tarj = {v["visual"]["query"]["queryState"]["Data"]["projections"][0]["field"]["Measure"]["Property"]: v
            for p in base for v in p["visuales"] if v["visual"]["visualType"] == "cardVisual"}
    for med, col in (("Desviación €", "Color de la desviación"),
                     ("Desviación frente al flexible €", "Color de la desviación frente al flexible"),
                     ("Desviación de la recarga €", "Color de la desviación de la recarga")):
        comprobar(col in json.dumps(tarj[med]["visual"]["objects"]["value"], ensure_ascii=False),
                  f"A11 la tarjeta «{med}» toma su color de «{col}», por su signo")
    comprobar("producir distinto" in json.dumps(tarj["Desviación frente al flexible €"], ensure_ascii=False),
              "A11 la tarjeta de la desviación frente al flexible dice que no lleva el efecto de producir distinto")
    textos4 = " ".join(t for v in base[3]["visuales"] for t in m.textos_fijos(v))
    comprobar("no tiene presupuesto" not in textos4 and "no repartido por meses" in textos4,
              "A11 la nota de la página 4 dice que la recarga anterior sí tiene presupuesto, sin repartir por meses")
    comprobar({"P4 Días presupuestados", "P4 Días reales", "P4 Eficiencia €", "P4 Coste por día €",
               "P4 Energía no producida MWh"} <= usadas["La recarga"],
              "A11 la página 4 da los días presupuestados y reales, el reparto y la energía no producida")
    tmdl = m.TMDL_MEDIDAS.read_text(encoding="utf-8")
    quien = tmdl[tmdl.find("measure 'A quién se pide'"):][:1500]
    comprobar("VALUES(desviaciones_ultimo_anio[centro_coste])" in quien,
              "A11 «A quién se pide» saca el centro de las combinaciones que pasan, para salir en las 16 filas")
    comprobar("ABS([P4 Eficiencia €] + VolDiasConSigno)" in tmdl, "A11 lo que depende de la gestión lleva los días de más en neto")
    import re as re_mod
    con_anio = re_mod.findall(r"measure '[^']*20\d\d[^']*'|displayFolder: .*20\d\d", tmdl)
    comprobar(not con_anio, f"A11 ninguna medida ni carpeta lleva el año en el nombre: {con_anio[:3]}")

    # A11 · UNION pide el mismo número de columnas en cada fila: dos filas sin «tolerancia» dejaron la tabla de
    # comprobaciones del cuadro sin calcular en Power BI (04/12/2026)
    filas_comp = [l for l in m.TMDL_COMPROBACIONES.read_text(encoding="utf-8").splitlines() if 'ROW("medida"' in l]
    sin_tol = [l.strip()[:60] for l in filas_comp if '"tolerancia"' not in l]
    comprobar(filas_comp and not sin_tol, f"A11 cada fila de comprobaciones_cuadro lleva sus seis columnas: {sin_tol}")

    # A11 · Ninguna tabla ni medida para con ERROR(): al actualizar, Power BI calcula las tablas cuando los parámetros
    # aún están vacíos y el error tumbaba la actualización entera (04/12/2026). Si falta un parámetro, lo dice la fila
    # «Parámetros del último año cerrado» de comprobaciones_cuadro
    tablas = m.TMDL_MEDIDAS.parent
    con_error = [f.name for f in tablas.glob("*.tmdl") if "ERROR(" in f.read_text(encoding="utf-8")]
    comprobar(not con_error, f"A11 ninguna tabla ni medida para la actualización con ERROR(): {con_error}")
    comprobar("Parámetros del último año cerrado" in m.TMDL_COMPROBACIONES.read_text(encoding="utf-8"),
              "A11 la tabla de comprobaciones avisa si faltan los parámetros del año")

    # A10 · Dos campos con el mismo nombre interno en un visual dan «Error al capturar los datos» (fallo visto en un cuadro anterior;
    # la tabla de la página 2 del 03/12, con la partida y el centro, los dos «nombre»)
    for p in base:
        for v in p["visuales"]:
            refs = [x for camino, x in m.recorrer(v) if camino[-1] == "nativeQueryRef"]
            comprobar(len(refs) == len(set(refs)), f"A10 {p['nombre']}/{v['name']}: nombres internos repetidos {refs}")
    p = copy.deepcopy(base)
    _, t = buscar(p, "tableEx")
    proy = t["visual"]["query"]["queryState"]["Values"]["projections"]
    proy[1]["nativeQueryRef"] = proy[0]["nativeQueryRef"]
    comprobar(any("nombre interno" in f for f in faltas(m, p, todas, todas)), "A10 un nombre interno repetido para el script")

    # A12 · Un rótulo de tarjeta o un subtítulo que no cabe sale cortado con «...»: en el PDF del 04/12 se cortaron el
    # de la tarjeta del flexible y el subtítulo del gráfico de la página 2. A 18 px caben unos 11 px por letra
    largos = [f for f in faltas(m, base, todas, todas) if "no cabe" in f]
    comprobar(not largos, f"A12 todos los rótulos y subtítulos caben: {largos}")
    p = copy.deepcopy(base)
    _, c = buscar(p, "cardVisual")
    c["visual"]["objects"]["label"][0]["properties"]["text"] = {"expr": {"Literal": {"Value": "'" + "x" * 60 + "'"}}}
    comprobar(any("no cabe" in f for f in faltas(m, p, todas, todas)), "A12 un rótulo de tarjeta de 60 letras para el script")
    p = copy.deepcopy(base)
    _, g = buscar(p, "clusteredBarChart")
    g["visual"]["visualContainerObjects"]["subTitle"][0]["properties"]["text"] = {
        "expr": {"Literal": {"Value": "'" + "x" * 120 + "'"}}}
    comprobar(any("no cabe" in f for f in faltas(m, p, todas, todas)), "A12 un subtítulo de 120 letras para el script")
    tabla2 = [v for v in base[1]["visuales"] if v["visual"]["visualType"] == "tableEx"][0]
    comprobar(tabla2["position"]["width"] >= 1140, "A12 la tabla de la página 2 deja sitio a «Director de administración»")

    # A8 · Ningún sí escrito a mano
    codigo = SCRIPT.read_text(encoding="utf-8")
    comprobar(m.buscar_si_escritos('x = {"paginas_ok": True}') != [], "A8 el buscador de síes escritos encuentra uno")
    comprobar(m.buscar_si_escritos(codigo) == [], f"A8 el script no lleva síes escritos: {m.buscar_si_escritos(codigo)}")


if __name__ == "__main__":
    if not SCRIPT.exists():
        print("FALLA: no existe", SCRIPT)
        sys.exit(1)
    parte_a(cargar())
    print(f"{len(FALLOS)} casos fallan" if FALLOS else "todas las pruebas pasan")
    sys.exit(1 if FALLOS else 0)
