import igraph as ig
import pytest

from lamfria import cargar_red, componente_gigante, guardar_lista_aristas
from lamfria.redes import leer_pajek

# nodos y aristas tras pasar a grafo simple no dirigido
ESPERADO = {
    "karate.net": (34, 78),
    "EColi.net": (2940, None),
    "Celengs.net": (None, None),
    "cerevisiae.net": (None, None),
    "football.net": (115, None),
    "futbol.net": (115, None),
    "lesmis.net": (77, 254),
    "Yeast.paj": (2361, None),
    "celegans.gml": (None, None),
}


@pytest.mark.parametrize("nombre", sorted(ESPERADO))
def test_carga_todas_las_redes_reales(redes, nombre):
    g = cargar_red(redes / nombre)
    nodos, aristas = ESPERADO[nombre]
    assert not g.is_directed()
    assert g.is_simple()
    assert g.vcount() > 0 and g.ecount() > 0
    if nodos is not None:
        assert g.vcount() == nodos
    if aristas is not None:
        assert g.ecount() == aristas
    assert len(g.vs["name"]) == g.vcount()


def test_pajek_coincide_con_igraph(redes):
    propio = cargar_red(redes / "karate.net")
    referencia = ig.Graph.Read_Pajek(str(redes / "karate.net"))
    referencia.to_undirected()
    referencia.simplify()
    assert propio.get_edgelist() == referencia.get_edgelist()


def test_ecoli_tabla_9_1(redes):
    # tabla 9.1: E. coli, 2940 nodos y 11627 aristas
    g = cargar_red(redes / "EColi.net")
    assert (g.vcount(), g.ecount()) == (2940, 11627)


def test_lista_de_aristas_de_snap(redes):
    g = cargar_red(redes / "tesis2018" / "ScaleFree4000Nodes.txt")
    assert (g.vcount(), g.ecount()) == (4000, 3999)
    assert g.is_tree()


@pytest.mark.parametrize(
    "nombre, nodos, aristas",
    [
        ("Random5620Nodes8804.txt", 5620, 8804),
        ("SmallWorld5000NodesRewire01.txt", 5000, 25000),
        ("floweru2v2.net", 2732, 4096),
        ("floweru1v3.net", 2732, 4096),
    ],
)
def test_redes_del_capitulo_4(redes, nombre, nodos, aristas):
    g = cargar_red(redes / "tesis2018" / nombre)
    assert (g.vcount(), g.ecount()) == (nodos, aristas)


def test_pajek_con_listas_arcos_y_lazos(tmp_path):
    ruta = tmp_path / "red.net"
    ruta.write_text(
        '*Network prueba\n% comentario\n*Vertices 4\n1 "a"\n2 b\n3\n*Arcs\n1 2 1.0\n2 1\n3 3\n*Edgeslist\n4 1 2\n*Otra\n9 9\n',
        encoding="utf-8",
    )
    g = cargar_red(ruta)
    assert g.vs["name"] == ["a", "b", "3", "4"]
    assert sorted(g.get_edgelist()) == [(0, 1), (0, 3), (1, 3)]


def test_pajek_errores(tmp_path):
    sin_vertices = tmp_path / "a.net"
    sin_vertices.write_text("*Edges\n1 2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Vertices"):
        leer_pajek(sin_vertices)
    fuera = tmp_path / "b.net"
    fuera.write_text("*Vertices 2\n*Edges\n1 3\n", encoding="utf-8")
    with pytest.raises(ValueError, match="fuera"):
        leer_pajek(fuera)


def test_pajek_con_numeros_reales(tmp_path):
    ruta = tmp_path / "c.net"
    ruta.write_text("*Vertices 2\n*Edges\n1.0 2.0\n", encoding="utf-8")
    assert cargar_red(ruta).ecount() == 1


def test_lista_de_aristas_con_comentarios_y_errores(tmp_path):
    ruta = tmp_path / "red.txt"
    ruta.write_text("# cabecera\nx y\ny z\n\nz x\nx x\n", encoding="utf-8")
    g = cargar_red(ruta)
    assert (g.vcount(), g.ecount()) == (3, 3)
    malo = tmp_path / "malo.edges"
    malo.write_text("1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="dos nodos"):
        cargar_red(malo)


def test_gml_sin_etiquetas(tmp_path):
    ruta = tmp_path / "red.gml"
    ig.Graph.Ring(5).write_gml(str(ruta))
    g = cargar_red(ruta)
    assert (g.vcount(), g.ecount()) == (5, 5)


def test_formato_desconocido(tmp_path):
    with pytest.raises(ValueError, match="extensión"):
        cargar_red(tmp_path / "red.xyz")
    with pytest.raises(ValueError, match="formato desconocido"):
        cargar_red(tmp_path / "red.txt", formato="csv")


def test_formato_explicito(tmp_path):
    ruta = tmp_path / "red.xyz"
    ruta.write_text("0 1\n1 2\n", encoding="utf-8")
    assert cargar_red(ruta, "aristas").ecount() == 2


def test_guardar_y_volver_a_cargar(tmp_path):
    g = ig.Graph.Star(6)
    ruta = tmp_path / "estrella.txt"
    guardar_lista_aristas(g, ruta)
    otra = cargar_red(ruta)
    assert otra.isomorphic(g)
    assert "Nodes: 6 Edges: 5" in ruta.read_text(encoding="utf-8")


def test_componente_gigante():
    g = ig.Graph(n=7, edges=[(0, 1), (1, 2), (3, 4)])
    assert componente_gigante(g).vcount() == 3
    assert componente_gigante(ig.Graph()).vcount() == 0


def test_pajek_lineas_incompletas_y_pesos_reales(tmp_path):
    corta = tmp_path / "d.net"
    corta.write_text("*Vertices 2\n*Edges\n1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="dos nodos"):
        cargar_red(corta)
    lista = tmp_path / "e.net"
    lista.write_text("*Vertices 3\n*Arcslist\n1 2 3 0.5\n", encoding="utf-8")
    assert cargar_red(lista).ecount() == 2
