import importlib.util
import json
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent


def _modulo():
    ruta = RAIZ / "scripts" / "reproduccion_tesis.py"
    spec = importlib.util.spec_from_file_location("reproduccion_tesis", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_radios_por_defecto_y_tope():
    r = _modulo()
    tabla = "4.4 E. coli"
    assert r.radios_sandbox(tabla, 11, None, False) is None
    assert r.radios_sandbox(tabla, 11, 5, False).tolist() == [1, 2, 3, 4, 5]
    assert r.radios_sandbox(tabla, 4, 5, False).tolist() == [1, 2, 3, 4]
    assert r.radios_sandbox(tabla, 11, None, True).tolist() == list(range(1, 9))


def test_radio_de_cada_tabla_2018():
    r = _modulo()
    assert [r.RADIO_2018[t] for t in r.TESIS] == [19, 8, 13, 8, 64]


def _correr(r, tmp_path, *opciones):
    salida = tmp_path / "r.json"
    r.main(["--solo", "4.5", "--secuencias", "2", "--repeticiones", "2", "--salida", str(salida), *opciones])
    return json.loads(salida.read_text())["4.5 (2,2)-flower"]


@pytest.mark.parametrize(
    "opciones, esperado", [((), None), (("--radio-max", "10"), [1, 10]), (("--emular-2018",), [1, 64])]
)
def test_opciones_de_radio_en_la_corrida(tmp_path, opciones, esperado):
    r = _modulo()
    assert _correr(r, tmp_path, *opciones)["radios_sandbox"] == esperado


def test_opciones_exclusivas(tmp_path):
    r = _modulo()
    with pytest.raises(SystemExit):
        r.main(["--radio-max", "5", "--emular-2018"])
