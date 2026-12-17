# Versiones anteriores

Código de referencia; no se instala ni se prueba. La versión vigente está en `src/lamfria/`.

- `2018/`: el código de la tesis (Python 2.7 y SNAP 4.0). Se copiaron los módulos de `lamfria/` (BCAlgorithm, CBBAlgorithm, FSBCAlgorithm, SBAlgorithm, Genetic, SimulatedAnnealing, FractalNetworkGenerators, robustness, utils), los guiones de pruebas, `Fractalidad/` (CBB y voraz) y los generadores de `datos/`. Quedaron fuera el binario `_snap.so` y `snap.py` (seis copias de 42 MB y 6,7 MB), los `.pyc`, la documentación compilada de Sphinx, los datos y los guiones de gráficas de `Results/Graphics`.
- `2021/`: la versión 2020-21 (Python 3 con SNAP; SandBox y robustez). Las redes resultantes de `output/` salieron del árbol; siguen en la rama `version-2021`.

Correspondencia de nombres: `FSBCAlgorithm` es BCFS, `BCAlgorithm` es BCC y `CBBAlgorithm` es la quema de cajas compacta de Song et al. (2007). Ver `docs/tesis.md`.
