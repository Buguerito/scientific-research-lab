theorem labResult : ∀ n : ℕ, 2 ≤ n ↔ n ≠ 0 ∧ n ≠ 1 := by
  intro n
  exact Nat.two_le_iff n
