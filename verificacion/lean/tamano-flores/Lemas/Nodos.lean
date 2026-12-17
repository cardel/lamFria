import Statement

/-! Lemas sobre las recurrencias de aristas y nodos. -/

namespace Lemas
open Statement

theorem aristas_eq (u v n : Nat) : aristas u v n = (u + v) ^ n := by
  induction n with
  | zero => rfl
  | succ n ih => simp only [aristas, ih, Nat.pow_succ, Nat.mul_comm]

/-- Con `k = (u - 1) + (v - 1)` y `u + v = k + 2`, la forma cerrada. -/
theorem nodos_eq (u v n : Nat) (hu : 1 ≤ u) (hv : 1 ≤ v) :
    ((u - 1) + (v - 1) + 1) * nodos u v n
      = ((u - 1) + (v - 1)) * (u + v) ^ n + (u + v) := by
  have hw : u + v = (u - 1) + (v - 1) + 2 := by omega
  generalize hk : (u - 1) + (v - 1) = k
  rw [hk] at hw
  induction n with
  | zero => simp only [nodos, Nat.pow_zero]; omega
  | succ n ih =>
    simp only [nodos, aristas_eq, Nat.pow_succ, hk]
    rw [hw] at ih ⊢
    grind

end Lemas
