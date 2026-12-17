import importlib.util
import json
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent


def _modulo():
    ruta = RAIZ / "scripts" / "barrido_semillas.py"
    spec = importlib.util.spec_from_file_location("barrido_semillas", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_lista_de_semillas():
    b = _modulo()
    assert b._lista("1-3,7") == (1, 2, 3, 7)
    assert b._lista("") == ()
    assert b.SEMILLAS == tuple(range(1, 31))


def test_diametro_2018_es_la_mayor_excentricidad_de_la_muestra():
    b = _modulo()
    excentricidades = np.array([3, 5, 9, 4])
    assert b.diametro_2018(excentricidades, semilla=1) == 9
    assert b.diametro_2018(np.arange(1000), semilla=1, nodos=10) <= 999


def test_barrido_sandbox_reproducible(tmp_path):
    b = _modulo()
    salida = tmp_path / "barrido.json"
    argumentos = [
        "--tablas",
        "4.4",
        "--semillas",
        "1-2",
        "--semillas-bc",
        "",
        "--repeticiones",
        "2",
        "--sin-radios",
        "--procesos",
        "1",
        "--salida",
        str(salida),
    ]
    b.main(argumentos)
    primera = json.loads(salida.read_text())
    b.main(argumentos)
    segunda = json.loads(salida.read_text())
    sb = primera["resumen"]["4.4 E. coli"]["SB"]["D0"]
    assert sb["n"] == 2 and sb["tesis"] == 3.51
    assert sb == segunda["resumen"]["4.4 E. coli"]["SB"]["D0"]
