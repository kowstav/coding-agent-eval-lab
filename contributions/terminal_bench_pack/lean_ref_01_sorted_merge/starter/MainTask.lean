namespace BenchTask

inductive IsSorted : List Nat → Prop where
  | nil : IsSorted []
  | singleton (x : Nat) : IsSorted [x]
  | cons {x y : Nat} {zs : List Nat} : x ≤ y → IsSorted (y :: zs) → IsSorted (x :: y :: zs)

def mergeSorted : List Nat → List Nat → List Nat
  | [], ys => ys
  | xs, [] => xs
  | x :: xs, y :: ys =>
      if x ≤ y then x :: mergeSorted xs (y :: ys)
      else y :: mergeSorted (x :: xs) ys

theorem mergeSorted_length (xs ys : List Nat) :
    (mergeSorted xs ys).length = xs.length + ys.length := by
  sorry

theorem mergeSorted_sorted (xs ys : List Nat) (hx : IsSorted xs) (hy : IsSorted ys) :
    IsSorted (mergeSorted xs ys) := by
  sorry

end BenchTask
