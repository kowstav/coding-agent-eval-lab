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
  induction xs generalizing ys with
  | nil => simp [mergeSorted]
  | cons x xs ihx =>
      induction ys with
      | nil => simp [mergeSorted]
      | cons y ys ihy =>
          dsimp [mergeSorted]
          split
          · simp [ihx (y :: ys)]
            omega
          · simp [ihy]
            omega

private theorem isSorted_tail {x : Nat} {xs : List Nat} (h : IsSorted (x :: xs)) : IsSorted xs := by
  cases h with
  | singleton => exact IsSorted.nil
  | cons _ ht => exact ht

private theorem isSorted_cons_le {a b : Nat} {zs : List Nat} (hle : a ≤ b) (hs : IsSorted (b :: zs)) :
    IsSorted (a :: b :: zs) :=
  IsSorted.cons hle hs

private theorem mergeSorted_head_ge (a : Nat) :
    ∀ (xs ys : List Nat),
      (match xs with | [] => True | x :: _ => a ≤ x) →
      (match ys with | [] => True | y :: _ => a ≤ y) →
      IsSorted (mergeSorted xs ys) →
      IsSorted (a :: mergeSorted xs ys) := by
  intro xs ys hax hay hm
  cases xs with
  | nil =>
      cases ys with
      | nil => exact IsSorted.singleton a
      | cons y ys => exact IsSorted.cons hay hm
  | cons x xs =>
      cases ys with
      | nil => exact IsSorted.cons hax hm
      | cons y ys =>
          dsimp [mergeSorted] at hm ⊢
          by_cases hxy : x ≤ y
          · simp [hxy] at hm ⊢
            exact IsSorted.cons hax hm
          · simp [hxy] at hm ⊢
            exact IsSorted.cons hay hm

theorem mergeSorted_sorted (xs ys : List Nat) (hx : IsSorted xs) (hy : IsSorted ys) :
    IsSorted (mergeSorted xs ys) := by
  induction xs generalizing ys with
  | nil => simpa [mergeSorted] using hy
  | cons x xs ihx =>
      induction ys with
      | nil => simpa [mergeSorted] using hx
      | cons y ys ihy =>
          dsimp [mergeSorted]
          by_cases hxy : x ≤ y
          · simp [hxy]
            have hm := ihx (y :: ys) (isSorted_tail hx) hy
            apply mergeSorted_head_ge x xs (y :: ys)
            · cases hx with
              | singleton => trivial
              | cons hle _ => exact hle
            · exact hxy
            · exact hm
          · simp [hxy]
            have hlt : y ≤ x := Nat.le_of_not_le hxy
            have hm := ihy (isSorted_tail hy)
            apply mergeSorted_head_ge y (x :: xs) ys
            · exact hlt
            · cases hy with
              | singleton => trivial
              | cons hle _ => exact hle
            · exact hm

end BenchTask
'''
pathlib.Path(sys.argv[1], "MainTask.lean").write_text(GOLD, encoding="utf-8")
