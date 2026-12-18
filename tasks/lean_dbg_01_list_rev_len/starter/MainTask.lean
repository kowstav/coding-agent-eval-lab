namespace BenchTask

def revAppend {α : Type} : List α → List α → List α
  | [], acc => acc
  | x :: xs, acc => revAppend xs (x :: acc)

def myReverse {α : Type} (xs : List α) : List α :=
  revAppend xs []

theorem revAppend_length {α : Type} : ∀ (xs acc : List α), (revAppend xs acc).length = xs.length + acc.length := by
  intro xs acc
  induction xs with
  | nil => simp [revAppend]
  | cons x xs ih =>
      -- BUG: forgets generalizing acc
      simp [revAppend, ih]

theorem myReverse_length {α : Type} (xs : List α) : (myReverse xs).length = xs.length := by
  simp [myReverse, revAppend_length]

theorem revAppend_eq_reverse_append {α : Type} : ∀ (xs acc : List α), revAppend xs acc = xs.reverse ++ acc := by
  sorry

theorem myReverse_inv {α : Type} (xs : List α) : myReverse (myReverse xs) = xs := by
  sorry

end BenchTask
