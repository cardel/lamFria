# LAMFRIA

Librería para el análisis de multifractalidad y robustez de redes complejas con algoritmos de inteligencia artificial, a partir de la tesis de maestría *Librería prototipo para el análisis de multifractalidad y robustez usando técnicas de inteligencia artificial* (Carlos Andrés Delgado Saavedra, Universidad del Valle, 2018; director Víctor Andrés Bucheli Guerrero). Esta versión reescribe la de 2018 (Python 2 y SNAP) y la de 2021 (Python 3 y SNAP, solo SandBox y robustez) sobre igraph y numpy, para Python 3.12 o posterior.

**Para probarla sin instalar nada:** <https://cardel.github.io/lamFria/>. La página ataca una red paso a paso, dibuja cómo se fragmenta y compara los seis ataques, con esta misma librería corriendo en el navegador.

[![Ataque por grado a la red de Los miserables](docs/pagina.png)](https://cardel.github.io/lamFria/)

## Qué hace

- **Redes**: carga Pajek (`.net`, `.paj`), GML y listas de aristas de SNAP; genera (u,v)-flowers, redes libres de escala (Barabási y Albert), de mundo pequeño (Watts y Strogatz), aleatorias G(n, m), caminos y mallas, todas con semilla.
- **Multifractalidad** (capítulo 4): exponentes de masa τ(q), dimensiones generalizadas D(q) y su variación ΔD con Box Covering Fixed Size (BCFS), Box Covering Compact (BCC) y SandBox; dimensión de cajas d_B con quema de cajas compacta (CBB).
- **Heurísticas de IA** (secciones 4.5 y 4.6): algoritmo genético y recocido simulado que eligen centros de cajas de grado alto y alejados entre sí; sus centros alimentan a BCFS, BCC y SandBox.
- **Robustez** (capítulos 5 y 6): ataques aleatorio, por grado, por cercanía, por intermediación, genético y por recocido; componente gigante, camino más corto medio, índice R de Schneider et al. y, si se pide, D(q) tras cada paso.

Toda función con azar recibe una semilla o un `numpy.random.Generator`: la misma semilla da el mismo resultado.

## Instalación

```bash
uv venv .venv --python 3.12        # o python3.12 -m venv .venv
uv pip install --python .venv/bin/python -e '.[dev]'
```

Sin `uv`: `.venv/bin/pip install -e '.[dev]'`. Las dependencias de uso son `igraph` y `numpy`; el extra `dev` añade pytest, pytest-cov, networkx y ruff.

## Uso de la línea de órdenes

`lamfria` reemplaza a `lamfria.py` de 2021.

```bash
lamfria info datos/redes/EColi.net
lamfria generar flor --u 2 --v 2 --generacion 6 -o flor.txt
lamfria generar mundo-pequeno --nodos 5000 --k 10 --p 0.1 --semilla 1 -o mp.txt
lamfria multifractal datos/redes/EColi.net --metodo todos --secuencias 200 -o ecoli.json
lamfria multifractal flor.txt --metodo bcc --ia genetico --radios 1:16 --escala caja
lamfria cajas flor.txt --tamanos 3,5,9,17
lamfria robustez datos/redes/Celengs.net --ataque todos --pasos 10 --multifractal -o robustez.json
```

`multifractal` y `robustez` imprimen un resumen (D0, D1, D2, Dmax, Dmin, ΔD o el índice R) y escriben el detalle en JSON. Por defecto q va de -10 a 10, los radios de 1 al diámetro y SandBox usa el 40 % de los nodos como centros; BCFS y BCC usan 2N secuencias de centros, como el anexo B de la tesis, salvo que se indique `--secuencias`. `--escala caja` ajusta contra ln((2r+1)/(2d+1)) en lugar de ln(r/d); ver [docs/validacion.md](docs/validacion.md).

`--trabajos N` reparte el cálculo entre N procesos (`0` o `-1` usa todos los núcleos; por defecto 1, sin procesos): la matriz de distancias por bloques de filas, BCFS y BCC por bloques de secuencias y SandBox por bloques de centros. Los órdenes y los centros aleatorios se sortean siempre en el proceso principal, así que la misma semilla da el mismo resultado, bit a bit, con cualquier número de trabajos. En la biblioteca es el argumento `trabajos=` de `matriz_distancias`, `bcfs`, `bcc`, `bcfs_y_bcc` y `sandbox`.

La orden de 2021 `python3 lamfria.py --file input/karate.net -t Pajek -o Karate` corría robustez con ataques aleatorio, por grado y por centralidad, q de 0 a 10, 40 % de centros y 20 repeticiones. Su equivalente es:

```bash
lamfria robustez datos/redes/karate.net --ataque aleatorio --multifractal --qmin 0 --qmax 10 -o karate.json
```

(una orden por ataque, o `--ataque todos` para los seis).

## Uso como biblioteca

```python
from lamfria import cargar_red, componente_gigante, matriz_distancias, bcfs_y_bcc, sandbox, curva_robustez

g = componente_gigante(cargar_red("datos/redes/EColi.net"))
D = matriz_distancias(g)                       # uint16, unos 200 MB para 10 000 nodos
fijo, compacto = bcfs_y_bcc(g, semilla=1, secuencias=200, distancias=D)
arena = sandbox(g, semilla=1, repeticiones=250, distancias=D)
print(fijo.resumen(), compacto.resumen(), arena.resumen())
r = curva_robustez(g, "grado", semilla=1, pasos=10)
print(r.indice_r)
```

## Pruebas

```bash
.venv/bin/python -m pytest            # unitarias y validación analítica, con cobertura
.venv/bin/python -m pytest -m lento   # flores de más de 10 000 nodos
python scripts/validacion_analitica.py --grandes   # tabla de docs/validacion.md
python scripts/reproduccion_tesis.py              # tablas 4.1 a 4.5 con el protocolo del anexo B
```

Qué cubre cada grupo: [docs/pruebas.md](docs/pruebas.md).

## Página

`web/` tiene la página y `web/puente.py`, que llama a la librería desde JavaScript con [Pyodide](https://pyodide.org). `scripts/armar-pagina.sh` copia la página, `src/lamfria` y las redes que ofrece en `build/pagina`. `.github/workflows/pages.yml` la publica cuando pasan las pruebas en `main`. Para verla en local:

```bash
scripts/armar-pagina.sh && python3 -m http.server -d build/pagina
```

`tests/test_pagina.py` comprueba que la página dé las mismas curvas que `lamfria robustez`.

## Docker e integración continua

```bash
docker build -t cardel87/lamfria:local .
docker run --rm cardel87/lamfria:local info /app/datos/redes/karate.net
docker run --rm -v "$PWD:/work" cardel87/lamfria:local multifractal /app/datos/redes/karate.net --metodo bcc --semilla 1 -o /work/karate.json
```

La imagen parte de `python:3.12-slim`, instala el paquete, corre sin privilegios y trae `datos/redes` en `/app/datos/redes`; el punto de entrada es `lamfria`. Para escribir resultados se monta una carpeta en `/work`.

`.github/workflows/pruebas.yml` tiene tres trabajos: `pruebas` (ruff y pytest con cobertura), `lean` (demostraciones de `verificacion/lean/tamano-flores`, con auditoría de `sorry` y axiomas) y `docker` (construye la imagen y corre la prueba de humo). La imagen se publica en Docker Hub desde una máquina con sesión iniciada, con `scripts/publicar-imagen.sh`, que exige un árbol limpio y un commit ya subido a `origin/main` y etiqueta con `latest` y el hash corto del commit. `sonarqube.yml` analiza el código con SonarQube Community; ver [docs/calidad.md](docs/calidad.md).

## Estructura

```
src/lamfria/   redes, generadores, distancias, ajuste, multifractal, heuristicas, robustez, paralelo, cli
tests/         pytest
scripts/       validación analítica y reproducción de la tesis
datos/redes/   redes de entrada (reales, generadas en 2021 y las del capítulo 4 de 2018)
legacy/2018/   código de la tesis (Python 2, sin SNAP vendorizado)
legacy/2021/   versión 2020-21 (Python 3 con SNAP)
docs/          documentación
```

La rama `version-2021` conserva el repositorio de 2021 tal como estaba, con las 855 redes resultantes de `output/networks`.

## Documentación

| Documento | Contenido |
|---|---|
| [docs/ACTUALIZACION.md](docs/ACTUALIZACION.md) | qué cambió de 2018 y 2021 a esta versión, y por qué igraph |
| [docs/tesis.md](docs/tesis.md) | resumen de la tesis, diferencias entre documento y código, erratas |
| [docs/validacion.md](docs/validacion.md) | validación analítica y reproducción de las tablas 4.1 a 4.5 |
| [docs/pruebas.md](docs/pruebas.md) | grupos de pruebas y cómo correrlas |
| [docs/calidad.md](docs/calidad.md) | análisis de SonarQube y cómo reproducirlo |

## Licencia

Apache 2.0 (`LICENSE`).
