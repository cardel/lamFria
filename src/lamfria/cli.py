"""Línea de órdenes ``lamfria``; reemplaza a ``lamfria.py`` de 2021."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

from lamfria import generadores
from lamfria.distancias import matriz_distancias
from lamfria.heuristicas import genetico, recocido
from lamfria.multifractal import ESCALAS, bcc, bcfs, cbb, sandbox
from lamfria.redes import cargar_red, componente_gigante, guardar_lista_aristas
from lamfria.robustez import ESTRATEGIAS, curva_robustez


def _radios(texto: str | None):
    """``1,2,4,8`` o ``a:b`` (de a hasta b, inclusive)."""
    if texto is None:
        return None
    if ":" in texto:
        inicio, fin = (int(x) for x in texto.split(":"))
        return list(range(inicio, fin + 1))
    return [int(x) for x in texto.split(",") if x.strip()]


def _q(args) -> np.ndarray:
    if args.qmin > args.qmax:
        raise SystemExit("error: qmin no puede ser mayor que qmax")
    return np.arange(args.qmin, args.qmax + 1, dtype=float)


def _escribir(datos: dict, salida: str | None) -> None:
    texto = json.dumps(datos, indent=2, ensure_ascii=False)
    if salida:
        Path(salida).write_text(texto + "\n", encoding="utf-8")
    else:
        print(texto)


def _cargar(args):
    return cargar_red(args.red, args.formato)


def orden_info(args) -> int:
    g = _cargar(args)
    gigante = componente_gigante(g)
    grados = np.asarray(g.degree()) if g.vcount() else np.zeros(1)
    datos = {
        "red": str(args.red),
        "nodos": g.vcount(),
        "aristas": g.ecount(),
        "grado_medio": float(grados.mean()),
        "grado_maximo": int(grados.max()),
        "nodos_componente_gigante": gigante.vcount(),
        "diametro_componente_gigante": int(gigante.diameter(directed=False)) if gigante.vcount() > 1 else 0,
        "camino_medio_componente_gigante": (
            float(gigante.average_path_length(directed=False)) if gigante.vcount() > 1 else 0.0
        ),
    }
    _escribir(datos, args.salida)
    return 0


def orden_generar(args) -> int:
    modelo = args.modelo
    if modelo == "flor":
        g = generadores.flor(args.u, args.v, args.generacion)
    elif modelo == "libre-escala":
        g = generadores.libre_escala(args.nodos, args.m, semilla=args.semilla)
    elif modelo == "mundo-pequeno":
        g = generadores.mundo_pequeno(args.nodos, args.k, args.p, semilla=args.semilla)
    elif modelo == "aleatoria":
        g = generadores.aleatoria(args.nodos, args.aristas, semilla=args.semilla)
    elif modelo == "camino":
        g = generadores.camino(args.nodos)
    else:
        g = generadores.malla(args.filas, args.columnas)
    guardar_lista_aristas(g, args.salida)
    print(f"{args.salida}: {g.vcount()} nodos, {g.ecount()} aristas")
    return 0


def _centros_ia(args, gigante, distancias):
    if args.ia is None:
        return None
    if args.ia == "genetico":
        resultado = genetico(
            gigante,
            semilla=args.semilla,
            tamano_poblacion=args.poblacion,
            iteraciones=args.iteraciones,
            distancias=distancias,
        )
    else:
        resultado = recocido(
            gigante,
            semilla=args.semilla,
            tamano=args.fraccion_centros,
            iteraciones=args.iteraciones,
            distancias=distancias,
        )
    return resultado


def orden_multifractal(args) -> int:
    g = _cargar(args)
    gigante = componente_gigante(g)
    q = _q(args)
    radios = _radios(args.radios)
    metodos = ["bcfs", "bcc", "sandbox"] if args.metodo == "todos" else [args.metodo]
    necesita_matriz = any(m in ("bcfs", "bcc") for m in metodos) or args.ia is not None
    distancias = matriz_distancias(gigante, trabajos=args.trabajos) if necesita_matriz else None
    heuristica = _centros_ia(args, gigante, distancias)
    centros = None if heuristica is None else heuristica.centros
    salida = {"red": str(args.red), "semilla": args.semilla, "resultados": []}
    if heuristica is not None:
        salida["heuristica"] = heuristica.como_dict()
    for metodo in metodos:
        if metodo == "sandbox":
            resultado = sandbox(
                gigante,
                q,
                semilla=args.semilla,
                fraccion_centros=args.fraccion_centros,
                repeticiones=args.repeticiones,
                radios=radios,
                centros=centros,
                distancias=distancias,
                escala=args.escala,
                trabajos=args.trabajos,
            )
        else:
            funcion = bcfs if metodo == "bcfs" else bcc
            resultado = funcion(
                gigante,
                q,
                semilla=args.semilla,
                secuencias=args.secuencias,
                radios=radios,
                centros=centros,
                distancias=distancias,
                escala=args.escala,
                trabajos=args.trabajos,
            )
        resumen = resultado.resumen()
        print(
            f"{resumen['metodo']:8s} D0={_f(resumen['D0'])} D1={_f(resumen['D1'])} D2={_f(resumen['D2'])} "
            f"Dmax={resumen['D_max']:.3f} Dmin={resumen['D_min']:.3f} dD={resumen['delta_D']:.3f}",
            file=sys.stderr,
        )
        salida["resultados"].append(resultado.como_dict())
    _escribir(salida, args.salida)
    return 0


def _f(valor) -> str:
    return "  -  " if valor is None else f"{valor:.3f}"


def orden_cajas(args) -> int:
    g = _cargar(args)
    resultado = cbb(g, _radios(args.tamanos), semilla=args.semilla, repeticiones=args.repeticiones)
    print(f"CBB d_B={resultado.dimension:.3f} R2={resultado.ajuste.r2:.4f}", file=sys.stderr)
    _escribir(resultado.como_dict(), args.salida)
    return 0


def orden_robustez(args) -> int:
    g = _cargar(args)
    ataques = list(ESTRATEGIAS) if args.ataque == "todos" else [args.ataque]
    multifractal = None
    if args.multifractal:
        multifractal = {
            "q": _q(args),
            "fraccion_centros": args.fraccion_centros,
            "repeticiones": args.repeticiones,
            "escala": args.escala,
            "trabajos": args.trabajos,
        }
    opciones = {
        "genetico": {"tamano_poblacion": args.poblacion, "iteraciones": args.iteraciones},
        "recocido": {"iteraciones": args.iteraciones},
    }
    salida = {"red": str(args.red), "semilla": args.semilla, "resultados": []}
    for ataque in ataques:
        resultado = curva_robustez(
            g, ataque, semilla=args.semilla, pasos=args.pasos, multifractal=multifractal, opciones_ia=opciones
        )
        print(
            f"{ataque:15s} R={resultado.indice_r:.4f} R_camino={resultado.indice_r_camino:.4f}",
            file=sys.stderr,
        )
        salida["resultados"].append(resultado.como_dict())
    _escribir(salida, args.salida)
    return 0


def _comunes_red(p: argparse.ArgumentParser) -> None:
    p.add_argument("red", help="archivo de la red (.net, .paj, .gml o lista de aristas)")
    p.add_argument("--formato", choices=["pajek", "gml", "aristas"], help="si la extensión no basta")
    p.add_argument("-o", "--salida", help="archivo JSON de salida; sin él, a la salida estándar")


def _comunes_multifractal(p: argparse.ArgumentParser) -> None:
    p.add_argument("--qmin", type=int, default=-10)
    p.add_argument("--qmax", type=int, default=10)
    p.add_argument("--fraccion-centros", type=float, default=0.4, help="SandBox y recocido (anexo B: 0,4)")
    p.add_argument("--repeticiones", type=int, default=20, help="repeticiones de SandBox")
    p.add_argument("--escala", choices=ESCALAS, default="radio", help="abscisa del ajuste: ln(r/d) o ln((2r+1)/(2d+1))")
    p.add_argument("--poblacion", type=int, default=200, help="población del genético (anexo B: 200)")
    p.add_argument("--iteraciones", type=int, default=250, help="iteraciones del genético o del recocido")
    p.add_argument("--semilla", type=int, default=1)
    p.add_argument(
        "--trabajos",
        type=int,
        default=1,
        help="procesos para el cálculo (0 o -1: todos los núcleos); no cambia el resultado",
    )


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="lamfria", description="Multifractalidad y robustez de redes complejas")
    sub = parser.add_subparsers(dest="orden", required=True)

    p = sub.add_parser("info", help="propiedades básicas de una red")
    _comunes_red(p)
    p.set_defaults(funcion=orden_info)

    p = sub.add_parser("generar", help="genera una red y la guarda como lista de aristas")
    p.add_argument("modelo", choices=["flor", "libre-escala", "mundo-pequeno", "aleatoria", "camino", "malla"])
    p.add_argument("-o", "--salida", required=True)
    p.add_argument("--u", type=int, default=2)
    p.add_argument("--v", type=int, default=2)
    p.add_argument("--generacion", type=int, default=6)
    p.add_argument("--nodos", type=int, default=1000)
    p.add_argument("--m", type=int, default=1, help="aristas por nodo nuevo (libre de escala)")
    p.add_argument("--k", type=int, default=10, help="vecinos por nodo (mundo pequeño)")
    p.add_argument("--p", type=float, default=0.1, help="probabilidad de recableado (mundo pequeño)")
    p.add_argument("--aristas", type=int, default=2000, help="aristas (aleatoria)")
    p.add_argument("--filas", type=int, default=50)
    p.add_argument("--columnas", type=int, default=50)
    p.add_argument("--semilla", type=int, default=1)
    p.set_defaults(funcion=orden_generar)

    p = sub.add_parser("multifractal", help="tau(q) y D(q) con BCFS, BCC o SandBox")
    _comunes_red(p)
    p.add_argument("--metodo", choices=["bcfs", "bcc", "sandbox", "todos"], default="todos")
    p.add_argument("--secuencias", type=int, help="secuencias T de BCFS y BCC (por defecto 2N, anexo B)")
    p.add_argument("--radios", help="radios del ajuste: 1,2,4,8 o 1:32 (por defecto 1 hasta el diámetro)")
    p.add_argument("--ia", choices=["genetico", "recocido"], help="elegir los centros con una heurística")
    _comunes_multifractal(p)
    p.set_defaults(funcion=orden_multifractal)

    p = sub.add_parser("cajas", help="dimensión de cajas d_B con quema de cajas compacta (CBB)")
    _comunes_red(p)
    p.add_argument("--tamanos", help="tamaños de caja l_B: 1,2,4 o 1:20")
    p.add_argument("--repeticiones", type=int, default=1)
    p.add_argument("--semilla", type=int, default=1)
    p.set_defaults(funcion=orden_cajas)

    p = sub.add_parser("robustez", help="curvas de robustez e índice R")
    _comunes_red(p)
    p.add_argument("--ataque", choices=[*ESTRATEGIAS, "todos"], default="todos")
    p.add_argument("--pasos", type=int, default=10, help="pasos de remoción (10 = 10 %% por paso)")
    p.add_argument("--multifractal", action="store_true", help="SandBox tras cada paso (capítulo 6)")
    _comunes_multifractal(p)
    p.set_defaults(funcion=orden_robustez)
    return parser


def main(argv=None) -> int:
    args = construir_parser().parse_args(argv)
    try:
        return args.funcion(args)
    except (ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
