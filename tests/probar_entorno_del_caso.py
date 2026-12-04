"""Prueba de scripts/entorno_del_caso.py: el Python que ejecuta un script tiene las versiones del entorno congelado.

Los scripts 09, 10 y 11 paraban si Python no estaba en una carpeta concreta de un ordenador. En otro ordenador, o en un
entorno creado desde environment_congelado.yml, paraban aunque las versiones fueran las mismas. Lo que el candado
protege son las versiones, así que se comprueban las versiones.

Casos:
- E1 · con el environment_congelado.yml del caso y el intérprete del caso, no hay motivo para parar;
- E2 · un yml con otra versión de pandas da motivo, y el motivo nombra pandas (tiene que salir en rojo);
- E3 · un yml con otra versión de Python da motivo, y el motivo nombra Python;
- E4 · sin yml, da motivo;
- E5 · un yml sin la línea de pandas da motivo: no se puede comprobar lo que no está escrito;
- E6 · los scripts 09, 10 y 11 ya no llevan ninguna ruta de una carpeta de usuario y usan el módulo.

Datos pequeños escritos aquí, en una carpeta temporal. Sale con 0 si pasa y con 1 si falla.
Uso:
    python -W error tests/probar_entorno_del_caso.py
"""

import re
import sys
import tempfile
from pathlib import Path

CASO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CASO / "scripts"))

fallos = []


def comprobar(condicion, caso):
    """Apunta el caso si falla."""
    if not condicion:
        fallos.append(caso)
        print("FALLA:", caso)


def yml(carpeta, lineas):
    """Escribe un environment_congelado.yml pequeño con las líneas de dependencias dadas."""
    ruta = carpeta / "environment_congelado.yml"
    ruta.write_text("name: prueba\nchannels:\n  - defaults\ndependencies:\n" + "".join(f"  - {x}\n" for x in lineas),
                    encoding="utf-8")
    return ruta


def main():
    """Lanza los seis casos."""
    try:
        import entorno_del_caso as m
    except ImportError as e:
        print("FALLA: no se puede importar scripts/entorno_del_caso.py:", e)
        print("1 caso falla")
        return 1
    import platform
    from importlib.metadata import version
    py, pd_v = platform.python_version(), version("pandas")

    # E1 · el yml real del caso con el intérprete del caso
    comprobar(m.motivo_para_parar(CASO / "environment_congelado.yml") is None, "E1 el yml del caso da motivo para parar")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        # E2 · otra versión de pandas
        mot = m.motivo_para_parar(yml(tmp, [f"python={py}", "pandas=0.0.1"]))
        comprobar(mot is not None and "pandas" in mot, f"E2 otra versión de pandas no para: {mot}")
        # E3 · otra versión de Python
        mot = m.motivo_para_parar(yml(tmp, ["python=2.7.0", f"pandas={pd_v}"]))
        comprobar(mot is not None and "Python" in mot, f"E3 otra versión de Python no para: {mot}")
        # E4 · sin yml
        mot = m.motivo_para_parar(tmp / "no_existe.yml")
        comprobar(mot is not None, "E4 sin yml no para")
        # E5 · yml sin pandas
        mot = m.motivo_para_parar(yml(tmp, [f"python={py}"]))
        comprobar(mot is not None and "pandas" in mot, f"E5 un yml sin pandas no para: {mot}")

    # E6 · ninguna ruta de una carpeta de usuario en los tres scripts, y los tres usan el módulo
    for nombre in ("09_informe_final.py", "10_cuadro_de_mando.py", "11_cuadro_de_mando_html.py"):
        texto = (CASO / "scripts" / nombre).read_text(encoding="utf-8")
        comprobar(not re.search(r"envs[/\\\\]", texto) and "PYTHON_CASO" not in texto, f"E6 {nombre} lleva la ruta del intérprete")
        comprobar("entorno_del_caso" in texto, f"E6 {nombre} no usa entorno_del_caso")

    print(f"Intérprete: {sys.executable}")
    print(f"{len(fallos)} casos fallan" if fallos else "Todo pasa")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
