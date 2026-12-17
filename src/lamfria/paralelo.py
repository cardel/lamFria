"""Reparto del cálculo determinista entre procesos.

Lo aleatorio (órdenes de centros, centros de SandBox) se sortea siempre en el
proceso principal con el generador de la semilla; los procesos solo reciben
trabajo determinista y los resultados se combinan en el orden en que se
pidieron. Por eso el resultado no depende del número de trabajos.

Los datos grandes (la matriz de distancias, la red) llegan a cada proceso una
sola vez, por el ``initializer`` del grupo. Donde existe ``fork`` (Linux) los
procesos los heredan sin copiarlos; en los demás sistemas se envían una vez
por proceso.
"""

from __future__ import annotations

import multiprocessing as mp
import os
from collections import deque
from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import ProcessPoolExecutor

#: Datos compartidos por las tareas de un grupo de procesos.
_ESTADO: dict = {}


def numero_trabajos(trabajos: int | None) -> int:
    """Procesos que se usan: ``1`` (o ``None``) sin procesos; ``0`` o ``-1``, todos los núcleos."""
    if trabajos is None:
        return 1
    trabajos = int(trabajos)
    if trabajos in (0, -1):
        return os.cpu_count() or 1
    if trabajos < -1:
        raise ValueError("trabajos debe ser un entero positivo, o 0 o -1 para usar todos los núcleos")
    return trabajos


def estado() -> dict:
    """Datos del grupo en el proceso que ejecuta la tarea."""
    return _ESTADO


def _iniciar(datos: dict) -> None:
    _ESTADO.clear()
    _ESTADO.update(datos)


def _contexto():
    return mp.get_context("fork" if "fork" in mp.get_all_start_methods() else None)


def en_orden(funcion: Callable, tareas: Iterable, trabajos: int, datos: dict) -> Iterator:
    """Aplica ``funcion`` a cada tarea y entrega los resultados en el orden de ``tareas``.

    ``datos`` queda disponible en :func:`estado`. Con un trabajo todo corre en
    este proceso. Con más, se mantienen a lo sumo ``2 * trabajos`` tareas en
    vuelo, para que un generador de tareas grande no se materialice entero.
    """
    trabajos = numero_trabajos(trabajos)
    if trabajos == 1:
        anterior = dict(_ESTADO)
        _iniciar(datos)
        try:
            for tarea in tareas:
                yield funcion(tarea)
        finally:
            _iniciar(anterior)
        return
    with ProcessPoolExecutor(
        max_workers=trabajos, mp_context=_contexto(), initializer=_iniciar, initargs=(datos,)
    ) as grupo:
        pendientes: deque = deque()
        for tarea in tareas:
            pendientes.append(grupo.submit(funcion, tarea))
            if len(pendientes) >= 2 * trabajos:
                yield pendientes.popleft().result()
        while pendientes:
            yield pendientes.popleft().result()


def trozos(total: int, trabajos: int, por_trabajo: int = 4, maximo: int | None = None) -> int:
    """Tamaño de bloque para repartir ``total`` elementos en unas ``por_trabajo`` tareas por proceso."""
    tamano = max(1, -(-total // (numero_trabajos(trabajos) * por_trabajo)))
    return tamano if maximo is None else min(tamano, maximo)
