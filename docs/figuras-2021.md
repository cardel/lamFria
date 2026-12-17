# Figuras de 2021: robustez frente a multifractalidad

El trabajo de 2020 y 2021 (sin publicar) está en `legacy/2021`; la rama `version-2021` guarda el original con sus datos. Sus seis figuras, publicadas en el sitio como `lamfria-1.svg` a `lamfria-6.svg`, se regeneran con el núcleo nuevo desde [`scripts/figuras_2021.py`](../scripts/figuras_2021.py).

## Cómo se regeneran

```bash
.venv/bin/python -m pip install -e '.[figuras]'      # una vez: agrega matplotlib (o: uv pip install --python .venv/bin/python -e '.[figuras]')
.venv/bin/python scripts/figuras_2021.py calcular   # igraph y lamfria; escribe figuras/2021/datos/*.csv
.venv/bin/python scripts/figuras_2021.py graficar   # matplotlib; lee los CSV y escribe figuras/2021/lamfria-N.{png,svg}
.venv/bin/python scripts/figuras_2021.py todo       # los dos pasos seguidos
```

La imagen de Docker también instala el extra `figuras`.

`calcular` reparte las 36 corridas (12 redes por 3 ataques) en procesos (`--procesos`, 12 por defecto) y acepta `--repeticiones` para bajar el costo de SandBox. Todas las semillas están fijas en el guion: la de cada red en `REDES` y la de cada ataque es `10 x semilla de la red + 1, 2 o 3`.

El 17 de diciembre de 2026 la corrida completa, con las 20 repeticiones de 2021, tardó 466 s de reloj con 12 procesos (4520 s sumando las 36 corridas; la más larga, cercanía sobre mundo pequeño con p = 0,1, 306 s). Repetir una corrida (aleatoria de 8000 aristas, cercanía) dio las mismas cifras, y dos pasadas de `graficar` dieron SVG idénticos byte a byte.

## Parámetros

| Parámetro | Valor | Origen en 2021 |
|---|---|---|
| Redes libres de escala | N = 2000, m = 20, 100, 200, 500 | `generar_redes.py`, líneas 30 a 44 |
| Redes de mundo pequeño | N = 2000, 500 vecinos por lado (grado 1000), p = 0; 0,1; 0,5; 0,7 | líneas 48 a 62 |
| Redes aleatorias G(n, m) | N = 2000, m = 4000, 8000, 16 000, 64 000 aristas | líneas 66 a 80 |
| Ataques | aleatorio, grado, cercanía | `lamfria.py`, líneas 67 a 69 |
| Paso de remoción | 5 % de los nodos iniciales, de 0 a 95 % | `lib/robustness.py`, líneas 34 y 53 |
| SandBox | 40 % de centros, 20 repeticiones | `lamfria.py`, líneas 60 y 61 |
| q | 0 a 10 | `lamfria.py`, líneas 56 y 57; `loadFile.py` lee 11 columnas |
| R y Delta D(q) | promedio y rango de D(q) sobre q | `generateGraphicsScaleFree.py`, líneas 64 y 65 |

## Qué figura es cada una

| Archivo | Redes en 2021 (según la leyenda) | Redes ahora |
|---|---|---|
| `lamfria-1` | aleatorias, 4000 y 8000 | aleatorias, 4000 y 8000 aristas |
| `lamfria-2` | libres de escala, grado 50 y 100 | m = 20 y 100 |
| `lamfria-3` | mundo pequeño, recableado 20 % y 50 % | p = 0,5 y 0,7 |
| `lamfria-4` | libres de escala, grado 200 y 500 | m = 200 y 500 |
| `lamfria-5` | aleatorias, 16 000 y 64 000 | aleatorias, 16 000 y 64 000 aristas |
| `lamfria-6` | mundo pequeño, recableado 0 % y 10 % | p = 0 y 0,1 |

Las leyendas de 2021 no corresponden a las redes que se graficaron. `combinedgraphics/script.sh` pasa los archivos en el orden alfabético del intérprete de órdenes, que pone `ScaleFree100` antes que `ScaleFree20` y `Random16000` antes que `Random4000`, y los guiones de figuras asignan las leyendas por posición. Además `generar_redes.py` guarda en `SmallWorldRewire05.txt` y `SmallWorldRewire07.txt` la red de p = 0,1 (líneas 57 y 61) y en `Random64000.txt` la de 16 000 aristas (línea 79); los archivos de la rama `version-2021` lo confirman. Las figuras nuevas usan las redes que el código pretendía y las nombran por su parámetro.

## Diferencias de método con 2021

| Aspecto | 2021 (SNAP) | Ahora (`lamfria`) |
|---|---|---|
| Red sobre la que se mide D(q) | la red entera tras cada paso, con nodos aislados y fragmentos como centros (`SBAlgorithm.py`, líneas 83 y 90) | la componente gigante |
| Radios | 1 al diámetro de la red inicial, fijo en todos los pasos y estimado con 100 búsquedas (`robustness.py`, línea 46; `SBAlgorithm.py`, línea 64) | 1 al diámetro exacto de la componente gigante en cada paso |
| Centros de SandBox | sorteados con reemplazo (`GetRndNId`) | sin reemplazo |
| Ataque por grado | quita uno a uno el nodo de mayor grado, recalculado tras cada remoción (`utils.py`, líneas 134 a 136) | ordena por grado una vez por paso y quita el 5 % de una vez |
| Cercanía | `GetClosenessCentr` de SNAP, recalculada en cada paso | `closeness` de igraph, recalculada en cada paso |
| Componente gigante de mundo pequeño | 961 514 aristas con p = 0,1, porque el generador descarta repetidas | 1 000 000 aristas con cualquier p |
| Paso sin ajuste posible | D(q) tiende a 0 cuando la red se fragmenta | si la componente gigante tiene diámetro menor que 2 no hay ajuste: el CSV anota `nan` y la curva se corta |

## Comparación con las figuras publicadas

En la red inicial el método coincide: R al 0 % da 1,89 contra 1,88 en m = 100; 2,03 contra 2,02 en m = 200; 1,03 contra 1,03 en m = 500; 3,10 contra 3,10 en la aleatoria de 16 000 aristas; 2,55 contra 2,65 en la de 4000, y ΔD(q) da 0,99 contra 1,00, 1,07 contra 1,08 y 0,53 contra 0,53 en las tres libres de escala densas. La excepción es m = 20 (2,40 contra 3,02), la red de mayor diámetro de las libres de escala (4), donde el diámetro estimado con 100 búsquedas y el exacto dan conjuntos de radios distintos.

Lo que se mantiene en las seis figuras: en el ataque aleatorio R casi no cambia hasta el 50 % en las redes densas; en las libres de escala los ataques por grado y por cercanía hacen subir R y bajar ΔD(q) desde cerca de 1 hasta menos de 0,3 (figuras 2 y 4); la aleatoria de 4000 aristas se fragmenta bajo el ataque por grado cerca del 45 % en las dos versiones; las dos redes de recableado alto dan curvas casi iguales (figura 3).

Lo que cambia:

- La escala de ΔD(q) en las aleatorias. En 2021 sube hasta 2 en la de 4000 aristas (figura 1) porque los nodos aislados entran como centros con masa 1; sobre la componente gigante no pasa de 0,45.
- El final de las curvas. Donde en 2021 R cae a 0, ahora la curva se corta cuando la componente gigante deja de admitir el ajuste (figuras 1, 5 y 6, ataques por grado y por cercanía).
- El salto de R en mundo pequeño con p = 0 (figura 6). Quitar cualquier nodo del anillo sube el diámetro de 2 a 3, y con radios 1 a 3 el ajuste da R cercano a 0,67; en 2021 los radios seguían en 1 y 2 y R quedaba entre 0,96 y 1.
- Los escalones de R en las libres de escala densas (figura 4, m = 200 al 60 % y m = 500 al 80 %), que coinciden con cambios del diámetro de la componente gigante: con dos o tres radios el ajuste es de dos o tres puntos.
- Las redes. La figura 3 de 2021 muestra dos veces la red de p = 0,1; las figuras 2, 4, 1 y 5 de 2021 tienen redes distintas de las de su leyenda (sección anterior). Las nuevas son otras realizaciones, con semilla fija.
