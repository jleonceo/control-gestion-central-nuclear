"""Prueba de scripts/entorno_del_caso.py: avisa si el Python que ejecuta un script no tiene las versiones congeladas.

Los scripts 09, 10 y 11 paraban si Python no estaba en una carpeta concreta de un ordenador. En otro ordenador, o en un
entorno creado desde environment_congelado.yml, paraban aunque las versiones fueran las mismas. Lo que el candado
protege son las versiones, así que se comprueban las versiones.
Desde la versión 1.1 una versión distinta da un aviso y no para: environment.yml pide versiones mínimas y
environment_congelado.yml guarda las exactas con que pasaron las pruebas.

Casos:
- E1 · con el environment_congelado.yml del caso y el intérprete del caso, no hay motivo para parar;
- E2 · un yml con otra versión de pandas da motivo, y el motivo nombra pandas (tiene que salir en rojo);
- E3 · un yml con otra versión de Python da motivo, y el motivo nombra Python;
- E4 · sin yml, da motivo;
- E5 · un yml sin la línea de pandas da motivo: no se puede comprobar lo que no está escrito;
- E6 · los scripts 09, 10 y 11 no llevan ninguna ruta de una carpeta de usuario, usan el aviso y no paran por él;
- E7 · el aviso con otra versión de pandas devuelve el texto y no para;
- E8 · environment.yml pide versiones mínimas: ninguna dependencia fijada con un solo «=», y Python y pandas están.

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
    comprobar(m.diferencia_de_version(CASO / "environment_congelado.yml") is None,
              "E1 el yml del caso da una diferencia de versión")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        # E2 · otra versión de pandas
        mot = m.diferencia_de_version(yml(tmp, [f"python={py}", "pandas=0.0.1"]))
        comprobar(mot is not None and "pandas" in mot, f"E2 otra versión de pandas no para: {mot}")
        # E3 · otra versión de Python
        mot = m.diferencia_de_version(yml(tmp, ["python=2.7.0", f"pandas={pd_v}"]))
        comprobar(mot is not None and "Python" in mot, f"E3 otra versión de Python no para: {mot}")
        # E4 · sin yml
        mot = m.diferencia_de_version(tmp / "no_existe.yml")
        comprobar(mot is not None, "E4 sin yml no para")
        # E5 · yml sin pandas
        mot = m.diferencia_de_version(yml(tmp, [f"python={py}"]))
        comprobar(mot is not None and "pandas" in mot, f"E5 un yml sin pandas no para: {mot}")
        # E7 · el aviso: devuelve el texto y el script sigue
        try:
            aviso = m.avisar(yml(tmp, [f"python={py}", "pandas=0.0.1"]))
        except Exception as e:      # el aviso no puede parar el script
            aviso = f"revienta: {e}"
        comprobar(aviso is not None and "pandas" in aviso and "revienta" not in aviso, f"E7 el aviso no sale: {aviso}")

    # E6 · ninguna ruta de una carpeta de usuario en los tres scripts, y los tres usan el módulo
    for nombre in ("09_informe_final.py", "10_cuadro_de_mando.py", "11_cuadro_de_mando_html.py"):
        texto = (CASO / "scripts" / nombre).read_text(encoding="utf-8")
        comprobar(not re.search(r"envs[/\\\\]", texto) and "PYTHON_CASO" not in texto, f"E6 {nombre} lleva la ruta del intérprete")
        comprobar("entorno_del_caso.avisar()" in texto, f"E6 {nombre} no usa el aviso de entorno_del_caso")
        comprobar("motivo_para_parar" not in texto, f"E6 {nombre} sigue parando por la versión")

    # E8 · environment.yml con versiones mínimas
    deps = re.findall(r"^\s*-\s*(\S+)\s*$", (CASO / "environment.yml").read_text(encoding="utf-8"), re.MULTILINE)
    fijas = [x for x in deps if re.fullmatch(r"[\w.-]+=[^=<>]+", x)]
    comprobar(not fijas, f"E8 environment.yml fija versiones exactas: {fijas[:3]}")
    comprobar(any(x.startswith("python>=") for x in deps) and any(x.startswith("pandas>=") for x in deps),
              "E8 environment.yml no pide la versión mínima de Python y de pandas")

    print(f"Intérprete: {sys.executable}")
    print(f"{len(fallos)} casos fallan" if fallos else "Todo pasa")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
