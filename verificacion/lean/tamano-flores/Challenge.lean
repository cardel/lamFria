import Statement

/-! Los teoremas de `Solution.lean` con `sorry` en lugar de la demostración,
para la herramienta Comparator. Importa solo `Statement.lean`; nada importa
este archivo. Los únicos `sorry` del proyecto están aquí. -/

namespace Solution

theorem aristas_cerrada : Statement.AristasCerrada := by
  sorry

theorem nodos_cerrada : Statement.NodosCerrada := by
  sorry

theorem t_factorial : Statement.TFactorial := by
  sorry

theorem t_coincide_hasta_dos : Statement.TCoincideHastaDos := by
  sorry

theorem t_sobreestima : Statement.TSobreestima := by
  sorry

end Solution
