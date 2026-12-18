import MainTask

namespace VerifyCheck

def _chk1 : ∀ (k : Nat) (t : BenchTask.Tree), BenchTask.Tree.mem k (BenchTask.Tree.insert k t) = true :=
  BenchTask.mem_insert_self

def _chk2 : ∀ (k x : Nat) (t : BenchTask.Tree), k ≠ x → BenchTask.Tree.mem k (BenchTask.Tree.insert x t) = BenchTask.Tree.mem k t :=
  BenchTask.mem_insert_other

#print axioms BenchTask.mem_insert_self
#print axioms BenchTask.mem_insert_other

end VerifyCheck
