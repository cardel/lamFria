# Tamaño de las (u,v)-flowers en Lean 4

Comprobación por máquina de las fórmulas de aristas y nodos de las
(u,v)-flowers (Rozenfeld, Havlin y ben-Avraham, 2007) y de la errata de la
ecuación 3.1 de la tesis, descrita en `docs/tesis.md`. Sigue la skill
`lean-proof-check`: los enunciados están en `Statement.lean`, las
demostraciones en `Solution.lean` y `Lemas/`, y `Challenge.lean` repite los
enunciados con `sorry` para el comparador. Solo usa Lean core, sin Mathlib.

## Qué se probó

| Enunciado | Nombre en Lean | Diferencia con el texto |
|---|---|---|
| (1) `M_n = w^n` aristas, `w = u + v` | `Solution.aristas_cerrada` | vale para todo `u, v`, sin las condiciones de flower |
| (2) `N_n = ((w - 2) w^n + w) / (w - 1)` nodos | `Solution.nodos_cerrada` | se prueba `(w - 1) N_n = (w - 2) w^n + w`, sin división, bajo `1 ≤ u ≤ v`, `v ≥ 2` |
| (3a) `T(n) = (n + 1) T(n - 1)`, `T(0) = 2` da `2 (n + 1)!` | `Solution.t_factorial` | factorial definido en `Statement.lean` |
| (3b) en la (2,2)-flower `T` coincide con `N` en `n ≤ 2` y no en `n = 3` (44 frente a 48) | `Solution.t_coincide_hasta_dos` | incluye `n = 0`, donde ambos valen 2 |
| (3c) en la (2,2)-flower `N_n < T(n)` para todo `n ≥ 3` | `Solution.t_sobreestima` | solo para `u = v = 2` |

Las recurrencias de `Statement.lean` son `M_0 = 1`, `M_{n+1} = w M_n`,
`N_0 = 2` y `N_{n+1} = N_n + M_n ((u - 1) + (v - 1))`: cada arista se cambia
por dos caminos de `u` y `v` aristas, que aportan `u - 1` y `v - 1` nodos
nuevos. Antes de la prueba se comparó en Python con la (2,2), la (1,3), la
(2,3) y la (3,5) hasta `n = 7`; para la (2,2) da `N = 2, 4, 12, 44, 172, 684,
2732` y `T = 2, 4, 12, 48, 240, 1440, 10080`.

## Qué no comprueba Lean

Que `Statement.lean` diga lo mismo que la tesis y que el artículo de origen.
Eso se comprueba leyendo ese archivo, que es corto, contra la sección 3.1 de la
tesis. Tampoco comprueba que `src/lamfria/generadores.py` construya la red
descrita por la recurrencia: eso lo hacen las pruebas de `tests/`.

## Cómo correrlo

Pide `elan` (instala la versión de Lean que fija `lean-toolchain`, 4.33.1).
Desde esta carpeta:

```bash
lake build
bash scripts/auditar.sh
```

`lake build` debe terminar sin errores y con avisos de `sorry` solo en
`Challenge.lean`. `scripts/auditar.sh` busca `sorry`, `axiom`, `unsafe`,
`implemented_by` y `native_decide` fuera de `Challenge.lean` y revisa que los
cinco teoremas dependan solo de `propext`, `Classical.choice` y `Quot.sound`.
El comparador de la skill (`comparator-check.sh`, segundo núcleo nanoda) no se
ha corrido sobre este proyecto.
