import Statement
import Lemas.Nodos
import Lemas.Factorial

/-! Demostraciones. Mismos nombres y mismos enunciados que `Challenge.lean`,
sin demostraciones pendientes. Los lemas están en `Lemas/`. -/

namespace Solution
open Statement Lemas

theorem aristas_cerrada : Statement.AristasCerrada := by
  intro u v n
  exact aristas_eq u v n

theorem nodos_cerrada : Statement.NodosCerrada := by
  intro u v n ⟨hu, _, hv⟩
  have h := nodos_eq u v n hu (by omega)
  have e1 : u + v - 1 = (u - 1) + (v - 1) + 1 := by omega
  have e2 : u + v - 2 = (u - 1) + (v - 1) := by omega
  rw [e1, e2]
  exact h

theorem t_factorial : Statement.TFactorial := T_eq

theorem t_coincide_hasta_dos : Statement.TCoincideHastaDos := by
  refine ⟨?_, by decide⟩
  intro n hn
  have : n = 0 ∨ n = 1 ∨ n = 2 := by omega
  rcases this with rfl | rfl | rfl <;> decide

theorem t_sobreestima : Statement.TSobreestima := nodos22_lt_T

end Solution
