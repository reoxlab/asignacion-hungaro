# Asignación óptima en Morelia: el algoritmo húngaro — Reox Lab

Vídeo corto de la serie **Algoritmos en Morelia**: Asignación óptima (Kuhn-Munkres) de 8 repartidores a 8 pedidos con distancias viales reales, contra el reparto voraz en orden.

## Cifras medidas

- Reparto voraz: **26,09 km**
- Algoritmo húngaro: **19,17 km** (verificado por fuerza bruta, 8! asignaciones)
- Ahorro: **6,92 km (26,5 %)**, cambian 6 emparejamientos

## Cómo correr

```sh
python3 modelo.py       # mide e imprime las cifras (cifras.json)
python3 test_modelo.py  # tests del modelo
python3 render.py       # vídeo 1080×1920, 45 s (necesita ffmpeg y PIL)
```

El grafo vial (`datos/morelia.json.gz`, 64 115 nodos y 77 782 tramos) se
descargó de OpenStreetMap con `descargar_grafo.py` (Overpass API) y se
reutiliza en toda la serie. La música es el tema propio de Reox Lab
(CC0 1.0), variante «épica» derivada del slug.

## Datos y licencias

Calles © colaboradores de OpenStreetMap, licencia ODbL.
Código y vídeo: Reox Lab. Simulado con Python.
