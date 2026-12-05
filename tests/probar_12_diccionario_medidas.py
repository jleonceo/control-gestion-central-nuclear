"""Prueba de scripts/12_diccionario_medidas.py: el diccionario de las medidas sale del modelo de Power BI.

Qué prueba, con un modelo pequeño escrito aquí:
- lee cada medida con su nombre, su carpeta, su descripción, su fórmula de una línea o de varias y su formato;
- separa de la descripción la cifra del JSON que rehace («JSON: P4 dias_reales.»);
- lee qué cifra del JSON compara cada medida en comprobaciones_indicadores y qué medidas usa comprobaciones_cuadro;
- el diccionario lleva cada medida una vez, con su cifra de Python y la diferencia con Power BI si se le da;
- el recuento del diccionario sale de las medidas leídas, no de un número escrito;
- para si una comprobación nombra una medida que no está en el modelo, o si una medida no tiene carpeta.

Uso: python -W error tests/probar_12_diccionario_medidas.py
Sale con 0 si todo pasa y con 1 si falla algo, y dice qué.
"""
import importlib.util
import sys
from pathlib import Path

CASO = Path(__file__).resolve().parents[1]
MODULO = CASO / "scripts" / "12_diccionario_medidas.py"
FALLOS = []

MEDIDAS = """/// Tabla que solo guarda las medidas.
table _Medidas
\tlineageTag: x

\t/// Meses cerrados del Calendario (R8). JSON: P1 meses.
\tmeasure 'P1 Meses' = COUNTROWS(VALUES(Calendario[mes])) + 0
\t\tformatString: 0
\t\tdisplayFolder: P1 Cierre del mes
\t\tlineageTag: a

\t/// Días de más por 24 horas (R7, reglas 1.8).
\t/// Segunda línea de la descripción. JSON: P4 energia_no_producida_mwh.
\tmeasure 'P4 Energía no producida MWh' =
\t\t\tVAR Anio = 2025
\t\t\tRETURN Anio * 24
\t\tformatString: #,0
\t\tdisplayFolder: P4 Recarga del último año
\t\tlineageTag: b

\t/// Cuadro de mando. Color de la desviación: naranja si sube el gasto.
\tmeasure 'Color de la desviación' = IF([P1 Meses] > 0, "#eb6834", "#1baf7a")
\t\tdisplayFolder: 07 Cuadro de mando
\t\tlineageTag: c
"""

INDICADORES = """\tpartition comprobaciones_indicadores = calculated
\t\tsource =
\t\t\t\tDATATABLE("pregunta", STRING, "cifra", STRING, "medida", STRING, {
\t\t\t\t{"P1", "meses", "P1 Meses"},
\t\t\t\t{"P4", "energia_no_producida_mwh", "P4 Energía no producida MWh"}
\t\t\t\t})
"""

CUADRO = """\t\t\t\tROW("medida", "Color de la desviación", "filtro", "sin filtro", "valor_cuadro", 1),
\t\t\t\tROW("medida", "Gasto real €", "filtro", "sin filtro", "valor_cuadro", 1),
"""

JSON = {"preguntas": [
    {"id": "P1", "cifras": [{"nombre": "meses", "valor": 24, "unidad": "meses"}]},
    {"id": "P4", "cifras": [{"nombre": "energia_no_producida_mwh", "valor": 151200.0, "unidad": "MWh"}]}]}


def comprobar(condicion, caso):
    """Apunta un caso que falla."""
    if not condicion:
        FALLOS.append(caso)
        print("FALLA:", caso)


def cargar():
    """El módulo, cargado desde su fichero, sin ejecutar su trabajo."""
    spec = importlib.util.spec_from_file_location("diccionario_medidas", MODULO)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def probar():
    """Los casos de la cabecera."""
    m = cargar()
    medidas = m.leer_medidas(MEDIDAS)
    nombres = [x["nombre"] for x in medidas]
    comprobar(nombres == ["P1 Meses", "P4 Energía no producida MWh", "Color de la desviación"], f"las tres medidas: {nombres}")
    p4 = medidas[1]
    comprobar(p4["carpeta"] == "P4 Recarga del último año", "la carpeta")
    comprobar(p4["formato"] == "#,0", "el formato")
    comprobar(p4["formula"] == "VAR Anio = 2025\nRETURN Anio * 24", f"la fórmula de varias líneas: {p4['formula']!r}")
    comprobar(medidas[0]["formula"] == "COUNTROWS(VALUES(Calendario[mes])) + 0", "la fórmula de una línea")
    comprobar(p4["descripcion"] == "Días de más por 24 horas (R7, reglas 1.8). Segunda línea de la descripción.",
              f"la descripción sin la cifra del JSON: {p4['descripcion']!r}")
    comprobar(p4["cifra_json"] == ("P4", "energia_no_producida_mwh"), "la cifra del JSON de la descripción")
    comprobar(medidas[2]["cifra_json"] is None and medidas[2]["formato"] is None, "sin JSON ni formato")
    comprobar(m.reglas_citadas(p4["descripcion"]) == ["R7", "reglas 1.8"], "las reglas que cita")

    mapa = m.leer_comprobaciones_indicadores(INDICADORES)
    comprobar(mapa == {"P1 Meses": ("P1", "meses"), "P4 Energía no producida MWh": ("P4", "energia_no_producida_mwh")},
              f"el mapa de comprobaciones_indicadores: {mapa}")
    cuadro = m.leer_comprobaciones_cuadro(CUADRO)
    comprobar(cuadro == ["Color de la desviación", "Gasto real €"], f"las medidas de comprobaciones_cuadro: {cuadro}")

    python = m.cifras_python(JSON)
    texto = m.diccionario(medidas, mapa, cuadro, python, {"P1 Meses": 24.0, "P4 Energía no producida MWh": 151200.5},
                          fecha="2026-12-04")
    comprobar(texto.count("\n### `P4 Energía no producida MWh`\n") == 1, "una ficha por medida")
    # El título de la ficha es el nombre literal de la medida entre acentos graves: un nombre con coma
    # («P5 Subida, el resto») no se lee como un título partido
    con_coma = [dict(medidas[0], nombre="P5 Subida, el resto")]
    comprobar("\n### `P5 Subida, el resto`\n" in m.diccionario(con_coma, {}, [], python, None, fecha="2026-12-04"),
              "el nombre con coma, entre acentos graves en el título")
    comprobar("Son 3 medidas" in texto, "el recuento sale de las medidas leídas")
    comprobar("| P4 Energía no producida MWh | P4 Recarga del último año | P4 energia_no_producida_mwh | 151.200 | 0,5 |"
              in texto, "la fila del cuadre con Python y la diferencia")
    comprobar("| Color de la desviación | 07 Cuadro de mando | — | — | — |" in texto, "una medida sin cifra del JSON")
    comprobar("```\nVAR Anio = 2025\nRETURN Anio * 24\n```" in texto, "la fórmula en su bloque")
    sin_pbi = m.diccionario(medidas, mapa, cuadro, python, None, fecha="2026-12-04")
    comprobar("| P4 Energía no producida MWh | P4 Recarga del último año | P4 energia_no_producida_mwh | 151.200 | sin medir |"
              in sin_pbi, "sin las cifras de Power BI, la diferencia no se inventa")

    # Los números, sin el ruido binario del float, y las carpetas en el orden de las preguntas
    comprobar(m.numero(975891010.7) == "975.891.010,7", f"sin ruido: {m.numero(975891010.7)}")
    comprobar(m.numero(-0.00008) == "-0,00008" and m.numero(24) == "24", "negativos pequeños y enteros")
    comprobar(m.numero(-0.0) == "0", f"el cero sin signo: {m.numero(-0.0)}")
    desordenadas = [dict(medidas[2]), dict(medidas[1]), dict(medidas[0], carpeta="VALOR Cifra que mide valor")]
    t2 = m.diccionario(desordenadas, {}, [], python, None, fecha="2026-12-04")
    comprobar(t2.index("## P4 ") < t2.index("## VALOR ") < t2.index("## 07 "), "las carpetas en el orden de las preguntas")

    # Lo que tiene que parar
    for caso, mapa_mal, med in (("una comprobación con una medida que no existe", {"P1 Otra": ("P1", "meses")}, medidas),
                                ("una medida sin carpeta", mapa, [dict(medidas[0], carpeta=None)] + medidas[1:])):
        try:
            m.diccionario(med, mapa_mal, cuadro, python, None, fecha="2026-12-04")
            comprobar(False, f"para con {caso}")
        except m.DiccionarioMal:
            pass


if __name__ == "__main__":
    if not MODULO.exists():
        print("FALLA: no existe", MODULO.name)
        sys.exit(1)
    probar()
    print("todas las pruebas pasan" if not FALLOS else f"{len(FALLOS)} fallan")
    sys.exit(1 if FALLOS else 0)
