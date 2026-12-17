# Actualización 2026: de SNAP y Python 2 a igraph y Python 3.12

La librería nació como tesis de maestría en la Universidad del Valle (2018). Su
código corría en Python 2.7 sobre SNAP 4.0, con el binario `_snap.so` copiado
seis veces en el repositorio; en 2020 y 2021 se pasó a Python 3 una parte (solo
SandBox y robustez), todavía sobre SNAP, para estudiar la relación entre
robustez y multifractalidad; ese trabajo no se publicó. Hoy ninguna de las dos corre: el
binario de 2018 pide símbolos de CPython 2 y `snap-stanford` no tiene versión
para Python 3.14. Esta actualización conserva los métodos de la tesis y cambia
lo que los rodea. El código anterior queda en `legacy/2018/` (sin SNAP
vendorizado) y `legacy/2021/`; la rama `version-2021` guarda el repositorio de
2021 completo.

## Qué cambió

| Pieza | 2018 | 2021 | 2026 |
|---|---|---|---|
| Lenguaje | Python 2.7 | Python 3 | Python 3.12 o posterior, paquete instalable con `pyproject.toml` |
| Grafos | SNAP 4.0 vendorizado (`_snap.so`, 42 MB por copia) | SNAP del sistema | igraph (núcleo en C) y numpy |
| Distancias | `GetShortPath` por cada par: N² búsquedas | `GetNodesAtHop` por radio | una búsqueda en anchura por nodo, matriz `uint16` |
| Métodos multifractales | BCFS, BCC, SandBox; CBB y voraz aparte | solo SandBox | BCFS, BCC, SandBox y CBB |
| Heurísticas de IA | genético y recocido, con errores | no | genético y recocido según las secciones 4.5 y 4.6 |
| Robustez | ataques aleatorio, grado, cercanía, genético y recocido | aleatorio, grado y cercanía | los cinco de la tesis y uno por intermediación, índice R |
| Generadores | (2,2) y (1,3)-flowers con matriz de adyacencia | guion aparte | (u,v)-flowers en general, libre de escala, mundo pequeño, aleatoria, camino y malla |
| Azar | sin semilla | `TRnd(1,0)` creado y sin usar | toda función con azar recibe una semilla |
| Entrada | guiones por prueba | `lamfria.py` con parámetros fijos | orden `lamfria` con subórdenes y salida JSON |
| Pruebas | ninguna | ninguna | 165 pruebas con pytest (3 lentas), cobertura del 100 % |
| Resultados en git | `Results/` y `build/` | 778 MB en `output/networks` | fuera del árbol; `salidas/` ignorada |

## Por qué igraph

El criterio fue procesar redes de 10 000 nodos en tiempos razonables, que es el
límite que la tesis no pasó (sección 7.2.2: no se probaron redes de más de
10 000 nodos; tabla 4.6: entre 1193 y 494 803 segundos por algoritmo, en
redes de 2732 a 5620 nodos). Medido en este equipo (16 núcleos, 31 GB) sobre la (2,2)-flower de
generación 7, con 10 924 nodos y 16 384 aristas:

| Operación | igraph | scipy.sparse.csgraph | networkx |
|---|---|---|---|
| distancias de todos los pares | 4,5 s | 0,65 s por cada 1000 orígenes, unos 7 s en total, en `float64` | 0,51 s por cada 200 orígenes, unos 28 s |
| intermediación de todos los nodos | 2,7 s | no la trae | no medida; su algoritmo es el mismo de Brandes en Python puro |
| cercanía de todos los nodos | 1,4 s | no la trae | no medida |

igraph calcula las tres cosas que el análisis necesita (distancias,
centralidades y componentes) en C, lee Pajek y GML, y no obliga a guardar la
matriz en `float64`. networkx queda como dependencia de desarrollo. Las
distancias se guardan en `uint16`: 240 MB para 10 924 nodos.

Con esto, el protocolo completo del anexo B (2N secuencias para BCFS y BCC, 250
repeticiones de SandBox) sobre las cinco redes del capítulo 4 corre en minutos;
las cifras están en [validacion.md](validacion.md).

## Donde el documento y el código no coincidían

Manda la tesis. La lista completa, con las erratas del documento, está en
[tesis.md](tesis.md). Las que cambian resultados:

- **Camino medio en robustez**: el código medía el diámetro efectivo del
  percentil 90 (`GetBfsEffDiam`) sobre una muestra; la sección 5.1 pide el
  promedio de los caminos más cortos de la componente gigante.
- **Función de evaluación de las heurísticas**: producto en el código, suma en
  la sección 4.5.
- **Genético**: el segundo padre se elegía mal y los nuevos individuos
  reemplazaban a otros al azar; la sección 4.5 pide ruleta para los dos padres
  y eliminar a los peores.
- **Recocido**: el código aceptaba todo vecino (estado y vecino eran el mismo
  arreglo), subía la temperatura y comparaba al revés.
- **BCC con centros del genético**: el código llamaba a BCFS.
- **SandBox tras un ataque**: los pares sin camino valían -1 en la matriz de
  2018 y contaban como dentro de cualquier radio.

## Riesgos del diagnóstico que se corrigieron

| Riesgo | Dónde estaba | Ahora |
|---|---|---|
| Regresión con denominador cero | `utils.linealRegresssion` | `ajuste_lineal` levanta `ValueError` con un punto o con x constante, y devuelve R² |
| `log` sin protección | `SBAlgorithm.py`, `FSBCAlgorithm.py` | las masas y las medidas son siempre positivas por construcción; un valor no finito en el ajuste levanta `ValueError` |
| Ajuste sin comprobar el rango | todos los métodos | radios validados entre 1 y el diámetro, al menos dos; R² por cada q en el resultado; `--radios` elige el rango |
| `except` desnudos | `utils.removeNodes`, `robustness.py` | no hay ninguno; solo se captura `ValueError` donde el ajuste ya no es posible, y se anota `None` |
| `while` que podía no terminar | muestreo del ataque aleatorio | muestra sin reemplazo con `Generator.choice` |
| Aleatoriedad sin semilla | ataque aleatorio, centros de SandBox | toda función con azar pide la semilla como argumento, sin valor por defecto |
| Diámetro estimado | `GetBfsFullDiam(g, 100)` | diámetro exacto |

## Pendiente para la fase siguiente

- Docker, integración continua, análisis estático y verificación en Lean.
- Gráficas: la versión de 2021 dibujaba D(q) y las curvas de robustez con
  matplotlib; esta fase entrega los datos en JSON.
- Repetir los capítulos 5 y 6 con el protocolo completo sobre las redes de la
  tabla 9.1.
