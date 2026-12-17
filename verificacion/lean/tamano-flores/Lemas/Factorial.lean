import Statement
import Lemas.Nodos

/-! Lemas sobre la recurrencia `T` de la tesis y su comparación con la
(2,2)-flower. -/

namespace Lemas
open Statement

theorem T_eq (n : Nat) : T n = 2 * fact (n + 1) := by
  induction n with
  | zero => rfl
  | succ n ih =>
    simp only [T, ih, fact]
    grind

/-- En la (2,2)-flower, `3 N n = 2 · 4^n + 4`. -/
theorem nodos22 (n : Nat) : 3 * nodos 2 2 n = 2 * 4 ^ n + 4 := by
  have h := nodos_eq 2 2 n (by decide) (by decide)
  simpa using h

/-- Cada generación de la (2,2)-flower tiene a lo sumo cuatro veces los nodos
de la anterior. -/
theorem nodos22_succ_le (n : Nat) : nodos 2 2 (n + 1) ≤ 4 * nodos 2 2 n := by
  have h1 := nodos22 n
  have h2 := nodos22 (n + 1)
  rw [Nat.pow_succ] at h2
  omega

theorem nodos22_lt_T (n : Nat) (h : 3 ≤ n) : nodos 2 2 n < T n := by
  induction n with
  | zero => omega
  | succ n ih =>
    by_cases h3 : n = 2
    · subst h3; decide
    · have ih' := ih (by omega)
      have hle := nodos22_succ_le n
      show nodos 2 2 (n + 1) < (n + 2) * T n
      have : 4 * T n ≤ (n + 2) * T n := Nat.mul_le_mul_right _ (by omega)
      omega

end Lemas
