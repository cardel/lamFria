import os

import numpy as np
import pytest

from lamfria import bcfs, bcfs_y_bcc, flor, matriz_distancias, sandbox
from lamfria.distancias import masas_por_radio
from lamfria.paralelo import en_orden, estado, numero_trabajos, trozos


def _iguales(a, b):
    for campo in ("q", "tau", "D", "r2", "radios", "log_r", "log_z", "z1"):
        assert np.array_equal(getattr(a, campo), getattr(b, campo)), campo
    assert (a.cajas is None and b.cajas is None) or np.array_equal(a.cajas, b.cajas)
    assert a.parametros == b.parametros


def test_numero_de_trabajos():
    assert numero_trabajos(None) == 1
    assert numero_trabajos(1) == 1
    assert numero_trabajos(3) == 3
    assert numero_trabajos(0) == numero_trabajos(-1) == (os.cpu_count() or 1)
    with pytest.raises(ValueError, match="trabajos"):
        numero_trabajos(-2)


def test_trozos():
    assert trozos(100, 1) == 25
    assert trozos(100, 2, por_trabajo=8, maximo=4) == 4
    assert trozos(0, 4) == 1


def _cuadrado(x):
    return x * x + estado()["suma"]


def test_en_orden_conserva_el_orden_y_el_estado():
    tareas = range(20)
    esperado = [x * x + 5 for x in tareas]
    assert list(en_orden(_cuadrado, iter(tareas), 1, {"suma": 5})) == esperado
    assert estado() == {}
    assert list(en_orden(_cuadrado, iter(tareas), 3, {"suma": 5})) == esperado


@pytest.mark.parametrize("trabajos", [2, -1])
def test_cubrimientos_iguales_con_cualquier_numero_de_trabajos(flor_2_2_6, trabajos):
    g, d = flor_2_2_6
    uno = bcfs_y_bcc(g, semilla=11, secuencias=37, distancias=d, trabajos=1)
    varios = bcfs_y_bcc(g, semilla=11, secuencias=37, distancias=d, trabajos=trabajos)
    for a, b in zip(uno, varios, strict=True):
        _iguales(a, b)


def test_bcfs_con_centros_y_matriz_calculada_en_paralelo():
    g = flor(2, 2, 5)
    uno = bcfs(g, semilla=3, secuencias=9, centros=[0, 1, 2], trabajos=1)
    dos = bcfs(g, semilla=3, secuencias=9, centros=[0, 1, 2], trabajos=2)
    _iguales(uno, dos)


@pytest.mark.parametrize("con_matriz", [True, False])
def test_sandbox_igual_con_cualquier_numero_de_trabajos(flor_2_2_6, con_matriz):
    g, d = flor_2_2_6
    distancias = d if con_matriz else None
    uno = sandbox(g, semilla=5, repeticiones=4, distancias=distancias, trabajos=1)
    dos = sandbox(g, semilla=5, repeticiones=4, distancias=distancias, trabajos=2)
    _iguales(uno, dos)


def test_matriz_y_masas_en_paralelo():
    g = flor(2, 2, 5)
    assert np.array_equal(matriz_distancias(g), matriz_distancias(g, trabajos=3))
    centros = np.arange(g.vcount())
    radios = np.array([1, 2, 5])
    assert np.array_equal(masas_por_radio(g, centros, radios), masas_por_radio(g, centros, radios, trabajos=2))
    assert masas_por_radio(g, [], radios, trabajos=2).shape == (0, 3)
