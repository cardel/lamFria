"""Regresión lineal por mínimos cuadrados con las comprobaciones que faltaban.

La versión de 2018 (``utils.linealRegresssion``) dividía por
``n*sum(x*x) - sum(x)**2`` sin mirar si era cero y aceptaba valores no finitos.
Aquí un ajuste imposible levanta ``ValueError`` y el resultado trae el
coeficiente de determinación para juzgar si la relación es lineal.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Ajuste:
    """Recta ``y = pendiente * x + intercepto`` y su calidad."""

    pendiente: float
    intercepto: float
    r2: float
    n: int


def ajuste_lineal(x, y) -> Ajuste:
    """Ajusta una recta por mínimos cuadrados.

    Levanta ``ValueError`` si hay menos de dos puntos, si las longitudes no
    coinciden, si hay valores no finitos o si ``x`` es constante.
    """
    x = np.asarray(x, dtype=float).ravel()
    y = np.asarray(y, dtype=float).ravel()
    if x.shape != y.shape:
        raise ValueError(f"x e y tienen longitudes distintas: {x.size} y {y.size}")
    if x.size < 2:
        raise ValueError("el ajuste necesita al menos dos puntos")
    if not (np.all(np.isfinite(x)) and np.all(np.isfinite(y))):
        raise ValueError("el ajuste recibió valores no finitos (log de cero o división por cero)")
    xm = x.mean()
    ym = y.mean()
    sxx = float(np.sum((x - xm) ** 2))
    if sxx <= np.finfo(float).eps * max(1.0, float(np.sum(x * x))):
        raise ValueError("x es constante: la pendiente no está definida")
    pendiente = float(np.sum((x - xm) * (y - ym)) / sxx)
    intercepto = float(ym - pendiente * xm)
    ss_res = float(np.sum((y - (pendiente * x + intercepto)) ** 2))
    ss_tot = float(np.sum((y - ym) ** 2))
    y_constante = ss_tot <= np.finfo(float).eps * max(1.0, float(np.sum(y * y)))
    r2 = 1.0 if y_constante else 1.0 - ss_res / ss_tot
    return Ajuste(pendiente=pendiente, intercepto=intercepto, r2=r2, n=int(x.size))
