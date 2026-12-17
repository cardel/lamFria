"""LAMFRIA: análisis de multifractalidad y robustez de redes complejas.

Reescritura de la librería de la tesis de maestría de 2018 (Python 2 y SNAP)
sobre igraph y numpy, para Python 3.12 o posterior.
"""

from lamfria.ajuste import Ajuste, ajuste_lineal
from lamfria.distancias import SIN_CAMINO, diametro, matriz_distancias
from lamfria.generadores import (
    aleatoria,
    aristas_flor,
    camino,
    flor,
    libre_escala,
    malla,
    mundo_pequeno,
    nodos_flor,
)
from lamfria.heuristicas import ResultadoHeuristica, aptitud, genetico, recocido
from lamfria.multifractal import (
    ResultadoCajas,
    ResultadoMultifractal,
    bcc,
    bcfs,
    bcfs_y_bcc,
    cbb,
    sandbox,
)
from lamfria.redes import cargar_red, componente_gigante, guardar_lista_aristas
from lamfria.robustez import ESTRATEGIAS, ResultadoRobustez, curva_robustez, indice_r

__version__ = "3.0.0"

__all__ = [
    "ESTRATEGIAS",
    "SIN_CAMINO",
    "Ajuste",
    "ResultadoCajas",
    "ResultadoHeuristica",
    "ResultadoMultifractal",
    "ResultadoRobustez",
    "ajuste_lineal",
    "aleatoria",
    "aptitud",
    "aristas_flor",
    "bcc",
    "bcfs",
    "bcfs_y_bcc",
    "camino",
    "cargar_red",
    "cbb",
    "componente_gigante",
    "curva_robustez",
    "diametro",
    "flor",
    "genetico",
    "guardar_lista_aristas",
    "indice_r",
    "libre_escala",
    "malla",
    "matriz_distancias",
    "mundo_pequeno",
    "nodos_flor",
    "recocido",
    "sandbox",
]
