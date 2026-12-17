"""Reproduce las tablas 4.1 a 4.5 de la tesis con parámetros acotados.

Uso:
    python scripts/reproduccion_tesis.py [--secuencias T] [--salida salidas/reproduccion.json]
                                         [--radio-max N | --emular-2018]

Las cinco redes son las del capítulo 4 (sección 4.4), tomadas de
``datos/redes``. Se usa q de -10 a 10, como ``pruebasFractalidad.py`` de 2018,
todos los radios de 1 al diámetro, como el documento, y:

- BCFS y BCC: ``--secuencias`` secuencias; por defecto 2N, como el anexo B;
- SandBox: 40 % de los nodos como centros y 250 repeticiones (anexo B).

Las filas de las tablas se leen así: dimensión fractal D(0), dimensión
fractal generalizada D(1), dimensión de correlación D(2), dimensión máxima y
mínima y variación, la diferencia de las dos. El documento no dice sobre qué
rango de q toma los extremos; se calculan en q de -10 a 10 y en q de 0 a 10.

``--radio-max N`` y ``--emular-2018`` cambian los radios de SandBox (BCFS y BCC
siguen con 1 al diámetro). Son una emulación: el R de cada tabla se escogió
porque reproduce la cifra de la tesis (``docs/validacion.md``), así que no
valida nada por sí solo.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from lamfria import bcfs_y_bcc, cargar_red, componente_gigante, matriz_distancias, sandbox
from lamfria.distancias import diametro

RAIZ = Path(__file__).resolve().parent.parent
REDES = RAIZ / "datos" / "redes"

# tabla: {red: (archivo, {fila: (BCFS, BCC, SB, artículo)})}
TESIS = {
    "4.1 libre de escala 4000": (
        "tesis2018/ScaleFree4000Nodes.txt",
        {
            "D0": (2.97, 3.34, 2.95, 3.19),
            "D1": (2.82, 2.95, 2.75, 3.15),
            "D2": (2.44, 2.28, 2.51, 2.81),
            "D_max": (2.97, 3.34, 3.14, 3.26),
            "D_min": (1.29, 1.55, 1.46, 1.75),
            "delta_D": (1.68, 1.79, 1.68, 1.51),
        },
    ),
    "4.2 mundo pequeño 5000, p = 0,1": (
        "tesis2018/SmallWorld5000NodesRewire01.txt",
        {
            "D0": (3.31, 3.46, 3.32, 2.79),
            "D1": (3.41, 3.5, 3.31, 2.8),
            "D2": (3.36, 3.47, 3.31, 2.81),
            "D_max": (3.41, 3.84, 3.35, 2.81),
            "D_min": (3.18, 3.29, 3.25, 2.75),
            "delta_D": (0.23, 0.55, 0.1, 0.06),
        },
    ),
    "4.3 aleatoria 5620": (
        "tesis2018/Random5620Nodes8804.txt",
        {
            "D0": (3.08, 3.42, 3.36, 3.54),
            "D1": (3.46, 3.53, 3.28, 3.56),
            "D2": (3.33, 3.41, 3.22, 3.52),
            "D_max": (3.45, 3.53, 3.46, 3.54),
            "D_min": (3.08, 3.01, 2.94, 3.61),
            "delta_D": (0.37, 0.52, 0.52, 0.33),
        },
    ),
    "4.4 E. coli": (
        "EColi.net",
        {
            "D0": (3.43, 3.35, 3.51, 3.56),
            "D1": (3.41, 3.03, 3.12, 3.45),
            "D2": (2.73, 2.25, 2.67, 2.9),
            "D_max": (3.41, 4.32, 3.6, 4.15),
            "D_min": (1.47, 1.43, 1.5, 2.1),
            "delta_D": (1.94, 2.91, 2.1, 2.05),
        },
    ),
    "4.5 (2,2)-flower": (
        "tesis2018/floweru2v2.net",
        {
            "D0": (1.64, 1.53, 1.52, None),
            "D1": (1.56, 1.48, 1.48, None),
            "D2": (1.48, 1.37, 1.44, None),
            "D_max": (1.92, 1.83, 1.64, None),
            "D_min": (1.13, 1.83, 1.13, None),
            "delta_D": (0.79, 0.74, 0.51, None),
        },
    ),
}

# Radio máximo del ajuste de SandBox que reproduce cada tabla (registro de semillas y radio máximo).
RADIO_2018 = {
    "4.1 libre de escala 4000": 19,
    "4.2 mundo pequeño 5000, p = 0,1": 8,
    "4.3 aleatoria 5620": 13,
    "4.4 E. coli": 8,
    "4.5 (2,2)-flower": 64,
}

Q = np.arange(-10, 11, dtype=float)
FILAS = ("D0", "D1", "D2", "D_max", "D_min", "delta_D", "D_max_q>=0", "D_min_q>=0", "delta_D_q>=0")


def _filas(resultado) -> dict:
    """Filas de las tablas: extremos en q de -10 a 10 y también en q de 0 a 10."""
    datos = resultado.resumen()
    positivos = resultado.D[resultado.q >= 0]
    datos["D_max_q>=0"] = float(positivos.max())
    datos["D_min_q>=0"] = float(positivos.min())
    datos["delta_D_q>=0"] = datos["D_max_q>=0"] - datos["D_min_q>=0"]
    return datos


def radios_sandbox(tabla: str, diametro: int, radio_max: int | None, emular_2018: bool):
    """Radios 1 a R de SandBox, o None (1 al diámetro). R nunca pasa del diámetro."""
    tope = RADIO_2018[tabla] if emular_2018 else radio_max
    if tope is None:
        return None
    return np.arange(1, min(tope, diametro) + 1)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--secuencias", type=int, default=0, help="0 = 2N, como el anexo B")
    parser.add_argument("--repeticiones", type=int, default=250)
    parser.add_argument("--semilla", type=int, default=1)
    parser.add_argument("--salida", default="salidas/reproduccion.json")
    parser.add_argument("--solo", help="subcadena del nombre de la tabla")
    grupo = parser.add_mutually_exclusive_group()
    grupo.add_argument(
        "--radio-max",
        type=int,
        help="SandBox ajusta con radios de 1 a N en vez de 1 al diámetro (emulación, no validación)",
    )
    grupo.add_argument(
        "--emular-2018",
        action="store_true",
        help="SandBox usa el R de cada tabla (19, 8, 13, 8 y 64): emulación; esos R se escogieron porque "
        "reproducen la cifra de la tesis, así que no validan nada por sí solos",
    )
    args = parser.parse_args(argv)
    resultados = {}
    for tabla, (archivo, filas) in TESIS.items():
        if args.solo and args.solo not in tabla:
            continue
        g = componente_gigante(cargar_red(REDES / archivo))
        inicio = time.time()
        D = matriz_distancias(g)
        radios = radios_sandbox(tabla, diametro(D), args.radio_max, args.emular_2018)
        secuencias = args.secuencias or 2 * g.vcount()
        fijo, compacto = bcfs_y_bcc(g, Q, semilla=args.semilla, secuencias=secuencias, distancias=D)
        medidos = {
            "BCFS": fijo,
            "BCC": compacto,
            "SB": sandbox(g, Q, semilla=args.semilla, repeticiones=args.repeticiones, distancias=D, radios=radios),
        }
        segundos = round(time.time() - inicio, 1)
        resultados[tabla] = {
            "archivo": archivo,
            "nodos_componente_gigante": g.vcount(),
            "diametro": medidos["BCFS"].diametro,
            "segundos": segundos,
            "secuencias": secuencias,
            "repeticiones_sandbox": args.repeticiones,
            "radios_sandbox": None if radios is None else [int(radios[0]), int(radios[-1])],
            "tesis": filas,
            "medido": {m: _filas(r) for m, r in medidos.items()},
            "q": Q.tolist(),
            "D": {m: r.D.tolist() for m, r in medidos.items()},
        }
        print(f"\nTabla {tabla}: N = {g.vcount()}, d = {medidos['BCFS'].diametro}, {segundos} s")
        print("| Fila | BCFS tesis | BCFS | BCC tesis | BCC | SB tesis | SB |")
        print("|---|---|---|---|---|---|---|")
        medidas = {m: _filas(r) for m, r in medidos.items()}
        for fila in FILAS:
            t_bcfs, t_bcc, t_sb, _ = filas.get(fila, ("", "", "", ""))
            v = [medidas[m][fila] for m in ("BCFS", "BCC", "SB")]
            print(f"| {fila} | {t_bcfs} | {v[0]:.2f} | {t_bcc} | {v[1]:.2f} | {t_sb} | {v[2]:.2f} |", flush=True)
    Path(args.salida).parent.mkdir(parents=True, exist_ok=True)
    Path(args.salida).write_text(json.dumps(resultados, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
