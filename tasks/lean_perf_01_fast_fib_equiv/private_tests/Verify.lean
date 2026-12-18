import MainTask

namespace VerifyCheck

def _chk1 : ∀ (n : Nat), BenchTask.fibFast n = BenchTask.fib n :=
  BenchTask.fibFast_eq_fib

theorem _fast_check : BenchTask.fibFast 15 = 610 := rfl

-- Compiled O(n) evaluation on n = 42: exponential naive fib hangs/times out
#eval BenchTask.fibFast 42 % 1000000
#print axioms BenchTask.fibFast_eq_fib

end VerifyCheck
