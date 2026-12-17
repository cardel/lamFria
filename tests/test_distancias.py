import igraph as ig
import numpy as np

from lamfria import SIN_CAMINO, diametro, matriz_distancias
from lamfria.distancias import masas_por_radio


def test_matriz_coincide_con_igraph():
    g = ig.Graph.Famous("Zachary")
    D = matriz_distancias(g, bloque=7)
    assert D.dtype == np.uint16
    assert np.array_equal(D, np.asarray(g.distances(), dtype=int))
    assert diametro(D) == g.diameter()


def test_pares_sin_camino():
    g = ig.Graph(n=4, edges=[(0, 1)])
    D = matriz_distancias(g)
    assert D[0, 2] == SIN_CAMINO
    assert diametro(D) == 1
    assert diametro(matriz_distancias(ig.Graph(n=3))) == 0


def test_masas_por_radio():
    g = ig.Graph.Ring(10)
    masas = masas_por_radio(g, [0, 3], [1, 2, 5, 9], bloque=1)
    assert masas.tolist() == [[3, 5, 10, 10], [3, 5, 10, 10]]
    camino = ig.Graph(n=5, edges=[(0, 1), (1, 2), (2, 3)])
    assert masas_por_radio(camino, [4], [1, 3]).tolist() == [[1, 1]]


def test_distancia_demasiado_grande():
    import pytest

    g = ig.Graph(n=70000, edges=[(i, i + 1) for i in range(69999)])
    with pytest.raises(ValueError, match="uint16"):
        from lamfria.distancias import _filas

        _filas(g, [0])


def test_diametro_de_una_matriz_vacia():
    assert diametro(np.zeros((0, 0), dtype=np.uint16)) == 0
