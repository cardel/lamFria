"""Une la página con la librería: recibe órdenes de JavaScript y responde JSON.

No calcula nada por su cuenta. Las curvas, los índices y las dimensiones salen
de ``lamfria`` tal como está en ``src/``; aquí solo se anota, además, qué nodos
quitó cada paso para poder dibujarlos.
"""

import json
import random
from pathlib import Path

import numpy as np

import lamfria
from lamfria import robustez

SEMILLA = 1
PASOS = 10
MAX_NODOS = 600
REPETICIONES = 50
CARPETA = Path("/redes")
# Los valores por defecto de la línea de órdenes, para que las cifras coincidan.
OPCIONES_IA = {"genetico": {"tamano_poblacion": 200, "iteraciones": 250}, "recocido": {"iteraciones": 250}}

_red = None
_quitados: dict[str, list[list[int]]] = {}

GENERADAS = {
    "flor": lambda: lamfria.flor(2, 2, 4),
    "libre-escala": lambda: lamfria.libre_escala(200, 2, semilla=SEMILLA),
    "mundo-pequeno": lambda: lamfria.mundo_pequeno(200, 4, 0.1, semilla=SEMILLA),
    "aleatoria": lambda: lamfria.aleatoria(200, 400, semilla=SEMILLA),
}


def abrir(nombre):
    """Deja lista una red generada o la del archivo ``CARPETA/<nombre>``."""
    global _red
    ruta = CARPETA / nombre
    if nombre in GENERADAS:
        # Se guarda y se vuelve a leer, como hace la línea de órdenes: el orden
        # de las aristas influye en los ataques con azar.
        ruta = CARPETA / "red.txt"
        lamfria.guardar_lista_aristas(GENERADAS[nombre](), ruta)
    g = lamfria.cargar_red(ruta)
    if not 10 <= g.vcount() <= MAX_NODOS:
        raise ValueError(
            f"la red tiene {g.vcount()} nodos y la página admite de 10 a {MAX_NODOS}; "
            "para redes mayores está la línea de órdenes"
        )
    _red = g
    _quitados.clear()
    # igraph sortea las posiciones con el módulo random; la semilla fija el dibujo.
    random.seed(SEMILLA)
    puntos = np.asarray(g.layout_fruchterman_reingold(niter=1500).coords)
    puntos = (puntos - puntos.min(axis=0)) / np.ptp(puntos, axis=0)
    nombres = g.vs["name"] if "name" in g.vs.attributes() else range(g.vcount())
    return json.dumps(
        {
            "nodos": [[round(x, 4), round(y, 4)] for x, y in puntos.tolist()],
            "nombres": [str(n) for n in nombres],
            "grados": g.degree(),
            "aristas": g.get_edgelist(),
            "diametro": g.diameter(),
            "gigante": lamfria.componente_gigante(g).vcount() / g.vcount(),
        }
    )


def atacar(estrategia):
    """Curva de robustez de la red abierta y los nodos que quitó cada paso."""
    pasos = []
    original = robustez._elegir

    def anotar(red, *resto):
        elegidos = original(red, *resto)
        ids = red.vs["original"]
        pasos.append([ids[i] for i in elegidos])
        return elegidos

    robustez._elegir = anotar
    try:
        resultado = lamfria.curva_robustez(_red, estrategia, semilla=SEMILLA, pasos=PASOS, opciones_ia=OPCIONES_IA)
    finally:
        robustez._elegir = original
    _quitados[estrategia] = pasos
    return json.dumps({**resultado.como_dict(), "quitados": pasos})


def dimensiones(estrategia, paso):
    """D(q) con SandBox tras ``paso`` pasos del ataque; nulo si ya no hay ajuste."""
    g = _red.copy()
    g.delete_vertices([i for quitados in _quitados.get(estrategia, [])[:paso] for i in quitados])
    try:
        r = lamfria.sandbox(g, semilla=SEMILLA, repeticiones=REPETICIONES)
    except ValueError:
        return json.dumps(None)
    return json.dumps({"q": r.q.tolist(), "D": r.D.tolist()})
