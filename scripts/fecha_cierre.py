"""La fecha de cierre del caso, sacada de los datos que han llegado (reglas de negocio 1.10, §5, «Fechas»).

La fecha de referencia es el último día del último mes con real: el del último extracto de SAP de data/raw/. Si la
entrega trae manifiesto con su corte, el corte tiene que ser esa misma fecha; si no lo es, se para, porque la entrega
y los ficheros dicen cosas distintas.

Lo usan scripts/01_diccionario_datos.py, 02_calidad_datos.py, 03_modelado_datos.py, 04_transformacion_datos.py y
06_indicadores.py. Este módulo no lee ni escribe nada al importarse.
Prueba: tests/probar_fecha_cierre.py.
"""

import calendar
import json
import re
from datetime import date
from pathlib import Path

# Un extracto mensual se llama extracto_AAAAMM.csv; cualquier otro nombre no es un mes del cierre
PATRON_EXTRACTO = re.compile(r"extracto_(\d{4})(\d{2})\.csv")


class FechaDeCierreMal(Exception):
    """No se puede fijar la fecha de cierre: no hay extractos o el manifiesto declara otro corte."""


def fecha_de_cierre(raw, hoy=None):
    """El último día del último mes con extracto en `raw`, contrastado con el corte del manifiesto si lo trae.

    Para también si ese mes todavía no ha terminado a fecha de hoy, o si falta un mes entre el primer y el último
    extracto: un extracto adelantado o un hueco no pueden mover la fecha de cierre."""
    raw = Path(raw)
    meses = sorted((int(m.group(1)), int(m.group(2))) for p in raw.glob("extracto_*.csv")
                   if (m := PATRON_EXTRACTO.fullmatch(p.name)))
    if not meses:
        raise FechaDeCierreMal(f"no hay ningún extracto_AAAAMM.csv en {raw}")
    anio, mes = meses[-1]
    fecha = date(anio, mes, calendar.monthrange(anio, mes)[1])
    hoy = hoy or date.today()
    if fecha >= hoy:
        raise FechaDeCierreMal(f"el último extracto es de {mes:02d}/{anio}, un mes que no ha terminado a "
                               f"{hoy.strftime('%d/%m/%Y')}")
    seguidos = [(a, m) for a in range(meses[0][0], anio + 1) for m in range(1, 13)
                if meses[0] <= (a, m) <= meses[-1]]
    faltan = [f"{m:02d}/{a}" for a, m in seguidos if (a, m) not in set(meses)]
    if faltan:
        raise FechaDeCierreMal(f"faltan los extractos de {', '.join(faltan)} entre el primero y el último")
    manifiesto = raw / "manifest.json"
    if manifiesto.exists():
        corte = json.loads(manifiesto.read_text(encoding="utf-8")).get("corte")
        if corte is not None and corte != fecha.isoformat():
            raise FechaDeCierreMal(f"el último extracto da el {fecha.isoformat()} y el manifiesto declara el corte "
                                   f"{corte}: la entrega no está completa o el manifiesto no es el suyo")
    return fecha


def anio_cerrado(fecha, anio):
    """Si el año `anio` está cerrado entero a la fecha de cierre: su 31 de diciembre es la fecha o anterior."""
    return fecha >= date(anio, 12, 31)
