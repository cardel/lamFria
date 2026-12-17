"""Distancias más cortas entre todos los pares, por búsqueda en anchura de igraph.

La versión de 2018 llamaba ``snap.GetShortPath`` para cada par, una búsqueda
completa por par, y guardaba la matriz en ``float64``. Aquí se hace una
búsqueda por nodo origen, en bloques, y la matriz se guarda en ``uint16``:
una red de 10 000 nodos ocupa unos 200 MB.
"""

from __future__ import annotations

import igraph as ig
import numpy as np

from lamfria.paralelo import en_orden, estado, numero_trabajos, trozos

#: Valor que marca un par sin camino en la matriz de distancias.
SIN_CAMINO = int(np.iinfo(np.uint16).max)


def _filas(g: ig.Graph, fuentes) -> np.ndarray:
    filas = np.asarray(g.distances(source=list(fuentes), mode="all"), dtype=float)
    infinitas = ~np.isfinite(filas)
    if np.any(filas[~infinitas] >= SIN_CAMINO):
        raise ValueError("la red tiene distancias mayores que las que caben en uint16")
    filas[infinitas] = SIN_CAMINO
    return filas


def _tarea_filas(fuentes) -> np.ndarray:
    return _filas(estado()["red"], fuentes)


def matriz_distancias(g: ig.Graph, bloque: int = 512, trabajos: int = 1) -> np.ndarray:
    """Matriz ``n x n`` de distancias en saltos; ``SIN_CAMINO`` si no hay camino.

    Con ``trabajos`` distinto de 1 los bloques de filas se reparten entre procesos.
    """
    n = g.vcount()
    salida = np.empty((n, n), dtype=np.uint16)
    trabajos = numero_trabajos(trabajos)
    if trabajos > 1:
        bloque = min(bloque, trozos(n, trabajos))
    inicios = range(0, n, bloque)
    tareas = (range(inicio, min(n, inicio + bloque)) for inicio in inicios)
    for inicio, filas in zip(inicios, en_orden(_tarea_filas, tareas, trabajos, {"red": g}), strict=True):
        salida[inicio : inicio + filas.shape[0]] = filas
    return salida


def _masas(g: ig.Graph, centros: np.ndarray, radios: np.ndarray) -> np.ndarray:
    tope = int(radios.max()) + 1
    filas = _filas(g, centros)
    k = centros.size
    clase = np.minimum(filas, tope).astype(np.int64)
    indices = (np.arange(k)[:, None] * (tope + 1) + clase).ravel()
    cuentas = np.bincount(indices, minlength=k * (tope + 1)).reshape(k, tope + 1)
    return np.cumsum(cuentas, axis=1)[:, radios]


def _tarea_masas(centros: np.ndarray) -> np.ndarray:
    datos = estado()
    return _masas(datos["red"], centros, datos["radios"])


def masas_por_radio(g: ig.Graph, centros, radios, bloque: int = 512, trabajos: int = 1) -> np.ndarray:
    """Número de nodos a distancia menor o igual que cada radio, para cada centro.

    Devuelve un arreglo ``len(centros) x len(radios)``. No guarda la matriz
    completa: hace una búsqueda en anchura por centro y acumula un histograma.
    Con ``trabajos`` distinto de 1 los bloques de centros se reparten entre procesos.
    """
    centros = np.asarray(centros, dtype=int)
    radios = np.asarray(radios, dtype=int)
    trabajos = numero_trabajos(trabajos)
    if trabajos > 1:
        bloque = min(bloque, trozos(centros.size, trabajos))
    tareas = (centros[inicio : inicio + bloque] for inicio in range(0, centros.size, bloque))
    partes = en_orden(_tarea_masas, tareas, trabajos, {"red": g, "radios": radios})
    return np.concatenate([np.empty((0, radios.size), dtype=np.int64), *partes])


def diametro(distancias: np.ndarray) -> int:
    """Mayor distancia finita de la matriz."""
    finitas = distancias[distancias != SIN_CAMINO]
    if finitas.size == 0:
        return 0
    return int(finitas.max())
