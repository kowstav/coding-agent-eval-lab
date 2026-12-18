import pathlib, sys
GOLD = '''namespace BenchTask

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
  match xs, ys with
  | [], ys => simp [mergeSorted]
  | _ :: _, [] => simp [mergeSorted]
  | x :: xs, y :: ys =>
      simp only [mergeSorted]
      split
      · simp [mergeSorted_length xs (y :: ys)]
        omega
      · simp [mergeSorted_length (x :: xs) ys]
        omega

private theorem isSorted_tail {x : Nat} {xs : List Nat} (h : IsSorted (x :: xs)) : IsSorted xs := by
  cases h with
  | singleton => exact IsSorted.nil
  | cons _ ht => exact ht

private def headLe (a : Nat) : List Nat → Prop
  | [] => True
  | x :: _ => a ≤ x

private theorem headLe_of_isSorted {x : Nat} {xs : List Nat} (h : IsSorted (x :: xs)) : headLe x xs := by
  cases h with
  | singleton => trivial
  | cons hle _ => exact hle

private theorem mergeSorted_head_ge (a : Nat) :
    ∀ (xs ys : List Nat), headLe a xs → headLe a ys → IsSorted (mergeSorted xs ys) →
      IsSorted (a :: mergeSorted xs ys) := by
  intro xs ys hax hay hm
  match xs, ys with
  | [], [] =>
      simp [mergeSorted]
      exact IsSorted.singleton a
  | [], y :: ys =>
      simp [mergeSorted] at hm ⊢
      exact IsSorted.cons hay hm
  | x :: xs, [] =>
      simp [mergeSorted] at hm ⊢
      exact IsSorted.cons hax hm
  | x :: xs, y :: ys =>
      simp only [mergeSorted] at hm ⊢
      by_cases hxy : x ≤ y
      · simp only [hxy, ↓reduceIte] at hm ⊢
        exact IsSorted.cons hax hm
      · simp only [hxy, ↓reduceIte] at hm ⊢
        exact IsSorted.cons hay hm

theorem mergeSorted_sorted (xs ys : List Nat) (hx : IsSorted xs) (hy : IsSorted ys) :
    IsSorted (mergeSorted xs ys) := by
  match xs, ys with
  | [], ys => simpa [mergeSorted] using hy
  | x :: xs, [] => simpa [mergeSorted] using hx
  | x :: xs, y :: ys =>
      simp only [mergeSorted]
      by_cases hxy : x ≤ y
      · simp only [hxy, ↓reduceIte]
        have hm := mergeSorted_sorted xs (y :: ys) (isSorted_tail hx) hy
        exact mergeSorted_head_ge x xs (y :: ys) (headLe_of_isSorted hx) hxy hm
      · simp only [hxy, ↓reduceIte]
        have hlt : y ≤ x := Nat.le_of_not_le hxy
        have hm := mergeSorted_sorted (x :: xs) ys hx (isSorted_tail hy)
        exact mergeSorted_head_ge y (x :: xs) ys hlt (headLe_of_isSorted hy) hm

end BenchTask
'''
pathlib.Path(sys.argv[1], "MainTask.lean").write_text(GOLD, encoding="utf-8")
