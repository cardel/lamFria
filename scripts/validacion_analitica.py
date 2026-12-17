"""Validación analítica de BCFS, BCC, SandBox y CBB contra dimensiones conocidas.

Uso:
    python scripts/validacion_analitica.py [--grandes] [--salida salidas/validacion.json]

Escribe una tabla en Markdown en la salida estándar y los datos en JSON.
Sin ``--grandes`` corre las redes de hasta unos 12 000 nodos (pocos minutos);
con ``--grandes`` añade SandBox sobre flores de 37 000 a 59 000 nodos.
"""

from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import igraph as ig
import numpy as np

from lamfria import bcc, bcfs, camino, cbb, flor, malla, matriz_distancias, sandbox

SEMILLAS = (1, 2, 3)


def casos():
    ln = math.log
    return [
        ("camino 3000", lambda: camino(3000), [10, 20, 40, 80, 160], 1.0),
        ("toro 100 x 100", lambda: ig.Graph.Lattice([100, 100], circular=True), [2, 4, 8, 16], 2.0),
        ("malla 100 x 100", lambda: malla(100, 100), [2, 4, 8, 16], 2.0),
        ("(2,2)-flower n=6", lambda: flor(2, 2, 6), [4, 8, 16], 2.0),
        ("(2,2)-flower n=7", lambda: flor(2, 2, 7), [4, 8, 16, 32], 2.0),
        ("(3,3)-flower n=5", lambda: flor(3, 3, 5), [4, 13, 40], ln(6) / ln(3)),
        ("(2,3)-flower n=6", lambda: flor(2, 3, 6), [4, 8, 16, 32], ln(5) / ln(2)),
        ("(2,4)-flower n=5", lambda: flor(2, 4, 5), [4, 8, 16], ln(6) / ln(2)),
    ]


def grandes():
    ln = math.log
    return [
        ("(2,2)-flower n=8", lambda: flor(2, 2, 8), [4, 8, 16, 32, 64], 2.0),
        ("(3,3)-flower n=6", lambda: flor(3, 3, 6), [4, 13, 40, 121], ln(6) / ln(3)),
        ("(2,3)-flower n=7", lambda: flor(2, 3, 7), [4, 8, 16, 32, 64], ln(5) / ln(2)),
        ("(2,4)-flower n=6", lambda: flor(2, 4, 6), [4, 8, 16, 32], ln(6) / ln(2)),
    ]


def _estadistica(valores):
    return {"media": float(np.mean(valores)), "desviacion": float(np.std(valores)), "valores": list(valores)}


def medir(nombre, construir, radios, teorico, solo_sandbox=False):
    g = construir()
    inicio = time.time()
    fila = {"red": nombre, "nodos": g.vcount(), "radios": radios, "teorico": teorico}
    distancias = None if solo_sandbox else matriz_distancias(g)
    for escala in ("radio", "caja"):
        if not solo_sandbox:
            fila[f"BCFS_{escala}"] = _estadistica(
                [
                    bcfs(g, [0], semilla=s, secuencias=20, radios=radios, distancias=distancias, escala=escala).D0
                    for s in SEMILLAS
                ]
            )
            fila[f"BCC_{escala}"] = _estadistica(
                [
                    bcc(g, [0], semilla=s, secuencias=20, radios=radios, distancias=distancias, escala=escala).D0
                    for s in SEMILLAS
                ]
            )
        fraccion, repeticiones = (0.02, 2) if solo_sandbox else (0.4, 5)
        fila[f"SB_{escala}"] = _estadistica(
            [
                sandbox(
                    g,
                    [0],
                    semilla=s,
                    fraccion_centros=fraccion,
                    repeticiones=repeticiones,
                    radios=radios,
                    distancias=distancias,
                    escala=escala,
                ).D0
                for s in (SEMILLAS[:1] if solo_sandbox else SEMILLAS)
            ]
        )
    if not solo_sandbox and g.vcount() <= 12000:
        tamanos = [2 * r + 1 for r in radios]
        fila["CBB"] = _estadistica([cbb(g, tamanos, semilla=s, distancias=distancias).dimension for s in SEMILLAS[:1]])
    fila["segundos"] = round(time.time() - inicio, 1)
    return fila


def no_fractales():
    filas = []
    for u, v in ((1, 2), (1, 3)):
        for n in range(3, 8):
            g = flor(u, v, n)
            filas.append({"red": f"({u},{v})-flower n={n}", "nodos": g.vcount(), "diametro": g.diameter()})
    for n in range(3, 8):
        g = flor(2, 2, n)
        filas.append({"red": f"(2,2)-flower n={n}", "nodos": g.vcount(), "diametro": g.diameter()})
    for n in (4, 5, 6):
        g = flor(1, 3, n)
        d = g.diameter()
        filas.append(
            {
                "red": f"(1,3)-flower n={n}, BCFS en todos los radios",
                "nodos": g.vcount(),
                "diametro": d,
                "D0": bcfs(g, [0], semilla=1, secuencias=10).D0,
            }
        )
    return filas


def _celda(fila, clave):
    if clave not in fila:
        return "-"
    datos = fila[clave]
    return f"{datos['media']:.3f} ± {datos['desviacion']:.3f}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--grandes", action="store_true")
    parser.add_argument("--salida", default="salidas/validacion.json")
    args = parser.parse_args()
    filas = [medir(*caso) for caso in casos()]
    if args.grandes:
        filas += [medir(*caso, solo_sandbox=True) for caso in grandes()]
    extra = no_fractales()
    Path(args.salida).parent.mkdir(parents=True, exist_ok=True)
    Path(args.salida).write_text(json.dumps({"fractales": filas, "no_fractales": extra}, indent=2) + "\n")
    print("| Red | N | radios | d_B teórica | BCFS r | BCC r | SB r | BCFS 2r+1 | BCC 2r+1 | SB 2r+1 | CBB |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for f in filas:
        celdas = [_celda(f, f"{m}_{e}") for e in ("radio", "caja") for m in ("BCFS", "BCC", "SB")]
        cbb_celda = _celda(f, "CBB")
        radios = ", ".join(str(r) for r in f["radios"])
        print(
            f"| {f['red']} | {f['nodos']} | {radios} | {f['teorico']:.3f} | " + " | ".join(celdas) + f" | {cbb_celda} |"
        )
    print()
    for f in extra:
        print(f)


if __name__ == "__main__":
    main()
