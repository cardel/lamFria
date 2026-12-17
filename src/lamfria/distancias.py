"""Distancias más cortas entre todos los pares, por búsqueda en anchura de igraph.

La versión de 2018 llamaba ``snap.GetShortPath`` para cada par, una búsqueda
completa por par, y guardaba la matriz en ``float64``. Aquí se hace una
búsqueda por nodo origen, en bloques, y la matriz se guarda en ``uint16``:
una red de 10 000 nodos ocupa unos 200 MB.
"""

from __future__ import annotations

import igraph as ig
import numpy as np

#: Valor que marca un par sin camino en la matriz de distancias.
SIN_CAMINO = int(np.iinfo(np.uint16).max)


def _filas(g: ig.Graph, fuentes) -> np.ndarray:
    filas = np.asarray(g.distances(source=list(fuentes), mode="all"), dtype=float)
    infinitas = ~np.isfinite(filas)
    if np.any(filas[~infinitas] >= SIN_CAMINO):
        raise ValueError("la red tiene distancias mayores que las que caben en uint16")
    filas[infinitas] = SIN_CAMINO
    return filas


def matriz_distancias(g: ig.Graph, bloque: int = 512) -> np.ndarray:
    """Matriz ``n x n`` de distancias en saltos; ``SIN_CAMINO`` si no hay camino."""
    n = g.vcount()
    salida = np.empty((n, n), dtype=np.uint16)
    for inicio in range(0, n, bloque):
        fin = min(n, inicio + bloque)
        salida[inicio:fin] = _filas(g, range(inicio, fin))
    return salida


def masas_por_radio(g: ig.Graph, centros, radios, bloque: int = 512) -> np.ndarray:
    """Número de nodos a distancia menor o igual que cada radio, para cada centro.

    Devuelve un arreglo ``len(centros) x len(radios)``. No guarda la matriz
    completa: hace una búsqueda en anchura por centro y acumula un histograma.
    """
    centros = np.asarray(centros, dtype=int)
    radios = np.asarray(radios, dtype=int)
    tope = int(radios.max()) + 1
    salida = np.empty((centros.size, radios.size), dtype=np.int64)
    for inicio in range(0, centros.size, bloque):
        trozo = centros[inicio : inicio + bloque]
        filas = _filas(g, trozo)
        k = trozo.size
        clase = np.minimum(filas, tope).astype(np.int64)
        indices = (np.arange(k)[:, None] * (tope + 1) + clase).ravel()
        cuentas = np.bincount(indices, minlength=k * (tope + 1)).reshape(k, tope + 1)
        acumuladas = np.cumsum(cuentas, axis=1)
        salida[inicio : inicio + k] = acumuladas[:, radios]
    return salida


def diametro(distancias: np.ndarray) -> int:
    """Mayor distancia finita de la matriz."""
    finitas = distancias[distancias != SIN_CAMINO]
    if finitas.size == 0:
        return 0
    return int(finitas.max())
