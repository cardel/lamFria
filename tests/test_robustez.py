import igraph as ig
import numpy as np
import pytest

from lamfria import ESTRATEGIAS, curva_robustez, indice_r


def test_indice_r_de_schneider_en_un_grafo_completo():
    # quitando un nodo por paso, s(Q) = (N - Q) / N y R = (N - 1) / (2N)
    n = 20
    r = curva_robustez(ig.Graph.Full(n), "aleatorio", semilla=0, pasos=n)
    assert r.indice_r == pytest.approx((n - 1) / (2 * n))
    assert r.componente_gigante[-1] == 0.0
    assert np.allclose(r.fracciones, np.arange(1, n + 1) / n)


def test_indice_r_de_una_estrella_atacada_por_grado():
    # al quitar el centro primero, s(Q) = 1/N para Q < N, así que R = (N - 1) / N^2
    n = 15
    r = curva_robustez(ig.Graph.Star(n), "grado", semilla=0, pasos=n)
    assert r.indice_r == pytest.approx((n - 1) / n**2)
    aleatorio = curva_robustez(ig.Graph.Star(n), "aleatorio", semilla=0, pasos=n)
    assert aleatorio.indice_r > r.indice_r


def test_indice_r_vacio():
    with pytest.raises(ValueError):
        indice_r([])


def test_protocolo_de_la_tesis_diez_por_ciento():
    g = ig.Graph.Lattice([15, 20], circular=False)
    r = curva_robustez(g, "grado", semilla=1, pasos=10)
    assert np.allclose(r.fracciones, np.arange(1, 11) / 10)
    assert r.componente_gigante.size == 10
    assert np.all(np.diff(r.componente_gigante) <= 0)
    assert r.indice_r == pytest.approx(np.mean(r.componente_gigante))


@pytest.mark.parametrize("estrategia", ESTRATEGIAS)
def test_todas_las_estrategias(estrategia):
    g = ig.Graph.Famous("Zachary")
    opciones = {"genetico": {"tamano_poblacion": 6, "iteraciones": 5}, "recocido": {"iteraciones": 50}}
    r = curva_robustez(g, estrategia, semilla=3, pasos=5, opciones_ia=opciones)
    assert r.fracciones.tolist() == pytest.approx([7 / 34, 14 / 34, 20 / 34, 27 / 34, 1.0])
    assert 0.0 <= r.indice_r <= 1.0
    assert r.componente_gigante[-1] == 0.0
    otra = curva_robustez(g, estrategia, semilla=3, pasos=5, opciones_ia=opciones)
    assert np.array_equal(r.componente_gigante, otra.componente_gigante)
    assert r.como_dict()["estrategia"] == estrategia


def test_ataque_dirigido_es_peor_que_el_aleatorio_en_libre_escala():
    from lamfria import libre_escala

    g = libre_escala(400, 2, semilla=2)
    aleatorio = curva_robustez(g, "aleatorio", semilla=2, pasos=10)
    grado = curva_robustez(g, "grado", semilla=2, pasos=10)
    assert grado.indice_r < aleatorio.indice_r


def test_ia_con_componente_gigante_pequena():
    # la componente gigante tiene 3 nodos y hay que quitar 4: se completa al azar
    g = ig.Graph(n=8, edges=[(0, 1), (1, 2), (3, 4), (5, 6)])
    r = curva_robustez(g, "genetico", semilla=0, pasos=2, opciones_ia={"genetico": {"tamano_poblacion": 4}})
    assert r.fracciones.tolist() == [0.5, 1.0]


def test_multifractal_tras_cada_paso():
    from lamfria import flor

    g = flor(2, 2, 4)
    parametros = {"q": [0, 1, 2], "fraccion_centros": 0.5, "repeticiones": 1}
    r = curva_robustez(g, "aleatorio", semilla=1, pasos=4, multifractal=parametros)
    assert len(r.dimensiones) == 5
    assert len(r.dimensiones[0]) == 3
    assert r.dimensiones[-1] is None  # ya no quedan nodos
    assert r.q == [0.0, 1.0, 2.0]
    sin_q = curva_robustez(g, "grado", semilla=1, pasos=2, multifractal={"repeticiones": 1})
    assert len(sin_q.q) == 21


def test_errores():
    g = ig.Graph.Ring(10)
    with pytest.raises(ValueError, match="estrategia"):
        curva_robustez(g, "otra", semilla=0)
    with pytest.raises(ValueError, match="pasos"):
        curva_robustez(g, "grado", semilla=0, pasos=11)
    with pytest.raises(ValueError, match="dos nodos"):
        curva_robustez(ig.Graph(n=1), "grado", semilla=0)
