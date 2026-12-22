#!/usr/bin/env python3
"""Asignación óptima (algoritmo húngaro) en Morelia (Reox Lab).

Serie «Algoritmos en Morelia» 10/14. Ocho repartidores y ocho pedidos
repartidos por la ciudad. El reparto voraz asigna en orden a cada
repartidor su pedido vialmente más cercano; el algoritmo húngaro
(Kuhn-Munkres) encuentra el reparto de costo total mínimo. Las
distancias son viales reales (Dijkstra sobre OpenStreetMap, respetando
sentidos únicos) y el óptimo se verifica por fuerza bruta en los tests
(8! = 40 320 repartos posibles).

Al ejecutarse imprime las cifras medidas y las guarda en cifras.json.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from grafo import adyacencia, cargar_grafo, dijkstra, nodo_mas_cercano

REPARTIDORES = [
    ("R1 · Centro", 19.7026, -101.1949),
    ("R2 · Acueducto", 19.7006, -101.1853),
    ("R3 · norte", 19.7350, -101.2000),
    ("R4 · poniente", 19.7050, -101.2250),
    ("R5 · sur", 19.6800, -101.1950),
    ("R6 · oriente", 19.7050, -101.1600),
    ("R7 · norponiente", 19.7250, -101.2150),
    ("R8 · suroriente", 19.6880, -101.1700),
]
PEDIDOS = [
    ("P1", 19.7100, -101.1900),
    ("P2", 19.6950, -101.2000),
    ("P3", 19.7328, -101.1819),
    ("P4", 19.7150, -101.2100),
    ("P5", 19.6850, -101.2050),
    ("P6", 19.6980, -101.1750),
    ("P7", 19.7200, -101.1700),
    ("P8", 19.6920, -101.1850),
]


def hungaro(costo):
    """Algoritmo húngaro (Kuhn-Munkres) para asignación de costo mínimo.

    Parámetros: matriz cuadrada de costos costo[i][j] (repartidor i,
    pedido j) en metros. Devuelve: lista asignacion donde
    asignacion[i] es el pedido del repartidor i, con costo total
    mínimo garantizado. Potenciales u/v: cada fila y columna resta su
    mínimo y el reparto óptimo se lee en los ceros que quedan.
    """
    n = len(costo)
    u = [0.0] * (n + 1)
    v = [0.0] * (n + 1)
    p = [0] * (n + 1)
    camino = [0] * (n + 1)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [float("inf")] * (n + 1)
        usado = [False] * (n + 1)
        while True:
            usado[j0] = True
            i0 = p[j0]
            delta = float("inf")
            j1 = 0
            for j in range(1, n + 1):
                if usado[j]:
                    continue
                actual = costo[i0 - 1][j - 1] - u[i0] - v[j]
                if actual < minv[j]:
                    minv[j] = actual
                    camino[j] = j0
                if minv[j] < delta:
                    delta = minv[j]
                    j1 = j
            for j in range(n + 1):
                if usado[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = camino[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break
    asignacion = [0] * n
    for j in range(1, n + 1):
        if p[j]:
            asignacion[p[j] - 1] = j - 1
    return asignacion


def reparto_voraz(costo):
    """Reparto voraz: en orden, cada repartidor toma su pedido más cerca.

    Parámetros: matriz de costos en metros.
    Devuelve: lista asignacion[i] = pedido del repartidor i.
    """
    libres = set(range(len(costo)))
    asignacion = []
    for i in range(len(costo)):
        j = min(libres, key=lambda j: costo[i][j])
        asignacion.append(j)
        libres.discard(j)
    return asignacion


def costo_total(asignacion, costo):
    """Costo total en metros de una asignación repartidor→pedido.

    Parámetros: asignación y matriz de costos. Devuelve: suma en metros.
    """
    return sum(costo[i][j] for i, j in enumerate(asignacion))


def reducciones(costo):
    """Etapas visibles del húngaro: restar mínimos de fila y de columna.

    Parámetros: matriz de costos en metros. Devuelve: dict con la
    matriz tras restar el mínimo de cada fila, tras restar además el
    mínimo de cada columna, y cuántos ceros quedan (el óptimo se lee
    entre esos ceros tras los ajustes de potenciales).
    """
    tras_filas = [[c - min(fila) for c in fila] for fila in costo]
    min_col = [min(tras_filas[i][j] for i in range(len(costo)))
               for j in range(len(costo))]
    tras_columnas = [[tras_filas[i][j] - min_col[j]
                      for j in range(len(costo))]
                     for i in range(len(costo))]
    ceros = sum(1 for fila in tras_columnas for c in fila if c < 1e-9)
    return {"tras_filas": tras_filas, "tras_columnas": tras_columnas,
            "ceros": ceros}


def medir():
    """Mide distancias viales y compara reparto voraz contra húngaro.

    Devuelve: dict con nodos, aristas, nodos de repartidores y pedidos,
    matriz de costos y rutas viales 8×8, ambas asignaciones y las
    reducciones del húngaro, para cifras, tests y render.
    """
    nodos, aristas = cargar_grafo()
    ady = adyacencia(nodos, aristas, dirigida=True)
    repartidores = [nodo_mas_cercano(nodos, lat, lon)[0]
                    for _, lat, lon in REPARTIDORES]
    pedidos = [nodo_mas_cercano(nodos, lat, lon)[0]
               for _, lat, lon in PEDIDOS]
    costo, rutas = [], []
    for origen in repartidores:
        fila_c, fila_r = [], []
        for destino in pedidos:
            res = dijkstra(ady, origen, destino)
            fila_c.append(res["distancia_m"])
            fila_r.append(res["ruta"])
        costo.append(fila_c)
        rutas.append(fila_r)
    return {
        "nodos": nodos, "aristas": aristas,
        "repartidores": repartidores, "pedidos": pedidos,
        "nombres_repartidores": [n for n, _, _ in REPARTIDORES],
        "nombres_pedidos": [n for n, _, _ in PEDIDOS],
        "costo": costo, "rutas": rutas,
        "voraz": reparto_voraz(costo), "optimo": hungaro(costo),
        "reducciones": reducciones(costo),
    }


def cifras(medicion):
    """Extrae las cifras publicables de una medición.

    Parámetros: el dict de ``medir``. Devuelve: dict JSON-serializable
    con km de cada reparto, ahorro, emparejamientos que cambian y el
    caso extremo (repartidor que más gana al pasar al óptimo).
    """
    costo = medicion["costo"]
    km_voraz = costo_total(medicion["voraz"], costo) / 1000.0
    km_optimo = costo_total(medicion["optimo"], costo) / 1000.0
    cambios = sum(1 for a, b in zip(medicion["voraz"], medicion["optimo"])
                  if a != b)
    ganancias = [(costo[i][medicion["voraz"][i]]
                  - costo[i][medicion["optimo"][i]]) / 1000.0
                 for i in range(len(costo))]
    i_max = max(range(len(costo)), key=lambda i: ganancias[i])
    return {
        "repartidores": len(REPARTIDORES),
        "pedidos": len(PEDIDOS),
        "repartos_posibles": 40320,
        "km_voraz": km_voraz,
        "km_optimo": km_optimo,
        "ahorro_km": km_voraz - km_optimo,
        "ahorro_pct": 100.0 * (km_voraz - km_optimo) / km_voraz,
        "emparejamientos_que_cambian": cambios,
        "ceros_tras_reducir": medicion["reducciones"]["ceros"],
        "mayor_ganancia": {
            "repartidor": medicion["nombres_repartidores"][i_max],
            "km_voraz": costo[i_max][medicion["voraz"][i_max]] / 1000.0,
            "km_optimo": costo[i_max][medicion["optimo"][i_max]] / 1000.0,
        },
    }


def main():
    """Mide, guarda cifras.json junto a este archivo e imprime el resumen."""
    datos = cifras(medir())
    ruta = Path(__file__).resolve().parent / "cifras.json"
    ruta.write_text(json.dumps(datos, indent=2, ensure_ascii=False))
    print(f"voraz: {datos['km_voraz']:.2f} km; húngaro: "
          f"{datos['km_optimo']:.2f} km")
    print(f"ahorro: {datos['ahorro_km']:.2f} km "
          f"({datos['ahorro_pct']:.1f} %), cambian "
          f"{datos['emparejamientos_que_cambian']} emparejamientos")


if __name__ == "__main__":
    main()
