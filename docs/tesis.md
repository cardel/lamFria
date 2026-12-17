# La tesis de 2018, sus diferencias con el código y sus erratas

Carlos Andrés Delgado Saavedra. *Librería prototipo para el análisis de multifractalidad y robustez usando técnicas de inteligencia artificial*. Tesis de Maestría en Ingeniería, énfasis en Ciencias de la Computación, Escuela de Ingeniería de Sistemas y Computación, Universidad del Valle, Cali, 2018. Director: Víctor Andrés Bucheli Guerrero, Ph.D.

## Qué propone

Objetivo general: desarrollar una librería prototipo de medición de parámetros para el análisis de la multifractalidad y la robustez en redes complejas con técnicas de inteligencia artificial.

- **Capítulo 3**: generación de (x,y)-flowers con la matriz de adyacencia; se estudian la (2,2) y la (1,3).
- **Capítulo 4**: análisis multifractal con BCFS, BCC y SandBox; un algoritmo genético y un recocido simulado que eligen los centros de las cajas (nodos de grado alto y alejados entre sí). Pruebas sobre cinco redes: libre de escala de 4000 nodos, mundo pequeño de 5000 con reconexión del 10 %, aleatoria de 5620, E. coli y (2,2)-flower.
- **Capítulo 5**: robustez con el índice R de Schneider et al. (2011), quitando el 10 % de los nodos por paso con ataques aleatorio, por grado, por centralidad, genético y por recocido.
- **Capítulo 6**: D(q) con SandBox tras cada paso de ataque.
- **Capítulo 7**: la librería, en Python 2.7 con SNAP 4.0.

Conclusiones del capítulo 4: los métodos de cubrimiento no son prácticos para redes grandes (tabla 4.6: hasta 494 803 s por corrida) y las heurísticas de IA reducen el tiempo de BCFS y BCC. Del capítulo 6: la estrategia de ataque que más altera la estructura es la de grado, y las redes de mundo pequeño conservan su estructura.

## Cómo se correspondían documento y código

| En el documento | En el código de 2018 | En esta versión |
|---|---|---|
| Box Covering Fixed Size (BCFS) | `FSBCAlgorithm` | `bcfs` |
| Box Covering Compact (BCC), "Box Compact Counting" en el capítulo 7 | `BCAlgorithm` | `bcc` |
| SandBox | `SBAlgorithm` | `sandbox` |
| no aparece | `CBBAlgorithm` (quema de cajas compacta de Song et al., 2007), en `Fractalidad/` | `cbb` |
| estrategia evolutiva, recocido | `Genetic`, `SimulatedAnnealing` | `genetico`, `recocido` |

`CBBAlgorithm` no es BCC: es el algoritmo monofractal de Song, Gallos, Havlin y Makse, y en 2018 quitaba elementos de la lista que recorría.

## Diferencias entre el documento y el código, resueltas a favor del documento

| Punto | Documento | Código de 2018 o 2021 | Esta versión |
|---|---|---|---|
| Radios de BCFS | r de 1 a d (sección 4.2, paso 4) | de 1 a d + 1 | de 1 a d |
| BCC con centros de IA | BCC | la rama `'BC'` de `Genetic` llamaba a `FSBCAlgorithm` | BCC |
| Diámetro | el de la red | `GetBfsFullDiam(g, 100)`, estimado con 100 búsquedas | exacto |
| Pares sin camino | no se mencionan | `GetShortPath` devuelve -1, que pasa la prueba `distancia <= radio` | solo la componente gigante; los pares sin camino no cuentan |
| Aptitud de las heurísticas | suma del grado y de la distancia entre centros (sección 4.5) | `100 * distancia * grado` | suma de los dos factores normalizados a [0, 1] |
| Tamaño de los individuos | 40 % a 80 % de los nodos (sección 4.5) | 40 % a 90 % | 40 % a 80 % |
| Selección de padres | ruleta | el ciclo salía al hallar el primer padre y el segundo quedaba en el individuo 0 | ruleta para los dos |
| Cambio de población | se eliminan los peores | se reemplazaban individuos al azar | se reemplazan los peores |
| Recocido | se acepta según la evaluación y la temperatura (sección 4.6) | estado y vecino eran el mismo arreglo; la temperatura subía, `k / Kmax`; aceptaba con `p < r` | Metropolis con enfriamiento geométrico desde 3000 (anexo B) |
| Camino medio en robustez | promedio de los caminos más cortos de la componente gigante (sección 5.1) | `GetBfsEffDiam`: diámetro efectivo del percentil 90 sobre el 40 % de los nodos | camino más corto medio exacto |
| Ataque simultáneo | 10 % de los nodos de una vez (sección 5.1) | el ataque por grado recalculaba el grado tras cada nodo | se ordena una vez por paso, para todas las estrategias |
| Índice R | promedio de las medidas tras cada paso | no se calculaba; se devolvían las curvas | `indice_r`; con un nodo por paso es la definición exacta de Schneider |

Puntos que el documento no fija y que siguen al código, o que se decidieron aquí:

- **Centralidad**: el documento dice "centralidad" sin decir cuál; el código usaba cercanía (`GetClosenessCentr`). `centralidad` es cercanía y se añadió `intermediacion`.
- **Centros de una heurística en BCFS y BCC**: el código los ponía primero y completaba con el resto de los nodos, pero barajaba otro arreglo; aquí se barajan los centros y el resto en cada secuencia.
- **Repeticiones de SandBox**: el promedio de los exponentes de cada repetición, como el código.
- **Rango de q de las tablas**: el código de pruebas usaba q de -10 a 10. La sección 4.4.1 dice que para BCFS los q negativos no tienen significado; las tablas no dicen sobre qué rango toman la dimensión máxima y la mínima. La reproducción da los dos rangos.
- **Parámetros**: el anexo B fija SandBox con 40 % de centros y 250 repeticiones; `pruebasFractalidad.py` usaba 60 % y 50. Por defecto se sigue el anexo B.

## Erratas del documento

1. **Ecuación 3.1**. Propone `T(n) = (n + 1) T(n - 1)`, `T(0) = 2`, cuya solución es `2 (n + 1)!`, y concluye que una generación tiene O(n!) vértices. El número de nodos es `N_n = ((w - 2) w^n + w) / (w - 1)` con `w = u + v`, de crecimiento geométrico; la misma sección 3.1 da bien el de aristas, `(x + y)^n`. La recurrencia coincide con la (2,2)-flower solo en n = 1 y n = 2 (4 y 12 nodos) y se separa desde n = 3 (44 frente a 48; en n = 6, 2732 frente a 10 080). El costo de generar la red es lineal en el número de aristas con listas de aristas, y cuadrático en el de nodos con matriz de adyacencia.
2. **Sección 3.1**: las condiciones "x ≤ 1 y y, y ≤ x ∧ y > 1" no son las de Rozenfeld et al.; son 1 ≤ u ≤ v con v ≥ 2. Para u > 1 los dos caminos tienen u - 1 y v - 1 nodos nuevos, no y - 1 los dos.
3. **Secciones 3.2.1 y 3.2.2**: la lista de posiciones de la matriz repite "(j, k + 1)" en lugar de "(j, k), (k, j), (j, k + 1), (k + 1, j)" en la (2,2) y de "(j, k + 1), (k + 1, j)" en la (1,3).
4. **Tabla 3.2**, (1,3)-flower: la generación 1 es un ciclo de 4 nodos, con grado promedio 2 (la tabla dice 1) y camino medio 4/3 (la tabla dice 1,2). En la generación 3 el camino medio es 3,41 (la tabla dice 3,11).
5. **Tabla 9.1**: la "séptima generación" de las flores, con 2732 nodos y 4096 aristas, es la n = 6 contando desde la arista inicial como n = 0. La columna "Diámetro camino promedio" trae el diámetro efectivo del percentil 90 de SNAP: 57,15 para la (2,2) y 7,87 para la (1,3), los mismos valores que `90% effective diameter` en las descripciones de 2018. El camino medio es 33,57 y 6,50.
6. **Tabla 9.1 y capítulos 5 y 6**: *C. elegans* aparece como "bacteria intestinal"; es un nematodo.
7. **Ecuaciones 4.3 y 4.5**: los límites se escriben con una variable x que no aparece (x → ∞ y x → 0); el límite es sobre el tamaño relativo de la caja, e → 0.
8. **Sección 4.2**: "regresión lineal entre log(N_B) y log(d_B)" debe ser log(r_B); y en el paso 7 de BCFS, N_B es el número de nodos de la caja B, no "de la red".
9. **Tabla 4.5**, BCC: la dimensión mínima, 1,83, es igual a la máxima, pero la variación es 0,74. Con la máxima de 1,83, la mínima sería 1,09.
10. **Tabla 4.3**, columna del artículo: la mínima, 3,61, es mayor que la máxima, 3,54, y la variación es 0,33.
11. **Tabla 4.4**, BCFS: la dimensión fractal, 3,43, es mayor que la máxima, 3,41. BCC: 4,32 - 1,43 = 2,89, no 2,91.
12. **Capítulo 6**: la sección 6.1.2 dice que la dimensión fractal tiende a 0 a medida que se pierden nodos y la 6.2 dice que tiende a 1.

## Un hallazgo sobre la tabla 4.5

La tesis informa para la (2,2)-flower una dimensión fractal entre 1,52 y 1,64 y la sección 4.4.5 la fija en 1,59. El valor analítico es d_B = ln 4 / ln 2 = 2. La diferencia viene del rango del ajuste: con los radios de 1 al diámetro, como manda la sección 4.2, entran los radios en que una sola caja cubre casi toda la red y `ln Z` deja de bajar. Esta versión reproduce las cifras de BCFS y SandBox de la tabla con ese rango, y con radios dentro del régimen de escala da entre 1,90 y 2,13 con BCFS y BCC. El detalle está en [validacion.md](validacion.md).
