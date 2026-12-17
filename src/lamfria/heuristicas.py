"""Heurísticas de inteligencia artificial para elegir centros de cajas (secciones 4.5 y 4.6).

Ambas buscan un conjunto de nodos de grado alto y alejados entre sí. La
función de evaluación es la suma de dos factores (sección 4.5): el grado medio
de los centros dividido por el grado máximo de la red y la distancia media
entre pares de centros dividida por el diámetro. Los dos quedan en [0, 1].

Diferencias con el código de 2018, que se resuelven a favor del documento:

- El código multiplicaba los dos factores (``100 * dist * grado``); el
  documento dice suma.
- El genético de 2018 elegía el segundo padre mal (salía del ciclo al hallar
  el primero) y reemplazaba individuos al azar; el documento pide ruleta para
  los dos padres y eliminar a los peores.
- El tamaño de los individuos va del 40 % al 80 % de los nodos (sección 4.5);
  el código usaba del 40 % al 90 %.
- El recocido de 2018 compartía el arreglo entre el estado actual y el
  vecino, así que aceptaba siempre; subía la temperatura en vez de bajarla y
  aceptaba con la desigualdad invertida. Aquí se usa el criterio de
  Metropolis con enfriamiento geométrico desde la temperatura inicial del
  anexo B (3000).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import igraph as ig
import numpy as np

from lamfria.distancias import diametro, matriz_distancias
from lamfria.redes import componente_gigante


@dataclass
class ResultadoHeuristica:
    """Centros elegidos (índices en la componente gigante) y evolución de la aptitud."""

    metodo: str
    centros: np.ndarray
    aptitud: float
    historia_media: list[float] = field(default_factory=list)
    historia_max: list[float] = field(default_factory=list)
    historia_min: list[float] = field(default_factory=list)
    iteraciones: int = 0

    def como_dict(self) -> dict:
        return {
            "metodo": self.metodo,
            "centros": self.centros.tolist(),
            "aptitud": self.aptitud,
            "iteraciones": self.iteraciones,
            "historia_media": self.historia_media,
            "historia_max": self.historia_max,
            "historia_min": self.historia_min,
        }


class _Contexto:
    def __init__(self, g: ig.Graph, distancias):
        self.grafo = componente_gigante(g)
        self.n = self.grafo.vcount()
        if self.n < 2:
            raise ValueError("la componente gigante necesita al menos dos nodos")
        self.D = matriz_distancias(self.grafo) if distancias is None else distancias
        if self.D.shape != (self.n, self.n):
            raise ValueError("la matriz de distancias no corresponde a la componente gigante de la red")
        self.grados = np.asarray(self.grafo.degree(), dtype=float)
        self.grado_max = max(1.0, float(self.grados.max()))
        self.diametro = max(1, diametro(self.D))


def _aptitud(ctx: _Contexto, centros: np.ndarray) -> float:
    k = centros.size
    grado = float(ctx.grados[centros].mean()) / ctx.grado_max
    if k < 2:
        return grado
    suma = float(ctx.D[np.ix_(centros, centros)].sum(dtype=np.int64))
    return grado + suma / (k * (k - 1)) / ctx.diametro


def aptitud(g: ig.Graph, centros, distancias: np.ndarray | None = None) -> float:
    """Función de evaluación de la sección 4.5 para un conjunto de centros."""
    ctx = _Contexto(g, distancias)
    return _aptitud(ctx, np.asarray(centros, dtype=int))


def _tamano(tamano, n: int, rng: np.random.Generator) -> int:
    if isinstance(tamano, (int, np.integer)):
        valor = int(tamano)
    else:
        menor, mayor = tamano
        valor = int(rng.integers(max(1, int(menor * n)), max(1, int(mayor * n)) + 1))
    if not 1 <= valor <= n:
        raise ValueError(f"el tamaño de un individuo debe estar entre 1 y {n}")
    return valor


def _ruleta(aptitudes: np.ndarray, rng: np.random.Generator) -> int:
    total = float(aptitudes.sum())
    if total <= 0.0:
        return int(rng.integers(aptitudes.size))
    return int(rng.choice(aptitudes.size, p=aptitudes / total))


def genetico(
    g: ig.Graph,
    *,
    semilla,
    tamano_poblacion: int = 200,
    iteraciones: int = 250,
    fraccion_nuevos: float = 0.3,
    prob_mutacion: float = 0.05,
    aburrimiento: int = 20,
    tamano=(0.4, 0.8),
    distancias: np.ndarray | None = None,
) -> ResultadoHeuristica:
    """Algoritmo genético de la sección 4.5, con los valores del anexo B por defecto.

    ``tamano`` es un entero (todos los individuos de ese tamaño, como en el
    ataque de robustez) o un par de fracciones de ``N``. Se detiene al llegar
    a ``iteraciones`` o tras ``aburrimiento`` generaciones sin que mejore el
    mejor individuo.
    """
    if tamano_poblacion < 2:
        raise ValueError("la población necesita al menos dos individuos")
    if not 0.0 < fraccion_nuevos <= 1.0:
        raise ValueError("fraccion_nuevos debe estar en (0, 1]")
    if not 0.0 <= prob_mutacion <= 1.0:
        raise ValueError("prob_mutacion debe estar en [0, 1]")
    if iteraciones < 1 or aburrimiento < 1:
        raise ValueError("iteraciones y aburrimiento deben ser positivos")
    rng = np.random.default_rng(semilla)
    ctx = _Contexto(g, distancias)
    n = ctx.n
    poblacion = [rng.choice(n, size=_tamano(tamano, n, rng), replace=False) for _ in range(tamano_poblacion)]
    aptitudes = np.array([_aptitud(ctx, ind) for ind in poblacion])
    nuevos = max(1, int(np.ceil(fraccion_nuevos * tamano_poblacion)))
    mejor = poblacion[int(np.argmax(aptitudes))].copy()
    mejor_aptitud = float(aptitudes.max())
    medias, maximos, minimos = [], [], []
    sin_mejora = 0
    generacion = 0
    for generacion in range(1, iteraciones + 1):
        hijos = []
        for _ in range(nuevos):
            padre = poblacion[_ruleta(aptitudes, rng)]
            madre = poblacion[_ruleta(aptitudes, rng)]
            union = np.union1d(padre, madre)
            hijo = rng.choice(union, size=min(padre.size, union.size), replace=False)
            if rng.random() < prob_mutacion and hijo.size < n:
                fuera = np.setdiff1d(np.arange(n), hijo)
                hijo[int(rng.integers(hijo.size))] = fuera[int(rng.integers(fuera.size))]
            hijos.append(hijo)
        aptitud_hijos = np.array([_aptitud(ctx, h) for h in hijos])
        peores = np.argsort(aptitudes, kind="stable")[: len(hijos)]
        for posicion, hijo, valor in zip(peores, hijos, aptitud_hijos):
            poblacion[posicion] = hijo
            aptitudes[posicion] = valor
        medias.append(float(aptitudes.mean()))
        maximos.append(float(aptitudes.max()))
        minimos.append(float(aptitudes.min()))
        if aptitudes.max() > mejor_aptitud:
            mejor_aptitud = float(aptitudes.max())
            mejor = poblacion[int(np.argmax(aptitudes))].copy()
            sin_mejora = 0
        else:
            sin_mejora += 1
            if sin_mejora >= aburrimiento:
                break
    return ResultadoHeuristica(
        metodo="genetico",
        centros=np.sort(mejor),
        aptitud=mejor_aptitud,
        historia_media=medias,
        historia_max=maximos,
        historia_min=minimos,
        iteraciones=generacion,
    )


def recocido(
    g: ig.Graph,
    *,
    semilla,
    tamano=0.4,
    iteraciones: int = 1000,
    temperatura_inicial: float = 3000.0,
    temperatura_final: float = 1e-3,
    distancias: np.ndarray | None = None,
) -> ResultadoHeuristica:
    """Recocido simulado de la sección 4.6.

    El estado es un conjunto de ``tamano`` nodos (entero, o fracción de ``N``;
    el anexo B usa el 40 %). El vecino cambia un nodo del estado por un vecino
    suyo en la red que no esté en el estado. La temperatura baja de forma
    geométrica de ``temperatura_inicial`` a ``temperatura_final``.
    """
    if iteraciones < 1:
        raise ValueError("se necesita al menos una iteración")
    if not 0.0 < temperatura_final < temperatura_inicial:
        raise ValueError("se requiere 0 < temperatura_final < temperatura_inicial")
    rng = np.random.default_rng(semilla)
    ctx = _Contexto(g, distancias)
    n = ctx.n
    k = int(tamano) if isinstance(tamano, (int, np.integer)) else max(1, int(tamano * n))
    if not 1 <= k <= n:
        raise ValueError(f"el tamaño del estado debe estar entre 1 y {n}")
    estado = rng.choice(n, size=k, replace=False)
    dentro = np.zeros(n, dtype=bool)
    dentro[estado] = True
    vecinos = [np.asarray(v, dtype=int) for v in ctx.grafo.get_adjlist()]
    D = ctx.D
    suma_grado = float(ctx.grados[estado].sum())
    suma_dist = float(D[np.ix_(estado, estado)].sum(dtype=np.int64))
    pares = k * (k - 1) if k > 1 else 1

    def valor(sg: float, sd: float) -> float:
        return sg / k / ctx.grado_max + (sd / pares / ctx.diametro if k > 1 else 0.0)

    actual = valor(suma_grado, suma_dist)
    mejor, mejor_estado = actual, estado.copy()
    historia = []
    factor = (temperatura_final / temperatura_inicial) ** (1.0 / max(1, iteraciones - 1))
    temperatura = temperatura_inicial
    for _ in range(iteraciones):
        i = int(rng.integers(k))
        viejo = int(estado[i])
        libres = vecinos[viejo][~dentro[vecinos[viejo]]]
        if libres.size:
            nuevo = int(libres[int(rng.integers(libres.size))])
            fila_viejo = float(D[viejo, estado].sum(dtype=np.int64))
            fila_nuevo = float(D[nuevo, estado].sum(dtype=np.int64)) - float(D[nuevo, viejo])
            sd = suma_dist - 2.0 * fila_viejo + 2.0 * fila_nuevo
            sg = suma_grado - ctx.grados[viejo] + ctx.grados[nuevo]
            candidato = valor(sg, sd)
            delta = candidato - actual
            if delta >= 0.0 or rng.random() < np.exp(delta / temperatura):
                estado[i] = nuevo
                dentro[viejo] = False
                dentro[nuevo] = True
                suma_dist, suma_grado, actual = sd, sg, candidato
                if actual > mejor:
                    mejor, mejor_estado = actual, estado.copy()
        historia.append(actual)
        temperatura *= factor
    return ResultadoHeuristica(
        metodo="recocido",
        centros=np.sort(mejor_estado),
        aptitud=float(mejor),
        historia_media=historia,
        historia_max=historia,
        historia_min=historia,
        iteraciones=iteraciones,
    )
