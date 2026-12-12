theorem labResult : ∀ n : Nat, ∃ k : Nat, n + n = 2 * k := by
  intro n
  exact ⟨n, (Nat.two_mul n).symm⟩
