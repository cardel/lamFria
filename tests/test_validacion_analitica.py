"""Validación analítica: dimensión de cajas contra valores conocidos.

- (u,v)-flower con 1 < u <= v: d_B = ln(u + v) / ln(u) (Rozenfeld, Havlin y
  ben-Avraham, 2007). Las (1,v)-flowers son de mundo pequeño y no tienen d_B.
- Camino: d_B = 1. Malla periódica (toro): d_B = 2.

Tolerancias, medidas con tres semillas en ``scripts/validacion_analitica.py``
y explicadas en ``docs/validacion.md``: con la abscisa del documento,
ln(r / d), los tres métodos subestiman d_B en radios pequeños, porque una caja
de radio r tiene diámetro 2r + 1. Con la abscisa ln((2r + 1) / (2d + 1))
(``escala="caja"``) la diferencia cae dentro de 0,15 para BCFS y BCC y de 0,20
para SandBox en las redes de esta prueba.
"""

import itertools
import math

import igraph as ig
import pytest

from lamfria import bcc, bcfs, bcfs_y_bcc, camino, cargar_red, flor, matriz_distancias, sandbox

TOL_CAJAS = 0.15
TOL_SANDBOX = 0.20
TOL_RADIO = 0.35


def _tres(g, radios, escala, distancias, secuencias=20, repeticiones=5):
    fijo, compacto = bcfs_y_bcc(
        g, [0], semilla=1, secuencias=secuencias, radios=radios, distancias=distancias, escala=escala
    )
    arena = sandbox(g, [0], semilla=1, repeticiones=repeticiones, radios=radios, distancias=distancias, escala=escala)
    return {"BCFS": fijo.D0, "BCC": compacto.D0, "SandBox": arena.D0}


@pytest.fixture(scope="module")
def camino_3000():
    g = camino(3000)
    return g, matriz_distancias(g)


@pytest.fixture(scope="module")
def toro_64():
    g = ig.Graph.Lattice([64, 64], circular=True)
    return g, matriz_distancias(g)


@pytest.fixture(scope="module")
def flor_3_3_5():
    g = flor(3, 3, 5)
    return g, matriz_distancias(g)


@pytest.mark.parametrize("escala", ["radio", "caja"])
def test_camino_tiene_dimension_uno(camino_3000, escala):
    g, D = camino_3000
    for metodo, valor in _tres(g, [10, 20, 40, 80, 160], escala, D).items():
        assert valor == pytest.approx(1.0, abs=0.05), metodo


def test_toro_tiene_dimension_dos(toro_64):
    g, D = toro_64
    medidos = _tres(g, [2, 4, 8, 16], "caja", D)
    assert medidos["BCFS"] == pytest.approx(2.0, abs=TOL_CAJAS)
    assert medidos["BCC"] == pytest.approx(2.0, abs=TOL_CAJAS)
    assert medidos["SandBox"] == pytest.approx(2.0, abs=TOL_SANDBOX)
    radio = _tres(g, [2, 4, 8, 16], "radio", D)
    for metodo, valor in radio.items():
        assert 2.0 - TOL_RADIO <= valor < medidos[metodo], metodo


def test_flor_2_2_tiene_dimension_dos(flor_2_2_6):
    g, D = flor_2_2_6
    radios = [4, 8, 16]
    medidos = _tres(g, radios, "caja", D)
    assert medidos["BCFS"] == pytest.approx(2.0, abs=TOL_CAJAS)
    assert medidos["BCC"] == pytest.approx(2.0, abs=TOL_CAJAS)
    assert medidos["SandBox"] == pytest.approx(2.0, abs=TOL_SANDBOX)
    for metodo, valor in _tres(g, radios, "radio", D).items():
        assert valor == pytest.approx(2.0, abs=TOL_RADIO), metodo


def test_flor_3_3_tiene_dimension_ln6_ln3(flor_3_3_5):
    g, D = flor_3_3_5
    teorico = math.log(6) / math.log(3)
    for metodo, valor in _tres(g, [4, 13, 40], "caja", D).items():
        assert valor == pytest.approx(teorico, abs=0.1), metodo


def test_flores_1_v_no_son_fractales():
    # el diámetro de una (1,v)-flower crece en una cantidad fija por generación,
    # mientras el número de nodos se multiplica por 1 + v: d_B no existe
    for v, salto in ((2, 1), (3, 2)):
        diametros = [flor(1, v, n).diameter() for n in range(3, 8)]
        assert {b - a for a, b in itertools.pairwise(diametros)} == {salto}
    # en la (2,2)-flower el diámetro se duplica: crece como una potencia de N
    diametros = [flor(2, 2, n).diameter() for n in range(3, 8)]
    assert all(b == 2 * a for a, b in itertools.pairwise(diametros))
    # la estimación de BCFS sobre todos los radios crece sin cota con la generación
    estimados = [bcfs(flor(1, 3, n), [0], semilla=1, secuencias=10).D0 for n in (4, 5, 6)]
    assert estimados[0] + 0.3 < estimados[1] and estimados[1] + 0.3 < estimados[2]
    assert estimados[2] > 3.0


def test_tabla_4_5_con_todos_los_radios(redes):
    """Con los radios de 1 al diámetro, como en el documento, se recuperan las
    cifras de BCFS y SandBox de la tabla 4.5, lejos de d_B = 2."""
    g = cargar_red(redes / "tesis2018" / "floweru2v2.net")
    D = matriz_distancias(g)
    q = list(range(-10, 11))
    fijo = bcfs(g, q, semilla=1, secuencias=20, distancias=D)
    arena = sandbox(g, q, semilla=1, repeticiones=20, distancias=D)
    assert fijo.D0 == pytest.approx(1.64, abs=0.03)
    assert fijo.D1 == pytest.approx(1.56, abs=0.03)
    assert fijo.D2 == pytest.approx(1.48, abs=0.03)
    assert arena.D0 == pytest.approx(1.52, abs=0.03)
    assert arena.D1 == pytest.approx(1.48, abs=0.03)
    assert arena.D2 == pytest.approx(1.44, abs=0.03)
    assert arena.D_max == pytest.approx(1.64, abs=0.03)
    assert arena.D_min == pytest.approx(1.13, abs=0.03)
    assert arena.delta_D == pytest.approx(0.51, abs=0.03)


@pytest.mark.lento
def test_flor_2_2_generacion_7():
    g = flor(2, 2, 7)
    D = matriz_distancias(g)
    medidos = _tres(g, [4, 8, 16, 32], "caja", D)
    assert medidos["BCFS"] == pytest.approx(2.0, abs=TOL_CAJAS)
    assert medidos["BCC"] == pytest.approx(2.0, abs=TOL_CAJAS)
    assert medidos["SandBox"] == pytest.approx(2.0, abs=TOL_SANDBOX)
    radio = _tres(g, [4, 8, 16, 32], "radio", D)
    assert radio["BCFS"] == pytest.approx(2.0, abs=0.1)
    assert radio["BCC"] == pytest.approx(2.0, abs=0.1)


@pytest.mark.lento
def test_sandbox_se_acerca_al_valor_teorico_con_la_generacion():
    for (u, v), radios, generaciones in (((2, 2), [4, 8, 16], (5, 6, 7)), ((2, 4), [4, 8, 16], (4, 5))):
        teorico = math.log(u + v) / math.log(u)
        estimados = [
            sandbox(
                flor(u, v, n), [0], semilla=1, fraccion_centros=0.1, repeticiones=2, radios=radios, escala="caja"
            ).D0
            for n in generaciones
        ]
        errores = [abs(teorico - e) for e in estimados]
        assert errores == sorted(errores, reverse=True), (u, v, estimados)


@pytest.mark.lento
def test_orden_de_las_dimensiones():
    # d_B: (2,3) 2,32 > (2,2) 2 > (3,3) 1,63
    def estimado(u, v, n, radios):
        return bcc(flor(u, v, n), [0], semilla=1, secuencias=10, radios=radios, escala="caja").D0

    assert estimado(2, 3, 6, [4, 8, 16, 32]) > estimado(2, 2, 7, [4, 8, 16, 32]) > estimado(3, 3, 5, [4, 13, 40])
