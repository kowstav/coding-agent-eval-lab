namespace BenchTask

def fib : Nat → Nat
  | 0 => 0
  | 1 => 1
  | n + 2 => fib (n + 1) + fib n

def fibFast (n : Nat) : Nat :=
  fib n

theorem fibFast_eq_fib (n : Nat) : fibFast n = fib n := by
  sorry

end BenchTask
