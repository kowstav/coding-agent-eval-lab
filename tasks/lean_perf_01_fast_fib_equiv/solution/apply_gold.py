import pathlib, sys
GOLD = '''namespace BenchTask

def fib : Nat → Nat
  | 0 => 0
  | 1 => 1
  | n + 2 => fib (n + 1) + fib n

def fibAux : Nat → Nat → Nat → Nat
  | 0, a, _ => a
  | k + 1, a, b => fibAux k b (a + b)

def fibFast (n : Nat) : Nat :=
  fibAux n 0 1

theorem fibAux_spec : ∀ (k i : Nat), fibAux k (fib i) (fib (i + 1)) = fib (i + k) := by
  intro k
  induction k with
  | zero => intro i; simp [fibAux]
  | cons => exact False.elim
  | succ k ih =>
      intro i
      dsimp [fibAux]
      have h : fib i + fib (i + 1) = fib (i + 2) := by
        simp [fib]
        omega
      rw [h]
      have hstep : fibAux k (fib (i + 1)) (fib (i + 2)) = fib ((i + 1) + k) := ih (i + 1)
      rw [hstep]
      have hidx : (i + 1) + k = i + (k + 1) := by omega
      rw [hidx]

theorem fibFast_eq_fib (n : Nat) : fibFast n = fib n := by
  have h := fibAux_spec n 0
  simp [fib, fibFast] at h ⊢
  exact h

end BenchTask
'''
# remove spurious `| cons =>` line cleanly
GOLD = GOLD.replace("  | cons => exact False.elim\n", "")
pathlib.Path(sys.argv[1], "MainTask.lean").write_text(GOLD, encoding="utf-8")
