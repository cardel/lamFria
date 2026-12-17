"""Regenera las seis figuras de 2021 (robustez frente a multifractalidad).

Uso:
    .venv/bin/python scripts/figuras_2021.py calcular [--procesos P] [--repeticiones R]
    .venv/bin/python scripts/figuras_2021.py graficar
    .venv/bin/python scripts/figuras_2021.py todo

``calcular`` escribe los CSV con igraph y el núcleo ``lamfria``; ``graficar``
lee los CSV y dibuja con matplotlib (extra ``figuras`` del proyecto,
``pip install -e '.[figuras]'``); ``todo`` hace los dos pasos con el mismo
intérprete.

El experimento es el de ``legacy/2021``: doce redes de 2000 nodos (cuatro
libres de escala, cuatro de mundo pequeño, cuatro aleatorias), tres ataques
(aleatorio, grado, centralidad de cercanía) que quitan el 5 % de los nodos
iniciales por paso, y SandBox tras cada paso con 40 % de centros, 20
repeticiones y q de 0 a 10. Cada figura muestra dos redes en tres paneles,
uno por ataque: en rojo R, el promedio de D(q) sobre q, y en azul
Delta D(q) = max D(q) - min D(q). Las diferencias con 2021 están en
``docs/figuras-2021.md``.
"""

from __future__ import annotations

import argparse
import csv
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "figuras" / "2021"
DATOS = SALIDA / "datos"

N = 2000
Q = list(range(11))  # q de 0 a 10, como lamfria.py de 2021
PASOS = 20  # 5 % de los nodos iniciales por paso
PORCENTAJES = [5 * k for k in range(PASOS)]  # 0 a 95 %, como percentNodes de 2021
FRACCION_CENTROS = 0.4
REPETICIONES = 20

# red: (familia, parámetro, semilla del generador)
REDES = {
    "libre_escala_m20": ("libre_escala", 20, 202101),
    "libre_escala_m100": ("libre_escala", 100, 202102),
    "libre_escala_m200": ("libre_escala", 200, 202103),
    "libre_escala_m500": ("libre_escala", 500, 202104),
    "mundo_pequeno_p00": ("mundo_pequeno", 0.0, 202105),
    "mundo_pequeno_p01": ("mundo_pequeno", 0.1, 202106),
    "mundo_pequeno_p05": ("mundo_pequeno", 0.5, 202107),
    "mundo_pequeno_p07": ("mundo_pequeno", 0.7, 202108),
    "aleatoria_m4000": ("aleatoria", 4000, 202109),
    "aleatoria_m8000": ("aleatoria", 8000, 202110),
    "aleatoria_m16000": ("aleatoria", 16000, 202111),
    "aleatoria_m64000": ("aleatoria", 64000, 202112),
}
# GenSmallWorld(2000, 500, p) de SNAP une cada nodo con los 500 siguientes del anillo:
# grado 1000, que en mundo_pequeno es k = 1000.
VECINOS_MUNDO_PEQUENO = 1000

ATAQUES = {"aleatorio": "random", "grado": "degree", "centralidad": "centrality"}
SEMILLA_ATAQUE = {"aleatorio": 1, "grado": 2, "centralidad": 3}  # se suman a 10 x semilla de la red

# figura del sitio: (archivo, redes, nombres en la leyenda)
FIGURAS = {
    "lamfria-1": ("aleatoria_m4000", "aleatoria_m8000"),
    "lamfria-2": ("libre_escala_m20", "libre_escala_m100"),
    "lamfria-3": ("mundo_pequeno_p05", "mundo_pequeno_p07"),
    "lamfria-4": ("libre_escala_m200", "libre_escala_m500"),
    "lamfria-5": ("aleatoria_m16000", "aleatoria_m64000"),
    "lamfria-6": ("mundo_pequeno_p00", "mundo_pequeno_p01"),
}

COLUMNAS_D = [f"D_q{q}" for q in Q]


def _leyenda(red: str) -> str:
    familia, parametro, _ = REDES[red]
    if familia == "libre_escala":
        return f"m = {parametro}"
    if familia == "mundo_pequeno":
        return f"rewire {parametro:.1f}"
    return f"{parametro} edges"


def generar(red: str):
    from lamfria import aleatoria, libre_escala, mundo_pequeno

    familia, parametro, semilla = REDES[red]
    if familia == "libre_escala":
        return libre_escala(N, parametro, semilla=semilla)
    if familia == "mundo_pequeno":
        return mundo_pequeno(N, VECINOS_MUNDO_PEQUENO, parametro, semilla=semilla)
    return aleatoria(N, parametro, semilla=semilla)


def correr(red: str, ataque: str, repeticiones: int) -> dict:
    from lamfria import componente_gigante, curva_robustez

    inicio = time.perf_counter()
    g = generar(red)
    semilla = 10 * REDES[red][2] + SEMILLA_ATAQUE[ataque]
    resultado = curva_robustez(
        g,
        ataque,
        semilla=semilla,
        pasos=PASOS,
        multifractal={"q": Q, "fraccion_centros": FRACCION_CENTROS, "repeticiones": repeticiones},
    )
    filas = []
    gigantes = [componente_gigante(g).vcount() / g.vcount(), *resultado.componente_gigante.tolist()]
    caminos = [1.0, *resultado.camino_medio.tolist()]
    for k, porcentaje in enumerate(PORCENTAJES):
        d = resultado.dimensiones[k]
        valores = np.full(len(Q), np.nan) if d is None else np.asarray(d, dtype=float)
        filas.append(
            {
                "red": red,
                "ataque": ataque,
                "semilla": semilla,
                "porcentaje": porcentaje,
                "componente_gigante": round(gigantes[k], 6),
                "camino_medio": round(caminos[k], 6),
                "R": round(float(np.mean(valores)), 6),
                "delta_D": round(float(np.max(valores) - np.min(valores)), 6),
                **{c: round(float(v), 6) for c, v in zip(COLUMNAS_D, valores)},
            }
        )
    info = {
        "red": red,
        "familia": REDES[red][0],
        "parametro": REDES[red][1],
        "semilla": REDES[red][2],
        "nodos": g.vcount(),
        "aristas": g.ecount(),
        "diametro": g.diameter(directed=False),
    }
    return {"filas": filas, "info": info, "segundos": time.perf_counter() - inicio, "ataque": ataque}


def calcular(procesos: int, repeticiones: int) -> None:
    DATOS.mkdir(parents=True, exist_ok=True)
    trabajos = [(red, ataque) for red in REDES for ataque in ATAQUES]
    filas, info, tiempos = [], {}, []
    inicio = time.perf_counter()
    with ProcessPoolExecutor(max_workers=procesos) as ex:
        futuros = {ex.submit(correr, red, ataque, repeticiones): (red, ataque) for red, ataque in trabajos}
        for futuro in as_completed(futuros):
            r = futuro.result()
            filas.extend(r["filas"])
            info[r["info"]["red"]] = r["info"]
            tiempos.append({"red": r["info"]["red"], "ataque": r["ataque"], "segundos": round(r["segundos"], 1)})
            print(f"{r['info']['red']:>20} {r['ataque']:>11} {r['segundos']:7.1f} s", flush=True)
    orden_red = list(REDES)
    orden_ataque = list(ATAQUES)
    filas.sort(key=lambda f: (orden_red.index(f["red"]), orden_ataque.index(f["ataque"]), f["porcentaje"]))
    tiempos.sort(key=lambda f: (orden_red.index(f["red"]), orden_ataque.index(f["ataque"])))
    _escribir(DATOS / "dimensiones.csv", filas)
    _escribir(DATOS / "redes.csv", [info[red] for red in orden_red])
    _escribir(DATOS / "tiempos.csv", tiempos)
    print(f"total {time.perf_counter() - inicio:.1f} s con {procesos} procesos y {repeticiones} repeticiones")


def _escribir(ruta: Path, filas: list[dict]) -> None:
    with ruta.open("w", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)


def _leer() -> dict:
    datos: dict = {}
    with (DATOS / "dimensiones.csv").open() as f:
        for fila in csv.DictReader(f):
            serie = datos.setdefault((fila["red"], fila["ataque"]), {"R": [], "delta_D": []})
            serie["R"].append(float(fila["R"]))
            serie["delta_D"].append(float(fila["delta_D"]))
    return datos


def graficar() -> None:
    import matplotlib

    matplotlib.use("Agg")
    matplotlib.rcParams["svg.hashsalt"] = "lamfria-2021"  # identificadores estables en el SVG
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MultipleLocator

    datos = _leer()
    fuente = {"weight": "normal", "size": 8}
    estilo_r = ["r--", "r-"]
    estilo_d = ["b--", "b-"]
    titulos = ["a) random", "b) degree", "c) centrality"]
    for nombre, redes in FIGURAS.items():
        fig, axs = plt.subplots(3, sharex=True)
        gemelos = [ax.twinx() for ax in axs]
        for k, ataque in enumerate(ATAQUES):
            gemelos[k].set_ylabel(r"$\Delta D_q$", color="blue")
            gemelos[k].tick_params(axis="y", labelcolor="blue")
            for i, red in enumerate(redes):
                serie = datos[(red, ataque)]
                axs[k].plot(PORCENTAJES, serie["R"], estilo_r[i], label="R " + _leyenda(red))
                gemelos[k].plot(PORCENTAJES, serie["delta_D"], estilo_d[i], label=r"$\Delta D_q$ " + _leyenda(red))
            axs[k].set_ylabel("R", color="red")
            axs[k].tick_params(axis="y", labelcolor="red")
            axs[k].set_xlabel("% nodes", fontdict=fuente)
            axs[k].set_xlim(0, 95)
            axs[k].xaxis.set_major_locator(MultipleLocator(5))
            axs[k].set_title(titulos[k], fontdict=fuente)
        fig.tight_layout()
        leyenda = axs[0].legend(loc="upper left", prop={"size": 8}, bbox_to_anchor=(1.2, 1))
        leyenda2 = gemelos[0].legend(loc="upper left", prop={"size": 8}, bbox_to_anchor=(1.2, 0.6))
        for formato, extra in (("svg", {}), ("png", {"dpi": 150})):
            fig.savefig(
                SALIDA / f"{nombre}.{formato}",
                bbox_extra_artists=(leyenda, leyenda2),
                bbox_inches="tight",
                format=formato,
                metadata={"Date": None} if formato == "svg" else None,
                **extra,
            )
        plt.close(fig)
        print(SALIDA / f"{nombre}.svg")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("orden", choices=["calcular", "graficar", "todo"])
    parser.add_argument("--procesos", type=int, default=min(12, os.cpu_count() or 1))
    parser.add_argument("--repeticiones", type=int, default=REPETICIONES)
    args = parser.parse_args()
    if args.orden in ("calcular", "todo"):
        calcular(args.procesos, args.repeticiones)
    if args.orden in ("graficar", "todo"):
        graficar()


if __name__ == "__main__":
    main()
