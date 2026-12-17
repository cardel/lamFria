from pathlib import Path

import pytest

from lamfria import flor, matriz_distancias

RAIZ = Path(__file__).resolve().parent.parent
REDES = RAIZ / "datos" / "redes"


@pytest.fixture(scope="session")
def redes() -> Path:
    return REDES


@pytest.fixture(scope="session")
def flor_2_2_6():
    g = flor(2, 2, 6)
    return g, matriz_distancias(g)
