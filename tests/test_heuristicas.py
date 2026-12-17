import igraph as ig
import numpy as np
import pytest

from lamfria import aptitud, genetico, matriz_distancias, recocido
from lamfria.heuristicas import _aptitud, _Contexto, _ruleta


def test_aptitud_calculada_a_mano():
    # estrella de 5 nodos: centro 0 con grado 4, hojas con grado 1, diámetro 2
    g = ig.Graph.Star(5)
    # centros {0, 1}: grado medio 2,5/4; distancia media 1/2
    assert aptitud(g, [0, 1]) == pytest.approx(2.5 / 4 + 1 / 2)
    # centros {1, 2}: grado medio 1/4; distancia media 2/2
    assert aptitud(g, [1, 2]) == pytest.approx(0.25 + 1.0)
    # un solo centro: solo el factor de grado
    assert aptitud(g, [0]) == pytest.approx(1.0)


def test_contexto_rechaza_redes_pequenas_y_matrices_ajenas():
    with pytest.raises(ValueError, match="dos nodos"):
        _Contexto(ig.Graph(n=1), None)
    with pytest.raises(ValueError, match="no corresponde"):
        _Contexto(ig.Graph.Ring(5), np.zeros((2, 2), dtype=np.uint16))


def test_ruleta_con_aptitudes_nulas():
    rng = np.random.default_rng(0)
    assert 0 <= _ruleta(np.zeros(4), rng) < 4
    assert _ruleta(np.array([0.0, 0.0, 1.0]), rng) == 2


@pytest.fixture(scope="module")
def zachary():
    g = ig.Graph.Famous("Zachary")
    return g, matriz_distancias(g)


def test_genetico_mejora_y_respeta_el_tamano(zachary):
    g, D = zachary
    r = genetico(g, semilla=1, tamano_poblacion=20, iteraciones=40, distancias=D)
    n = g.vcount()
    assert int(0.4 * n) <= r.centros.size <= int(0.8 * n)
    assert np.unique(r.centros).size == r.centros.size
    assert r.aptitud == pytest.approx(_aptitud(_Contexto(g, D), r.centros))
    assert r.historia_max[-1] >= r.historia_max[0]
    assert r.historia_media[-1] >= r.historia_media[0]
    assert r.como_dict()["metodo"] == "genetico"


def test_genetico_tamano_fijo_aburrimiento_y_semilla(zachary):
    g, D = zachary
    a = genetico(g, semilla=5, tamano_poblacion=10, iteraciones=500, aburrimiento=3, tamano=4, distancias=D)
    assert a.centros.size == 4
    assert a.iteraciones < 500
    b = genetico(g, semilla=5, tamano_poblacion=10, iteraciones=500, aburrimiento=3, tamano=4, distancias=D)
    assert np.array_equal(a.centros, b.centros)
    todo = genetico(g, semilla=5, tamano_poblacion=4, iteraciones=3, prob_mutacion=1.0, tamano=34, distancias=D)
    assert todo.centros.size == 34


@pytest.mark.parametrize(
    "kwargs",
    [
        {"tamano_poblacion": 1},
        {"fraccion_nuevos": 0.0},
        {"prob_mutacion": 1.5},
        {"iteraciones": 0},
        {"tamano": 0},
        {"tamano": 99},
    ],
)
def test_genetico_parametros_invalidos(zachary, kwargs):
    g, D = zachary
    with pytest.raises(ValueError):
        genetico(g, semilla=0, distancias=D, **kwargs)


def test_recocido_aptitud_incremental_coincide(zachary):
    g, D = zachary
    r = recocido(g, semilla=2, tamano=8, iteraciones=400, distancias=D)
    assert r.centros.size == 8 and np.unique(r.centros).size == 8
    assert r.aptitud == pytest.approx(_aptitud(_Contexto(g, D), r.centros))
    assert r.aptitud >= max(r.historia_media)
    assert len(r.historia_media) == 400
    otra = recocido(g, semilla=2, tamano=8, iteraciones=400, distancias=D)
    assert np.array_equal(r.centros, otra.centros)


def test_recocido_mejora_a_un_estado_al_azar(zachary):
    g, D = zachary
    r = recocido(g, semilla=3, tamano=0.2, iteraciones=2000, distancias=D)
    ctx = _Contexto(g, D)
    rng = np.random.default_rng(3)
    al_azar = np.mean([_aptitud(ctx, rng.choice(34, size=r.centros.size, replace=False)) for _ in range(50)])
    assert r.aptitud > al_azar


def test_recocido_sin_vecinos_libres():
    # en un grafo completo con todos los nodos en el estado no hay vecino libre
    g = ig.Graph.Full(4)
    r = recocido(g, semilla=0, tamano=4, iteraciones=5)
    assert r.centros.tolist() == [0, 1, 2, 3]


@pytest.mark.parametrize(
    "kwargs",
    [{"iteraciones": 0}, {"temperatura_final": 0.0}, {"temperatura_final": 5000.0}, {"tamano": 0}],
)
def test_recocido_parametros_invalidos(zachary, kwargs):
    g, D = zachary
    with pytest.raises(ValueError):
        recocido(g, semilla=0, distancias=D, **kwargs)
