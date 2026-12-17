import igraph as ig
import numpy as np
import pytest

from lamfria import bcc, bcfs, bcfs_y_bcc, cbb, matriz_distancias, sandbox
from lamfria.multifractal import _cubrimiento, _log_escala

Q = [-2, 0, 1, 2, 3]


def test_cubrimiento_cubre_todo_y_respeta_el_radio():
    g = ig.Graph.Famous("Zachary")
    D = matriz_distancias(g)
    rng = np.random.default_rng(0)
    for radio in (1, 2, 3):
        orden = rng.permutation(g.vcount())
        tamanos = _cubrimiento(D, orden, radio)
        assert tamanos.sum() == g.vcount()
        assert np.all(tamanos >= 1)


def test_cubrimiento_de_un_camino_con_orden_fijo():
    g = ig.Graph(n=7, edges=[(i, i + 1) for i in range(6)])
    D = matriz_distancias(g)
    # centros 1 y 4 con radio 1 cubren 0..2 y 3..5; queda el 6
    tamanos = _cubrimiento(D, np.array([1, 4, 0, 2, 3, 5, 6]), 1)
    assert tamanos.tolist() == [3, 3, 1]


@pytest.mark.parametrize("metodo", [bcfs, bcc])
def test_propiedades_de_la_particion(metodo, flor_2_2_6):
    g, D = flor_2_2_6
    r = metodo(g, Q, semilla=1, secuencias=3, radios=[1, 2, 4, 8, 16, 32, 64], distancias=D)
    # Z_r(1) = sum mu = 1, así que tau(1) = 0
    assert r.tau[Q.index(1)] == pytest.approx(0.0, abs=1e-9)
    # Z_r(0) es el número de cajas y tau(0) = -D(0)
    assert np.allclose(np.exp(r.log_z[Q.index(0)]), r.cajas)
    assert r.tau[Q.index(0)] == pytest.approx(-r.D0)
    # D(q) no crece con q
    assert np.all(np.diff(r.D) <= 1e-9)
    assert r.cajas[-1] == 1
    assert r.nodos == 2732 and r.diametro == 64
    assert r.delta_D == pytest.approx(r.D_max - r.D_min)


def test_bcc_usa_menos_cajas_que_el_promedio_de_bcfs(flor_2_2_6):
    g, D = flor_2_2_6
    radios = [1, 2, 4, 8]
    a = bcfs(g, Q, semilla=4, secuencias=6, radios=radios, distancias=D)
    b = bcc(g, Q, semilla=4, secuencias=6, radios=radios, distancias=D)
    assert np.all(b.cajas <= a.cajas)


def test_misma_semilla_mismo_resultado(flor_2_2_6):
    g, D = flor_2_2_6
    radios = [2, 4, 8]
    for metodo in (bcfs, bcc):
        a = metodo(g, Q, semilla=11, secuencias=2, radios=radios, distancias=D)
        b = metodo(g, Q, semilla=11, secuencias=2, radios=radios, distancias=D)
        assert np.array_equal(a.D, b.D)
    s1 = sandbox(g, Q, semilla=11, repeticiones=2, radios=radios, distancias=D)
    s2 = sandbox(g, Q, semilla=11, repeticiones=2, radios=radios)
    assert np.allclose(s1.D, s2.D)


def test_sandbox_sobre_un_anillo_es_exacto():
    # en un anillo M(r) = 2r + 1 para todo centro: D(q) es igual para todo q
    g = ig.Graph.Ring(401)
    r = sandbox(g, Q, semilla=0, fraccion_centros=0.1, repeticiones=2, radios=[10, 20, 40, 80], escala="caja")
    assert np.allclose(r.D, 1.0)
    assert r.D0 == pytest.approx(1.0, abs=1e-9)
    assert r.delta_D == pytest.approx(0.0, abs=1e-9)
    assert r.r2[0] == pytest.approx(1.0)


def test_sandbox_q_igual_a_uno_y_resumen(flor_2_2_6):
    g, D = flor_2_2_6
    r = sandbox(g, Q, semilla=3, repeticiones=2, radios=[2, 4, 8, 16], distancias=D)
    resumen = r.resumen()
    assert set(resumen) >= {"D0", "D1", "D2", "D_max", "D_min", "delta_D"}
    datos = r.como_dict()
    assert len(datos["D"]) == len(Q) and datos["cajas"] is None
    assert datos["parametros"]["repeticiones"] == 2
    with pytest.raises(KeyError):
        r.dimension(7)


def test_resumen_sin_q_cero():
    g = ig.Graph.Ring(50)
    r = sandbox(g, [2, 3], semilla=0, repeticiones=1, radios=[2, 4, 8])
    assert r.resumen()["D0"] is None


def test_centros_de_una_heuristica(flor_2_2_6):
    g, D = flor_2_2_6
    centros = np.arange(0, 2732, 3)
    a = bcfs(g, Q, semilla=2, secuencias=2, radios=[2, 4, 8], centros=centros, distancias=D)
    b = bcc(g, Q, semilla=2, secuencias=2, radios=[2, 4, 8], centros=centros, distancias=D)
    s = sandbox(g, Q, semilla=2, radios=[2, 4, 8], centros=centros, distancias=D)
    assert a.parametros["centros_dados"] and b.parametros["centros_dados"]
    assert s.parametros["repeticiones"] == 1
    for malos in ([], [0, 0], [5000]):
        with pytest.raises(ValueError):
            bcfs(g, Q, semilla=2, secuencias=1, radios=[2, 4], centros=malos, distancias=D)


def test_secuencias_por_defecto_son_2n():
    g = ig.Graph.Ring(12)
    r = bcfs(g, [0], semilla=0, radios=[1, 2, 3])
    assert r.parametros["secuencias"] == 24


def test_componente_gigante_y_matriz_que_no_corresponde():
    g = ig.Graph.Ring(30) + ig.Graph(n=3, edges=[(0, 1)])
    r = bcfs(g, [0, 2], semilla=0, secuencias=2, radios=[1, 2, 4])
    assert r.nodos == 30
    with pytest.raises(ValueError, match="no corresponde"):
        bcfs(g, [0], semilla=0, secuencias=1, distancias=np.zeros((3, 3), dtype=np.uint16))
    with pytest.raises(ValueError, match="no corresponde"):
        sandbox(g, [0], semilla=0, distancias=np.zeros((3, 3), dtype=np.uint16))


@pytest.mark.parametrize(
    "kwargs, mensaje",
    [
        ({"radios": [1]}, "dos radios"),
        ({"radios": [1, 99]}, "entre 1 y el diámetro"),
        ({"secuencias": 0}, "al menos una secuencia"),
        ({"escala": "otra"}, "escala desconocida"),
    ],
)
def test_parametros_invalidos_de_cubrimiento(kwargs, mensaje):
    g = ig.Graph.Ring(20)
    base = {"semilla": 0, "secuencias": 1}
    base.update(kwargs)
    with pytest.raises(ValueError, match=mensaje):
        bcfs(g, [0, 2], **base)


def test_parametros_invalidos_de_sandbox():
    g = ig.Graph.Ring(20)
    with pytest.raises(ValueError, match="fraccion_centros"):
        sandbox(g, [0], semilla=0, fraccion_centros=0.0)
    with pytest.raises(ValueError, match="repetición"):
        sandbox(g, [0], semilla=0, repeticiones=0)
    with pytest.raises(ValueError, match="finitos"):
        sandbox(g, [np.inf], semilla=0)
    with pytest.raises(ValueError, match="aristas"):
        sandbox(ig.Graph(n=3), [0], semilla=0)
    # grafo completo: diámetro 1, un solo radio
    with pytest.raises(ValueError, match="dos radios"):
        sandbox(ig.Graph.Full(5), [0], semilla=0)


def test_log_escala():
    radios = np.array([1, 3])
    assert np.allclose(_log_escala(radios, 3, "radio"), np.log([1 / 3, 1]))
    assert np.allclose(_log_escala(radios, 3, "caja"), np.log([3 / 7, 1]))


def test_cbb_en_un_camino_y_errores():
    g = ig.Graph(n=1000, edges=[(i, i + 1) for i in range(999)])
    r = cbb(g, [8, 16, 32, 64], semilla=0, repeticiones=3)
    # en un camino, una caja de tamaño l_B tiene a lo sumo l_B nodos
    assert np.all(r.cajas >= 1000 / np.array([8, 16, 32, 64]))
    assert r.dimension == pytest.approx(1.0, abs=0.1)
    assert r.como_dict()["metodo"] == "CBB"
    assert cbb(ig.Graph.Ring(10), semilla=0).tamanos[0] == 1
    with pytest.raises(ValueError):
        cbb(g, [3], semilla=0)
    with pytest.raises(ValueError):
        cbb(g, [2, 4], semilla=0, repeticiones=0)


def test_bcfs_y_bcc_en_una_pasada_da_lo_mismo(flor_2_2_6):
    g, D = flor_2_2_6
    radios = [2, 4, 8]
    fijo, compacto = bcfs_y_bcc(g, Q, semilla=9, secuencias=3, radios=radios, distancias=D)
    assert np.allclose(fijo.D, bcfs(g, Q, semilla=9, secuencias=3, radios=radios, distancias=D).D)
    assert np.allclose(compacto.D, bcc(g, Q, semilla=9, secuencias=3, radios=radios, distancias=D).D)
    assert (fijo.metodo, compacto.metodo) == ("BCFS", "BCC")
