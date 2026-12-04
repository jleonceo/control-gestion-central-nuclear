"""Cuadro de mando de la Central Nuclear Meridiana: las cuatro páginas del informe de Power BI, en PBIR.

Sigue assets/06_patron_cuadro_de_mando.md con esta forma: las páginas van en el
proyecto de Power BI y se escriben con Power BI cerrado. Cada página contesta una pregunta del seguimiento mensual que
pide el briefing: el gasto, las desviaciones, la producción y la recarga, con filtros de mes, centro, partida y proyecto.

El script no calcula cifras: las tarjetas, los gráficos y las tablas nombran medidas de la carpeta «07 Cuadro de mando»
de `_Medidas`. Antes de escribir nada, para si:
- un visual nombra una medida que no está en el modelo (el visual saldría vacío);
- una tarjeta nombra una medida que no está en la tabla `comprobaciones_cuadro`, que la cuadra con su cifra del informe;
- un texto fijo lleva un mes, un año, una fecha o una cifra de tres dígitos o más (se quedaría con el cierre de hoy);
- una página tiene menos de tres o más de cuatro tarjetas, o más de dos gráficos;
- los filtros de una página no van de lo general a lo concreto: año, mes, centro, partida y proyecto.

Lee: powerbi/control_gestion_central_nuclear.SemanticModel/definition/tables/_Medidas.tmdl y comprobaciones_cuadro.tmdl;
informes/indicadores.json, solo para su fecha_datos.
Deja: las páginas en powerbi/control_gestion_central_nuclear.Report/definition/pages/ (quita la página vacía) e informes/cuadro_de_mando.json.
No toca report.json ni el modelo. Prueba: tests/probar_10_cuadro_de_mando.py.

Uso:
    python -W error scripts/10_cuadro_de_mando.py
Sale con 0 si escribe y con 1 si para.
"""

import datetime as dt
import json
import re
import shutil
import sys
from pathlib import Path

# =====================================================================================================================
# 0 · Configuración
# =====================================================================================================================

CASO = Path(__file__).resolve().parents[1]
PBI = CASO / "powerbi"
INFORME = PBI / "control_gestion_central_nuclear.Report"
TABLAS = PBI / "control_gestion_central_nuclear.SemanticModel" / "definition" / "tables"
TMDL_MEDIDAS = TABLAS / "_Medidas.tmdl"
TMDL_COMPROBACIONES = TABLAS / "comprobaciones_cuadro.tmdl"
RUTA_IND = CASO / "informes" / "indicadores.json"
RUTA_JSON = CASO / "informes" / "cuadro_de_mando.json"

# El Python tiene que tener las versiones del entorno congelado del caso, esté donde esté instalado
sys.path.insert(0, str(Path(__file__).resolve().parent))
import entorno_del_caso  # noqa: E402

ESQUEMA_VISUAL = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.9.0/schema.json"
ESQUEMA_PAGINA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"
ESQUEMA_PAGINAS = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json"

# Colores (G3 y versión 1.1): azul la serie y gris el presupuesto, como antes; una desviación va
# en naranja si es desfavorable y en verde si es favorable, con el color que da su medida (el gris no)
AZUL, NARANJA, VERDE, GRIS, TINTA, SECUNDARIO = "#2a78d6", "#eb6834", "#1baf7a", "#898781", "#0b0b0b", "#52514e"
REJILLA, FONDO_TARJETA = "#e1e0d9", "#f3f3f1"

# Los filtros, de lo general a lo concreto (D8): el tiempo, el árbol de centros, la partida y el proyecto
ORDEN_FILTROS = ["Calendario.anio", "Calendario.mes", "dim_centro_coste.nombre", "dim_clase_coste.nombre",
                 "dim_elemento_pep.nombre_proyecto"]
GRAFICOS = {"clusteredColumnChart", "clusteredBarChart", "lineChart"}

# Un mes, un año desde 2020, una fecha con barras o una cifra de tres dígitos o más (con o sin punto de miles)
MESES = ("enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre"
         "|ene|feb|mar|abr|may|jun|jul|ago|sep|oct|nov|dic")
CIFRA = re.compile(rf"\b({MESES})\b|\b20[2-9]\d\b|\d{{1,2}}/\d{{1,2}}/\d{{2,4}}|\b\d{{1,3}}(\.\d{{3}})+\b|\b\d{{3,}}\b",
                   re.IGNORECASE)
# Lo que ocupa una letra de 18 px en un rótulo o un subtítulo, medido en el PDF del 04/12/2026
PX_POR_LETRA = 11
# Textos fijos con una cifra que no cambia con el cierre: la regla que la fija
EXCEPCIONES = {
    "Presupuesto flexible: el presupuesto con el gasto variable ajustado a los MWh producidos, sin el efecto de producir "
    "distinto. Una desviación se explica si pasa a la vez el 5 % del flexible y 100.000 €.":
        "el umbral de R1; cambia solo si cambia la regla",
}


class Parada(Exception):
    """El script para a propósito: una guardia salta antes de escribir."""


# =====================================================================================================================
# 1 · Lectura del modelo
# =====================================================================================================================

def medidas_del_modelo(tmdl):
    """Los nombres de las medidas de `_Medidas`, con o sin comillas en el TMDL."""
    nombres = set()
    for linea in tmdl.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\tmeasure (?:'((?:[^']|'')+)'|([^\s=]+))\s*=", linea)
        if m:
            nombres.add((m.group(1) or m.group(2)).replace("''", "'"))
    return nombres


def medidas_comprobadas(tmdl):
    """Las medidas que tienen su fila en la tabla `comprobaciones_cuadro`."""
    if not tmdl.exists():
        return set()
    return set(re.findall(r'ROW\("medida", "([^"]+)"', tmdl.read_text(encoding="utf-8")))


# =====================================================================================================================
# 2 · Piezas de PBIR (las de un cuadro de mando anterior, con sus fallos ya corregidos)
# =====================================================================================================================

def lit(v):
    """Un literal de formato, que va con expr (los de filtro van sin él)."""
    return {"expr": {"Literal": {"Value": v}}}


def color(c):
    """Un color sólido."""
    return {"solid": {"color": lit(f"'{c}'")}}


def color_de_medida(nombre):
    """Un color que da una medida, fila a fila."""
    return {"solid": {"color": {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": "_Medidas"}},
                                                     "Property": nombre}}}}}


def medida(nombre, rotulo=None):
    """La proyección de una medida de `_Medidas`."""
    p = {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": "_Medidas"}}, "Property": nombre}},
         "queryRef": f"_Medidas.{nombre}", "nativeQueryRef": nombre}
    if rotulo:
        p["displayName"] = rotulo
    return p


def columna(tabla, col, rotulo=None, activa=True):
    """La proyección de una columna; en las tablas va sin «active», que dejaría fuera las medidas."""
    p = {"field": {"Column": {"Expression": {"SourceRef": {"Entity": tabla}}, "Property": col}},
         "queryRef": f"{tabla}.{col}", "nativeQueryRef": col}
    if activa:
        p["active"] = True
    if rotulo:
        p["displayName"] = rotulo
    return p


def orden_columna(tabla, col):
    """Ordena por una columna, de menor a mayor."""
    return {"sort": [{"field": {"Column": {"Expression": {"SourceRef": {"Entity": tabla}}, "Property": col}},
                      "direction": "Ascending"}]}


def orden_medida(nombre, sentido="Descending"):
    """Ordena por una medida."""
    return {"sort": [{"field": {"Measure": {"Expression": {"SourceRef": {"Entity": "_Medidas"}}, "Property": nombre}},
                      "direction": sentido}]}


def filtro_en(nombre, tabla, col, valores):
    """Filtro por una lista de valores; los literales de filtro van sin expr (343 problemas en un cuadro de mando anterior)."""
    vals = [[{"Literal": {"Value": v if v.endswith("L") else f"'{v}'"}}] for v in valores]
    return {"filters": [{"name": nombre, "field": {"Column": {"Expression": {"SourceRef": {"Entity": tabla}},
                                                              "Property": col}},
                         "type": "Categorical",
                         "filter": {"Version": 2, "From": [{"Name": "c", "Entity": tabla, "Type": 0}],
                                    "Where": [{"Condition": {"In": {"Expressions": [{"Column": {
                                        "Expression": {"SourceRef": {"Source": "c"}}, "Property": col}}],
                                        "Values": vals}}}]},
                         "howCreated": "User"}]}


def contenedor(titulo=None, subtitulo=None, alt="", fondo=None):
    """Título de 24, subtítulo de 18, márgenes y texto alternativo; fondo gris claro si se pide."""
    fondo_props = {"show": lit("true" if fondo else "false")}
    if fondo:
        fondo_props |= {"color": color(fondo), "transparency": lit("0D")}
    o = {"background": [{"properties": fondo_props}],
         "border": [{"properties": {"show": lit("false")}}],
         "padding": [{"properties": {k: lit("12D") for k in ("top", "bottom", "left", "right")}}],
         "general": [{"properties": {"altText": lit(f"'{alt}'")}}]}
    if titulo:
        o["title"] = [{"properties": {"show": lit("true"), "text": lit(f"'{titulo}'"), "fontSize": lit("24D"),
                                      "bold": lit("true"), "titleWrap": lit("true"), "fontColor": color(TINTA)}}]
    else:
        o["title"] = [{"properties": {"show": lit("false")}}]
    if subtitulo:
        o["subTitle"] = [{"properties": {"show": lit("true"), "text": lit(f"'{subtitulo}'"), "fontSize": lit("18D"),
                                         "fontColor": color(SECUNDARIO)}}]
    return o


def visual(nombre, pos, cuerpo, filtros=None):
    """Un visual con su posición (x, y, ancho, alto y, si se da, el orden de tabulación)."""
    x, y, w, h, z = pos if len(pos) == 5 else (*pos, 1000)
    v = {"$schema": ESQUEMA_VISUAL, "name": nombre,
         "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z}, "visual": cuerpo}
    if filtros:
        v["filterConfig"] = filtros
    return v


def texto(nombre, pos, valor, tam, negrita=False, col=TINTA):
    """Cuadro de texto, sin marco."""
    return visual(nombre, pos, {
        "visualType": "textbox",
        "objects": {"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": valor, "textStyle": {
            "fontFamily": "Segoe UI Semibold" if negrita else "Segoe UI", "fontSize": f"{tam}px", "color": col}}],
            "horizontalTextAlignment": "left"}]}}]},
        "visualContainerObjects": {"background": [{"properties": {"show": lit("false")}}],
                                   "border": [{"properties": {"show": lit("false")}}],
                                   "padding": [{"properties": {k: lit("0D") for k in ("top", "bottom", "left", "right")}}]}})


def tarjeta(nombre, pos, m, rotulo, color_medida=None):
    """Tarjeta: cifra de 36 entera, como en las tablas, y rótulo de 18 sobre fondo gris claro. La cifra va en azul;
    si es una desviación, en el color que da su medida: naranja si es desfavorable y verde si es favorable."""
    valor = {"fontSize": lit("36D"), "fontColor": color_de_medida(color_medida) if color_medida else color(AZUL),
             "labelDisplayUnits": lit("1D")}
    return visual(nombre, pos, {
        "visualType": "cardVisual",
        "query": {"queryState": {"Data": {"projections": [medida(m)]}}},
        "objects": {"value": [{"properties": valor, "selector": {"id": "default"}}],
                    "label": [{"properties": {"show": lit("true"), "text": lit(f"'{rotulo}'"), "fontSize": lit("18D"),
                                              "fontColor": color(SECUNDARIO)}, "selector": {"id": "default"}}],
                    "outline": [{"properties": {"show": lit("false")}, "selector": {"id": "default"}}]},
        "visualContainerObjects": contenedor(alt=f"Tarjeta: {rotulo}", fondo=FONDO_TARJETA)})


def segmentador(nombre, pos, campo, cabecera, valores=None):
    """Segmentador desplegable con «Seleccionar todo»; con valores sale ya elegido (la selección visible vive en
    general.filter)."""
    tabla, col = campo.split(".")
    filtros = filtro_en(f"Filtro{nombre}", tabla, col, valores) if valores else None
    objetos = {"data": [{"properties": {"mode": lit("'Dropdown'")}}],
               "selection": [{"properties": {"selectAllCheckboxEnabled": lit("true")}}],
               # El segmentador lee el tamaño en textSize; con fontSize salía con la letra por defecto (revisión del 03/12)
               "header": [{"properties": {"show": lit("true"), "text": lit(f"'{cabecera}'"), "textSize": lit("16D")}}],
               "items": [{"properties": {"textSize": lit("16D")}}]}
    if valores:
        objetos["general"] = [{"properties": {"filter": {"filter": filtros["filters"][0]["filter"]}}}]
    return visual(nombre, pos, {
        "visualType": "slicer",
        "query": {"queryState": {"Values": {"projections": [columna(tabla, col)]}}},
        "objects": objetos,
        "visualContainerObjects": {"padding": [{"properties": {k: lit("8D") for k in ("top", "bottom", "left", "right")}}],
                                   "general": [{"properties": {"altText": lit(f"'Filtro de {cabecera.lower()}'")}}]}},
        filtros)


def ejes(etiquetas=True):
    """Ejes legibles, sin cuadrícula vertical y con la horizontal tenue; leyenda arriba."""
    o = {"categoryAxis": [{"properties": {"show": lit("true"), "fontSize": lit("16D"), "showAxisTitle": lit("false"),
                                          "gridlineShow": lit("false"), "axisType": lit("'Categorical'")}}],
         "valueAxis": [{"properties": {"show": lit("true"), "fontSize": lit("16D"), "showAxisTitle": lit("false"),
                                       "gridlineShow": lit("true"), "gridlineColor": color(REJILLA),
                                       "gridlineThickness": lit("1D")}}],
         "legend": [{"properties": {"show": lit("true"), "position": lit("'Top'"), "fontSize": lit("16D")}}],
         "general": [{"properties": {"responsive": lit("false")}}]}
    if etiquetas:
        o["labels"] = [{"properties": {"show": lit("true"), "fontSize": lit("14D"), "color": color(TINTA),
                                       "labelDisplayUnits": lit("1D")}}]
    return o


def grafico(nombre, pos, tipo, categoria, series, titulo, subtitulo, alt, colores=None, color_medida=None,
            ordenar=None, leyenda=True, etiquetas=True):
    """Gráfico de columnas, barras o líneas; el color de cada serie, o de cada barra si lo da una medida."""
    q = {"queryState": {"Category": {"projections": [categoria]}, "Y": {"projections": series}}}
    if ordenar:
        q["sortDefinition"] = ordenar
    obj = ejes(etiquetas)
    # En las barras, el eje de las categorías deja sitio a los nombres largos («Mantenimiento en parada», revisión)
    if tipo == "clusteredBarChart":
        obj["categoryAxis"][0]["properties"]["maxMarginFactor"] = lit("55L")
    if not leyenda:
        obj["legend"] = [{"properties": {"show": lit("false")}}]
    if colores:
        obj["dataPoint"] = [{"properties": {"fill": color(c)}, "selector": {"metadata": s["queryRef"]}}
                            for s, c in zip(series, colores)]
    if color_medida:
        obj["dataPoint"] = [{"properties": {"fill": color_de_medida(color_medida)},
                             "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}]
    return visual(nombre, pos, {"visualType": tipo, "query": q, "objects": obj,
                                "visualContainerObjects": contenedor(titulo, subtitulo, alt)})


def tabla(nombre, pos, filas, valores, titulo, subtitulo, alt, ordenar=None, totales=True, color_fila=None):
    """Tabla con letra de 16, sin «active» en las columnas; el color de una columna, fila a fila, va en values con
    dataViewWildcard (en columnFormatting saldría todo de un color)."""
    # Dos columnas con el mismo nombre interno dan «Error al capturar los datos» (la partida y el centro se llaman
    # los dos «nombre»): la segunda lleva delante su tabla
    vistos = set()
    for f in filas:
        f.pop("active", None)
        if f["nativeQueryRef"] in vistos:
            f["nativeQueryRef"] = f["queryRef"].replace(".", "_")
        vistos.add(f["nativeQueryRef"])
    q = {"queryState": {"Values": {"projections": filas + valores}}}
    if ordenar:
        q["sortDefinition"] = ordenar
    obj = {"columnHeaders": [{"properties": {"fontSize": lit("16D"), "wordWrap": lit("true")}}],
           "values": [{"properties": {"fontSize": lit("16D")}}],
           "total": [{"properties": {"totals": lit("true" if totales else "false"), "fontSize": lit("16D")}}]}
    if color_fila:
        m, c = color_fila
        obj["values"].append({"properties": {"fontColor": color_de_medida(c)},
                              "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}],
                                           "metadata": f"_Medidas.{m}"}})
    return visual(nombre, pos, {"visualType": "tableEx", "query": q, "objects": obj,
                                "visualContainerObjects": contenedor(titulo, subtitulo, alt)})


# =====================================================================================================================
# 3 · Las cuatro páginas
# =====================================================================================================================

MES = columna("Calendario", "primer_dia_mes", "Mes")
ORDEN_MES = orden_columna("Calendario", "primer_dia_mes")
ANIO_CON_PRESUPUESTO = ["2025L"]          # el único año cerrado con presupuesto (reglas de negocio §5)
RECARGA_CON_PRESUPUESTO = ["Recarga de 2025"]


def titulo(n, t):
    """El título de la página, que dice de qué trata sin cifras que caduquen."""
    return texto(n, (32, 16, 1856, 56), t, 32, negrita=True)


def filtros(p, campos, valores=None):
    """La fila de filtros, en el orden de ORDEN_FILTROS; los valores, los que salen elegidos al abrir."""
    cabeceras = {"Calendario.anio": "Año", "Calendario.mes": "Mes del año", "dim_centro_coste.nombre": "Centro de coste",
                 "dim_clase_coste.nombre": "Partida", "dim_elemento_pep.nombre_proyecto": "Proyecto"}
    anchos = {"Calendario.anio": 220, "Calendario.mes": 220, "dim_centro_coste.nombre": 420,
              "dim_clase_coste.nombre": 560, "dim_elemento_pep.nombre_proyecto": 420}
    valores = valores or {}
    v, x = [], 32
    for i, campo in enumerate(campos):
        v.append(segmentador(f"{p}{20 + i:02d}", (x, 80, anchos[campo], 80, 2000 + i), campo, cabeceras[campo],
                             valores.get(campo)))
        x += anchos[campo] + 16
    return v


def tarjetas(p, lista):
    """Las tarjetas de una página, en una fila de cuatro del mismo ancho."""
    return [tarjeta(f"{p}{10 + i:02d}", (32 + i * 468, 176, 452, 128, 3000 + i), m, r, a)
            for i, (m, r, a) in enumerate(lista)]


def pagina_gasto(p):
    """¿Cómo va el gasto frente al presupuesto?"""
    v = [titulo(p + "01", "El gasto de la central frente a su presupuesto")]
    v += filtros(p, ORDEN_FILTROS[:4], {"Calendario.anio": ANIO_CON_PRESUPUESTO})
    v += tarjetas(p, [("Gasto real €", "Gasto real (€)", None), ("Presupuesto €", "Presupuesto (€)", None),
                      ("Desviación €", "Desviación (€; positiva, desfavorable)", "Color de la desviación"),
                      ("Ejecución del presupuesto", "Ejecución del presupuesto", None)])
    v.append(texto(p + "02", (32, 316, 1856, 36),
                   "Gasto: los apuntes a los tres centros de coste. Solo el último año cerrado tiene presupuesto, así "
                   "que la desviación compara esos meses.", 18, col=SECUNDARIO))
    # El puente del presupuesto al real (versión 1.1): lo que separa la tarjeta del presupuesto de la del real, paso a paso.
    # Barras y no cascada: en la cascada el presupuesto de partida salía como subida, en el color de lo desfavorable
    v.append(grafico(p + "03", (32, 360, 900, 704), "clusteredBarChart",
                     columna("pasos_puente", "paso", "Paso"),
                     [medida("Puente del presupuesto al real €", "Importe")],
                     "Del presupuesto al real: qué explica la desviación",
                     "En €. Suman la desviación. Naranja: sube el gasto · verde: lo baja",
                     "Gráfico de barras: la desviación partida en producir distinto de lo previsto, el precio de las "
                     "partidas que siguen a los MWh, la recarga y los gastos fijos",
                     color_medida="Color del paso del puente", ordenar=orden_columna("pasos_puente", "orden"),
                     leyenda=False))
    # El real de los mismos meses que el presupuesto: sin filtro de año, el real de dos años no se compara con uno
    v.append(tabla(p + "04", (948, 360, 940, 704), [columna("dim_clase_coste", "nombre", "Partida")],
                   [medida("Gasto real con presupuesto €", "Real"), medida("Presupuesto €", "Presupuesto"),
                    medida("Desviación €", "Desviación")],
                   "Gasto y presupuesto por partida", "En €. Desviación en naranja si es desfavorable y en verde si es favorable",
                   "Tabla por partida: gasto real, presupuesto y desviación",
                   ordenar=orden_medida("Gasto real con presupuesto €"),
                   color_fila=("Desviación €", "Color de la desviación")))
    return "El gasto", v


def pagina_desviaciones(p):
    """¿Qué desviaciones pasan el umbral y a quién se piden?"""
    v = [titulo(p + "01", "Las desviaciones frente al presupuesto flexible y a quién se piden")]
    v += filtros(p, ORDEN_FILTROS[:4], {"Calendario.anio": ANIO_CON_PRESUPUESTO})
    # La desviación frente al flexible no es la de la página 1: no lleva lo que cambió el gasto por producir distinto.
    # El rótulo lo dice corto, porque el largo salía cortado en el PDF del 04/12; la nota de debajo lo explica entero
    v += tarjetas(p, [("Desviación frente al flexible €", "Desviación sin producir distinto (€)",
                       "Color de la desviación frente al flexible"),
                      ("Combinaciones revisadas", "Partida, centro y mes revisados", None),
                      ("Sobre el umbral", "Pasan el umbral", None),
                      ("Sobre el umbral, a sus responsables", "Se piden a su responsable", None)])
    v.append(texto(p + "02", (32, 316, 1856, 36), list(EXCEPCIONES)[0], 18, col=SECUNDARIO))
    # La tabla lleva siete columnas: con 940 px la desviación quedaba detrás de la barra (revisión del 03/12)
    # 700 px y no 760: la tabla necesita 1.140 para «Director de administración» sin barra de desplazamiento (PDF del 04/12)
    v.append(grafico(p + "03", (32, 360, 700, 704), "clusteredBarChart", columna("dim_clase_coste", "nombre", "Partida"),
                     [medida("Desviación frente al flexible €", "Desviación frente al flexible")],
                     "Desviación frente al flexible por partida",
                     "En €. En color si pasa el umbral: naranja sube, verde baja",
                     "Gráfico de barras: desviación frente al flexible de cada partida; en color, las que tienen alguna "
                     "desviación que pasa el umbral", color_medida="Color del umbral",
                     ordenar=orden_medida("Desviación frente al flexible €"), leyenda=False))
    # Sin la columna del centro: el responsable ya lo dice, y con ella «A quién se pide» no cabía (captura del 03/12)
    v.append(tabla(p + "04", (748, 360, 1140, 704),
                   [columna("dim_clase_coste", "nombre", "Partida"), MES | {}],
                   [medida("Real sobre el umbral €", "Real"), medida("Flexible sobre el umbral €", "Flexible"),
                    medida("Desviación sobre el umbral €", "Desviación"), medida("A quién se pide", "A quién se pide")],
                   "Las desviaciones que pasan el umbral",
                   "En €. Las de la recarga se explican en su proyecto",
                   "Tabla de las desviaciones que pasan el umbral por partida, centro y mes, con a quién se piden",
                   ordenar=orden_medida("Desviación sobre el umbral €"), totales=False))
    return "Las desviaciones", v


def pagina_produccion(p):
    """¿Cuánto se produjo y cuánto cuesta el MWh?"""
    v = [titulo(p + "01", "La producción de la central y el coste de cada MWh")]
    # Con un año elegido: sin él, los MWh producidos de dos años salían junto a los presupuestados de uno (revisión)
    v += filtros(p, ORDEN_FILTROS[:4], {"Calendario.anio": ANIO_CON_PRESUPUESTO})
    v += tarjetas(p, [("MWh producidos", "MWh producidos", None), ("MWh presupuestados", "MWh presupuestados", None),
                      ("Factor de carga", "Factor de carga", None), ("Coste por MWh €", "Coste por MWh (€)", None)])
    v.append(texto(p + "02", (32, 316, 1856, 36),
                   "La producción es de toda la central: no cambia con el centro ni con la partida. Un mes entero en "
                   "parada no tiene coste por MWh.", 18, col=SECUNDARIO))
    v.append(grafico(p + "03", (32, 360, 1856, 352), "clusteredColumnChart", MES,
                     [medida("MWh producidos", "Producidos"), medida("MWh presupuestados", "Presupuestados")],
                     "MWh producidos y presupuestados de cada mes",
                     "Azul: producidos · gris: presupuestados, solo del último año cerrado",
                     "Gráfico de columnas: MWh producidos y presupuestados de cada mes cerrado",
                     colores=[AZUL, GRIS], ordenar=ORDEN_MES, etiquetas=False))
    # El acumulado del año (reglas de negocio §6): el de cada mes se disparaba en los meses de recarga y aplastaba la línea
    v.append(grafico(p + "04", (32, 720, 1856, 344), "lineChart", MES,
                     [medida("Coste por MWh acumulado del año €", "Coste por MWh acumulado")],
                     "Coste por MWh acumulado del año",
                     "En €: el gasto del año hasta cada mes entre sus MWh. El de cada mes suelto se dispara en los meses "
                     "de recarga, que producen poco",
                     "Gráfico de líneas: coste por MWh acumulado del año hasta cada mes cerrado",
                     colores=[AZUL], ordenar=ORDEN_MES, leyenda=False, etiquetas=False))
    return "Producción y coste por MWh", v


def pagina_recarga(p):
    """¿Cuánto se desvió la recarga?"""
    v = [titulo(p + "01", "La recarga: su coste frente al presupuesto")]
    v += filtros(p, [ORDEN_FILTROS[0], ORDEN_FILTROS[1], ORDEN_FILTROS[4]],
                 {"Calendario.anio": ANIO_CON_PRESUPUESTO, "dim_elemento_pep.nombre_proyecto": RECARGA_CON_PRESUPUESTO})
    v += tarjetas(p, [("Coste de la recarga €", "Coste de la recarga (€)", None),
                      ("Presupuesto de la recarga €", "Presupuesto (€)", None),
                      ("Desviación de la recarga €", "Desviación (€; positiva, desfavorable)",
                       "Color de la desviación de la recarga"),
                      ("Días de parada", "Días de parada de la central", None)])
    # La recarga anterior sí tiene presupuesto de proyecto; lo que no tiene es su reparto por meses (versión 1.1)
    v.append(texto(p + "02", (32, 316, 1856, 36),
                   "Coste: los trabajos de la recarga cargados a su proyecto, que no lleva centro de coste. La recarga "
                   "anterior tiene presupuesto de proyecto, no repartido por meses: no se compara mes a mes.", 18,
                   col=SECUNDARIO))
    v.append(grafico(p + "03", (32, 360, 900, 704), "clusteredBarChart",
                     columna("dim_elemento_pep", "nombre_elemento", "Elemento"),
                     [medida("Coste de la recarga €", "Coste"), medida("Presupuesto de la recarga €", "Presupuesto")],
                     "Coste y presupuesto por elemento del proyecto", "En €. Azul: coste · gris: presupuesto",
                     "Gráfico de barras: coste y presupuesto de cada elemento del proyecto de la recarga",
                     colores=[AZUL, GRIS]))
    v.append(tabla(p + "04", (948, 360, 940, 380), [MES | {}],
                   # Solo los meses con coste de la recarga y la desviación en naranja si es desfavorable (revisión)
                   [medida("Coste de la recarga €", "Coste"), medida("Presupuesto de la recarga €", "Presupuesto"),
                    medida("Desviación de la recarga €", "Desviación"),
                    medida("Días de parada de la recarga", "Días de parada")],
                   "Coste y presupuesto de cada mes", "En €, con los días de parada de la central",
                   "Tabla por mes: coste y presupuesto de la recarga, desviación y días de parada",
                   ordenar=ORDEN_MES,
                   color_fila=("Desviación de la recarga €", "Color de la desviación de la recarga")))
    # La desviación de la recarga del último año partida en días de más y coste por día, con los días presupuestados al
    # lado de los reales y la energía que no se produjo (versión 1.1). Son las cifras del informe: no cambian con los filtros
    v.append(tabla(p + "05", (948, 756, 940, 308), [],
                   [medida("P4 Días presupuestados", "Días previstos"), medida("P4 Días reales", "Días reales"),
                    medida("P4 Eficiencia €", "Días de más (€)"), medida("P4 Coste por día €", "Coste por día (€)"),
                    medida("P4 Energía no producida MWh", "MWh no producidos")],
                   "La desviación de la recarga partida", "No cambia con los filtros. La energía no producida no es gasto",
                   "Tabla: días presupuestados y reales, la desviación por los días de más y por el coste por día, y la "
                   "energía que no se produjo", totales=False))
    return "La recarga", v


def paginas():
    """Las cuatro páginas en su orden, cada una con su identificador, su nombre y sus visuales."""
    lista = []
    for i, f in enumerate([pagina_gasto, pagina_desviaciones, pagina_produccion, pagina_recarga], start=1):
        nombre, visuales = f(f"c71v{i}".ljust(18, "0"))
        lista.append({"id": f"c71p{i}".ljust(20, "0"), "nombre": nombre, "visuales": visuales})
    return lista


# =====================================================================================================================
# 4 · Guardias, antes de escribir
# =====================================================================================================================

def recorrer(x, camino=()):
    """Todos los valores de un JSON con su camino de claves."""
    if isinstance(x, dict):
        for k, v in x.items():
            yield from recorrer(v, camino + (k,))
    elif isinstance(x, list):
        for v in x:
            yield from recorrer(v, camino)
    else:
        yield camino, x


def textos_fijos(vis):
    """Los textos que el lector ve escritos en el visual: cuadros de texto, rótulos de columna, títulos, subtítulos,
    rótulos de tarjeta y textos alternativos."""
    for camino, valor in recorrer(vis):
        if not isinstance(valor, str):
            continue
        if camino[-1] == "value" and "textRuns" in camino or camino[-1] == "displayName":
            yield valor
        elif camino[-1] == "Value" and valor.startswith("'") and any(
                k in camino for k in ("title", "subTitle", "label", "altText", "text", "header")):
            yield valor.strip("'")


def textos_que_no_caben(vis):
    """Los rótulos de tarjeta y los subtítulos más largos que su visual: salen cortados con «...». Con la letra de 18
    caben unas 11 px por letra, medido en el PDF del 04/12/2026; se dejan 20 px de margen."""
    ancho = vis["position"]["width"]
    cabe = int((ancho - 20) / PX_POR_LETRA)
    largos = []
    for camino, valor in recorrer(vis):
        if (isinstance(valor, str) and camino[-1] == "Value" and valor.startswith("'") and "text" in camino
                and ("subTitle" in camino or (vis["visual"]["visualType"] == "cardVisual" and "label" in camino))):
            if len(valor.strip("'")) > cabe:
                largos.append(valor.strip("'"))
    return largos


def cifra_escrita(t):
    """La cifra que caduca escrita en un texto, o None."""
    if t in EXCEPCIONES:
        return None
    m = CIFRA.search(t)
    return m.group(0) if m else None


def medidas_nombradas(pagina):
    """Las medidas que nombran los visuales de una página."""
    return {valor for v in pagina["visuales"] for camino, valor in recorrer(v) if camino[-2:] == ("Measure", "Property")}


def contar(pagina, tipo):
    """Visuales de un tipo en una página; «graficos» cuenta los tres tipos de gráfico."""
    tipos = GRAFICOS if tipo == "graficos" else {tipo}
    return sum(1 for v in pagina["visuales"] if v["visual"]["visualType"] in tipos)


def faltas(lista, medidas, comprobadas):
    """Todo lo que impide escribir las páginas, en frases."""
    malas = []
    nombres = [v["name"] for p in lista for v in p["visuales"]]
    if len(nombres) != len(set(nombres)) or any(len(n) != 20 for n in nombres):
        malas.append("los nombres de los visuales no son únicos de 20 caracteres")
    for p in lista:
        for m in sorted(medidas_nombradas(p) - medidas):
            malas.append(f"{p['nombre']}: nombra la medida «{m}», que no está en el modelo")
        for v in p["visuales"]:
            refs = [x for camino, x in recorrer(v) if camino[-1] == "nativeQueryRef"]
            if len(refs) != len(set(refs)):
                malas.append(f"{p['nombre']}: el visual {v['name']} repite un nombre interno de campo: {refs}")
            if v["visual"]["visualType"] == "cardVisual":
                m = v["visual"]["query"]["queryState"]["Data"]["projections"][0]["field"]["Measure"]["Property"]
                if m not in comprobadas:
                    malas.append(f"{p['nombre']}: la tarjeta de «{m}» no está en la tabla de comprobaciones")
            for t in textos_que_no_caben(v):
                malas.append(f"{p['nombre']}: el texto «{t}» no cabe en su visual de {v['position']['width']} px")
            for t in textos_fijos(v):
                c = cifra_escrita(t)
                if c:
                    malas.append(f"{p['nombre']}: el texto fijo «{t}» lleva «{c}»")
        n = contar(p, "cardVisual")
        if not 3 <= n <= 4:
            malas.append(f"{p['nombre']}: tiene {n} tarjetas y van de tres a cuatro")
        if contar(p, "graficos") > 2:
            malas.append(f"{p['nombre']}: tiene {contar(p, 'graficos')} gráficos y van como mucho dos")
        segs = sorted((v for v in p["visuales"] if v["visual"]["visualType"] == "slicer"), key=lambda v: v["position"]["x"])
        campos = [v["visual"]["query"]["queryState"]["Values"]["projections"][0]["queryRef"] for v in segs]
        if [c for c in ORDEN_FILTROS if c in campos] != campos:
            malas.append(f"{p['nombre']}: los filtros no van de lo general a lo concreto: {campos}")
    return malas


def buscar_si_escritos(codigo):
    """Líneas que escriben una comprobación con su sí puesto a mano."""
    patron = re.compile(r"[\"'][a-z_]+_ok[\"']\s*:\s*True\b")
    return [linea.strip() for linea in codigo.splitlines() if patron.search(linea)]


# =====================================================================================================================
# 5 · Escritura
# =====================================================================================================================

def escribir_json(ruta, dato):
    """Un JSON en UTF-8, con su carpeta."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(dato, ensure_ascii=False, indent=2), encoding="utf-8")


def escribir(lista, informe):
    """Escribe las páginas en `informe` y quita las que no son suyas (la página vacía); no toca report.json."""
    carpeta = informe / "definition" / "pages"
    nuevas = {p["id"] for p in lista}
    for vieja in carpeta.iterdir():
        if vieja.is_dir() and vieja.name not in nuevas:
            shutil.rmtree(vieja)
    for p in lista:
        destino = carpeta / p["id"]
        if destino.exists():
            shutil.rmtree(destino)
        escribir_json(destino / "page.json", {
            "$schema": ESQUEMA_PAGINA, "name": p["id"], "displayName": p["nombre"], "displayOption": "FitToPage",
            "height": 1080, "width": 1920,
            "objects": {"background": [{"properties": {"color": color("#FFFFFF"), "transparency": lit("0D")}}]}})
        for v in p["visuales"]:
            escribir_json(destino / "visuals" / v["name"] / "visual.json", v)
    escribir_json(carpeta / "pages.json", {"$schema": ESQUEMA_PAGINAS, "pageOrder": [p["id"] for p in lista],
                                           "activePageName": lista[0]["id"]})


def principal():
    """Comprueba el intérprete, monta las páginas, pasa las guardias y escribe. Devuelve el código de salida."""
    entorno_del_caso.avisar()
    try:
        lista = paginas()
        malas = faltas(lista, medidas_del_modelo(TMDL_MEDIDAS), medidas_comprobadas(TMDL_COMPROBACIONES))
        if malas:
            raise Parada("; ".join(malas))
        fecha = json.loads(RUTA_IND.read_text(encoding="utf-8"))["fecha_datos"]
    except (Parada, OSError, KeyError) as e:
        print(f"PARADO: {e}")
        return 1
    escribir(lista, INFORME)
    escribir_json(RUTA_JSON, {
        "fecha_datos": fecha, "fecha_ejecucion": dt.datetime.now().replace(microsecond=0).isoformat(),
        "paginas": [{"nombre": p["nombre"], "visuales": len(p["visuales"]), "tarjetas": contar(p, "cardVisual"),
                     "graficos": contar(p, "graficos"), "medidas": sorted(medidas_nombradas(p))} for p in lista],
        "estado": "OK"})
    for p in lista:
        print(f"{p['nombre']}: {len(p['visuales'])} visuales, {contar(p, 'cardVisual')} tarjetas, "
              f"{contar(p, 'graficos')} gráficos, {len(medidas_nombradas(p))} medidas")
    print(f"OK: {len(lista)} páginas escritas en {INFORME.relative_to(CASO).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
