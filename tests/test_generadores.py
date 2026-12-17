import math

import igraph as ig
import pytest

from lamfria import aleatoria, aristas_flor, camino, cargar_red, flor, libre_escala, malla, mundo_pequeno, nodos_flor


@pytest.mark.parametrize("u, v", [(1, 2), (1, 3), (2, 2), (2, 3), (3, 3), (2, 4), (1, 5)])
@pytest.mark.parametrize("n", [0, 1, 2, 3, 4])
def test_nodos_y_aristas_de_las_flores(u, v, n):
    # M_n = w^n y N_n = ((w - 2) w^n + w) / (w - 1), con w = u + v
    g = flor(u, v, n)
    w = u + v
    assert g.ecount() == w**n == aristas_flor(u, v, n)
    assert g.vcount() * (w - 1) == (w - 2) * w**n + w
    assert g.vcount() == nodos_flor(u, v, n)
    assert g.is_connected() and g.is_simple()


def test_la_ecuacion_3_1_de_la_tesis_no_cuenta_los_nodos():
    # T(n) = (n + 1) T(n - 1), T(0) = 2 da 2 (n + 1)!: coincide con N_n hasta
    # n = 2 (4 y 12 nodos) y se separa desde n = 3 (44 frente a 48)
    for n in (1, 2):
        assert nodos_flor(2, 2, n) == 2 * math.factorial(n + 1)
    for n in range(3, 9):
        assert nodos_flor(2, 2, n) < 2 * math.factorial(n + 1)
    assert (nodos_flor(2, 2, 6), 2 * math.factorial(7)) == (2732, 10080)
    # el crecimiento es geométrico, de razón w = u + v
    assert nodos_flor(2, 2, 8) / nodos_flor(2, 2, 7) == pytest.approx(4, rel=1e-3)


@pytest.mark.parametrize(
    "n, nodos, aristas, grado, diametro, camino_medio",
    [
        (0, 2, 1, 1.0, 1, 1.0),
        (1, 4, 4, 2.0, 2, 1.33),
        (2, 12, 16, 2.67, 4, 2.3),
        (3, 44, 64, 2.91, 8, 4.35),
    ],
)
def test_tabla_3_1_flor_2_2(n, nodos, aristas, grado, diametro, camino_medio):
    g = flor(2, 2, n)
    assert (g.vcount(), g.ecount(), g.diameter()) == (nodos, aristas, diametro)
    assert 2 * g.ecount() / g.vcount() == pytest.approx(grado, abs=0.005)
    assert g.average_path_length() == pytest.approx(camino_medio, abs=0.005)


def test_tabla_3_2_flor_1_3_y_sus_erratas():
    filas = [(flor(1, 3, n), n) for n in range(4)]
    assert [g.vcount() for g, _ in filas] == [2, 4, 12, 44]
    assert [g.ecount() for g, _ in filas] == [1, 4, 16, 64]
    assert [g.diameter() for g, _ in filas] == [1, 2, 4, 6]
    g1 = filas[1][0]
    # la tabla da grado promedio 1 y camino medio 1,2 para la generación 1;
    # la generación 1 es un ciclo de 4 nodos: grado 2 y camino medio 4/3
    assert 2 * g1.ecount() / g1.vcount() == 2.0
    assert g1.average_path_length() == pytest.approx(4 / 3)
    # la tabla da 3,11 para la generación 3
    assert filas[3][0].average_path_length() == pytest.approx(3.408, abs=0.001)


def test_flores_de_2018_son_isomorfas_a_las_generadas(redes):
    # tabla 9.1: "séptima generación" con 2732 nodos y 4096 aristas es n = 6 aquí
    for nombre, (u, v) in {"floweru2v2.net": (2, 2), "floweru1v3.net": (1, 3)}.items():
        vieja = cargar_red(redes / "tesis2018" / nombre)
        assert vieja.isomorphic(flor(u, v, 6))


def test_diametros_de_la_tabla_9_1():
    assert flor(2, 2, 6).diameter() == 64
    assert flor(1, 3, 6).diameter() == 12


def test_flor_parametros_invalidos():
    with pytest.raises(ValueError):
        flor(3, 2, 2)
    with pytest.raises(ValueError):
        flor(1, 1, 2)
    with pytest.raises(ValueError):
        flor(2, 2, -1)


def test_camino_y_malla():
    assert camino(10).diameter() == 9
    m = malla(4, 5)
    assert (m.vcount(), m.ecount(), m.diameter()) == (20, 31, 7)
    with pytest.raises(ValueError):
        camino(1)
    with pytest.raises(ValueError):
        malla(1, 5)


def _iguales(a: ig.Graph, b: ig.Graph) -> bool:
    return sorted(a.get_edgelist()) == sorted(b.get_edgelist())


def test_aleatoria_con_semilla():
    a = aleatoria(200, 500, semilla=7)
    assert (a.vcount(), a.ecount()) == (200, 500) and a.is_simple()
    assert _iguales(a, aleatoria(200, 500, semilla=7))
    assert not _iguales(a, aleatoria(200, 500, semilla=8))
    densa = aleatoria(10, 40, semilla=1)
    assert densa.ecount() == 40 and densa.is_simple()
    with pytest.raises(ValueError):
        aleatoria(5, 11, semilla=1)


def test_libre_escala_con_semilla():
    arbol = libre_escala(500, 1, semilla=3)
    assert arbol.is_tree()
    g = libre_escala(1000, 3, semilla=3)
    assert g.ecount() == 6 + 3 * (1000 - 4) and g.is_simple()
    assert max(g.degree()) > 30  # concentradores
    assert _iguales(g, libre_escala(1000, 3, semilla=3))
    with pytest.raises(ValueError):
        libre_escala(3, 3, semilla=1)


def test_mundo_pequeno_con_semilla():
    # la tabla 9.1 trae 5000 nodos y 25000 aristas: k = 10
    g = mundo_pequeno(5000, 10, 0.1, semilla=5)
    assert (g.vcount(), g.ecount()) == (5000, 25000) and g.is_simple()
    anillo = mundo_pequeno(100, 4, 0.0, semilla=5)
    assert set(anillo.degree()) == {4}
    assert anillo.diameter() == 25
    recableada = mundo_pequeno(1000, 10, 0.1, semilla=5)
    assert recableada.diameter() < mundo_pequeno(1000, 10, 0.0, semilla=5).diameter()
    assert _iguales(recableada, mundo_pequeno(1000, 10, 0.1, semilla=5))
    completa = mundo_pequeno(5, 4, 1.0, semilla=1)
    assert completa.ecount() == 10
    for k, p in [(3, 0.1), (0, 0.1), (10, 0.1), (4, 1.5)]:
        with pytest.raises(ValueError):
            mundo_pequeno(10, k, p, semilla=1)
