import MainTask

namespace VerifyCheck

def _chk1 : ∀ {α : Type} (xs acc : List α), (BenchTask.revAppend xs acc).length = xs.length + acc.length :=
  @BenchTask.revAppend_length

def _chk2 : ∀ {α : Type} (xs : List α), (BenchTask.myReverse xs).length = xs.length :=
  @BenchTask.myReverse_length

def _chk3 : ∀ {α : Type} (xs : List α), BenchTask.myReverse (BenchTask.myReverse xs) = xs :=
  @BenchTask.myReverse_inv

#print axioms BenchTask.revAppend_length
#print axioms BenchTask.myReverse_length
#print axioms BenchTask.myReverse_inv

end VerifyCheck
