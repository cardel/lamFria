"""Análisis de robustez (capítulos 5 y 6).

En cada paso se quita de una vez una fracción fija de los nodos iniciales,
elegidos con la estrategia de ataque sobre la red que queda (ataque
simultáneo, sección 5.1), y se miden:

- ``s``: nodos de la componente gigante sobre los nodos iniciales;
- ``l``: camino más corto medio dentro de la componente gigante, dividido por
  el de la red inicial.

El índice R de Schneider et al. (2011) es ``R = (1/N) sum_{Q=1}^{N} s(Q/N)``.
Con pasos de tamaño ``1/K`` se aproxima por ``(1/K) sum_{k=1}^{K} s(k/K)``,
que es el "promedio de la suma de las medidas" de la sección 5.1; con
``pasos = N`` se recupera la definición exacta. El mismo promedio sobre ``l``
da ``R_l``.

Diferencias con el código de 2018 y 2021, a favor del documento:

- El código medía ``GetBfsEffDiam`` (diámetro efectivo del percentil 90 sobre
  una muestra de nodos) y lo llamaba camino medio; aquí se mide el camino más
  corto medio exacto de la componente gigante, como dice la sección 5.1.
- El ataque aleatorio del código muestreaba con reemplazo en un ``while`` que
  podía no terminar; aquí se toma una muestra sin reemplazo de los nodos
  vivos.
- El ataque por grado del código recalculaba el grado tras cada nodo; aquí se
  ordena una vez por paso, como el resto de ataques simultáneos.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import igraph as ig
import numpy as np

from lamfria.heuristicas import genetico, recocido
from lamfria.multifractal import sandbox
from lamfria.redes import componente_gigante

ESTRATEGIAS = ("aleatorio", "grado", "centralidad", "intermediacion", "genetico", "recocido")


@dataclass
class ResultadoRobustez:
    estrategia: str
    nodos_iniciales: int
    fracciones: np.ndarray
    componente_gigante: np.ndarray
    camino_medio: np.ndarray
    indice_r: float
    indice_r_camino: float
    dimensiones: list = field(default_factory=list)
    q: list | None = None

    def como_dict(self) -> dict:
        return {
            "estrategia": self.estrategia,
            "nodos_iniciales": self.nodos_iniciales,
            "fracciones": self.fracciones.tolist(),
            "componente_gigante": self.componente_gigante.tolist(),
            "camino_medio": self.camino_medio.tolist(),
            "indice_r": self.indice_r,
            "indice_r_camino": self.indice_r_camino,
            "q": self.q,
            "dimensiones": self.dimensiones,
        }


def indice_r(medidas) -> float:
    """Promedio de las medidas tomadas tras cada paso de remoción (índice R)."""
    medidas = np.asarray(medidas, dtype=float)
    if medidas.size == 0:
        raise ValueError("no hay medidas para promediar")
    return float(np.mean(medidas))


def _camino_medio(g: ig.Graph) -> float:
    gigante = componente_gigante(g)
    if gigante.vcount() < 2:
        return 0.0
    return float(gigante.average_path_length(directed=False))


def _orden_por(valores, rng: np.random.Generator) -> np.ndarray:
    """Índices de mayor a menor valor; los empates se rompen al azar con la semilla."""
    valores = np.asarray(valores, dtype=float)
    desempate = rng.permutation(valores.size)
    return np.lexsort((desempate, -valores))


def _elegir(g: ig.Graph, estrategia: str, cuantos: int, rng: np.random.Generator, opciones: dict) -> list[int]:
    n = g.vcount()
    cuantos = min(cuantos, n)
    if estrategia == "aleatorio":
        return rng.choice(n, size=cuantos, replace=False).tolist()
    if estrategia == "grado":
        return _orden_por(g.degree(), rng)[:cuantos].tolist()
    if estrategia == "centralidad":
        cercania = np.nan_to_num(np.asarray(g.closeness(mode="all"), dtype=float))
        return _orden_por(cercania, rng)[:cuantos].tolist()
    if estrategia == "intermediacion":
        return _orden_por(g.betweenness(directed=False), rng)[:cuantos].tolist()
    # genético y recocido trabajan sobre la componente gigante
    componentes = g.connected_components(mode="weak")
    gigante_ids = np.asarray(componentes[int(np.argmax(componentes.sizes()))])
    gigante = g.subgraph(gigante_ids)
    elegidos: list[int] = []
    tamano = min(cuantos, gigante.vcount())
    semilla_ia = int(rng.integers(2**63 - 1))
    if gigante.vcount() >= 2 and tamano >= 1:
        if estrategia == "genetico":
            resultado = genetico(gigante, semilla=semilla_ia, tamano=tamano, **opciones.get("genetico", {}))
        else:
            resultado = recocido(gigante, semilla=semilla_ia, tamano=tamano, **opciones.get("recocido", {}))
        elegidos = gigante_ids[resultado.centros].tolist()
    if len(elegidos) < cuantos:
        resto = np.setdiff1d(np.arange(n), elegidos)
        elegidos += rng.choice(resto, size=cuantos - len(elegidos), replace=False).tolist()
    return elegidos


def curva_robustez(
    g: ig.Graph,
    estrategia: str,
    *,
    semilla,
    pasos: int = 10,
    multifractal: dict | None = None,
    opciones_ia: dict | None = None,
) -> ResultadoRobustez:
    """Ataca la red en ``pasos`` pasos iguales hasta quitar todos los nodos.

    ``pasos = 10`` reproduce el protocolo de la tesis (10 % por paso).
    ``multifractal``, si se da, son los parámetros de :func:`sandbox` y se
    calcula ``D(q)`` de la componente gigante tras cada paso (capítulo 6);
    cuando la componente gigante ya no admite el ajuste se anota ``None``.
    ``opciones_ia`` lleva los parámetros de ``genetico`` y ``recocido``.
    """
    if estrategia not in ESTRATEGIAS:
        raise ValueError(f"estrategia desconocida: {estrategia}; use una de {', '.join(ESTRATEGIAS)}")
    n0 = g.vcount()
    if n0 < 2:
        raise ValueError("la red necesita al menos dos nodos")
    if pasos < 1 or pasos > n0:
        raise ValueError(f"pasos debe estar entre 1 y {n0}")
    rng = np.random.default_rng(semilla)
    opciones = opciones_ia or {}
    red = g.copy()
    red.vs["original"] = list(range(n0))
    camino_inicial = _camino_medio(red)
    fracciones, gigantes, caminos, dimensiones = [], [], [], []
    q = None
    quitados = 0
    if multifractal is not None:
        dimensiones.append(_dimensiones(red, multifractal, rng))
    for k in range(1, pasos + 1):
        objetivo = round(k * n0 / pasos)
        cuantos = objetivo - quitados
        if cuantos > 0:
            elegidos = _elegir(red, estrategia, cuantos, rng, opciones)
            red.delete_vertices(elegidos)
            quitados += len(elegidos)
        fracciones.append(quitados / n0)
        gigantes.append(componente_gigante(red).vcount() / n0)
        caminos.append(_camino_medio(red) / camino_inicial if camino_inicial > 0 else 0.0)
        if multifractal is not None:
            dimensiones.append(_dimensiones(red, multifractal, rng))
    if multifractal is not None:
        q = sandbox_q(multifractal)
    return ResultadoRobustez(
        estrategia=estrategia,
        nodos_iniciales=n0,
        fracciones=np.asarray(fracciones),
        componente_gigante=np.asarray(gigantes),
        camino_medio=np.asarray(caminos),
        indice_r=indice_r(gigantes),
        indice_r_camino=indice_r(caminos),
        dimensiones=dimensiones,
        q=q,
    )


def sandbox_q(parametros: dict) -> list:
    from lamfria.multifractal import Q_POR_DEFECTO

    q = parametros.get("q")
    return (Q_POR_DEFECTO if q is None else np.asarray(q, dtype=float)).tolist()


def _dimensiones(red: ig.Graph, parametros: dict, rng: np.random.Generator):
    opciones = {k: v for k, v in parametros.items() if k != "q"}
    try:
        resultado = sandbox(red, parametros.get("q"), semilla=int(rng.integers(2**63 - 1)), **opciones)
    except ValueError:
        return None
    return resultado.D.tolist()
