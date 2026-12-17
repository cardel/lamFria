"""Carga y escritura de redes.

Formatos de ``datos/redes``: Pajek (``.net``, ``.paj``; secciones ``*Vertices``,
``*Edges``, ``*Arcs``, ``*Edgeslist`` y ``*Arcslist``, comentarios con ``%``),
GML (``.gml``) y lista de aristas de SNAP (``.txt``, ``.edges``, ``.dat``;
comentarios con ``#``). Toda red se carga como grafo no dirigido y simple: los
arcos pasan a aristas, los lazos se quitan y las aristas repetidas se funden.
"""

from __future__ import annotations

from pathlib import Path

import igraph as ig

FORMATOS = {
    ".net": "pajek",
    ".paj": "pajek",
    ".gml": "gml",
    ".txt": "aristas",
    ".edges": "aristas",
    ".dat": "aristas",
    ".tsv": "aristas",
}


def _simple(n: int, aristas, nombres=None) -> ig.Graph:
    g = ig.Graph(n=n, edges=list(aristas), directed=False)
    if nombres is not None:
        g.vs["name"] = nombres
    g.simplify(multiple=True, loops=True)
    return g


def _enteros_iniciales(valores: list[str]) -> list[int]:
    """Números de nodo al inicio de una línea; se detiene en el primer atributo."""
    salida = []
    for valor in valores:
        try:
            numero = float(valor)
        except ValueError:
            break
        if not numero.is_integer():
            break
        salida.append(int(numero))
    return salida


def leer_pajek(ruta: Path) -> ig.Graph:
    n = None
    nombres: list[str] = []
    aristas: list[tuple[int, int]] = []
    seccion = None
    with open(ruta, encoding="utf-8", errors="replace") as archivo:
        for numero, linea in enumerate(archivo, start=1):
            texto = linea.strip()
            if not texto or texto.startswith("%"):
                continue
            if texto.startswith("*"):
                partes = texto.split()
                clave = partes[0].lower()
                if clave == "*vertices":
                    n = int(partes[1])
                    nombres = [str(i) for i in range(1, n + 1)]
                    seccion = "vertices"
                elif clave in ("*edges", "*arcs"):
                    seccion = "aristas"
                elif clave in ("*edgeslist", "*arcslist"):
                    seccion = "listas"
                else:
                    seccion = None
                continue
            if n is None or seccion is None:
                continue
            if seccion == "vertices":
                partes = texto.split(maxsplit=1)
                indice = int(partes[0]) - 1
                if len(partes) > 1:
                    resto = partes[1]
                    if resto.startswith('"'):
                        cierre = resto.find('"', 1)
                        nombres[indice] = resto[1:cierre] if cierre > 0 else resto[1:]
                    else:
                        nombres[indice] = resto.split()[0]
                continue
            extremos = _enteros_iniciales(texto.split())
            if len(extremos) < 2:
                raise ValueError(f"{ruta}:{numero}: se esperaban dos nodos")
            if seccion == "aristas":
                pares = [(extremos[0], extremos[1])]
            else:
                pares = [(extremos[0], otro) for otro in extremos[1:]]
            for a, b in pares:
                if not (1 <= a <= n and 1 <= b <= n):
                    raise ValueError(f"{ruta}:{numero}: el nodo está fuera de 1..{n}")
                aristas.append((a - 1, b - 1))
    if n is None:
        raise ValueError(f"{ruta}: falta la sección *Vertices")
    return _simple(n, aristas, nombres)


def leer_lista_aristas(ruta: Path) -> ig.Graph:
    """Lista de aristas. Si la cabecera de SNAP declara ``Nodes: N`` y los
    identificadores son enteros de 0 a N - 1, se conservan los nodos aislados."""
    indices: dict[str, int] = {}
    aristas: list[tuple[int, int]] = []
    declarados = None
    with open(ruta, encoding="utf-8", errors="replace") as archivo:
        for numero, linea in enumerate(archivo, start=1):
            texto = linea.strip()
            if texto.startswith("#") and "Nodes:" in texto:
                declarados = int(texto.split("Nodes:")[1].split()[0])
            if not texto or texto.startswith(("#", "%")):
                continue
            partes = texto.replace(",", " ").split()
            if len(partes) < 2:
                raise ValueError(f"{ruta}:{numero}: se esperaban dos nodos")
            a, b = (indices.setdefault(p, len(indices)) for p in partes[:2])
            aristas.append((a, b))
    nombres = list(indices)
    if declarados is not None and all(n.isdigit() for n in nombres):
        enteros = [int(n) for n in nombres]
        if not enteros or max(enteros) < declarados:
            reales = [(enteros[a], enteros[b]) for a, b in aristas]
            return _simple(declarados, reales, [str(i) for i in range(declarados)])
    return _simple(len(nombres), aristas, nombres)


def leer_gml(ruta: Path) -> ig.Graph:
    g = ig.Graph.Read_GML(str(ruta))
    nombres = g.vs["label"] if "label" in g.vs.attributes() else [str(i) for i in range(g.vcount())]
    return _simple(g.vcount(), g.get_edgelist(), [str(x) for x in nombres])


def cargar_red(ruta, formato: str | None = None) -> ig.Graph:
    """Carga una red como grafo de igraph no dirigido y simple.

    ``formato`` es ``"pajek"``, ``"gml"`` o ``"aristas"``; si falta, se deduce
    de la extensión.
    """
    ruta = Path(ruta)
    if formato is None:
        formato = FORMATOS.get(ruta.suffix.lower())
        if formato is None:
            raise ValueError(f"no se reconoce la extensión de {ruta.name}; indique el formato")
    lectores = {"pajek": leer_pajek, "gml": leer_gml, "aristas": leer_lista_aristas}
    if formato not in lectores:
        raise ValueError(f"formato desconocido: {formato}; use pajek, gml o aristas")
    return lectores[formato](ruta)


def componente_gigante(g: ig.Graph) -> ig.Graph:
    """Subgrafo de la componente conexa más grande (vacío si la red no tiene nodos)."""
    if g.vcount() == 0:
        return g.copy()
    return g.connected_components(mode="weak").giant()


def guardar_lista_aristas(g: ig.Graph, ruta) -> None:
    """Escribe la red como lista de aristas con la cabecera que usaba SNAP."""
    ruta = Path(ruta)
    with open(ruta, "w", encoding="utf-8") as archivo:
        archivo.write(f"# Undirected graph: {ruta.name}\n")
        archivo.write(f"# Nodes: {g.vcount()} Edges: {g.ecount()}\n")
        archivo.write("# NodeId\tNodeId\n")
        archivo.writelines(f"{a}\t{b}\n" for a, b in g.get_edgelist())
