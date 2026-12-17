import numpy as np
import pytest

from lamfria import ajuste_lineal


def test_recta_exacta():
    x = np.array([0.0, 1.0, 2.0, 3.0])
    a = ajuste_lineal(x, 2.5 * x - 1.0)
    assert a.pendiente == pytest.approx(2.5)
    assert a.intercepto == pytest.approx(-1.0)
    assert a.r2 == pytest.approx(1.0)
    assert a.n == 4


def test_y_constante_da_r2_uno():
    a = ajuste_lineal([1, 2, 3], [5, 5, 5])
    assert a.pendiente == pytest.approx(0.0)
    assert a.r2 == 1.0


def test_r2_menor_que_uno_con_ruido():
    rng = np.random.default_rng(0)
    x = np.linspace(0, 1, 50)
    a = ajuste_lineal(x, x + rng.normal(0, 0.1, 50))
    assert 0.5 < a.r2 < 1.0


@pytest.mark.parametrize(
    "x, y, mensaje",
    [
        ([1.0], [2.0], "dos puntos"),
        ([1.0, 2.0], [1.0], "longitudes"),
        ([1.0, 1.0, 1.0], [1.0, 2.0, 3.0], "constante"),
        ([1.0, 2.0], [-np.inf, 1.0], "no finitos"),
        ([1.0, np.nan], [1.0, 2.0], "no finitos"),
    ],
)
def test_ajustes_imposibles(x, y, mensaje):
    with pytest.raises(ValueError, match=mensaje):
        ajuste_lineal(x, y)
