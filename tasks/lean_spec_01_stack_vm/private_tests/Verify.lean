import MainTask

namespace VerifyCheck

def _chk1 : ∀ (p q : List BenchTask.Instr) (s : List Int), BenchTask.exec (p ++ q) s = (BenchTask.exec p s).bind (BenchTask.exec q) :=
  BenchTask.exec_append

def _chk2 : ∀ (e : BenchTask.Expr) (s : List Int), BenchTask.exec (BenchTask.compile e) s = some (BenchTask.eval e :: s) :=
  BenchTask.compile_correct

#print axioms BenchTask.exec_append
#print axioms BenchTask.compile_correct

end VerifyCheck
