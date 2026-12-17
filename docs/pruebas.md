# Pruebas

Las pruebas están en [`tests/`](../tests/) y corren con pytest y pytest-cov. La configuración está en `pyproject.toml`: excluye las marcadas `lento` y escribe la cobertura en la terminal y en `coverage.xml`.

## Cómo correrlas

```bash
uv venv .venv --python 3.12 && uv pip install --python .venv/bin/python -e '.[dev]'
.venv/bin/python -m pytest                                  # todo menos lo lento
.venv/bin/python -m pytest -m lento                         # flores de 10 924 nodos
.venv/bin/python -m pytest tests/test_validacion_analitica.py   # solo la validación analítica
```

## Qué cubre cada grupo

| Archivo | Grupo | Qué comprueba |
|---|---|---|
| `test_ajuste.py` | unitarias | regresión exacta en una recta; `ValueError` con un punto, longitudes distintas, x constante y valores no finitos (los casos de denominador cero y `log(0)` del código de 2018) |
| `test_redes.py` | formatos | carga de las nueve redes reales de `datos/redes` y de las del capítulo 4; nodos y aristas de E. coli contra la tabla 9.1; Pajek igual al lector de igraph; secciones `*Arcs`, `*Edgeslist`, atributos tras las aristas, lazos y aristas repetidas; nodos aislados declarados en la cabecera de SNAP; errores de formato |
| `test_generadores.py` | generadores | nodos y aristas de 35 flores contra las fórmulas cerradas; tablas 3.1 y 3.2 de la tesis y sus erratas; ecuación 3.1; isomorfismo con las flores de 2018; diámetros de la tabla 9.1; semilla de los modelos aleatorios |
| `test_distancias.py` | distancias | matriz igual a la de igraph, pares sin camino, masas por radio, desborde de `uint16` |
| `test_multifractal.py` | unitarias del análisis | el cubrimiento cubre todo y respeta el radio; `tau(1) = 0` y `tau(0) = -D(0)`; D(q) no crece con q; BCC nunca usa más cajas que BCFS; misma semilla, mismo resultado; SandBox exacto en un anillo; centros dados por una heurística; parámetros inválidos |
| `test_validacion_analitica.py` | validación | d_B de las (u,v)-flowers, del camino y de la malla periódica contra su valor teórico; las (1,v)-flowers no son fractales; reproducción de la tabla 4.5 (ver [validacion.md](validacion.md)) |
| `test_heuristicas.py` | IA | función de evaluación calculada a mano; el genético mejora y respeta tamaños, se detiene por aburrimiento y repite con la semilla; la aptitud incremental del recocido coincide con la calculada de nuevo; el recocido supera al azar |
| `test_robustez.py` | robustez | índice R exacto en un grafo completo, (N-1)/(2N), y en una estrella atacada por grado, (N-1)/N²; protocolo de 10 % por paso; las seis estrategias; el ataque por grado daña más que el aleatorio en una red libre de escala; D(q) tras cada paso |
| `test_paralelo.py` | paralelismo | BCFS, BCC, SandBox (con matriz y por búsqueda en anchura), la matriz de distancias y las masas dan resultados idénticos con 1, 2 y todos los trabajos; orden de los resultados; valores de `trabajos` |
| `test_reproduccion_tesis.py` | script de reproducción | radios de SandBox con `--radio-max` y `--emular-2018`, tope en el diámetro, opciones exclusivas |
| `test_cli.py` | línea de órdenes | cada orden con sus opciones y la salida JSON; errores con código 1 |

Lentas (`-m lento`): validación sobre la (2,2)-flower de generación 7, con 10 924 nodos. Calcular la matriz de distancias tarda unos 10 s y ocupa 240 MB.

## Fuera de pytest

| Qué | Cómo | Dónde corre |
|---|---|---|
| Estilo | `ruff check src tests` | job `pruebas` de `pruebas.yml` |
| Humo de Docker | `docker build -t cardel87/lamfria:ci .`, luego `info` sobre `datos/redes/karate.net` (34 nodos, 78 aristas) y `multifractal --metodo bcc --secuencias 20 --semilla 1` | job `docker` de `pruebas.yml` |
| Demostraciones en Lean | `lake build` y `scripts/auditar.sh` en `verificacion/lean/tamano-flores/`: sin `sorry` y solo los axiomas `propext`, `Classical.choice` y `Quot.sound` | job `lean` de `pruebas.yml` |
| Análisis estático | SonarQube Community con cobertura, puerta de calidad y hallazgos en el resumen del job; ver [calidad.md](calidad.md) | `sonarqube.yml` |

Cada empuje a `main` que pasa `pruebas` y `docker` publica la imagen `cardel87/lamfria` con las etiquetas `latest` y el hash del commit.

## Reglas

- Una aserción contra la tesis o contra un valor teórico no se ajusta para que pase. Si el método da otra cifra, se investiga y la diferencia se anota en [validacion.md](validacion.md) con su causa.
- Toda prueba con azar fija la semilla. Las tolerancias de la validación están medidas con varias semillas y se documentan en [validacion.md](validacion.md).
