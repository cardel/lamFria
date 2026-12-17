"""Generadores de redes con semilla explícita.

Las (u, v)-flowers siguen a Rozenfeld, Havlin y ben-Avraham (2007): la
generación 0 es una arista y cada generación reemplaza toda arista por dos
caminos paralelos de longitudes ``u`` y ``v``. Con ``w = u + v`` la generación
``n`` tiene ``w**n`` aristas y ``((w - 2) * w**n + w) / (w - 1)`` nodos. La tesis
cuenta las generaciones desde 1, así que su "séptima generación" es ``n = 6``.

Los modelos aleatorios usan un ``numpy.random.Generator``, no el generador
global de igraph, para que la misma semilla dé la misma red en cualquier
equipo.
"""

from __future__ import annotations

import igraph as ig
import numpy as np


def _rng(semilla) -> np.random.Generator:
    return np.random.default_rng(semilla)


def aristas_flor(u: int, v: int, n: int) -> int:
    """Número de aristas de la generación ``n``: ``(u + v) ** n``."""
    return (u + v) ** n


def nodos_flor(u: int, v: int, n: int) -> int:
    """Número de nodos de la generación ``n``: ``((w - 2) w**n + w) / (w - 1)``."""
    w = u + v
    return ((w - 2) * w**n + w) // (w - 1)


def flor(u: int, v: int, n: int) -> ig.Graph:
    """(u, v)-flower de generación ``n``, con ``1 <= u <= v`` y ``v >= 2``.

    Los nodos 0 y 1 son los extremos de la arista inicial.
    """
    if not (1 <= u <= v and v >= 2):
        raise ValueError("se requiere 1 <= u <= v y v >= 2")
    if n < 0:
        raise ValueError("la generación no puede ser negativa")
    aristas = [(0, 1)]
    total = 2
    for _ in range(n):
        nuevas = []
        for a, b in aristas:
            for largo in (u, v):
                previo = a
                for _ in range(largo - 1):
                    nuevas.append((previo, total))
                    previo = total
                    total += 1
                nuevas.append((previo, b))
        aristas = nuevas
    return ig.Graph(n=total, edges=aristas, directed=False)


def camino(n: int) -> ig.Graph:
    """Red lineal de ``n`` nodos (dimensión fractal 1)."""
    if n < 2:
        raise ValueError("el camino necesita al menos dos nodos")
    return ig.Graph(n=n, edges=[(i, i + 1) for i in range(n - 1)])


def malla(filas: int, columnas: int) -> ig.Graph:
    """Malla cuadrada de ``filas x columnas`` (dimensión fractal 2)."""
    if filas < 2 or columnas < 2:
        raise ValueError("la malla necesita al menos 2 x 2 nodos")
    return ig.Graph.Lattice([columnas, filas], circular=False)


def aleatoria(n: int, m: int, *, semilla) -> ig.Graph:
    """Red de Erdős y Rényi G(n, m): ``m`` aristas distintas elegidas al azar."""
    maximo = n * (n - 1) // 2
    if not 0 <= m <= maximo:
        raise ValueError(f"m debe estar entre 0 y {maximo}")
    rng = _rng(semilla)
    if 2 * m > maximo:
        i, j = np.triu_indices(n, k=1)
        elegidas = rng.choice(maximo, size=m, replace=False)
        return ig.Graph(n=n, edges=list(zip(i[elegidas].tolist(), j[elegidas].tolist())))
    pares: set[tuple[int, int]] = set()
    while len(pares) < m:
        a, b = (int(x) for x in rng.integers(n, size=2))
        if a != b:
            pares.add((min(a, b), max(a, b)))
    return ig.Graph(n=n, edges=sorted(pares))


def libre_escala(n: int, m: int, *, semilla) -> ig.Graph:
    """Red de Barabási y Albert: cada nodo nuevo se une a ``m`` nodos por grado.

    Parte de un grafo completo de ``m + 1`` nodos. Con ``m = 1`` da un árbol,
    como la red de 4000 nodos y 3999 aristas de la tesis.
    """
    if m < 1 or n <= m:
        raise ValueError("se requiere 1 <= m < n")
    rng = _rng(semilla)
    aristas = [(i, j) for i in range(m + 1) for j in range(i + 1, m + 1)]
    repetidos = [x for arista in aristas for x in arista] or [0]
    for nuevo in range(m + 1, n):
        destinos: set[int] = set()
        while len(destinos) < m:
            destinos.add(repetidos[int(rng.integers(len(repetidos)))])
        for d in sorted(destinos):
            aristas.append((nuevo, d))
            repetidos.extend((nuevo, d))
    return ig.Graph(n=n, edges=aristas)


def mundo_pequeno(n: int, k: int, p: float, *, semilla) -> ig.Graph:
    """Red de Watts y Strogatz: anillo con ``k`` vecinos por nodo y recableado ``p``.

    ``k`` es par. Cada arista ``(i, i + j)`` se recablea con probabilidad ``p``
    hacia un destino al azar que no produzca lazos ni aristas repetidas.
    """
    if k % 2 or k < 2 or k >= n:
        raise ValueError("k debe ser par, al menos 2 y menor que n")
    if not 0.0 <= p <= 1.0:
        raise ValueError("p debe estar entre 0 y 1")
    rng = _rng(semilla)
    vecinos = [set() for _ in range(n)]
    for i in range(n):
        for j in range(1, k // 2 + 1):
            vecinos[i].add((i + j) % n)
            vecinos[(i + j) % n].add(i)
    for j in range(1, k // 2 + 1):
        for i in range(n):
            b = (i + j) % n
            if rng.random() >= p or b not in vecinos[i]:
                continue
            if len(vecinos[i]) >= n - 1:
                continue
            while True:
                nuevo = int(rng.integers(n))
                if nuevo != i and nuevo not in vecinos[i]:
                    break
            vecinos[i].discard(b)
            vecinos[b].discard(i)
            vecinos[i].add(nuevo)
            vecinos[nuevo].add(i)
    aristas = [(i, j) for i in range(n) for j in vecinos[i] if i < j]
    return ig.Graph(n=n, edges=aristas)
