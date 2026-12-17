"""Barrido de semillas sobre las tablas 4.1 a 4.5 de la tesis.

Uso:
    python scripts/barrido_semillas.py [--tablas 4.3,4.4] [--semillas 1-30]
        [--semillas-bc 1-10] [--procesos N] [--salida salidas/barrido_semillas.json]

Para cada red se mide, con la lista fija de semillas ``SEMILLAS``:

- SandBox con 40 % de centros y 250 repeticiones (anexo B), radios de 1 al
  diámetro, como ``reproduccion_tesis.py``;
- SandBox con radios de 1 al diámetro que estimaba el código de 2018,
  ``snap.GetBfsFullDiam(graph, 100, False)`` sobre la red completa: la mayor
  excentricidad entre 100 nodos tomados al azar con esa misma semilla;
- SandBox con semilla 1 y radio máximo de la mitad del diámetro al diámetro;
- BCFS y BCC con 2N secuencias de centros y las semillas ``SEMILLAS_BC``.

De cada fila se da media, desviación estándar, mínimo y máximo, junto a la
cifra de la tesis. Las corridas se reparten entre ``--procesos`` procesos.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from reproduccion_tesis import FILAS, REDES, TESIS, Q, _filas

from lamfria import bcfs_y_bcc, cargar_red, componente_gigante, matriz_distancias, sandbox

SEMILLAS = tuple(range(1, 31))
SEMILLAS_BC = tuple(range(1, 11))
TABLAS = ("4.3", "4.4")
NODOS_DIAMETRO_2018 = 100
METODOS = ("BCFS", "BCC", "SB")
COLUMNA = {"BCFS": 0, "BCC": 1, "SB": 2, "SB_diametro_2018": 2}

_REDES: dict = {}


def _lista(texto: str) -> tuple[int, ...]:
    """``1-30`` o ``1,2,5``; cadena vacía da la lista vacía."""
    valores: list[int] = []
    for parte in filter(None, (p.strip() for p in texto.split(","))):
        if "-" in parte:
            inicio, fin = (int(x) for x in parte.split("-"))
            valores.extend(range(inicio, fin + 1))
        else:
            valores.append(int(parte))
    return tuple(valores)


def _red(tabla: str):
    """Red completa, componente gigante, distancias y excentricidades, una vez por proceso."""
    if tabla not in _REDES:
        completa = cargar_red(REDES / TESIS[tabla][0])
        g = componente_gigante(completa)
        excentricidades = np.asarray(completa.eccentricity(), dtype=int)
        _REDES[tabla] = (g, matriz_distancias(g), excentricidades)
    return _REDES[tabla]


def diametro_2018(excentricidades: np.ndarray, semilla: int, nodos: int = NODOS_DIAMETRO_2018) -> int:
    """Diámetro como lo estimaba 2018: la mayor excentricidad de ``nodos`` nodos al azar.

    Las excentricidades son las de la red completa, cada nodo dentro de su
    componente, como una búsqueda en anchura desde ese nodo.
    """
    rng = np.random.default_rng(semilla)
    k = min(nodos, excentricidades.size)
    return int(excentricidades[rng.choice(excentricidades.size, size=k, replace=False)].max())


def _corrida(tarea):
    tabla, tipo, semilla, radio_max, repeticiones, secuencias = tarea
    g, D, excentricidades = _red(tabla)
    inicio = time.time()
    if tipo == "BC":
        fijo, compacto = bcfs_y_bcc(g, Q, semilla=semilla, secuencias=secuencias or 2 * g.vcount(), distancias=D)
        filas = {"BCFS": _filas(fijo), "BCC": _filas(compacto)}
    else:
        if tipo == "SB_diametro_2018":
            radio_max = diametro_2018(excentricidades, semilla)
        radios = None if radio_max is None else np.arange(1, radio_max + 1)
        resultado = sandbox(g, Q, semilla=semilla, repeticiones=repeticiones, distancias=D, radios=radios)
        filas = {tipo: _filas(resultado)}
    return {
        "tabla": tabla,
        "tipo": tipo,
        "semilla": semilla,
        "radio_max": radio_max,
        "segundos": round(time.time() - inicio, 2),
        "filas": filas,
    }


def _estadisticos(valores) -> dict:
    v = np.asarray(valores, dtype=float)
    return {
        "media": float(v.mean()),
        "desv": float(v.std(ddof=1)) if v.size > 1 else 0.0,
        "min": float(v.min()),
        "max": float(v.max()),
        "n": int(v.size),
    }


def resumir(corridas: list[dict]) -> dict:
    """Media, desviación, mínimo y máximo por tabla, método y fila, con la cifra de la tesis."""
    resumen: dict = {}
    grupos: dict = {}
    for c in corridas:
        if c["tipo"] == "SB_radio":
            continue
        for metodo, filas in c["filas"].items():
            grupos.setdefault((c["tabla"], metodo), []).append(filas)
    for (tabla, metodo), lista in grupos.items():
        tesis = TESIS[tabla][1]
        bloque = {}
        for fila in FILAS:
            datos = _estadisticos([f[fila] for f in lista])
            cifra = tesis.get(fila, (None,) * 4)[COLUMNA[metodo]]
            datos["tesis"] = cifra
            if cifra is not None and datos["desv"] > 0:
                datos["z"] = (cifra - datos["media"]) / datos["desv"]
            bloque[fila] = datos
        resumen.setdefault(tabla, {})[metodo] = bloque
    return resumen


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--tablas", default=",".join(TABLAS), help="prefijos de tabla, p. ej. 4.3,4.4; 'todas'")
    parser.add_argument("--semillas", default=f"{SEMILLAS[0]}-{SEMILLAS[-1]}")
    parser.add_argument(
        "--semillas-bc", default=f"{SEMILLAS_BC[0]}-{SEMILLAS_BC[-1]}", help="'' para omitir BCFS y BCC"
    )
    parser.add_argument("--repeticiones", type=int, default=250)
    parser.add_argument("--secuencias", type=int, default=0, help="0 = 2N, como el anexo B")
    parser.add_argument("--sin-radios", action="store_true", help="omite el barrido del radio máximo")
    parser.add_argument("--procesos", type=int, default=os.cpu_count() or 1)
    parser.add_argument("--salida", default="salidas/barrido_semillas.json")
    args = parser.parse_args(argv)

    prefijos = None if args.tablas == "todas" else tuple(p.strip() for p in args.tablas.split(","))
    tablas = [t for t in TESIS if prefijos is None or t.startswith(prefijos)]
    semillas, semillas_bc = _lista(args.semillas), _lista(args.semillas_bc)

    tareas = []
    for tabla in tablas:
        for s in semillas_bc:
            tareas.append((tabla, "BC", s, None, args.repeticiones, args.secuencias))
        for s in semillas:
            tareas.append((tabla, "SB", s, None, args.repeticiones, args.secuencias))
            tareas.append((tabla, "SB_diametro_2018", s, None, args.repeticiones, args.secuencias))
        if not args.sin_radios:
            d = _red(tabla)[0].diameter(directed=False)
            for r in range(max(2, d // 2), d + 1):
                tareas.append((tabla, "SB_radio", 1, r, args.repeticiones, args.secuencias))

    inicio = time.time()
    if args.procesos <= 1:
        corridas = [_corrida(t) for t in tareas]
    else:
        with ProcessPoolExecutor(max_workers=args.procesos) as ejecutor:
            corridas = list(ejecutor.map(_corrida, tareas))
    total = round(time.time() - inicio, 1)

    salida = {
        "semillas": list(semillas),
        "semillas_bc": list(semillas_bc),
        "repeticiones_sandbox": args.repeticiones,
        "procesos": args.procesos,
        "segundos": total,
        "diametros": {t: int(_red(t)[0].diameter(directed=False)) for t in tablas},
        "resumen": resumir(corridas),
        "corridas": corridas,
    }
    Path(args.salida).parent.mkdir(parents=True, exist_ok=True)
    Path(args.salida).write_text(json.dumps(salida, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    for tabla, metodos in salida["resumen"].items():
        print(f"\nTabla {tabla}, diámetro {salida['diametros'][tabla]}")
        print("| Método | Fila | tesis | media | desv | mín | máx |")
        print("|---|---|---|---|---|---|---|")
        for metodo, bloque in metodos.items():
            for fila in ("D0", "D1", "D2", "D_max", "D_min"):
                b = bloque[fila]
                print(
                    f"| {metodo} | {fila} | {b['tesis']} | {b['media']:.3f} | {b['desv']:.4f} | {b['min']:.3f} | {b['max']:.3f} |"
                )
        radios = [c for c in corridas if c["tabla"] == tabla and c["tipo"] == "SB_radio"]
        for c in radios:
            f = c["filas"]["SB_radio"]
            print(
                f"radio máx {c['radio_max']}: "
                + ", ".join(f"{k} {f[k]:.2f}" for k in ("D0", "D1", "D2", "D_max", "D_min"))
            )
        d18 = [c["radio_max"] for c in corridas if c["tabla"] == tabla and c["tipo"] == "SB_diametro_2018"]
        if d18:
            valores, cuentas = np.unique(d18, return_counts=True)
            print("diámetro estimado como en 2018: " + ", ".join(f"{v} ({n} veces)" for v, n in zip(valores, cuentas)))
    print(f"\n{len(tareas)} corridas en {total} s con {args.procesos} procesos")


if __name__ == "__main__":
    main()
