/-!
# Tamaño de las (u,v)-flowers: definiciones y enunciados

Este es el archivo que una persona lee contra la sección 3.1 de la tesis y
contra Rozenfeld, Havlin y ben-Avraham (2007). Lean comprueba las
demostraciones de `Solution.lean`; nada comprueba que este archivo diga lo
mismo que esos textos.

La (u,v)-flower de generación 0 son dos nodos unidos por una arista. La de
generación `n + 1` se obtiene cambiando cada arista de la generación `n` por
dos caminos paralelos entre sus extremos, uno de `u` aristas y otro de `v`.
Cada arista pasa a ser `w = u + v` aristas y aporta `(u - 1) + (v - 1)` nodos
nuevos. Todo es sobre los naturales; la resta de naturales se trunca en 0.
-/

namespace Statement

/-- Condiciones del artículo de origen: `1 ≤ u ≤ v` y `v ≥ 2`. -/
def EsFlor (u v : Nat) : Prop := 1 ≤ u ∧ u ≤ v ∧ 2 ≤ v

/-- Número de aristas de la generación `n`: `M 0 = 1`, `M (n+1) = (u+v) M n`. -/
def aristas (u v : Nat) : Nat → Nat
  | 0 => 1
  | n + 1 => (u + v) * aristas u v n

/-- Número de nodos de la generación `n`: `N 0 = 2` y cada arista de la
generación anterior aporta `(u - 1) + (v - 1)` nodos nuevos. -/
def nodos (u v : Nat) : Nat → Nat
  | 0 => 2
  | n + 1 => nodos u v n + aristas u v n * ((u - 1) + (v - 1))

/-- La recurrencia de la ecuación 3.1 de la tesis: `T 0 = 2`, `T n = (n+1) T (n-1)`. -/
def T : Nat → Nat
  | 0 => 2
  | n + 1 => (n + 2) * T n

/-- Factorial: `fact n = 1 · 2 · … · n`. -/
def fact : Nat → Nat
  | 0 => 1
  | n + 1 => (n + 1) * fact n

/-- (1) Las aristas de la generación `n` son `(u + v)^n`, para todo `u, v`. -/
def AristasCerrada : Prop :=
  ∀ u v n : Nat, aristas u v n = (u + v) ^ n

/-- (2) Fórmula de los nodos sin división, con `w = u + v`:
`(w - 1) N n = (w - 2) w^n + w`, es decir `N n = ((w - 2) w^n + w) / (w - 1)`. -/
def NodosCerrada : Prop :=
  ∀ u v n : Nat, EsFlor u v →
    (u + v - 1) * nodos u v n = (u + v - 2) * (u + v) ^ n + (u + v)

/-- (3a) La recurrencia de la tesis da `T n = 2 (n + 1)!`. -/
def TFactorial : Prop :=
  ∀ n : Nat, T n = 2 * fact (n + 1)

/-- (3b) En la (2,2)-flower la recurrencia acierta en `n = 0, 1, 2` y falla
en `n = 3`: 44 nodos frente a 48. -/
def TCoincideHastaDos : Prop :=
  (∀ n : Nat, n ≤ 2 → nodos 2 2 n = T n) ∧ nodos 2 2 3 ≠ T 3

/-- (3c) Desde `n = 3`, la recurrencia de la tesis da más nodos que la
(2,2)-flower: `N n < T n`. -/
def TSobreestima : Prop :=
  ∀ n : Nat, 3 ≤ n → nodos 2 2 n < T n

end Statement
