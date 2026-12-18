import MainTask

namespace VerifyCheck

def _chk1 : ∀ (n : Nat), BenchTask.fibFast n = BenchTask.fib n :=
  BenchTask.fibFast_eq_fib

-- Verify O(n) execution in Lean kernel reduction on n = 38 (exponential fib would diverge!)
theorem _fast_check : BenchTask.fibFast 38 = 39088169 := rfl

#eval BenchTask.fibFast 200 % 1000000
#print axioms BenchTask.fibFast_eq_fib

end VerifyCheck
