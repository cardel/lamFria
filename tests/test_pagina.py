"""La página debe dar las mismas curvas que la línea de órdenes que muestra."""

import importlib.util
import json
from pathlib import Path

import pytest

from lamfria import robustez
from lamfria.cli import main

RAIZ = Path(__file__).resolve().parents[1]
GENERAR = {
    "flor": ["flor", "--u", "2", "--v", "2", "--generacion", "4"],
    "libre-escala": ["libre-escala", "--nodos", "200", "--m", "2"],
}


@pytest.fixture
def puente(tmp_path):
    especificacion = importlib.util.spec_from_file_location("puente", RAIZ / "web" / "puente.py")
    modulo = importlib.util.module_from_spec(especificacion)
    especificacion.loader.exec_module(modulo)
    modulo.CARPETA = tmp_path
    return modulo


@pytest.mark.parametrize("red", ["karate.net", *GENERAR])
@pytest.mark.parametrize("ataque", ["aleatorio", "grado", "recocido"])
def test_mismas_curvas_que_la_linea_de_ordenes(puente, tmp_path, red, ataque):
    archivo = tmp_path / "cli.txt"
    if red in GENERAR:
        main(["generar", *GENERAR[red], "--semilla", "1", "-o", str(archivo)])
    else:
        archivo = RAIZ / "datos" / "redes" / red
        (tmp_path / red).write_bytes(archivo.read_bytes())
    salida = tmp_path / "salida.json"
    main(["robustez", str(archivo), "--ataque", ataque, "--pasos", "10", "--semilla", "1", "-o", str(salida)])
    esperado = json.loads(salida.read_text())["resultados"][0]

    nodos = len(json.loads(puente.abrir(red))["nodos"])
    obtenido = json.loads(puente.atacar(ataque))
    quitados = [i for paso in obtenido.pop("quitados") for i in paso]
    assert obtenido == esperado
    assert sorted(quitados) == list(range(nodos))


def test_el_ataque_deja_la_libreria_como_estaba(puente):
    original = robustez._elegir
    puente.abrir("flor")
    puente.atacar("grado")
    assert robustez._elegir is original


def test_dimensiones_nulas_cuando_no_queda_red(puente):
    puente.abrir("flor")
    puente.atacar("grado")
    assert json.loads(puente.dimensiones("grado", 0))["D"]
    assert json.loads(puente.dimensiones("grado", 10)) is None


def test_rechaza_redes_fuera_de_rango(puente, tmp_path):
    (tmp_path / "corta.txt").write_text("0 1\n1 2\n")
    with pytest.raises(ValueError, match="admite de 10 a 600"):
        puente.abrir("corta.txt")
