import json

import pytest

from lamfria import cargar_red
from lamfria.cli import _radios, main


def _json(ruta):
    return json.loads(ruta.read_text(encoding="utf-8"))


def test_info(redes, tmp_path, capsys):
    assert main(["info", str(redes / "karate.net")]) == 0
    datos = json.loads(capsys.readouterr().out)
    assert (datos["nodos"], datos["aristas"], datos["diametro_componente_gigante"]) == (34, 78, 5)
    salida = tmp_path / "info.json"
    assert main(["info", str(redes / "karate.net"), "-o", str(salida)]) == 0
    assert _json(salida)["nodos"] == 34


@pytest.mark.parametrize(
    "argumentos, nodos",
    [
        (["flor", "--u", "2", "--v", "2", "--generacion", "3"], 44),
        (["libre-escala", "--nodos", "100", "--m", "2"], 100),
        (["mundo-pequeno", "--nodos", "100", "--k", "4"], 100),
        (["aleatoria", "--nodos", "100", "--aristas", "150"], 100),
        (["camino", "--nodos", "30"], 30),
        (["malla", "--filas", "4", "--columnas", "5"], 20),
    ],
)
def test_generar(tmp_path, argumentos, nodos, capsys):
    salida = tmp_path / "red.txt"
    assert main(["generar", *argumentos, "-o", str(salida), "--semilla", "3"]) == 0
    assert cargar_red(salida).vcount() == nodos
    assert "nodos" in capsys.readouterr().out


def test_multifractal_todos(tmp_path, capsys):
    red = tmp_path / "flor.txt"
    main(["generar", "flor", "--generacion", "4", "-o", str(red)])
    salida = tmp_path / "mf.json"
    codigo = main(
        [
            "multifractal",
            str(red),
            "--qmin",
            "0",
            "--qmax",
            "3",
            "--secuencias",
            "2",
            "--repeticiones",
            "2",
            "--radios",
            "1,2,4,8",
            "-o",
            str(salida),
        ]
    )
    assert codigo == 0
    datos = _json(salida)
    assert [r["metodo"] for r in datos["resultados"]] == ["BCFS", "BCC", "SandBox"]
    assert "D0=" in capsys.readouterr().err


@pytest.mark.parametrize("ia", ["genetico", "recocido"])
def test_multifractal_con_ia(tmp_path, ia):
    red = tmp_path / "flor.txt"
    main(["generar", "flor", "--generacion", "3", "-o", str(red)])
    salida = tmp_path / "mf.json"
    codigo = main(
        [
            "multifractal",
            str(red),
            "--metodo",
            "sandbox",
            "--ia",
            ia,
            "--qmin",
            "0",
            "--qmax",
            "2",
            "--poblacion",
            "6",
            "--iteraciones",
            "5",
            "--radios",
            "1:4",
            "-o",
            str(salida),
        ]
    )
    assert codigo == 0
    datos = _json(salida)
    assert datos["heuristica"]["metodo"] == ia
    assert datos["resultados"][0]["parametros"]["centros_dados"] is True


def test_multifractal_solo_sandbox_sin_salida(redes, capsys):
    assert main(["multifractal", str(redes / "karate.net"), "--metodo", "sandbox", "--qmin", "0", "--qmax", "2"]) == 0
    assert json.loads(capsys.readouterr().out)["resultados"][0]["metodo"] == "SandBox"


def test_q_invertido(redes):
    with pytest.raises(SystemExit):
        main(["multifractal", str(redes / "karate.net"), "--qmin", "3", "--qmax", "1"])


def test_cajas(tmp_path, capsys):
    red = tmp_path / "c.txt"
    main(["generar", "camino", "--nodos", "200", "-o", str(red)])
    salida = tmp_path / "c.json"
    assert main(["cajas", str(red), "--tamanos", "4,8,16", "-o", str(salida)]) == 0
    assert _json(salida)["metodo"] == "CBB"


def test_robustez(redes, tmp_path, capsys):
    salida = tmp_path / "r.json"
    codigo = main(
        [
            "robustez",
            str(redes / "karate.net"),
            "--pasos",
            "4",
            "--multifractal",
            "--qmin",
            "0",
            "--qmax",
            "2",
            "--repeticiones",
            "1",
            "--poblacion",
            "4",
            "--iteraciones",
            "3",
            "-o",
            str(salida),
        ]
    )
    assert codigo == 0
    datos = _json(salida)
    assert len(datos["resultados"]) == 6
    assert "R=" in capsys.readouterr().err
    assert main(["robustez", str(redes / "karate.net"), "--ataque", "grado", "-o", str(salida)]) == 0
    assert _json(salida)["resultados"][0]["estrategia"] == "grado"


def test_errores_devuelven_uno(tmp_path, capsys):
    assert main(["info", str(tmp_path / "no-existe.net")]) == 1
    assert main(["multifractal", str(tmp_path / "x.zzz")]) == 1
    assert "error" in capsys.readouterr().err


def test_radios():
    assert _radios(None) is None
    assert _radios("1:4") == [1, 2, 3, 4]
    assert _radios("1, 2,8") == [1, 2, 8]


def test_trabajos_no_cambian_el_resultado(tmp_path):
    red = tmp_path / "flor.txt"
    main(["generar", "flor", "--generacion", "4", "-o", str(red)])
    salidas = []
    for trabajos in ("1", "2"):
        salida = tmp_path / f"mf{trabajos}.json"
        base = ["multifractal", str(red), "--secuencias", "6", "--repeticiones", "3", "--trabajos", trabajos]
        assert main([*base, "-o", str(salida)]) == 0
        salidas.append(_json(salida)["resultados"])
        robustez = tmp_path / f"r{trabajos}.json"
        args = ["robustez", str(red), "--ataque", "grado", "--pasos", "3", "--multifractal", "--repeticiones", "2"]
        assert main([*args, "--trabajos", trabajos, "-o", str(robustez)]) == 0
        salidas.append(_json(robustez)["resultados"])
    assert salidas[0] == salidas[2]
    assert salidas[1] == salidas[3]
