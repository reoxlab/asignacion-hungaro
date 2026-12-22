# El algoritmo húngaro en Morelia — Reox Lab

Vídeo corto de la serie **Algoritmos en Morelia** (10/14): ocho
repartidores y ocho pedidos repartidos por la ciudad, ¿quién lleva
cada pedido para que el total sea el menor posible? Las distancias son
viales reales (Dijkstra sobre OpenStreetMap, respetando sentidos
únicos).

El reparto voraz asigna en orden a cada repartidor su pedido más
cercano, y el último paga el plato. El algoritmo húngaro
(Kuhn-Munkres) mira la tabla completa de costos: resta el mínimo de
cada fila y de cada columna, y el reparto óptimo se lee en los ceros
que quedan. El óptimo se verifica por fuerza bruta en los tests
(8! = 40 320 repartos posibles).

## Cifras medidas

- Reparto voraz: **26,09 km** (el último, R8, viaja **5,99 km**)
- Reparto óptimo: **19,17 km** (R8 baja a **1,72 km**)
- Ahorro: **6,92 km (26,5 %)**, cambian **6 de 8** emparejamientos
- Tras reducir filas y columnas quedan **11 ceros** en la tabla

## Cómo correr

```sh
python3 modelo.py       # mide e imprime las cifras (cifras.json)
python3 test_modelo.py  # tests: óptimo por fuerza bruta, rutas reales
python3 render.py       # vídeo 1080×1920, 60 s (ffmpeg, PIL, NumPy)
python3 render.py --previas 1.5,24,46   # fotogramas sueltos
```

El grafo vial (`datos/morelia.json.gz`, 64 115 nodos y 77 782 tramos)
se descargó de OpenStreetMap con `descargar_grafo.py` (Overpass API) y
se reutiliza en toda la serie.

## Datos y licencias

Calles © colaboradores de OpenStreetMap, licencia ODbL.
Código y vídeo: Reox Lab. Simulado con Python / NumPy.
