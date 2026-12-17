# Validación

Dos comprobaciones: contra valores analíticos de la dimensión de cajas, que no dependen de la tesis, y contra las tablas 4.1 a 4.5 de la tesis. Las pruebas de regresión están en [`tests/test_validacion_analitica.py`](../tests/test_validacion_analitica.py); las tablas completas salen de [`scripts/validacion_analitica.py`](../scripts/validacion_analitica.py) y [`scripts/reproduccion_tesis.py`](../scripts/reproduccion_tesis.py). Cifras medidas el 17 de diciembre de 2026 con igraph 1.0.0, numpy 2.5.5 y Python 3.14.10.

## Valores analíticos

- (u,v)-flower con 1 < u ≤ v: d_B = ln(u + v) / ln u (Rozenfeld, Havlin y ben-Avraham, 2007). (2,2): 2; (3,3): 1,631; (2,3): 2,322; (2,4): 2,585.
- (1,v)-flower: red de mundo pequeño, sin dimensión de cajas finita.
- Camino: 1. Malla cuadrada: 2.

Para BCFS y BCC, D(0) es d_B: Z_r(0) es el número de cajas y τ(0) = -D(0). En SandBox, D(0) es la dimensión de masa. Las tres se ajustan sobre un conjunto de radios dentro del régimen de escala, lejos del radio 1 y del diámetro.

### Dos abscisas

El documento ajusta contra ln(r / d), con r el radio de la caja. En la notación de Song et al. (2007), una caja de radio r corresponde a un tamaño de caja l_B = 2r + 1, y d_B se define con l_B; en radios pequeños la pendiente contra ln r subestima d_B en un factor cercano a 2r / (2r + 1). `escala="caja"` (opción `--escala caja`) ajusta contra ln((2r + 1) / (2d + 1)). No cambia los cubrimientos ni las masas, solo la abscisa. Por defecto se usa la del documento.

### Resultados

D(0) medido, media ± desviación estándar con las semillas 1, 2 y 3. BCFS y BCC con 20 secuencias de centros; SandBox con 40 % de centros y 5 repeticiones. CBB con tamaños l_B = 2r + 1 y una semilla. Las cuatro últimas filas son solo SandBox, con 2 % de centros y 2 repeticiones, sobre redes de 37 000 a 59 000 nodos.

| Red | N | radios | d_B teórica | BCFS, ln r | BCC, ln r | SB, ln r | BCFS, ln(2r+1) | BCC, ln(2r+1) | SB, ln(2r+1) | CBB |
|---|---|---|---|---|---|---|---|---|---|---|
| camino | 3000 | 10, 20, 40, 80, 160 | 1 | 0,967 ± 0,001 | 0,994 ± 0,000 | 0,971 ± 0,000 | 0,983 ± 0,001 | 1,010 ± 0,000 | 0,987 ± 0,000 | 0,990 |
| toro 100 × 100 | 10 000 | 2, 4, 8, 16 | 2 | 1,709 ± 0,001 | 1,737 ± 0,005 | 1,799 ± 0,000 | 1,882 ± 0,001 | 1,913 ± 0,006 | 1,981 ± 0,000 | 1,878 |
| malla 100 × 100 | 10 000 | 2, 4, 8, 16 | 2 | 1,641 ± 0,003 | 1,676 ± 0,007 | 1,734 ± 0,000 | 1,807 ± 0,003 | 1,846 ± 0,008 | 1,909 ± 0,001 | 1,776 |
| (2,2), n = 6 | 2732 | 4, 8, 16 | 2 | 1,899 ± 0,006 | 1,998 ± 0,007 | 1,707 ± 0,003 | 2,026 ± 0,006 | 2,132 ± 0,007 | 1,820 ± 0,004 | 1,705 |
| (2,2), n = 7 | 10 924 | 4, 8, 16, 32 | 2 | 1,918 ± 0,002 | 1,964 ± 0,028 | 1,782 ± 0,001 | 2,015 ± 0,002 | 2,064 ± 0,030 | 1,872 ± 0,001 | 1,817 |
| (3,3), n = 5 | 6222 | 4, 13, 40 | 1,631 | 1,520 ± 0,004 | 1,549 ± 0,015 | 1,526 ± 0,001 | 1,594 ± 0,005 | 1,623 ± 0,015 | 1,599 ± 0,001 | 1,434 |
| (2,3), n = 6 | 11 720 | 4, 8, 16, 32 | 2,322 | 2,008 ± 0,019 | 2,097 ± 0,051 | 2,028 ± 0,001 | 2,111 ± 0,020 | 2,205 ± 0,054 | 2,131 ± 0,001 | 2,204 |
| (2,4), n = 5 | 6222 | 4, 8, 16 | 2,585 | 1,960 ± 0,017 | 2,016 ± 0,041 | 2,166 ± 0,002 | 2,092 ± 0,018 | 2,152 ± 0,044 | 2,311 ± 0,002 | 2,085 |
| (2,2), n = 8 | 43 692 | 4, 8, 16, 32, 64 | 2 | | | 1,838 | | | 1,911 | |
| (3,3), n = 6 | 37 326 | 4, 13, 40, 121 | 1,631 | | | 1,552 | | | 1,604 | |
| (2,3), n = 7 | 58 595 | 4, 8, 16, 32, 64 | 2,322 | | | 2,102 | | | 2,186 | |
| (2,4), n = 6 | 37 326 | 4, 8, 16, 32 | 2,585 | | | 2,263 | | | 2,378 | |

Lo que muestran:

- **Camino**: los tres métodos quedan a menos de 0,035 de 1 con cualquiera de las dos abscisas.
- **(2,2) y (3,3)**: con ln(2r + 1), BCFS y BCC quedan a menos de 0,14 del valor teórico y SandBox a menos de 0,19; en la (3,3) los tres quedan a menos de 0,04. Con ln r, BCFS y BCC quedan a menos de 0,12 y SandBox subestima entre 0,10 y 0,29.
- **Toro y malla**: el toro, sin bordes, da 1,88 a 1,98 con ln(2r + 1). La malla con bordes queda más abajo, de 1,81 a 1,91, porque las cajas del borde están incompletas.
- **(2,3) y (2,4)**: con u < v los métodos subestiman más, de 0,12 a 0,63, y la diferencia baja al crecer la red: SandBox con ln(2r + 1) pasa de 2,131 a 2,186 en la (2,3) y de 2,311 a 2,378 en la (2,4) al subir una generación; en la (2,2), de 1,820 a 1,872 y a 1,911 entre n = 6 y n = 8. Se atribuye al tamaño finito: con unos 10 000 nodos el régimen de escala abarca pocos radios.
- **CBB**, con una sola semilla, da 0,990 en el camino y queda entre 0,12 y 0,50 por debajo del valor teórico en las mallas y las flores. Se incluye como referencia, sin tolerancia en las pruebas.

### (1,v)-flowers

| Red | n = 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|
| nodos de la (1,2) | 15 | 42 | 123 | 366 | 1095 |
| diámetro de la (1,2) | 3 | 4 | 5 | 6 | 7 |
| nodos de la (1,3) y de la (2,2) | 44 | 172 | 684 | 2732 | 10 924 |
| diámetro de la (1,3) | 6 | 8 | 10 | 12 | 14 |
| diámetro de la (2,2) | 8 | 16 | 32 | 64 | 128 |

El diámetro de una (1,v)-flower crece en una cantidad fija por generación mientras los nodos se multiplican por 1 + v: crece como ln N, que es la marca de una red de mundo pequeño, y no hay potencia N ~ d^{d_B}. En la (2,2) se duplica. La estimación de BCFS sobre todos los radios en la (1,3) sube sin estabilizarse: 2,21, 2,75 y 3,29 para n = 4, 5 y 6.

### Tolerancias de las pruebas

| Abscisa | BCFS y BCC | SandBox | Redes |
|---|---|---|---|
| ln((2r + 1) / (2d + 1)) | 0,15 | 0,20 | toro 64 × 64, (2,2) n = 6 y n = 7 |
| ln((2r + 1) / (2d + 1)) | 0,10 | 0,10 | (3,3) n = 5 |
| ln(r / d) | 0,35 | 0,35 | toro 64 × 64 y (2,2) n = 6; en el toro, además, menor que con ln(2r + 1) |
| ln(r / d) | 0,10 | | (2,2) n = 7 (lenta) |
| las dos | 0,05 | 0,05 | camino de 3000 nodos |

Las tolerancias se fijaron después de medir con tres semillas y no se ajustan para que una prueba pase. Las pruebas lentas comprueban además que el error de SandBox baja al crecer la generación en la (2,2) y la (2,4), y que BCC ordena las dimensiones como la teoría: (2,3) > (2,2) > (3,3).

## Reproducción de la tesis

Las cinco redes de la sección 4.4 se tomaron de los archivos de 2018 (`datos/redes/tesis2018/` y `datos/redes/EColi.net`) y se midieron sobre su componente gigante, como hacía el código de BCFS y BCC. Parámetros: q de -10 a 10, como `pruebasFractalidad.py`; radios de 1 al diámetro, como la sección 4.2; BCFS y BCC con 2N secuencias de centros y SandBox con 40 % de centros y 250 repeticiones, como el anexo B; semilla 1. Es el protocolo completo del anexo B, sin recortes: las cinco redes tardan 634 s en total en este equipo. La tabla 4.6 de la tesis da, para las mismas redes, entre 10 715 y 494 803 s por red solo para BCFS o BCC.

Las filas de las tablas se leen como D(0), D(1), D(2) y la dimensión máxima, mínima y su diferencia. El documento no dice que la segunda fila, "dimensión fractal generalizada", sea D(1); las coincidencias de las tablas 4.2 y 4.5 lo indican. Tampoco dice sobre qué rango de q toma los extremos, y las tablas no usan siempre el mismo: en BCFS, las tablas 4.1 y 4.2 coinciden con los extremos en q ≥ 0 (en la 4.2, las seis cifras a 0,01), que es lo que pide la sección 4.4.1 al decir que para BCFS los q negativos no tienen significado, mientras la 4.5 coincide con q de -10 a 10. En BCC y SandBox los extremos de la tesis coinciden mejor con q de -10 a 10. Por eso se dan los dos.

**Tabla 4.1, libre de escala 4000** (4000 nodos en la componente gigante, diámetro 24, 8000 secuencias, 187 s en total):

| Fila | BCFS tesis | BCFS | BCC tesis | BCC | SB tesis | SB | artículo de Wang |
|---|---|---|---|---|---|---|---|
| D(0) | 2,97 | 2,98 | 3,34 | 3,08 | 2,95 | 2,66 | 3,19 |
| D(1) | 2,82 | 2,72 | 2,95 | 2,34 | 2,75 | 2,45 | 3,15 |
| D(2) | 2,44 | 2,33 | 2,28 | 1,80 | 2,51 | 2,21 | 2,81 |
| máxima | 2,97 | 2,98 | 3,34 | 3,86 | 3,14 | 3,12 | 3,26 |
| mínima | 1,29 | 0,82 | 1,55 | 1,18 | 1,46 | 1,35 | 1,75 |
| variación | 1,68 | 2,16 | 1,79 | 2,67 | 1,68 | 1,77 | 1,51 |
| máxima, q ≥ 0 | | 2,98 | | 3,08 | | 2,66 | |
| mínima, q ≥ 0 | | 1,24 | | 1,18 | | 1,35 | |
| variación, q ≥ 0 | | 1,74 | | 1,90 | | 1,31 | |

**Tabla 4.2, mundo pequeño 5000, p = 0,1** (5000 nodos en la componente gigante, diámetro 9, 10000 secuencias, 74 s en total):

| Fila | BCFS tesis | BCFS | BCC tesis | BCC | SB tesis | SB | artículo de Wang |
|---|---|---|---|---|---|---|---|
| D(0) | 3,31 | 3,32 | 3,46 | 3,47 | 3,32 | 3,20 | 2,79 |
| D(1) | 3,41 | 3,41 | 3,50 | 3,45 | 3,31 | 3,19 | 2,80 |
| D(2) | 3,36 | 3,36 | 3,47 | 3,39 | 3,31 | 3,18 | 2,81 |
| máxima | 3,41 | 3,41 | 3,84 | 4,12 | 3,35 | 3,26 | 2,81 |
| mínima | 3,18 | 1,76 | 3,29 | 3,22 | 3,25 | 3,11 | 2,75 |
| variación | 0,23 | 1,65 | 0,55 | 0,90 | 0,10 | 0,14 | 0,06 |
| máxima, q ≥ 0 | | 3,41 | | 3,47 | | 3,20 | |
| mínima, q ≥ 0 | | 3,18 | | 3,22 | | 3,11 | |
| variación, q ≥ 0 | | 0,23 | | 0,25 | | 0,08 | |

**Tabla 4.3, aleatoria 5620** (5324 nodos en la componente gigante, diámetro 16, 10648 secuencias, 252 s en total):

| Fila | BCFS tesis | BCFS | BCC tesis | BCC | SB tesis | SB | artículo de Wang |
|---|---|---|---|---|---|---|---|
| D(0) | 3,08 | 3,24 | 3,42 | 3,47 | 3,36 | 3,10 | 3,54 |
| D(1) | 3,46 | 3,31 | 3,53 | 3,30 | 3,28 | 3,01 | 3,56 |
| D(2) | 3,33 | 3,15 | 3,41 | 3,14 | 3,22 | 2,94 | 3,52 |
| máxima | 3,45 | 3,31 | 3,53 | 3,97 | 3,46 | 3,55 | 3,54 |
| mínima | 3,08 | 1,06 | 3,01 | 2,76 | 2,94 | 2,66 | 3,61 |
| variación | 0,37 | 2,25 | 0,52 | 1,21 | 0,52 | 0,89 | 0,33 |
| máxima, q ≥ 0 | | 3,31 | | 3,47 | | 3,10 | |
| mínima, q ≥ 0 | | 2,72 | | 2,76 | | 2,66 | |
| variación, q ≥ 0 | | 0,59 | | 0,71 | | 0,45 | |

**Tabla 4.4, E. coli** (2538 nodos en la componente gigante, diámetro 11, 5076 secuencias, 46 s en total):

| Fila | BCFS tesis | BCFS | BCC tesis | BCC | SB tesis | SB | artículo de Wang |
|---|---|---|---|---|---|---|---|
| D(0) | 3,43 | 3,51 | 3,35 | 3,59 | 3,51 | 2,95 | 3,56 |
| D(1) | 3,41 | 3,04 | 3,03 | 2,59 | 3,12 | 2,53 | 3,45 |
| D(2) | 2,73 | 2,38 | 2,25 | 1,82 | 2,67 | 2,14 | 2,90 |
| máxima | 3,41 | 3,51 | 4,32 | 4,36 | 3,60 | 3,66 | 4,15 |
| mínima | 1,47 | 1,27 | 1,43 | 1,08 | 1,50 | 1,27 | 2,10 |
| variación | 1,94 | 2,24 | 2,91 | 3,28 | 2,10 | 2,39 | 2,05 |
| máxima, q ≥ 0 | | 3,51 | | 3,59 | | 2,95 | |
| mínima, q ≥ 0 | | 1,27 | | 1,08 | | 1,27 | |
| variación, q ≥ 0 | | 2,24 | | 2,51 | | 1,69 | |

**Tabla 4.5, (2,2)-flower** (2732 nodos en la componente gigante, diámetro 64, 5464 secuencias, 75 s en total):

| Fila | BCFS tesis | BCFS | BCC tesis | BCC | SB tesis | SB | artículo de Wang |
|---|---|---|---|---|---|---|---|
| D(0) | 1,64 | 1,64 | 1,53 | 1,55 | 1,52 | 1,52 |  |
| D(1) | 1,56 | 1,57 | 1,48 | 1,50 | 1,48 | 1,49 |  |
| D(2) | 1,48 | 1,48 | 1,37 | 1,40 | 1,44 | 1,44 |  |
| máxima | 1,92 | 1,89 | 1,83 | 1,83 | 1,64 | 1,64 |  |
| mínima | 1,13 | 1,14 | 1,83 | 1,10 | 1,13 | 1,14 |  |
| variación | 0,79 | 0,76 | 0,74 | 0,73 | 0,51 | 0,51 |  |
| máxima, q ≥ 0 | | 1,64 | | 1,55 | | 1,52 | |
| mínima, q ≥ 0 | | 1,14 | | 1,10 | | 1,14 | |
| variación, q ≥ 0 | | 0,50 | | 0,45 | | 0,39 | |

Lo que se reproduce y lo que no:

- **(2,2)-flower, tabla 4.5**: las 18 cifras de la tesis quedan a 0,03 o menos, salvo la mínima de BCC. La tesis da 1,83, igual a la máxima, con una variación de 0,74; aquí la mínima es 1,10 y la variación 0,73. La mínima de la tesis es una errata: con 1,83 la variación sería 0. La prueba `test_tabla_4_5_con_todos_los_radios` fija las cifras de BCFS y SandBox con 20 secuencias.
- **Mundo pequeño, tabla 4.2**: BCFS coincide en las seis filas con los extremos en q ≥ 0, y BCC queda a 0,08 o menos en D(0), D(1), D(2) y la mínima. SandBox queda de 0,09 a 0,14 por debajo en las cinco primeras filas con radios hasta el diámetro, y a 0,01 o menos con radios hasta 8 (ver más abajo).
- **Libre de escala, tabla 4.1**: BCFS coincide en D(0) y en la máxima y queda a 0,11 en D(1) y D(2). BCC y SandBox quedan más lejos, hasta 0,6 en D(1) de BCC.
- **Aleatoria, tabla 4.3, y E. coli, tabla 4.4**: en D(0), D(1) y D(2), BCFS y BCC quedan entre 0,05 y 0,44 de la tesis según la fila, y SandBox de 0,26 a 0,59 por debajo. Las dos redes tienen nodos fuera de la componente gigante (296 y 402), y la SandBox de 2018 trabajaba sobre la red completa. Se probó si la diferencia venía de ahí, emulando el cálculo de 2018, en que los pares sin camino valían -1 y contaban dentro de todo radio: da D(0) de 0,89 en E. coli, más lejos todavía de la tesis (3,51).

**Semillas y radio máximo de SandBox.** `scripts/barrido_semillas.py` repite las tablas con una lista fija de semillas: 1 a 30 para SandBox y 1 a 10 para BCFS y BCC, con los parámetros del anexo B. La semilla no explica ninguna de las diferencias. En SandBox la desviación estándar entre semillas es de 0,007 o menos en D(0), D(1), D(2), la máxima y la mínima de las cinco tablas, y en BCFS y BCC, medidos en la 4.3 y la 4.4, de 0,03 o menos, salvo D(2) y la mínima de BCC en E. coli (0,09). Las cifras de SandBox de la tesis quedan fuera del rango de las 30 semillas en las tablas 4.1 a 4.4, y las de BCFS y BCC fuera del rango de las 10 semillas en la 4.3 y la 4.4. Lo que sí las recupera es el radio máximo del ajuste. Con radios de 1 a R, sin otro cambio, SandBox da:

| Tabla | diámetro | R | D(0) | D(1) | D(2) | máxima | mínima |
|---|---|---|---|---|---|---|---|
| 4.1 libre de escala | 24 | 19 | 2,95 (2,95) | 2,76 (2,75) | 2,52 (2,51) | 3,15 (3,14) | 1,55 (1,46) |
| 4.2 mundo pequeño | 9 | 8 | 3,32 (3,32) | 3,32 (3,31) | 3,31 (3,31) | 3,35 (3,35) | 3,26 (3,25) |
| 4.3 aleatoria | 16 | 13 | 3,36 (3,36) | 3,29 (3,28) | 3,23 (3,22) | 3,48 (3,46) | 2,95 (2,94) |
| 4.4 E. coli | 11 | 8 | 3,51 (3,51) | 3,13 (3,12) | 2,67 (2,67) | 3,62 (3,60) | 1,60 (1,50) |
| 4.5 (2,2)-flower | 64 | 64 | 1,52 (1,52) | 1,49 (1,48) | 1,44 (1,44) | 1,64 (1,64) | 1,14 (1,13) |

Entre paréntesis, la cifra de la tesis; semilla 1. Las 20 cifras de D(0), D(1), D(2) y la máxima quedan a 0,02 o menos, y la mínima a 0,01 salvo en la 4.1 y la 4.4 (0,09 y 0,10). El código de 2018 no ajustaba hasta el diámetro: tomaba `snap.GetBfsFullDiam(graph, 100, False)`, la mayor distancia encontrada desde 100 nodos al azar. Emulado con las 30 semillas, ese cálculo da 8 o 9 en la 4.2 y 64 en la 4.5, que contienen la R de la tabla; en la 4.1, la 4.3 y la 4.4 da de 20 a 24, de 14 a 16 y de 9 a 11, una unidad o más por encima de R. Para que 100 nodos den R en esas tres redes, ninguno puede tener excentricidad mayor que R, y la fracción de nodos que la cumple (0,91, 0,89 y 0,87) hace esa probabilidad, con reposición, menor que 5·10⁻⁵. Las cifras de SandBox de la tesis corresponden entonces a un ajuste con radios de 1 a R, con R por debajo del diámetro; de dónde salió esa R en las tablas 4.1, 4.3 y 4.4 no lo muestra el código que se conserva.

Ninguna de estas tablas valida los métodos contra un valor conocido: lo hace la sección anterior. Lo que muestra la tabla 4.5 es que la dimensión de 1,52 a 1,64 que la tesis da para la (2,2)-flower, cuyo valor analítico es 2, sale del rango del ajuste. Con radios de 1 al diámetro entran los radios grandes, donde una caja cubre casi toda la red y la curva ln Z se aplana; con radios de 4 a 16, la misma red da 1,90 a 2,13 con BCFS y BCC.

### Emulación de la tesis con `--emular-2018` y `--radio-max`

`scripts/reproduccion_tesis.py --radio-max N` ajusta SandBox con radios de 1 a N (sin pasar del diámetro), y `--emular-2018` usa el R de cada tabla de la sección anterior: 19, 8, 13, 8 y 64 para las tablas 4.1 a 4.5. BCFS y BCC siguen con radios de 1 al diámetro. Es una emulación. Esos R se escogieron porque reproducen la cifra de la tesis, así que la coincidencia no valida nada por sí sola; el valor por defecto sigue siendo radios de 1 al diámetro, como manda la sección 4.2 de la tesis.

Corrida con `--emular-2018` (semilla 1, parámetros del anexo B, 641 s en total; salida en `salidas/reproduccion_emular_2018.json`). SandBox, tesis frente a medido:

| Tabla (R) | D(0) | D(1) | D(2) | máxima | mínima | variación |
|---|---|---|---|---|---|---|
| 4.1 (19) | 2,95 / 2,95 | 2,75 / 2,76 | 2,51 / 2,52 | 3,14 / 3,15 | 1,46 / 1,55 | 1,68 / 1,59 |
| 4.2 (8) | 3,32 / 3,32 | 3,31 / 3,32 | 3,31 / 3,31 | 3,35 / 3,35 | 3,25 / 3,26 | 0,10 / 0,09 |
| 4.3 (13) | 3,36 / 3,36 | 3,28 / 3,29 | 3,22 / 3,23 | 3,46 / 3,48 | 2,94 / 2,95 | 0,52 / 0,53 |
| 4.4 (8) | 3,51 / 3,51 | 3,12 / 3,13 | 2,67 / 2,67 | 3,60 / 3,62 | 1,50 / 1,60 | 2,10 / 2,02 |
| 4.5 (64) | 1,52 / 1,52 | 1,48 / 1,49 | 1,44 / 1,44 | 1,64 / 1,64 | 1,13 / 1,14 | 0,51 / 0,51 |

Cada celda es tesis / medido. Coincide con la tabla de R anterior: a 0,02 o menos salvo la mínima de las tablas 4.1 y 4.4 (0,09 y 0,10) y la variación que arrastra.
