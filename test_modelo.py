"""Tests de asignacion-hungaro: húngaro óptimo verificado por fuerza bruta.

Se corren con ``python3 -m pytest test_modelo.py`` o directamente con
``python3 test_modelo.py`` (sin pytest) desde esta carpeta.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from modelo import medir

_MEDICION = None


def medicion():
    """Devuelve la medición compartida, calculándola una sola vez."""
    global _MEDICION
    if _MEDICION is None:
        _MEDICION = medir()
    return _MEDICION

import itertools


def test_asignaciones_validas():
    """Voraz y húngaro asignan cada pedido exactamente una vez."""
    m = medicion()
    for asignacion in (m["voraz"], m["optimo"]):
        assert sorted(asignacion) == list(range(8))


def test_hungaro_es_optimo():
    """Ninguna de las 8! asignaciones cuesta menos que la húngara."""
    from modelo import costo_total
    m = medicion()
    optimo = costo_total(m["optimo"], m["costo"])
    for perm in itertools.permutations(range(8)):
        assert costo_total(list(perm), m["costo"]) >= optimo - 1e-9


def test_hungaro_no_empeora_voraz():
    """El óptimo cuesta igual o menos que el reparto voraz."""
    from modelo import costo_total
    m = medicion()
    assert costo_total(m["optimo"], m["costo"]) <= \
        costo_total(m["voraz"], m["costo"])

if __name__ == "__main__":
    for nombre, funcion in sorted(globals().items()):
        if nombre.startswith("test_"):
            funcion()
            print(f"OK {nombre}")
    print("todos los tests en verde")
