"""Comprueba lo que el diseño del modelo de datos afirma sobre los datos de entrada.

Método: modelado-datos. El diseño está en docs/modelo/modelo-datos.md; su bloque de configuración se copia
aquí (apartado 1). El script no cruza tablas, no corrige y no construye el calendario ni ninguna dimensión: comprueba
el grano, las claves, los tipos de las claves de cada relación, el rango de las fechas, la forma de los presupuestos al
pasarlos a filas y los recuentos del registro de exclusiones. Para esos recuentos mira si una clave está en otra tabla,
sin unir filas ni guardar nada.

Entrada: las doce tablas de data/raw/ (el extracto son los 24 ficheros extracto_AAAAMM.csv), leídas como texto.
Salida: informes/modelado-datos.json y, generado de él, informes/modelado-datos.md.
Lee además, si existen, informes/calidad-datos.json (huellas y vacíos por columna, que deja scripts/02_calidad_datos.py
y que tiene que ser posterior a ese script) y docs/modelo/modelo-datos.md (la línea de aprobación).

Sale con 1 si alguna comprobación falla y con 0 si no.
Uso:
    python -W error scripts/03_modelado_datos.py
    (con --caso RUTA trabaja sobre otra carpeta con la misma estructura, como hace su prueba)
"""

import argparse
import hashlib
import json
import platform
import re
import sys
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import numpy as np
import pandas as pd

# La fecha de cierre sale de los extractos que han llegado (reglas de negocio 1.10, §5); el módulo vive junto a este
# script
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fecha_cierre  # noqa: E402

# =====================================================================================================================
# 1. Configuración, copiada del diseño (docs/modelo/modelo-datos.md)
# =====================================================================================================================

# Versión del método con que se escribió el script
VERSION_METODO = "20/11/2026"

# 1.1 Meses de las plantillas y clases de coste que nombran las reglas de negocio. La fecha de referencia no se
# escribe aquí: es la del último extracto de data/raw/, contrastada con el corte del manifiesto (reglas de negocio §5)
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
CLASE_MANT_PARADA = "CL11"                      # reglas de negocio §3 y §5, regla 5: mantenimiento en parada
CLASE_LIQUIDACION = "CL20"                      # reglas de negocio §5: liquidación
CLASES_AMORTIZACION = ["CL12", "CL13"]          # reglas de negocio §6: las dos amortizaciones
CALENDARIO = {"periodo": "dia", "desde": "2024-01-01", "hasta": "2026-12-31",
              "columnas": ["fecha", "anio", "mes", "primer_dia_mes", "mes_cerrado"],
              "motivo": "del primer día del real al último mes del presupuesto de 2026 (diseño del modelo)"}

# 1.2 Las doce tablas: grano, clave del grano, tipo, nombre en el modelo, origen, utilidad y papel de cada columna
TABLAS = [
    {"tabla": "jerarquia_centros", "modelo": "dim_centro_coste (se aplana dentro)", "tipo": "dimension",
     "grano": "una fila es un nodo del árbol de centros: la raíz, un nodo que agrupa o un centro",
     "clave_grano": ["nodo"], "origen": "SAP", "utilidad": "agrupa los centros en Explotación y Estructura",
     "columnas": {"nodo": "clave", "nodo_padre": "clave", "nombre": "atributo", "tipo": "atributo"}},
    {"tabla": "centros_coste", "modelo": "dim_centro_coste", "tipo": "dimension",
     "grano": "una fila es un centro de coste, una hoja del árbol", "clave_grano": ["centro_coste"],
     "origen": "SAP", "utilidad": "a quién se pide cada explicación (preguntas 1, 3 y 5)",
     "columnas": {"centro_coste": "clave", "nombre": "atributo", "nodo_padre": "clave", "responsable": "atributo",
                  "valido_desde": "atributo", "valido_hasta": "atributo", "centro_beneficio": "atributo"}},
    {"tabla": "clases_coste", "modelo": "dim_clase_coste", "tipo": "dimension",
     "grano": "una fila es una clase de coste", "clave_grano": ["clase_coste"], "origen": "SAP",
     "utilidad": "el grupo de cada gasto decide si se flexibiliza y a qué componente del MWh va (preguntas 3, 5, 6)",
     "columnas": {"clase_coste": "clave", "nombre": "atributo", "grupo": "atributo", "tributo": "atributo",
                  "inductor": "atributo"}},
    {"tabla": "proyectos", "modelo": "dim_elemento_pep (se aplana dentro)", "tipo": "dimension",
     "grano": "una fila es un proyecto: una recarga o la inversión de un año", "clave_grano": ["proyecto"],
     "origen": "SAP", "utilidad": "estado, fechas y presupuesto de vida de cada proyecto (preguntas 2 y 4)",
     "columnas": {"proyecto": "clave", "nombre": "atributo", "tipo": "atributo", "estado": "atributo",
                  "fecha_liberacion": "atributo", "fecha_fin": "atributo", "presupuesto": "medida"}},
    {"tabla": "elementos_pep", "modelo": "dim_elemento_pep", "tipo": "dimension",
     "grano": "una fila es un elemento de proyecto", "clave_grano": ["elemento_pep"], "origen": "SAP",
     "utilidad": "a dónde se liquida cada parte del proyecto (preguntas 2 y 4)",
     "columnas": {"elemento_pep": "clave", "proyecto": "clave", "nombre": "atributo", "receptor": "atributo",
                  "porcentaje": "atributo"}},
    {"tabla": "activos_fijos", "modelo": "dim_activo", "tipo": "dimension",
     "grano": "una fila es un activo: la instalación, una inversión o la revisión de una recarga",
     "clave_grano": ["activo"], "origen": "SAP", "utilidad": "la base de la amortización (preguntas 2 y 6)",
     "columnas": {"activo": "clave", "nombre": "atributo", "clase": "atributo", "fecha_alta": "atributo",
                  "coste": "medida", "pendiente_1_1_2024": "medida", "fecha_fin_amortizacion": "atributo",
                  "fiscal_acumulada_1_1_2024": "medida"}},
    {"tabla": "amortizacion_fiscal", "modelo": "hechos_amortizacion_fiscal", "tipo": "hechos",
     "grano": "una fila es un activo en un año", "clave_grano": ["activo", "ejercicio"], "origen": "cálculo fiscal",
     "utilidad": "la amortización contable, la fiscal y su ajuste (pregunta 2)",
     "columnas": {"activo": "clave", "ejercicio": "clave", "contable": "medida", "fiscal_maxima": "medida",
                  "fiscal": "medida", "ajuste": "medida"}},
    {"tabla": "operacion_mensual", "modelo": "hechos_operacion", "tipo": "hechos",
     "grano": "una fila es un mes de operación de la planta", "clave_grano": ["mes"],
     "origen": "datos de operación de la planta",
     "utilidad": "los MWh, los días de parada y el precio de la energía (preguntas 1, 3, 4, 5 y 6)",
     "columnas": {"mes": "clave", "dias_parada": "medida", "horas_disponibles": "medida", "factor_carga": "medida",
                  "mwh_brutos": "medida", "precio_eur_mwh": "medida", "valor_energia": "medida"}},
    {"tabla": "presupuesto_gasto_2025", "modelo": "hechos_presupuesto_gasto (con 2026)", "tipo": "hechos",
     "grano": "una fila es un escenario, una clase y un centro, con los doce meses de 2025 en columnas",
     "clave_grano": ["escenario", "clase_coste", "centro_coste"], "origen": "plantilla de Excel del presupuesto",
     "utilidad": "la comparación de cada mes de 2025 (pregunta 3)",
     "columnas": {"escenario": "atributo", "clase_coste": "clave", "centro_coste": "clave",
                  **{m: "medida" for m in MESES}}},
    {"tabla": "presupuesto_gasto_2026", "modelo": "hechos_presupuesto_gasto (con 2025)", "tipo": "hechos",
     "grano": "una fila es un escenario, una clase y un centro, con los doce meses de 2026 en columnas",
     "clave_grano": ["escenario", "clase_coste", "centro_coste"], "origen": "plantilla de Excel del presupuesto",
     "utilidad": "la referencia del presupuesto de 2026 (pregunta 6)",
     "columnas": {"escenario": "atributo", "clase_coste": "clave", "centro_coste": "clave",
                  **{m: "medida" for m in MESES}}},
    {"tabla": "presupuesto_proyectos", "modelo": "hechos_presupuesto_proyectos", "tipo": "hechos",
     "grano": "una fila es un elemento de proyecto, con los doce meses del año del proyecto en columnas",
     "clave_grano": ["proyecto", "elemento_pep"], "origen": "plantilla de Excel del presupuesto",
     "utilidad": "el presupuesto de la recarga de 2025 y de la inversión (pregunta 4)",
     "columnas": {"proyecto": "clave", "elemento_pep": "clave", **{m: "medida" for m in MESES}}},
    {"tabla": "extracto", "modelo": "hechos_extracto", "tipo": "hechos",
     "grano": "una fila es un apunte del extracto de SAP", "clave_grano": ["id_apunte"], "origen": "SAP",
     "utilidad": "el real de cada clase, centro y mes; el coste de cada proyecto; liquidaciones, bajas, "
                 "amortizaciones y activaciones (preguntas 1 a 6)",
     "columnas": {"id_apunte": "clave", "sociedad": "atributo", "area_costes": "atributo", "ejercicio": "atributo",
                  "periodo": "atributo", "documento": "atributo", "posicion": "atributo",
                  "fecha_contabilizacion": "clave", "clase_coste": "clave", "centro_coste": "clave",
                  "elemento_pep": "clave", "proyecto": "atributo", "activo": "clave", "texto": "atributo",
                  "importe": "medida", "moneda": "atributo", "origen": "atributo"}},
]

# 1.3 Las relaciones del modelo de Power BI. Cada clave se comprueba en su columna de origen (tabla y columna de
#     data/raw/); las que se forman en Power Query se comprueban en la columna de la que salen. Son las 13 de
#     powerbi/.../relationships.tmdl; su prueba compara las dos listas.
PROC_DICC = "diccionario de la organización (data/raw/diccionario.md, columna Relación y clave primaria)"
RELACIONES = [
    {"id": "R01", "desde": "hechos_extracto", "hacia": "dim_clase_coste", "clave_desde": ["clase_coste"],
     "clave_hacia": ["clase_coste"], "origen_desde": ("extracto", "clase_coste"),
     "origen_hacia": ("clases_coste", "clase_coste"), "cardinalidad": "N:1", "activa": "sí",
     "procedencia": "reglas de negocio §4 (cada clase tiene un grupo) y " + PROC_DICC,
     "motivo": "repartir el real por clase y por grupo (variable, fijo...)"},
    {"id": "R02", "desde": "hechos_extracto", "hacia": "dim_centro_coste", "clave_desde": ["centro_coste"],
     "clave_hacia": ["centro_coste"], "origen_desde": ("extracto", "centro_coste"),
     "origen_hacia": ("centros_coste", "centro_coste"), "cardinalidad": "N:1", "activa": "sí",
     "procedencia": "reglas de negocio §3 (un apunte, un solo objeto) y " + PROC_DICC,
     "motivo": "el gasto es lo que llega a los tres centros (reglas de negocio §5)"},
    {"id": "R03", "desde": "hechos_extracto", "hacia": "dim_elemento_pep", "clave_desde": ["elemento_pep"],
     "clave_hacia": ["elemento_pep"], "origen_desde": ("extracto", "elemento_pep"),
     "origen_hacia": ("elementos_pep", "elemento_pep"), "cardinalidad": "N:1", "activa": "sí",
     "procedencia": "reglas de negocio §3 y CN-07 §4 (cada apunte va a una hoja de uno de los dos árboles) y " + PROC_DICC,
     "motivo": "el coste de cada proyecto y su saldo (preguntas 2 y 4)"},
    {"id": "R04", "desde": "hechos_extracto", "hacia": "dim_activo", "clave_desde": ["activo"],
     "clave_hacia": ["activo"], "origen_desde": ("extracto", "activo"), "origen_hacia": ("activos_fijos", "activo"),
     "cardinalidad": "N:1", "activa": "sí", "procedencia": "reglas de negocio §3 y §5 (amortización, baja, activación) y "
                                                           + PROC_DICC,
     "motivo": "la amortización, la baja y la activación de cada activo (pregunta 2)"},
    {"id": "R05", "desde": "hechos_extracto", "hacia": "Calendario", "clave_desde": ["fecha_contabilizacion"],
     "clave_hacia": ["fecha"], "origen_desde": ("extracto", "fecha_contabilizacion"), "origen_hacia": None,
     "cardinalidad": "N:1", "activa": "sí", "procedencia": "reglas de negocio §5 (cada apunte vale en su fecha de contabilización)",
     "motivo": "el mes de cada apunte"},
    # R06 se quitó el 04/12/2026: era la relación inactiva de elemento_pep_liquidado y ninguna medida la usaba. La
    # comprobación de la liquidación lee la columna directamente (modelo-datos.md, D5). Los demás ids no se renumeran
    {"id": "R07", "desde": "hechos_operacion", "hacia": "Calendario", "clave_desde": ["mes"],
     "clave_hacia": ["fecha"], "origen_desde": ("operacion_mensual", "mes"), "origen_hacia": None,
     "cardinalidad": "N:1", "activa": "sí", "procedencia": "diccionario: mes es el primer día del mes",
     "motivo": "los MWh y los días del mes junto al gasto del mes"},
    {"id": "R08", "desde": "hechos_presupuesto_gasto", "hacia": "dim_clase_coste", "clave_desde": ["clase_coste"],
     "clave_hacia": ["clase_coste"], "origen_desde": ("presupuesto_gasto_2025+2026", "clase_coste"),
     "origen_hacia": ("clases_coste", "clase_coste"), "cardinalidad": "N:1", "activa": "sí",
     "procedencia": "reglas de negocio §6 (el presupuesto de gasto es por clase, centro y mes) y " + PROC_DICC,
     "motivo": "comparar con el real por clase"},
    {"id": "R09", "desde": "hechos_presupuesto_gasto", "hacia": "dim_centro_coste", "clave_desde": ["centro_coste"],
     "clave_hacia": ["centro_coste"], "origen_desde": ("presupuesto_gasto_2025+2026", "centro_coste"),
     "origen_hacia": ("centros_coste", "centro_coste"), "cardinalidad": "N:1", "activa": "sí",
     "procedencia": "reglas de negocio §6 y R1 (la desviación se explica por clase, centro y mes) y " + PROC_DICC,
     "motivo": "comparar con el real por centro; falta en el listado de partida"},
    {"id": "R10", "desde": "hechos_presupuesto_gasto", "hacia": "Calendario", "clave_desde": ["fecha_mes"],
     "clave_hacia": ["fecha"], "origen_desde": None, "origen_hacia": None, "cardinalidad": "N:1", "activa": "sí",
     "procedencia": "reglas de negocio §6 (por mes); la fecha se forma con el año de la tabla y la columna del mes",
     "motivo": "comparar con el real del mismo mes"},
    {"id": "R11", "desde": "hechos_presupuesto_proyectos", "hacia": "dim_elemento_pep", "clave_desde": ["elemento_pep"],
     "clave_hacia": ["elemento_pep"], "origen_desde": ("presupuesto_proyectos", "elemento_pep"),
     "origen_hacia": ("elementos_pep", "elemento_pep"), "cardinalidad": "N:1", "activa": "sí",
     "procedencia": "reglas de negocio §3 (cada elemento con su presupuesto) y " + PROC_DICC,
     "motivo": "el presupuesto de la recarga frente a su coste (pregunta 4); falta en el listado de partida"},
    {"id": "R12", "desde": "hechos_presupuesto_proyectos", "hacia": "Calendario", "clave_desde": ["fecha_mes"],
     "clave_hacia": ["fecha"], "origen_desde": None, "origen_hacia": None, "cardinalidad": "N:1", "activa": "sí",
     "procedencia": "diccionario: los meses son del año del proyecto",
     "motivo": "el presupuesto del proyecto mes a mes"},
    {"id": "R13", "desde": "hechos_amortizacion_fiscal", "hacia": "dim_activo", "clave_desde": ["activo"],
     "clave_hacia": ["activo"], "origen_desde": ("amortizacion_fiscal", "activo"),
     "origen_hacia": ("activos_fijos", "activo"), "cardinalidad": "N:1", "activa": "sí",
     "procedencia": "reglas R9 (por activo y año) y " + PROC_DICC, "motivo": "la amortización de cada activo"},
    {"id": "R14", "desde": "hechos_amortizacion_fiscal", "hacia": "Calendario", "clave_desde": ["fecha_ejercicio"],
     "clave_hacia": ["fecha"], "origen_desde": ("amortizacion_fiscal", "ejercicio"), "origen_hacia": None,
     "cardinalidad": "N:1", "activa": "sí",
     "procedencia": "reglas de negocio §5 (el ejercicio es el año natural); la fecha es el 31/12 del ejercicio",
     "motivo": "comparar la tabla fiscal con la amortización del extracto del mismo año"},
]
FILTRO = "único, de la dimensión a los hechos"

# 1.4 El plan de cruces: los de preparación los hace la transformación; los de análisis, cada pregunta en su grano
PLAN_CRUCES = [
    {"orden": 1, "fase": "transformacion", "pregunta": "todas", "partida": "centros_coste",
     "se_une": "jerarquia_centros", "clave_partida": ["nodo_padre"], "clave_une": ["nodo"], "cardinalidad": "N:1",
     "tipo_cruce": "left", "magnitudes_control": [], "filas_esperadas": "las de centros_coste",
     "agregar_antes": None, "para": "el nombre del nodo de cada centro, al aplanar dim_centro_coste"},
    {"orden": 2, "fase": "transformacion", "pregunta": "todas", "partida": "resultado del cruce 1",
     "se_une": "jerarquia_centros", "clave_partida": ["nodo_padre del nodo"], "clave_une": ["nodo"],
     "cardinalidad": "N:1", "tipo_cruce": "left", "magnitudes_control": [], "filas_esperadas": "las de centros_coste",
     "agregar_antes": None, "para": "la raíz de cada centro, al aplanar dim_centro_coste"},
    {"orden": 3, "fase": "transformacion", "pregunta": "2 y 4", "partida": "elementos_pep", "se_une": "proyectos",
     "clave_partida": ["proyecto"], "clave_une": ["proyecto"], "cardinalidad": "N:1", "tipo_cruce": "left",
     "magnitudes_control": ["porcentaje"], "filas_esperadas": "las de elementos_pep",
     "agregar_antes": None, "para": "los datos del proyecto en cada elemento, al aplanar dim_elemento_pep"},
    {"orden": 4, "fase": "transformacion", "pregunta": "4", "partida": "presupuesto_proyectos pasado a filas",
     "se_une": "proyectos", "clave_partida": ["proyecto"], "clave_une": ["proyecto"], "cardinalidad": "N:1",
     "tipo_cruce": "left", "magnitudes_control": ["importe"], "filas_esperadas": "las del paso a filas",
     "agregar_antes": None, "para": "el año del proyecto, con el que se forma la fecha del mes"},
    {"orden": 5, "fase": "transformacion", "pregunta": "3 y 4", "partida": "extracto",
     "se_une": "liquidaciones de los documentos con mantenimiento en parada", "clave_partida": ["documento"],
     "clave_une": ["documento"], "cardinalidad": "N:1", "tipo_cruce": "left", "magnitudes_control": ["importe"],
     "filas_esperadas": "las del extracto",
     "agregar_antes": "de los apuntes de liquidación (CL20), solo los de documentos que tienen un apunte CL11, con su "
                      "documento y su elemento_pep; la columna nueva se rellena solo en los apuntes CL11",
     "para": "elemento_pep_liquidado: la recarga de cada apunte de mantenimiento en parada"},
    {"orden": 6, "fase": "analisis", "pregunta": "3", "partida": "presupuesto de gasto de 2025 pasado a filas",
     "se_une": "real de 2025 a centros, agregado", "clave_partida": ["clase_coste", "centro_coste", "mes"],
     "clave_une": ["clase_coste", "centro_coste", "mes"], "cardinalidad": "1:1", "tipo_cruce": "left",
     "magnitudes_control": ["presupuesto", "real"], "filas_esperadas": "las del presupuesto de 2025 pasado a filas",
     "agregar_antes": "extracto, apuntes con centro de 2025: suma de importe por clase, centro y mes",
     "para": "la desviación frente al estático, en su grano (reglas de negocio §6, R1)"},
    {"orden": 7, "fase": "analisis", "pregunta": "3", "partida": "presupuesto de gasto de 2025 pasado a filas",
     "se_une": "operacion_mensual", "clave_partida": ["mes"], "clave_une": ["mes"], "cardinalidad": "N:1",
     "tipo_cruce": "left", "magnitudes_control": ["presupuesto"], "filas_esperadas": "las del presupuesto",
     "agregar_antes": None, "para": "los MWh y el precio reales del mes, para el presupuesto flexible (R3)"},
    {"orden": 8, "fase": "analisis", "pregunta": "1 y 5", "partida": "real a centros agregado por clase y mes",
     "se_une": "operacion_mensual", "clave_partida": ["mes"], "clave_une": ["mes"], "cardinalidad": "N:1",
     "tipo_cruce": "left", "magnitudes_control": ["importe"], "filas_esperadas": "las del real agregado",
     "agregar_antes": "extracto, apuntes con centro: suma de importe por clase y mes",
     "para": "los devengos de cada mes con MWh (R8) y el coste por MWh (reglas de negocio §6)"},
    {"orden": 9, "fase": "analisis", "pregunta": "2", "partida": "amortizacion_fiscal",
     "se_une": "amortización del extracto agregada", "clave_partida": ["activo", "ejercicio"],
     "clave_une": ["activo", "ejercicio"], "cardinalidad": "1:1", "tipo_cruce": "left",
     "magnitudes_control": ["contable", "importe"], "filas_esperadas": "las de amortizacion_fiscal",
     "agregar_antes": "extracto, apuntes CL12 y CL13: suma de importe por activo y ejercicio",
     "para": "la amortización del extracto frente a la contable de la tabla fiscal (R9)"},
    {"orden": 10, "fase": "analisis", "pregunta": "4", "partida": "presupuesto_proyectos pasado a filas",
     "se_une": "cargos del extracto a elementos, agregados", "clave_partida": ["elemento_pep", "mes"],
     "clave_une": ["elemento_pep", "mes"], "cardinalidad": "1:1", "tipo_cruce": "left",
     "magnitudes_control": ["presupuesto", "real"], "filas_esperadas": "las del presupuesto de proyectos pasado a filas",
     "agregar_antes": "extracto, apuntes a elementos sin las liquidaciones (CL10 y CL15): suma por elemento y mes",
     "para": "el coste de la recarga de 2025 frente a su presupuesto (R6)"},
]

# 1.5 El registro de exclusiones, una fila por clase de la población de las reglas de negocio §7
EXCLUSIONES = [
    {"id": "EX-01", "que_sale": "los meses posteriores a la fecha de referencia, que no tienen real, con sus filas "
                               "del presupuesto de gasto",
     "de_que_calculo": "ejecución y desviaciones (preguntas 3 y 6)",
     "como": "fuera de la comparación; no son un gasto de cero ni una desviación del −100 %",
     "por_que": "reglas de negocio §5: solo se comparan meses cerrados, los de la fecha de referencia o anteriores",
     "recuperable": "sí, cuando llegue el real de esos meses"},
    {"id": "EX-02", "que_sale": "los apuntes a centros de 2024", "de_que_calculo": "desviaciones de gasto (pregunta 3)",
     "como": "entran en el gasto, el cierre y el coste por MWh; no en las desviaciones",
     "por_que": "reglas de negocio §7, población: las desviaciones, solo en 2025, el único año con presupuesto de gasto",
     "recuperable": "no: no hay presupuesto de gasto de 2024"},
    {"id": "EX-03", "que_sale": "los meses sin MWh", "de_que_calculo": "coste por MWh del mes (pregunta 5)",
     "como": "sin cifra mensual; su gasto entra en el acumulado del año",
     "por_que": "reglas de negocio §6: un mes sin MWh no tiene coste por MWh; reglas de negocio §7, población",
     "recuperable": "no: el mes no produjo"},
    {"id": "EX-04", "que_sale": "los apuntes que no van a un centro: cargos y liquidaciones de proyectos y activaciones",
     "de_que_calculo": "gasto del mes, desviaciones y coste por MWh (preguntas 3, 5 y 6)",
     "como": "fuera del gasto; entran en los proyectos (preguntas 2 y 4) y en los activos (pregunta 2)",
     "por_que": "reglas de negocio §5: el gasto es la suma de los apuntes a los tres centros; lo cargado a un proyecto no es "
                "gasto hasta que se liquida; la activación es balance",
     "recuperable": "no hace falta: se cuentan en su pregunta"},
    {"id": "EX-05", "que_sale": "los pares de activo y mes cerrado sin apunte de amortización",
     "de_que_calculo": "amortización de cada activo (preguntas 2 y 6)",
     "como": "el activo no entra ese mes", "por_que": "reglas de negocio §7, población: los activos, los que tienen amortización "
                                                     "en el mes; las bajas, en el mes de baja",
     "recuperable": "no hace falta: ese mes no le toca amortizar (R9)"},
    {"id": "EX-06", "que_sale": "los proyectos sin apuntes", "de_que_calculo": "liquidación y desviación de proyectos "
                                                                               "(preguntas 2 y 4)",
     "como": "sin real; su presupuesto mensual no entra en ninguna desviación cerrada",
     "por_que": "reglas de negocio §3: un proyecto creado no admite apuntes; reglas de negocio §7, población: los proyectos, con todos sus "
                "apuntes", "recuperable": "sí, cuando se libere y reciba apuntes"},
]

# 1.6 La elección del paso a filas: decidida por la persona responsable el 01/12/2026, «Anular dinamización de otras
# columnas» (modelo-datos.md, D10). No queda ninguna decisión pendiente.
PENDIENTES = []
TEORIA = [
    {"apartado": "granularidad y cardinalidad", "para": "la cardinalidad de cada relación sale del negocio y del "
                                                            "diccionario, no de los datos; los hechos de grano distinto "
                                                            "se llevan al grano común"},
    {"apartado": "cambiar el nivel", "para": "flujos que se suman (importes, MWh, días) frente a niveles que no "
                                                  "(factor de carga, precio, coste y pendiente de un activo)"},
    {"apartado": "regularizar una serie", "para": "un mes sin real en 2026 no es un cero; marzo de 2024 sí es un "
                                                       "cero real de MWh"},
    {"apartado": "apilar registros", "para": "los 24 extractos y los presupuestos de 2025 y 2026 se apilan, con "
                                                 "las mismas columnas"},
]
DATOS_PERSONALES = ("No existe docs/fuentes/proteccion-datos.json: los datos no pasaron por la protección "
                    "porque no hay datos personales (reglas de negocio §9). Los responsables de los centros van por su "
                    "cargo. Este diseño no usa ni deja ninguna columna de datos personales.")


# =====================================================================================================================
# 2. Lectura y utilidades
# =====================================================================================================================

def huella(ruta):
    """Huella SHA-256 de un fichero."""
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def huellas_raw(raw):
    """Huellas de los CSV de data/raw/ (sin la copia en Excel), con la ruta relativa al caso."""
    return {f"data/raw/{p.name}": huella(p) for p in sorted(raw.glob("*.csv"))}


def leer(ruta):
    """Lee un CSV como texto, sin convertir vacíos en nulos (dtype=str, keep_default_na=False)."""
    return pd.read_csv(ruta, dtype=str, keep_default_na=False, encoding="utf-8")


def leer_tablas(raw):
    """Las doce tablas; el extracto, con sus ficheros apilados y el nombre del fichero en `fichero`."""
    t = {d["tabla"]: leer(raw / f"{d['tabla']}.csv") for d in TABLAS if d["tabla"] != "extracto"}
    partes = []
    for p in sorted(raw.glob("extracto_*.csv")):
        df = leer(p)
        df["fichero"] = p.stem
        partes.append(df)
    t["extracto"] = pd.concat(partes, ignore_index=True)
    return t


def suma(serie):
    """Suma exacta de una columna de importes en texto, como texto con sus decimales."""
    return str(sum((Decimal(v) for v in serie if v != ""), Decimal("0.00")))


def clase_de_valor(valor):
    """El tipo de un valor de texto: entero, decimal, fecha o texto."""
    if re.fullmatch(r"-?\d+", valor):
        return "entero"
    if re.fullmatch(r"-?\d+\.\d+", valor):
        return "decimal"
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", valor):
        return "fecha"
    return "texto"


def tipos(serie):
    """Los tipos de los valores no vacíos de una columna y si alguno trae espacios por fuera."""
    llenos = serie[serie != ""]
    return sorted({clase_de_valor(v) for v in llenos}), bool((llenos != llenos.str.strip()).any())


def a_filas(df, claves, forma):
    """Pasa los meses de columnas a filas de las dos formas de Power Query, sin guardar nada.

    forma "meses": solo las doce columnas de mes (value_vars); forma "otras": todas las columnas que no son clave.
    """
    if forma == "meses":
        return df.melt(id_vars=claves, value_vars=MESES, var_name="mes", value_name="importe")
    return df.melt(id_vars=claves, var_name="mes", value_name="importe")


# =====================================================================================================================
# 3. Comprobaciones del diseño
# =====================================================================================================================

def comprobar_tablas(t):
    """Columnas que nombra el diseño y unicidad de la clave del grano de cada tabla."""
    salida = []
    for d in TABLAS:
        df = t[d["tabla"]]
        columnas = [c for c in df.columns if c != "fichero"]
        faltan = [c for c in d["columnas"] if c not in columnas]
        sobran = [c for c in columnas if c not in d["columnas"]]
        repetidas = int(df.duplicated(d["clave_grano"], keep=False).sum()) if not faltan else None
        salida.append({"tabla": d["tabla"], "modelo": d["modelo"], "tipo": d["tipo"], "origen": d["origen"],
                       "utilidad": d["utilidad"], "grano": d["grano"], "clave_grano": d["clave_grano"],
                       "filas": len(df), "columnas": len(columnas), "columnas_faltan": faltan,
                       "columnas_sobran": sobran, "clave_unica": repetidas == 0, "filas_repetidas": repetidas,
                       "papel_columnas": d["columnas"]})
    return salida


def comprobar_relaciones(t):
    """Mismo tipo y sin espacios a los dos lados de cada relación con columna de origen."""
    salida = []
    for r in RELACIONES:
        lados = {}
        for lado in ("origen_desde", "origen_hacia"):
            if r[lado] is None:
                lados[lado] = None
                continue
            tabla, col = r[lado]
            serie = pd.concat([t[x][col] for x in ("presupuesto_gasto_2025", "presupuesto_gasto_2026")]) \
                if tabla == "presupuesto_gasto_2025+2026" else t[tabla][col]
            tp, espacios = tipos(serie)
            lados[lado] = {"tabla": tabla, "columna": col, "tipos": tp, "espacios": espacios,
                           "vacios": int((serie == "").sum())}
        d, h = lados["origen_desde"], lados["origen_hacia"]
        if d and h:
            mismo_tipo = d["tipos"] == h["tipos"] and len(d["tipos"]) == 1 and not d["espacios"] and not h["espacios"]
        elif d:
            mismo_tipo = len(d["tipos"]) == 1 and not d["espacios"]
        else:
            mismo_tipo = None
        salida.append({k: v for k, v in r.items() if k not in ("origen_desde", "origen_hacia")}
                      | {"maestro": r["hacia"], "filtro": FILTRO, "lado_desde": d, "lado_hacia": h,
                         "mismo_tipo": mismo_tipo})
    return salida


def comprobar_fechas(t, fecha):
    """Rango de cada fecha; si entra en el calendario; si el primer y el último mes del real están completos, con
    la fecha de cierre como último día."""
    desde, hasta = date.fromisoformat(CALENDARIO["desde"]), date.fromisoformat(CALENDARIO["hasta"])
    ext = t["extracto"]
    f = pd.to_datetime(ext["fecha_contabilizacion"], format="%Y-%m-%d")
    meses_real = pd.period_range(f.min(), f.max(), freq="M")
    meses_presentes = set(f.dt.to_period("M"))
    fichero_mes = ext["fichero"].str[-6:] == f.dt.strftime("%Y%m")
    hechos = {
        "extracto": [d.date() for d in f],
        "operacion_mensual": [date.fromisoformat(m) for m in t["operacion_mensual"]["mes"]],
        "presupuesto_gasto_2025": [date(2025, 1, 1), date(2025, 12, 1)],
        "presupuesto_gasto_2026": [date(2026, 1, 1), date(2026, 12, 1)],
        "presupuesto_proyectos": [date(int(a), 1, 1) for a in anios_proyectos(t).values()]
                                 + [date(int(a), 12, 1) for a in anios_proyectos(t).values()],
        "amortizacion_fiscal": [date(int(a), 12, 31) for a in t["amortizacion_fiscal"]["ejercicio"]],
    }
    rangos = [{"tabla": k, "minimo": min(v).isoformat(), "maximo": max(v).isoformat(),
               "fuera_del_calendario": sum(1 for x in v if not desde <= x <= hasta), "con_calendario": "sí"}
              for k, v in hechos.items()]
    atributos = [("centros_coste", "valido_desde"), ("centros_coste", "valido_hasta"), ("proyectos", "fecha_liberacion"),
                 ("proyectos", "fecha_fin"), ("activos_fijos", "fecha_alta"), ("activos_fijos", "fecha_fin_amortizacion")]
    for tabla, col in atributos:
        v = t[tabla][col]
        rangos.append({"tabla": tabla, "columna": col, "minimo": v.min(), "maximo": v.max(),
                       "fuera_del_calendario": int(((v < CALENDARIO["desde"]) | (v > CALENDARIO["hasta"])).sum()),
                       "con_calendario": "no: es un atributo"})
    rangos[0]["columna"] = "fecha_contabilizacion"
    dias = len(pd.date_range(CALENDARIO["desde"], CALENDARIO["hasta"], freq="D"))
    meses_cal = pd.period_range(CALENDARIO["desde"], CALENDARIO["hasta"], freq="M")
    cerrados = [m for m in meses_cal if m.end_time.date() <= fecha]
    calendario = CALENDARIO | {
        "dias": dias, "meses": len(meses_cal), "meses_cerrados": len(cerrados),
        "meses_abiertos": len(meses_cal) - len(cerrados),
        "primer_mes_cerrado": str(cerrados[0]) if cerrados else None,
        "ultimo_mes_cerrado": str(cerrados[-1]) if cerrados else None,
        "meses_del_real": len(meses_real), "meses_del_real_que_faltan": [str(m) for m in meses_real
                                                                         if m not in meses_presentes],
        "primer_periodo_completo": bool(meses_real[0] in meses_presentes),
        "ultimo_periodo_completo": bool(f.max().date() == fecha),
        "apuntes_fuera_del_mes_de_su_fichero": int((~fichero_mes).sum()),
        "hechos_dentro": all(r["fuera_del_calendario"] == 0 for r in rangos if r["con_calendario"] == "sí"),
        "fichero": None}
    return rangos, calendario


def anios_proyectos(t):
    """El año de cada proyecto con presupuesto mensual: el de su liberación (diccionario: «del año del proyecto»)."""
    pr = t["proyectos"].set_index("proyecto")
    return {p: pr.loc[p, "fecha_liberacion"][:4] for p in t["presupuesto_proyectos"]["proyecto"].unique() if p in pr.index}


def comprobar_paso_a_filas(t):
    """Filas y suma antes y después de pasar los meses a filas, de las dos formas; celdas que Power Query perdería."""
    claves = {"presupuesto_gasto_2025": ["escenario", "clase_coste", "centro_coste"],
              "presupuesto_gasto_2026": ["escenario", "clase_coste", "centro_coste"],
              "presupuesto_proyectos": ["proyecto", "elemento_pep"]}
    salida = []
    for tabla, cl in claves.items():
        df = t[tabla]
        antes = suma(df[MESES].to_numpy().ravel())
        largo = a_filas(df, cl, "meses")
        otras = a_filas(df, cl, "otras")
        salida.append({"tabla": tabla, "claves": cl, "filas_antes": len(df), "filas_despues": len(largo),
                       "filas_despues_otras_columnas": len(otras), "suma_antes": antes, "suma": suma(largo["importe"]),
                       "suma_otras_columnas": suma(otras["importe"]),
                       "suma_cuadra": antes == suma(largo["importe"]) == suma(otras["importe"]),
                       "las_dos_formas_iguales": len(largo) == len(otras) and suma(largo["importe"]) == suma(
                           otras["importe"]),
                       "suma_por_escenario": {e: suma(g["importe"]) for e, g in largo.groupby("escenario")}
                       if "escenario" in cl else None,
                       "celdas_de_mes_vacias": int((df[MESES] == "").to_numpy().sum()),
                       "columnas_que_no_son_ni_clave_ni_mes": [c for c in df.columns if c not in cl + MESES]})
    return salida


def contar_vacios(t, calidad):
    """Celdas vacías por columna, las que Power Query tiene que volver a contar, contra el JSON de calidad."""
    propio = {d["tabla"]: {c: int((t[d["tabla"]][c] == "").sum()) for c in d["columnas"] if c in t[d["tabla"]]}
              for d in TABLAS}
    suyo = calidad["celdas_vacias"]["por_tabla"] if calidad else None
    return {"por_tabla": propio, "total": sum(sum(v.values()) for v in propio.values()),
            "iguales_que_calidad": (propio == suyo) if suyo is not None else None,
            "motivo_si_null": None if suyo is not None else "no existe informes/calidad-datos.json"}


def comprobar_dimensiones(t):
    """Lo que el diseño afirma para aplanar las dos ramas: árbol de tres niveles y proyecto del elemento."""
    j = t["jerarquia_centros"].set_index("nodo")
    raices = j.index[j["tipo"] == "raiz"].tolist()
    centros = t["centros_coste"]
    camino_ok = 0
    for padre in centros["nodo_padre"]:
        if padre in j.index and j.loc[padre, "tipo"] == "nodo" and j.loc[padre, "nodo_padre"] in raices:
            camino_ok += 1
    ext = t["extracto"]
    nodos_con_apuntes = sorted(set(ext.loc[ext["centro_coste"] != "", "centro_coste"]) & set(j.index[j["tipo"] != "centro"]))
    el = t["elementos_pep"].set_index("elemento_pep")["proyecto"]
    con_el = ext[ext["elemento_pep"] != ""]
    proyecto_distinto = int((con_el["proyecto"] != con_el["elemento_pep"].map(el)).sum())
    pr = t["proyectos"].set_index("proyecto")
    anios = {p: (pr.loc[p, "fecha_liberacion"][:4], pr.loc[p, "fecha_fin"][:4])
             for p in t["presupuesto_proyectos"]["proyecto"].unique()}
    presup_elementos = sum(Decimal(pr.loc[p, "presupuesto"]) for p in t["elementos_pep"]["proyecto"])
    return {"arbol_centros": {"raices": len(raices), "centros": len(centros), "centros_con_nodo_bajo_la_raiz": camino_ok,
                              "nodos_con_apuntes": nodos_con_apuntes, "se_puede_aplanar": camino_ok == len(centros)
                              and len(raices) == 1 and not nodos_con_apuntes},
            "elemento_y_proyecto": {"apuntes_con_elemento": len(con_el),
                                    "apuntes_con_proyecto_distinto_del_de_su_elemento": proyecto_distinto,
                                    "presupuesto_sumado_por_proyecto": suma(t["proyectos"]["presupuesto"]),
                                    "presupuesto_sumado_por_elemento_al_aplanar": str(presup_elementos)},
            "anio_de_cada_proyecto_presupuestado": {p: {"liberacion": a, "fin": b, "igual": a == b}
                                                    for p, (a, b) in anios.items()}}


def comprobar_claves_propias(t):
    """Los dos pasos propios del caso: el código que es proyecto y activo, y el mantenimiento en parada."""
    ext = t["extracto"]
    comunes = sorted(set(t["proyectos"]["proyecto"]) & set(t["activos_fijos"]["activo"]))
    como_activo = ext[ext["activo"].isin(comunes)]
    el = t["elementos_pep"].set_index("elemento_pep")["proyecto"]
    como_proyecto = ext[ext["elemento_pep"].map(el).isin(comunes)]
    por_codigo = [{"codigo": c, "apuntes_como_activo": int((como_activo["activo"] == c).sum()),
                   "importe_como_activo": suma(como_activo.loc[como_activo["activo"] == c, "importe"]),
                   "apuntes_como_proyecto": int((como_proyecto["elemento_pep"].map(el) == c).sum()),
                   "importe_como_proyecto": suma(como_proyecto.loc[como_proyecto["elemento_pep"].map(el) == c,
                                                                   "importe"])} for c in comunes]
    mant = ext[ext["clase_coste"] == CLASE_MANT_PARADA]
    detalle = []
    for _, a in mant.iterrows():
        liq = ext[(ext["documento"] == a["documento"]) & (ext["clase_coste"] == CLASE_LIQUIDACION)]
        encaja = len(liq) == 1 and liq["elemento_pep"].iloc[0] != "" and \
            Decimal(liq["importe"].iloc[0]) == -Decimal(a["importe"])
        detalle.append({"id_apunte": a["id_apunte"], "documento": a["documento"], "mes": a["fecha_contabilizacion"][:7],
                        "importe": a["importe"], "liquidaciones_en_el_documento": len(liq),
                        "elemento_pep_liquidado": liq["elemento_pep"].iloc[0] if len(liq) == 1 else None,
                        "proyecto": el.get(liq["elemento_pep"].iloc[0]) if len(liq) == 1 else None,
                        "encaja": encaja})
    return {"codigo_proyecto_y_activo": {
                "codigos": comunes, "apuntes_como_activo": len(como_activo), "importe_como_activo": suma(como_activo["importe"]),
                "apuntes_como_proyecto": len(como_proyecto), "importe_como_proyecto": suma(como_proyecto["importe"]),
                "apuntes_con_activo_y_elemento": int(((ext["activo"] != "") & (ext["elemento_pep"] != "")).sum()),
                "por_codigo": por_codigo,
                "si_se_mezclaran": {"apuntes": len(como_activo) + len(como_proyecto),
                                    "importe_de_mas": suma(como_activo["importe"])}},
            "mantenimiento_en_parada": {"apuntes": len(mant), "importe": suma(mant["importe"]),
                                        "con_su_liquidacion": sum(1 for d in detalle if d["encaja"]),
                                        "detalle": detalle}}


def presupuesto_sin_real(t, fecha):
    """Las filas de los presupuestos de gasto, pasadas a filas, de los meses posteriores a la fecha de cierre: los que
    no tienen real (EX-01). Cada fila es un escenario, una clase, un centro y un mes."""
    importes = []
    for tabla in ("presupuesto_gasto_2025", "presupuesto_gasto_2026"):
        anio = int(tabla[-4:])
        largo = a_filas(t[tabla], ["escenario", "clase_coste", "centro_coste"], "meses")
        abiertos = [m for i, m in enumerate(MESES) if pd.Period(f"{anio}-{i + 1:02d}", "M").end_time.date() > fecha]
        importes += list(largo.loc[largo["mes"].isin(abiertos), "importe"])
    return importes


def contar_exclusiones(t, paso, fecha):
    """Los recuentos del registro de exclusiones, sacados de los datos, a la fecha de cierre."""
    ext = t["extracto"]
    centros = ext[ext["centro_coste"] != ""]
    anios_presupuesto = {"2025", "2026"}
    sin_real = presupuesto_sin_real(t, fecha)
    fuera = centros[~centros["fecha_contabilizacion"].str[:4].isin(anios_presupuesto)]
    op = t["operacion_mensual"]
    sin_mwh = sorted(op.loc[op["mwh_brutos"].map(Decimal) == 0, "mes"].str[:7])
    gasto_sin_mwh = centros[centros["fecha_contabilizacion"].str[:7].isin(sin_mwh)]
    sin_centro = ext[ext["centro_coste"] == ""]
    meses = sorted(ext["fecha_contabilizacion"].str[:7].unique())
    amort = ext[ext["clase_coste"].isin(CLASES_AMORTIZACION)]
    por_activo = {a: len(meses) - amort.loc[amort["activo"] == a, "fecha_contabilizacion"].str[:7].nunique()
                  for a in t["activos_fijos"]["activo"]}
    sin_apuntes = sorted(set(t["proyectos"]["proyecto"]) - set(ext["proyecto"]))
    pp = t["presupuesto_proyectos"]
    real_en_abiertos = int((pd.to_datetime(ext["fecha_contabilizacion"], format="%Y-%m-%d").dt.date > fecha).sum())
    meses_abiertos = len([m for m in pd.period_range(CALENDARIO["desde"], CALENDARIO["hasta"], freq="M")
                          if m.end_time.date() > fecha])
    cuentas = {
        "EX-01": {"meses": meses_abiertos, "registros": len(sin_real), "importe": suma(sin_real),
                  "apuntes_reales_en_esos_meses": real_en_abiertos,
                  "unidad": "filas del presupuesto de gasto pasado a filas, de los meses sin real"},
        "EX-02": {"meses": int(fuera["fecha_contabilizacion"].str[:7].nunique()), "registros": len(fuera),
                  "importe": suma(fuera["importe"]), "unidad": "apuntes a centros"},
        "EX-03": {"meses": sin_mwh, "registros": len(gasto_sin_mwh), "importe": suma(gasto_sin_mwh["importe"]),
                  "unidad": "apuntes a centros del mes"},
        "EX-04": {"registros": len(sin_centro), "importe": suma(sin_centro["importe"]),
                  "por_origen": {o: int(n) for o, n in sin_centro["origen"].value_counts().sort_index().items()},
                  "unidad": "apuntes"},
        "EX-05": {"registros": sum(por_activo.values()), "por_activo": por_activo, "meses_cerrados": len(meses),
                  "unidad": "pares de activo y mes"},
        "EX-06": {"proyectos": sin_apuntes, "registros": len(sin_apuntes),
                  "filas_de_presupuesto": int(pp["proyecto"].isin(sin_apuntes).sum()) * 12,
                  "importe": suma(pp.loc[pp["proyecto"].isin(sin_apuntes), MESES].to_numpy().ravel()),
                  "unidad": "proyectos"},
    }
    return [e | cuentas[e["id"]] for e in EXCLUSIONES]


def leer_aprobacion(md):
    """Busca la línea fija de aprobación solo en el apartado «Decisiones de modelado»."""
    vacio = {"aprobado": False, "fecha": None, "quien": None}
    if not md.exists():
        return vacio
    texto = md.read_text(encoding="utf-8")
    apartado = re.search(r"^##[^\n]*Decisiones de modelado[^\n]*\n(.*?)(?=^## |\Z)", texto, re.M | re.S)
    if not apartado:
        return vacio
    linea = re.search(r"^Aprobado: sí · ([^<>\n·]+?) · (\d{4}-\d{2}-\d{2})\s*$", apartado.group(1), re.M)
    if not linea:
        return vacio
    return {"aprobado": True, "fecha": linea.group(2), "quien": linea.group(1).strip()}


# =====================================================================================================================
# 4. Validación, JSON e informe
# =====================================================================================================================

def validar(r):
    """Cada afirmación del diseño, calculada; las que no se cumplen van a fallos."""
    cp, dim = r["claves_propias"], r["dimensiones"]
    lista = [(f"clave del grano única en {x['tabla']} ({', '.join(x['clave_grano'])})",
              x["clave_unica"] and not x["columnas_faltan"]) for x in r["tablas"]]
    lista += [("documento y posición únicos en el extracto",
               r["unicidad_extra"]["documento_posicion"]["filas_repetidas"] == 0),
              ("mismo tipo y sin espacios en las claves de cada relación",
               all(x["mismo_tipo"] is not False for x in r["relaciones"])),
              ("cada fecha de los hechos dentro del calendario", r["calendario"]["hechos_dentro"]),
              ("cada apunte en el mes de su fichero", r["calendario"]["apuntes_fuera_del_mes_de_su_fichero"] == 0),
              ("ningún mes del real falta", r["calendario"]["meses_del_real_que_faltan"] == []),
              ("los presupuestos suman lo mismo al pasarlos a filas, de las dos formas",
               all(p["suma_cuadra"] for p in r["power_query"]["paso_a_filas"])),
              ("ninguna celda de mes vacía, que Power Query perdería al pasar a filas",
               all(p["celdas_de_mes_vacias"] == 0 for p in r["power_query"]["paso_a_filas"])),
              ("el árbol de centros tiene tres niveles y los nodos no reciben apuntes",
               dim["arbol_centros"]["se_puede_aplanar"]),
              ("el proyecto de cada apunte es el de su elemento",
               dim["elemento_y_proyecto"]["apuntes_con_proyecto_distinto_del_de_su_elemento"] == 0),
              ("cada proyecto presupuestado empieza y acaba en el mismo año",
               all(v["igual"] for v in dim["anio_de_cada_proyecto_presupuestado"].values())),
              ("ningún apunte lleva elemento de proyecto y activo a la vez",
               cp["codigo_proyecto_y_activo"]["apuntes_con_activo_y_elemento"] == 0),
              ("cada apunte de mantenimiento en parada tiene una sola liquidación en su documento, por el importe "
               "contrario", cp["mantenimiento_en_parada"]["con_su_liquidacion"] == cp["mantenimiento_en_parada"]
               ["apuntes"]),
              ("las huellas de data/raw/ son iguales antes y después", r["huellas"]["iguales"])]
    if r["huellas"]["iguales_que_calidad"] is not None:
        lista.append(("las huellas de data/raw/ son las de entradas en calidad-datos.json",
                      r["huellas"]["iguales_que_calidad"]))
    if r["power_query"]["vacios"]["iguales_que_calidad"] is not None:
        lista.append(("las celdas vacías por columna son las de calidad-datos.json",
                      r["power_query"]["vacios"]["iguales_que_calidad"]))
    comprobaciones = [{"comprobacion": c, "cumple": bool(ok)} for c, ok in lista]
    return {"comprobaciones": comprobaciones, "fallos": [c for c in comprobaciones if not c["cumple"]]}


def es(valor):
    """Un número o un importe en texto, escrito a la española."""
    if valor is None:
        return "sin dato"
    if isinstance(valor, str) and re.fullmatch(r"-?\d+(\.\d+)?", valor):
        entero, _, dec_ = valor.partition(".")
        signo = "-" if entero.startswith("-") else ""
        entero = f"{int(entero.lstrip('-')):,}".replace(",", ".")
        return f"{signo}{entero},{dec_}" if dec_ else f"{signo}{entero}"
    if isinstance(valor, int):
        return f"{valor:,}".replace(",", ".")
    return str(valor)


def informe(r):
    """El informe para la persona, generado solo con lo que trae el JSON."""
    s = ["# Modelado de datos · comprobación del diseño", "",
         f"Generado por `{r['script']}` el {r['fecha_ejecucion']} a partir de `informes/modelado-datos.json`. "
         f"Fecha de los datos: {r['fecha_datos']}. El diseño está en `{r['diseno']}`.", "", "## Resumen", "",
         f"- **Estado:** {r['resultado']['estado']}; riesgo {r['resultado']['riesgo']}.",
         f"- {r['resultado']['resumen']}",
         f"- **Aprobación del diseño:** {'sí, ' + r['aprobado']['quien'] + ' el ' + r['aprobado']['fecha'] if r['aprobado']['aprobado'] else 'pendiente de la persona responsable'}.",
         f"- **Siguiente:** {r['resultado']['siguiente']}", "", "## Tablas y grano", "",
         "| Tabla de origen | En el modelo | Tipo | Grano | Clave del grano | Filas | ¿Única? |", "|---|---|---|---|---|---:|---|"]
    for x in r["tablas"]:
        s.append(f"| {x['tabla']} | {x['modelo']} | {x['tipo']} | {x['grano']} | {', '.join(x['clave_grano'])} | "
                 f"{es(x['filas'])} | {'sí' if x['clave_unica'] else 'no, ' + es(x['filas_repetidas']) + ' filas'} |")
    u = r["unicidad_extra"]["documento_posicion"]
    s += ["", f"En el extracto, la pareja documento y posición tiene {es(u['filas_repetidas'])} filas repetidas.", "",
          "## Relaciones", "", "| Id | Desde | Hacia | Claves | Cardinalidad | Activa | ¿Mismo tipo? |",
          "|---|---|---|---|---|---|---|"]
    for x in r["relaciones"]:
        mt = {True: "sí", False: "no", None: "se forma en Power Query"}[x["mismo_tipo"]]
        s.append(f"| {x['id']} | {x['desde']} | {x['hacia']} | {', '.join(x['clave_desde'])} → "
                 f"{', '.join(x['clave_hacia'])} | {x['cardinalidad']} | {x['activa']} | {mt} |")
    c = r["calendario"]
    s += ["", "## Calendario", "",
          f"- Por días, del {c['desde']} al {c['hasta']}: {es(c['dias'])} días y {es(c['meses'])} meses, de ellos "
          f"{es(c['meses_cerrados'])} cerrados ({c['primer_mes_cerrado']} a {c['ultimo_mes_cerrado']}).",
          f"- El real ocupa {es(c['meses_del_real'])} meses, sin ninguno que falte; primer mes completo: "
          f"{'sí' if c['primer_periodo_completo'] else 'no'}; último: {'sí' if c['ultimo_periodo_completo'] else 'no'}.",
          f"- Fechas de los hechos dentro del calendario: {'sí' if c['hechos_dentro'] else 'no'}. No se construye "
          f"hasta que se apruebe el diseño.", "", "| Tabla | Columna | Mínimo | Máximo | Fuera | Con el calendario |",
          "|---|---|---|---|---:|---|"]
    for x in r["fechas"]:
        s.append(f"| {x['tabla']} | {x.get('columna', 'mes que sale de la tabla')} | {x['minimo']} | {x['maximo']} | "
                 f"{es(x['fuera_del_calendario'])} | {x['con_calendario']} |")
    s += ["", "## Registro de exclusiones", "", "| Id | Qué sale | De qué cálculo | Registros | Importe (€) | ¿Recuperable? |",
          "|---|---|---|---:|---:|---|"]
    for x in r["exclusiones"]:
        s.append(f"| {x['id']} | {x['que_sale']} | {x['de_que_calculo']} | {es(x['registros'])} {x['unidad']} | "
                 f"{es(x.get('importe'))} | {x['recuperable']} |")
    cp = r["claves_propias"]
    k, m = cp["codigo_proyecto_y_activo"], cp["mantenimiento_en_parada"]
    s += ["", "## Las dos claves propias del caso", "",
          f"- Códigos que son a la vez proyecto y activo: {', '.join(k['codigos'])}. Como activo, {es(k['apuntes_como_activo'])} "
          f"apuntes por {es(k['importe_como_activo'])} €; como proyecto, por su elemento, {es(k['apuntes_como_proyecto'])} "
          f"apuntes por {es(k['importe_como_proyecto'])} €. Apuntes con elemento y activo a la vez: "
          f"{es(k['apuntes_con_activo_y_elemento'])}.",
          f"- Mantenimiento en parada: {es(m['apuntes'])} apuntes por {es(m['importe'])} €; "
          f"{es(m['con_su_liquidacion'])} encuentran su liquidación en su documento."]
    for d in m["detalle"]:
        s.append(f"  - apunte {d['id_apunte']} ({d['mes']}): {es(d['importe'])} €, liquidado desde "
                 f"{d['elemento_pep_liquidado']}, proyecto {d['proyecto']}.")
    s += ["", "## Power Query: el paso a filas", "",
          "| Presupuesto | Claves | Filas antes | Filas después | Suma (€) | ¿Cuadra? | ¿Las dos formas iguales? |",
          "|---|---|---:|---:|---:|---|---|"]
    for p in r["power_query"]["paso_a_filas"]:
        s.append(f"| {p['tabla']} | {', '.join(p['claves'])} | {es(p['filas_antes'])} | {es(p['filas_despues'])} | "
                 f"{es(p['suma'])} | {'sí' if p['suma_cuadra'] else 'no'} | {'sí' if p['las_dos_formas_iguales'] else 'no'} |")
    v = r["power_query"]["vacios"]
    igual = {True: "sí", False: "no", None: "no se pudo comparar"}[v["iguales_que_calidad"]]
    s += ["", f"Celdas vacías que Power Query tiene que volver a contar: {es(v['total'])} en total; iguales que en "
              f"el diagnóstico de calidad: {igual}.", "", "## Plan de cruces", "",
          "| Orden | Fase | Pregunta | Partida | Se une | Claves | Cardinalidad | Agregar antes |",
          "|---:|---|---|---|---|---|---|---|"]
    for p in r["plan_cruces"]:
        s.append(f"| {p['orden']} | {p['fase']} | {p['pregunta']} | {p['partida']} | {p['se_une']} | "
                 f"{', '.join(p['clave_partida'])} → {', '.join(p['clave_une'])} | {p['cardinalidad']} | "
                 f"{p['agregar_antes'] or 'no'} |")
    s += ["", "## Comprobaciones", ""]
    s += [f"- {'cumple' if x['cumple'] else 'NO CUMPLE'}: {x['comprobacion']}" for x in r["validacion"]["comprobaciones"]]
    s += ["", "## Decisiones pendientes", ""]
    s += [f"- {p['id']}: {p['pregunta']}. Opciones: {'; '.join(p['opciones'])}. {p['lo_que_cambia']}"
          for p in r["pendientes"]] or ["- Ninguna."]
    s += ["", "## Datos personales", "", r["datos_personales"], "", "## Teoría aplicada", ""]
    s += [f"- {x['apartado']}: {x['para']}." for x in r["teoria_aplicada"]]
    s += ["", "## Límites", "", *[f"- {x}" for x in r["limites"]], ""]
    return "\n".join(s)


def ejecutar(caso):
    """Hace las comprobaciones, escribe el JSON y el informe y devuelve el código de salida."""
    raw, informes = caso / "data" / "raw", caso / "informes"
    ruta_json, ruta_calidad = informes / "modelado-datos.json", informes / "calidad-datos.json"
    huellas_antes = huellas_raw(raw)
    # La fecha de cierre, del último extracto contrastado con el manifiesto; si no se puede fijar, para sin escribir
    try:
        fecha = fecha_cierre.fecha_de_cierre(raw)
    except fecha_cierre.FechaDeCierreMal as error:
        print(f"PARADO: no se puede fijar la fecha de cierre: {error}")
        return 1
    calidad = json.loads(ruta_calidad.read_text(encoding="utf-8")) if ruta_calidad.exists() else None
    t = leer_tablas(raw)

    # Comprobaciones del diseño, cada una en su función del apartado 3
    tablas = comprobar_tablas(t)
    ext = t["extracto"]
    rangos, calendario = comprobar_fechas(t, fecha)
    paso = comprobar_paso_a_filas(t)
    huellas_despues = huellas_raw(raw)
    suyas = {e["ruta"]: e["sha256"] for e in calidad["entradas"]} if calidad else None
    r = {"metodo": "modelado-datos", "version_metodo": VERSION_METODO, "script": "scripts/03_modelado_datos.py",
         "fecha_datos": fecha.isoformat(), "fecha_ejecucion": datetime.now().isoformat(timespec="seconds"),
         "entorno": {"python": platform.python_version(), "pandas": pd.__version__,
                     "numpy": np.__version__},
         "entradas": [{"ruta": ruta, "sha256": h, "filas": len(leer(caso / ruta)), "columnas": len(leer(caso / ruta).columns)}
                      for ruta, h in huellas_antes.items()],
         "diseno": "docs/modelo/modelo-datos.md",
         "aprobado": leer_aprobacion(caso / "docs" / "modelo" / "modelo-datos.md"),
         "tablas": tablas,
         "unicidad_extra": {"documento_posicion": {
             "tabla": "extracto", "clave": ["documento", "posicion"],
             "filas_repetidas": int(ext.duplicated(["documento", "posicion"], keep=False).sum())}},
         "escenarios": {x: sorted(t[x]["escenario"].unique()) for x in ("presupuesto_gasto_2025", "presupuesto_gasto_2026")},
         "relaciones": comprobar_relaciones(t), "fechas": rangos, "calendario": calendario,
         "dimensiones": comprobar_dimensiones(t), "claves_propias": comprobar_claves_propias(t),
         "power_query": {"paso_a_filas": paso, "vacios": contar_vacios(t, calidad),
                         "extracto": {"ficheros": int(ext["fichero"].nunique()), "filas": len(ext),
                                      "suma_importe": suma(ext["importe"])}},
         "exclusiones": contar_exclusiones(t, paso, fecha), "forma_entrega": "tablas_separadas", "plan_cruces": PLAN_CRUCES,
         "huellas": {"iguales": huellas_antes == huellas_despues, "ficheros": len(huellas_antes),
                     "iguales_que_calidad": (huellas_antes == suyas) if suyas is not None else None},
         "teoria_aplicada": TEORIA, "datos_personales": DATOS_PERSONALES,
         "limites": ["el script comprueba el grano y los tipos de las claves; si las claves casan entre tablas lo mide "
                     "integracion-datos (y ya lo contó el diagnóstico de calidad en sus cruces)",
                     "en pandas, a diferencia de SQL, las claves vacías se emparejan entre sí al cruzar: el plan dice "
                     "qué se hace con ellas antes de cruzar",
                     "un maestro que cambia con el tiempo se modela con la versión que hay, no con la vigente en la "
                     "fecha de cada hecho",
                     "lo que hace Power Query no se ejecuta aquí: las cifras del paso a filas y de los vacíos son las "
                     "que Power Query tiene que repetir"]}

    # La elección del paso a filas: lo que cambia hoy, medido con las dos formas
    iguales = all(p["las_dos_formas_iguales"] for p in paso)
    pendientes = [p | {"lo_que_cambia": ("Con los datos de hoy, ninguna cifra: las dos formas dan las mismas filas y la "
                                         "misma suma en los tres presupuestos. Cambia lo que pasa si la plantilla cambia "
                                         "de forma (modelo-datos.md, apartado de Power Query).") if iguales else
                       "Con los datos de hoy las dos formas dan filas o sumas distintas: ver paso_a_filas."}
                  for p in PENDIENTES]
    r["pendientes"] = pendientes
    r["validacion"] = validar(r)
    fallos = r["validacion"]["fallos"]
    aprobado = r["aprobado"]["aprobado"]
    if fallos:
        estado, riesgo = "PARADO", "alto"
        resumen = (f"{len(fallos)} afirmaciones del diseño no se cumplen en los datos: "
                   + "; ".join(f["comprobacion"] for f in fallos) + ". El diseño se revisa antes de seguir.")
        siguiente = "revisar el diseño con modelado-datos: los datos contradicen lo que afirma"
    elif not aprobado:
        estado, riesgo = "PARADO", "medio"
        resumen = (f"Las {len(r['validacion']['comprobaciones'])} afirmaciones del diseño se cumplen en los datos. "
                   f"El diseño espera la aprobación de la persona responsable, con {len(pendientes)} decisión pendiente.")
        siguiente = "aprobación del diseño por la persona responsable; después, reglas de transformación y Calendario"
    else:
        estado, riesgo = ("AVISO" if pendientes else "OK"), "bajo"
        resumen = (f"Diseño aprobado y sus {len(r['validacion']['comprobaciones'])} afirmaciones se cumplen. "
                   f"Quedan {len(pendientes)} decisiones pendientes.")
        siguiente = "reglas de transformación; construir el Calendario en data/processed/calendario.parquet"
    r["resultado"] = {"estado": estado, "riesgo": riesgo, "resumen": resumen,
                      "artefactos": ["informes/modelado-datos.json", "informes/modelado-datos.md"],
                      "siguiente": siguiente}
    orden = ["metodo", "version_metodo", "script", "fecha_datos", "fecha_ejecucion", "entorno", "entradas", "resultado",
             "pendientes"]
    r = {k: r[k] for k in orden} | {k: v for k, v in r.items() if k not in orden}

    # Escribir el JSON y, de él, el informe
    informes.mkdir(parents=True, exist_ok=True)
    ruta_json.write_text(json.dumps(r, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    (informes / "modelado-datos.md").write_text(informe(r), encoding="utf-8")
    print(f"{estado}: {resumen}")
    return 1 if fallos else 0


# =====================================================================================================================
# 5. Ejecución
# =====================================================================================================================

if __name__ == "__main__":
    argumentos = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    argumentos.add_argument("--caso", default=str(Path(__file__).resolve().parents[1]),
                            help="carpeta del caso (por defecto, la de este script)")
    sys.exit(ejecutar(Path(argumentos.parse_args().caso)))
