"""Análisis multifractal: BCFS, BCC, SandBox y la quema de cajas compacta (CBB).

Convenciones del capítulo 4 de la tesis, que siguen a Wang et al. (2012), Li,
Yu y Zhou (2014) y Liu, Yu y Anh (2015):

- Una caja de radio ``r`` con centro ``c`` contiene los nodos a distancia
  menor o igual que ``r`` de ``c``; los radios van de 1 al diámetro ``d``.
- Cubrimiento (BCFS y BCC): la medida de una caja es ``mu(B) = N_B / N``, la
  función de partición es ``Z_r(q) = sum mu(B)**q`` y los exponentes de masa
  ``tau(q)`` son la pendiente de ``ln Z_r(q)`` frente a ``ln(r / d)``.
  ``D(q) = tau(q) / (q - 1)`` y ``D(1)`` es la pendiente de
  ``sum mu ln mu`` frente a ``ln(r / d)`` (ecuaciones 4.2 a 4.5).
- SandBox: ``M(r)`` es el número de nodos a distancia menor o igual que ``r``
  de un centro; ``tau(q)`` es la pendiente de ``ln <M(r)**(q - 1)>`` frente a
  ``ln(r / d)`` y ``D(1)`` la de ``<ln M(r)>``.

Con estas convenciones ``tau(0) = -D(0)`` en los tres métodos y ``D(0)`` es la
dimensión fractal de cajas ``d_B``.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import igraph as ig
import numpy as np

from lamfria.ajuste import Ajuste, ajuste_lineal
from lamfria.distancias import SIN_CAMINO, diametro, masas_por_radio, matriz_distancias
from lamfria.paralelo import en_orden, estado, numero_trabajos, trozos
from lamfria.redes import componente_gigante

Q_POR_DEFECTO = np.arange(-10, 11, dtype=float)


@dataclass
class ResultadoMultifractal:
    """Exponentes de masa y dimensiones generalizadas de una red."""

    metodo: str
    q: np.ndarray
    tau: np.ndarray
    D: np.ndarray
    r2: np.ndarray
    radios: np.ndarray
    log_r: np.ndarray
    log_z: np.ndarray
    z1: np.ndarray
    diametro: int
    nodos: int
    cajas: np.ndarray | None = None
    parametros: dict = field(default_factory=dict)

    def dimension(self, q: float) -> float:
        posicion = np.flatnonzero(np.isclose(self.q, q))
        if posicion.size == 0:
            raise KeyError(f"q = {q} no se calculó")
        return float(self.D[posicion[0]])

    @property
    def D0(self) -> float:
        return self.dimension(0)

    @property
    def D1(self) -> float:
        return self.dimension(1)

    @property
    def D2(self) -> float:
        return self.dimension(2)

    @property
    def D_max(self) -> float:
        return float(np.max(self.D))

    @property
    def D_min(self) -> float:
        return float(np.min(self.D))

    @property
    def delta_D(self) -> float:
        """Variación de la dimensión, ``max D(q) - min D(q)`` en el rango de q."""
        return self.D_max - self.D_min

    def resumen(self) -> dict:
        datos = {"metodo": self.metodo, "nodos": self.nodos, "diametro": self.diametro}
        for nombre in ("D0", "D1", "D2"):
            try:
                datos[nombre] = getattr(self, nombre)
            except KeyError:
                datos[nombre] = None
        datos.update(D_max=self.D_max, D_min=self.D_min, delta_D=self.delta_D)
        return datos

    def como_dict(self) -> dict:
        datos = self.resumen()
        datos.update(
            q=self.q.tolist(),
            tau=self.tau.tolist(),
            D=self.D.tolist(),
            r2=self.r2.tolist(),
            radios=self.radios.tolist(),
            log_r=self.log_r.tolist(),
            log_z=self.log_z.tolist(),
            z1=self.z1.tolist(),
            cajas=None if self.cajas is None else self.cajas.tolist(),
            parametros=self.parametros,
        )
        return datos


@dataclass
class ResultadoCajas:
    """Número de cajas por tamaño y dimensión de cajas ``d_B`` (monofractal)."""

    metodo: str
    tamanos: np.ndarray
    cajas: np.ndarray
    ajuste: Ajuste
    nodos: int

    @property
    def dimension(self) -> float:
        return -self.ajuste.pendiente

    def como_dict(self) -> dict:
        return {
            "metodo": self.metodo,
            "nodos": self.nodos,
            "tamanos": self.tamanos.tolist(),
            "cajas": self.cajas.tolist(),
            "dimension": self.dimension,
            "r2": self.ajuste.r2,
        }


def _valores_q(q) -> np.ndarray:
    valores = Q_POR_DEFECTO.copy() if q is None else np.asarray(q, dtype=float).ravel()
    if valores.size == 0 or not np.all(np.isfinite(valores)):
        raise ValueError("los valores de q deben ser finitos y al menos uno")
    return valores


def _radios(radios, d: int) -> np.ndarray:
    if d < 1:
        raise ValueError("la red no tiene aristas: no hay radios que medir")
    if radios is None:
        valores = np.arange(1, d + 1)
    else:
        valores = np.unique(np.asarray(radios, dtype=int))
    if valores.size < 2:
        raise ValueError("se necesitan al menos dos radios distintos para el ajuste; el diámetro es " + str(d))
    if valores[0] < 1 or valores[-1] > d:
        raise ValueError(f"los radios deben estar entre 1 y el diámetro, {d}")
    return valores


def _preparar(g: ig.Graph, distancias, trabajos: int = 1):
    gigante = componente_gigante(g)
    if distancias is None:
        distancias = matriz_distancias(gigante, trabajos=trabajos)
    elif distancias.shape != (gigante.vcount(), gigante.vcount()):
        raise ValueError("la matriz de distancias no corresponde a la componente gigante de la red")
    return gigante, distancias


def _validar_centros(centros, n: int) -> np.ndarray | None:
    if centros is None:
        return None
    centros = np.asarray(centros, dtype=int).ravel()
    if centros.size == 0:
        raise ValueError("la lista de centros está vacía")
    if np.unique(centros).size != centros.size:
        raise ValueError("los centros no pueden repetirse")
    if centros.min() < 0 or centros.max() >= n:
        raise ValueError(f"los centros deben estar entre 0 y {n - 1}")
    return centros


def _ordenes(n: int, secuencias: int, rng: np.random.Generator, centros):
    """Secuencias de centros: permutaciones al azar o, si hay centros dados,
    esos centros en orden aleatorio seguidos del resto de los nodos."""
    resto = None if centros is None else np.setdiff1d(np.arange(n), centros)
    for _ in range(secuencias):
        if centros is None:
            yield rng.permutation(n)
        else:
            yield np.concatenate([rng.permutation(centros), rng.permutation(resto)])


def _cubrimiento(distancias: np.ndarray, orden: np.ndarray, radio: int) -> np.ndarray:
    """Tamaños de las cajas de un cubrimiento voraz con centros en ``orden``."""
    n = distancias.shape[0]
    cubierto = np.zeros(n, dtype=bool)
    tamanos = []
    faltan = n
    for centro in orden:
        if cubierto[centro]:
            continue
        caja = distancias[centro] <= radio
        caja &= ~cubierto
        cuantos = int(np.count_nonzero(caja))
        cubierto |= caja
        tamanos.append(cuantos)
        faltan -= cuantos
        if faltan == 0:
            break
    return np.asarray(tamanos, dtype=float)


def _particion(tamanos: np.ndarray, n: int, q: np.ndarray):
    mu = tamanos / n
    z = np.power(mu[:, None], q[None, :]).sum(axis=0)
    z1 = float(np.sum(mu * np.log(mu)))
    return z, z1


def _exponentes(q, log_r, log_z, z1):
    tau = np.empty(q.size)
    dimensiones = np.empty(q.size)
    r2 = np.empty(q.size)
    for i, qi in enumerate(q):
        ajuste = ajuste_lineal(log_r, log_z[i])
        tau[i] = ajuste.pendiente
        if np.isclose(qi, 1.0):
            ajuste_1 = ajuste_lineal(log_r, z1)
            dimensiones[i] = ajuste_1.pendiente
            r2[i] = ajuste_1.r2
        else:
            dimensiones[i] = ajuste.pendiente / (qi - 1.0)
            r2[i] = ajuste.r2
    return tau, dimensiones, r2


def _bloques(ordenes, tamano: int):
    bloque = []
    for orden in ordenes:
        bloque.append(orden)
        if len(bloque) == tamano:
            yield np.stack(bloque)
            bloque = []
    if bloque:
        yield np.stack(bloque)


def _tarea_cubrimientos(ordenes: np.ndarray):
    """Cubrimientos de un bloque de secuencias, para todos los radios.

    Devuelve ``Z_r(q)``, la suma de ``mu ln mu`` y el número de cajas de cada
    secuencia, y por radio el primer cubrimiento de menos cajas del bloque.
    """
    datos = estado()
    distancias, radios, q = datos["distancias"], datos["radios"], datos["q"]
    n = distancias.shape[0]
    z = np.empty((len(ordenes), q.size, radios.size))
    z1 = np.empty((len(ordenes), radios.size))
    cajas = np.empty((len(ordenes), radios.size))
    minimos: list[np.ndarray | None] = [None] * radios.size
    for s, orden in enumerate(ordenes):
        for j, radio in enumerate(radios):
            tamanos = _cubrimiento(distancias, orden, int(radio))
            z[s, :, j], z1[s, j] = _particion(tamanos, n, q)
            cajas[s, j] = tamanos.size
            if minimos[j] is None or tamanos.size < minimos[j].size:
                minimos[j] = tamanos
    return z, z1, cajas, minimos


def _cubrimientos(g, q, secuencias, semilla, radios, centros, distancias, escala, trabajos=1):
    _log_escala(np.array([1.0]), 1, escala)
    trabajos = numero_trabajos(trabajos)
    gigante, distancias = _preparar(g, distancias, trabajos)
    n = gigante.vcount()
    d = diametro(distancias)
    radios = _radios(radios, d)
    q = _valores_q(q)
    centros = _validar_centros(centros, n)
    if secuencias is None:
        secuencias = 2 * n
    if secuencias < 1:
        raise ValueError("se necesita al menos una secuencia de centros")
    rng = np.random.default_rng(semilla)
    suma_z = np.zeros((q.size, radios.size))
    suma_z1 = np.zeros(radios.size)
    suma_cajas = np.zeros(radios.size)
    minimos: list[np.ndarray | None] = [None] * radios.size
    bloques = _bloques(_ordenes(n, secuencias, rng, centros), trozos(secuencias, trabajos, 8, 64))
    datos = {"distancias": distancias, "radios": radios, "q": q}
    for z, z1, cajas, menores in en_orden(_tarea_cubrimientos, bloques, trabajos, datos):
        for s in range(z.shape[0]):
            suma_z += z[s]
            suma_z1 += z1[s]
            suma_cajas += cajas[s]
        for j, tamanos in enumerate(menores):
            if minimos[j] is None or tamanos.size < minimos[j].size:
                minimos[j] = tamanos
    contexto = {"n": n, "d": d, "radios": radios, "q": q, "secuencias": secuencias}
    return contexto, suma_z / secuencias, suma_z1 / secuencias, suma_cajas / secuencias, minimos


ESCALAS = ("radio", "caja")


def _log_escala(radios: np.ndarray, d: int, escala: str) -> np.ndarray:
    """``ln(r / d)`` (escala del documento) o ``ln((2r + 1) / (2d + 1))``.

    La segunda usa el diámetro de la caja, ``l_B = 2 r + 1`` (Song et al., 2007),
    y corrige el sesgo hacia abajo que tiene la escala por radio en radios
    pequeños. Solo cambia la abscisa del ajuste.
    """
    if escala == "radio":
        return np.log(radios / d)
    if escala == "caja":
        return np.log((2 * radios + 1) / (2 * d + 1))
    raise ValueError(f"escala desconocida: {escala}; use radio o caja")


def _resultado(metodo, contexto, z, z1, cajas, parametros, escala):
    log_r = _log_escala(contexto["radios"], contexto["d"], escala)
    log_z = np.log(z)
    tau, dimensiones, r2 = _exponentes(contexto["q"], log_r, log_z, z1)
    return ResultadoMultifractal(
        metodo=metodo,
        q=contexto["q"],
        tau=tau,
        D=dimensiones,
        r2=r2,
        radios=contexto["radios"],
        log_r=log_r,
        log_z=log_z,
        z1=np.asarray(z1, dtype=float),
        diametro=contexto["d"],
        nodos=contexto["n"],
        cajas=np.asarray(cajas, dtype=float),
        parametros=parametros,
    )


def bcfs(
    g: ig.Graph,
    q=None,
    *,
    semilla,
    secuencias: int | None = None,
    radios=None,
    centros=None,
    distancias: np.ndarray | None = None,
    escala: str = "radio",
    trabajos: int = 1,
) -> ResultadoMultifractal:
    """Box Covering Fixed Size (sección 4.2): promedio de ``Z_r(q)`` sobre ``T`` secuencias.

    ``secuencias`` es ``T``; si falta se usa ``2 N``, el 200 % del anexo B.
    ``centros`` son los que devuelve una heurística de IA: se toman primero,
    en orden aleatorio, y el resto de nodos completa el cubrimiento.
    ``trabajos`` reparte bloques de secuencias entre procesos (``0`` o ``-1``,
    todos los núcleos); las secuencias se sortean antes en este proceso, así
    que con la misma semilla el resultado es el mismo con cualquier número de
    trabajos.
    """
    contexto, z, z1, cajas, _ = _cubrimientos(g, q, secuencias, semilla, radios, centros, distancias, escala, trabajos)
    parametros = {"secuencias": contexto["secuencias"], "centros_dados": centros is not None, "escala": escala}
    return _resultado("BCFS", contexto, z, z1, cajas, parametros, escala)


def bcc(
    g: ig.Graph,
    q=None,
    *,
    semilla,
    secuencias: int | None = None,
    radios=None,
    centros=None,
    distancias: np.ndarray | None = None,
    escala: str = "radio",
    trabajos: int = 1,
) -> ResultadoMultifractal:
    """Box Covering Compact (sección 4.2): para cada radio, el cubrimiento con menos cajas.

    Entre las ``T`` secuencias se conserva, radio por radio, el cubrimiento de
    menor número de cajas, y ``Z_r(q)`` se calcula sobre él.
    """
    contexto, _, _, _, minimos = _cubrimientos(g, q, secuencias, semilla, radios, centros, distancias, escala, trabajos)
    parametros = {"secuencias": contexto["secuencias"], "centros_dados": centros is not None, "escala": escala}
    return _compacto(contexto, minimos, parametros, escala)


def bcfs_y_bcc(
    g: ig.Graph,
    q=None,
    *,
    semilla,
    secuencias: int | None = None,
    radios=None,
    centros=None,
    distancias: np.ndarray | None = None,
    escala: str = "radio",
    trabajos: int = 1,
) -> tuple[ResultadoMultifractal, ResultadoMultifractal]:
    """BCFS y BCC sobre los mismos cubrimientos, en una sola pasada.

    Da lo mismo que llamar a :func:`bcfs` y a :func:`bcc` con la misma semilla,
    a la mitad del costo.
    """
    contexto, z, z1, cajas, minimos = _cubrimientos(
        g, q, secuencias, semilla, radios, centros, distancias, escala, trabajos
    )
    parametros = {"secuencias": contexto["secuencias"], "centros_dados": centros is not None, "escala": escala}
    fijo = _resultado("BCFS", contexto, z, z1, cajas, dict(parametros), escala)
    return fijo, _compacto(contexto, minimos, parametros, escala)


def _compacto(contexto, minimos, parametros, escala):
    q_vals = contexto["q"]
    z = np.empty((q_vals.size, len(minimos)))
    z1 = np.empty(len(minimos))
    for j, tamanos in enumerate(minimos):
        z[:, j], z1[j] = _particion(tamanos, contexto["n"], q_vals)
    cajas = np.array([t.size for t in minimos], dtype=float)
    return _resultado("BCC", contexto, z, z1, cajas, parametros, escala)


def _masas_desde_matriz(distancias: np.ndarray, centros: np.ndarray, radios: np.ndarray) -> np.ndarray:
    tope = int(radios.max()) + 1
    filas = np.minimum(distancias[centros].astype(np.int64), tope)
    k = centros.size
    indices = (np.arange(k)[:, None] * (tope + 1) + filas).ravel()
    cuentas = np.bincount(indices, minlength=k * (tope + 1)).reshape(k, tope + 1)
    return np.cumsum(cuentas, axis=1)[:, radios]


def _tarea_masas_matriz(centros: np.ndarray) -> np.ndarray:
    datos = estado()
    return _masas_desde_matriz(datos["distancias"], centros, datos["radios"])


def _masas_en_paralelo(distancias: np.ndarray, centros: np.ndarray, radios: np.ndarray, trabajos: int) -> np.ndarray:
    tamano = trozos(centros.size, trabajos)
    tareas = (centros[i : i + tamano] for i in range(0, centros.size, tamano))
    datos = {"distancias": distancias, "radios": radios}
    return np.concatenate(list(en_orden(_tarea_masas_matriz, tareas, trabajos, datos)))


def sandbox(
    g: ig.Graph,
    q=None,
    *,
    semilla,
    fraccion_centros: float = 0.4,
    repeticiones: int = 20,
    radios=None,
    centros=None,
    distancias: np.ndarray | None = None,
    escala: str = "radio",
    trabajos: int = 1,
) -> ResultadoMultifractal:
    """Algoritmo SandBox (sección 4.3) sobre la componente gigante.

    En cada repetición se eligen al azar ``fraccion_centros`` de los nodos
    como centros; los exponentes son el promedio de las repeticiones. Con
    ``centros`` dados se hace una sola pasada con esos centros. Sin matriz de
    distancias, las masas se calculan con una búsqueda en anchura por centro.
    ``trabajos`` reparte el cálculo de las masas entre procesos; los centros
    se sortean antes, así que el resultado no cambia.
    """
    trabajos = numero_trabajos(trabajos)
    gigante = componente_gigante(g)
    n = gigante.vcount()
    if distancias is not None:
        if distancias.shape != (n, n):
            raise ValueError("la matriz de distancias no corresponde a la componente gigante de la red")
        d = diametro(distancias)
    else:
        d = int(gigante.diameter(directed=False)) if n > 1 else 0
    radios = _radios(radios, d)
    q = _valores_q(q)
    centros = _validar_centros(centros, n)
    if centros is None:
        if not 0.0 < fraccion_centros <= 1.0:
            raise ValueError("fraccion_centros debe estar en (0, 1]")
        if repeticiones < 1:
            raise ValueError("se necesita al menos una repetición")
        k = max(1, int(fraccion_centros * n))
    _log_escala(radios, d, escala)
    rng = np.random.default_rng(semilla)
    pasadas = [centros] if centros is not None else [rng.choice(n, size=k, replace=False) for _ in range(repeticiones)]
    necesarios = np.unique(np.concatenate(pasadas))
    if distancias is not None:
        masas_necesarias = _masas_en_paralelo(distancias, necesarios, radios, trabajos)
    else:
        masas_necesarias = masas_por_radio(gigante, necesarios, radios, trabajos=trabajos)
    todas = np.zeros((n, radios.size))
    todas[necesarios] = masas_necesarias
    log_r = _log_escala(radios, d, escala)
    taus, dims, r2s, logs, z1s = [], [], [], [], []
    for elegidos in pasadas:
        masas = todas[elegidos]
        log_z = np.log(np.mean(np.power(masas[:, :, None], (q - 1.0)[None, None, :]), axis=0)).T
        z1 = np.mean(np.log(masas), axis=0)
        tau, dimensiones, r2 = _exponentes(q, log_r, log_z, z1)
        taus.append(tau)
        dims.append(dimensiones)
        r2s.append(r2)
        logs.append(log_z)
        z1s.append(z1)
    parametros = {
        "fraccion_centros": None if centros is not None else fraccion_centros,
        "repeticiones": len(pasadas),
        "centros_dados": centros is not None,
        "desviacion_D": np.std(dims, axis=0).tolist(),
        "escala": escala,
    }
    return ResultadoMultifractal(
        metodo="SandBox",
        q=q,
        tau=np.mean(taus, axis=0),
        D=np.mean(dims, axis=0),
        r2=np.mean(r2s, axis=0),
        radios=radios,
        log_r=log_r,
        log_z=np.mean(logs, axis=0),
        z1=np.mean(z1s, axis=0),
        diametro=d,
        nodos=n,
        cajas=None,
        parametros=parametros,
    )


def cbb(
    g: ig.Graph,
    tamanos=None,
    *,
    semilla,
    repeticiones: int = 1,
    distancias: np.ndarray | None = None,
) -> ResultadoCajas:
    """Quema de cajas compacta (Song, Gallos, Havlin y Makse, 2007).

    Una caja de tamaño ``l_B`` reúne nodos que distan entre sí menos que
    ``l_B``. ``d_B`` es menos la pendiente de ``ln N_B`` frente a ``ln l_B``.
    Para cada tamaño se conserva el menor número de cajas de las repeticiones.
    No aparece en el texto de la tesis; la versión de 2018 lo traía en
    ``CBBAlgorithm`` y aquí sirve de referencia para ``d_B``.
    """
    gigante, distancias = _preparar(g, distancias)
    n = gigante.vcount()
    d = diametro(distancias)
    if tamanos is None:
        tamanos = np.arange(1, d + 2)
    tamanos = np.unique(np.asarray(tamanos, dtype=int))
    if tamanos.size < 2 or tamanos[0] < 1:
        raise ValueError("se necesitan al menos dos tamaños de caja mayores o iguales que 1")
    if repeticiones < 1:
        raise ValueError("se necesita al menos una repetición")
    rng = np.random.default_rng(semilla)
    cajas = np.empty(tamanos.size)
    for j, tamano in enumerate(tamanos):
        mejor = None
        for _ in range(repeticiones):
            sin_cubrir = np.ones(n, dtype=bool)
            cuenta = 0
            while sin_cubrir.any():
                candidatos = sin_cubrir.copy()
                while candidatos.any():
                    indices = np.flatnonzero(candidatos)
                    p = indices[int(rng.integers(indices.size))]
                    candidatos[p] = False
                    sin_cubrir[p] = False
                    candidatos &= distancias[p] < tamano
                cuenta += 1
            mejor = cuenta if mejor is None else min(mejor, cuenta)
        cajas[j] = mejor
    ajuste = ajuste_lineal(np.log(tamanos), np.log(cajas))
    return ResultadoCajas(metodo="CBB", tamanos=tamanos, cajas=cajas, ajuste=ajuste, nodos=n)


__all__ = [
    "Q_POR_DEFECTO",
    "SIN_CAMINO",
    "ResultadoCajas",
    "ResultadoMultifractal",
    "bcc",
    "bcfs",
    "bcfs_y_bcc",
    "cbb",
    "sandbox",
]
