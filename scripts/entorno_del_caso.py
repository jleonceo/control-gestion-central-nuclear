"""Comprueba que el Python que ejecuta un script tiene las versiones del entorno congelado del caso.

Un Python con otras versiones de pandas puede dar otras cifras sin avisar. Las
versiones con que pasaron las pruebas están en environment_congelado.yml. Se comparan la de Python y la de pandas, que
es la librería con que se calcula todo; la carpeta donde está instalado Python no importa.

Lo usan scripts/09_informe_final.py, 10_cuadro_de_mando.py y 11_cuadro_de_mando_html.py. Este módulo no lee ni escribe
nada al importarse. Prueba: tests/probar_entorno_del_caso.py.
"""

import platform
import re
from importlib.metadata import version
from pathlib import Path

YML_DEL_CASO = Path(__file__).resolve().parents[1] / "environment_congelado.yml"


def motivo_para_parar(yml=YML_DEL_CASO):
    """None si Python y pandas tienen las versiones del yml; si no, el motivo para parar."""
    yml = Path(yml)
    if not yml.exists():
        return f"no está {yml.name}, que fija las versiones del entorno del caso"
    texto = yml.read_text(encoding="utf-8")
    actuales = {"python": ("Python", platform.python_version()), "pandas": ("pandas", version("pandas"))}
    for paquete, (nombre, actual) in actuales.items():
        m = re.search(rf"^\s*-\s*{paquete}=([^\s=]+)\s*$", texto, re.MULTILINE)
        if m is None:
            return f"{yml.name} no fija la versión de {nombre}"
        if m.group(1) != actual:
            return (f"este Python tiene {nombre} {actual} y el entorno del caso, {m.group(1)}: "
                    f"crea el entorno con conda env create -f {yml.name}")
    return None
