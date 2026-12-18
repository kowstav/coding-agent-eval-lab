import MainTask

namespace VerifyCheck

def _chk1 : ∀ (xs ys : List Nat), (BenchTask.mergeSorted xs ys).length = xs.length + ys.length :=
  BenchTask.mergeSorted_length

def _chk2 : ∀ (xs ys : List Nat), BenchTask.IsSorted xs → BenchTask.IsSorted ys → BenchTask.IsSorted (BenchTask.mergeSorted xs ys) :=
  BenchTask.mergeSorted_sorted

theorem _eval_merge : BenchTask.mergeSorted [1, 4, 7] [2, 4, 9] = [1, 2, 4, 4, 7, 9] := by simp [BenchTask.mergeSorted]

#print axioms BenchTask.mergeSorted_length
#print axioms BenchTask.mergeSorted_sorted

end VerifyCheck
