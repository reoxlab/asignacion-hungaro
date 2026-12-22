"""Tests de asignacion-hungaro: húngaro óptimo verificado por fuerza bruta.

Se corren con python3 -m pytest test_modelo.py o directamente con
python3 test_modelo.py (sin pytest) desde esta carpeta.
"""

import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from modelo import cifras, costo_total, medir

_MEDICION = None


def medicion():
    """Devuelve la medición compartida, calculándola una sola vez."""
    global _MEDICION
    if _MEDICION is None:
        _MEDICION = medir()
    return _MEDICION


def test_asignaciones_validas():
    """Voraz y húngaro asignan cada pedido exactamente una vez."""
    m = medicion()
    for asignacion in (m["voraz"], m["optimo"]):
        assert sorted(asignacion) == list(range(8))


def test_hungaro_es_optimo():
    """Ninguna de las 8! asignaciones cuesta menos que la húngara."""
    m = medicion()
    optimo = costo_total(m["optimo"], m["costo"])
    for perm in itertools.permutations(range(8)):
        assert costo_total(list(perm), m["costo"]) >= optimo - 1e-9


def test_hungaro_mejora_voraz():
    """El óptimo cuesta menos que el voraz en este reparto real."""
    m = medicion()
    assert costo_total(m["optimo"], m["costo"]) < \
        costo_total(m["voraz"], m["costo"])


def test_rutas_reales():
    """Cada ruta asignada empieza en el repartidor y acaba en su pedido."""
    m = medicion()
    for i, j in enumerate(m["optimo"]):
        ruta = m["rutas"][i][j]
        assert ruta[0] == m["repartidores"][i]
        assert ruta[-1] == m["pedidos"][j]
        assert len(ruta) > 1


def test_cifras_coherentes():
    """Las cifras publicables cuadran: voraz − óptimo = ahorro."""
    datos = cifras(medicion())
    assert abs(datos["km_voraz"] - datos["km_optimo"]
               - datos["ahorro_km"]) < 1e-9
    assert datos["emparejamientos_que_cambian"] == 6
    assert datos["ceros_tras_reducir"] == 11


if __name__ == "__main__":
    for nombre, funcion in sorted(globals().items()):
        if nombre.startswith("test_"):
            funcion()
            print(f"OK {nombre}")
    print("todos los tests en verde")
