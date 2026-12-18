import pathlib, sys
GOLD = '''namespace BenchTask

inductive Tree where
  | empty : Tree
  | node : Tree → Nat → Tree → Tree
  deriving Repr, DecidableEq

def Tree.insert (x : Nat) : Tree → Tree
  | .empty => .node .empty x .empty
  | .node l v r =>
      if x < v then .node (Tree.insert x l) v r
      else if v < x then .node l v (Tree.insert x r)
      else .node l v r

def Tree.mem (k : Nat) : Tree → Bool
  | .empty => false
  | .node l v r =>
      if k == v then true
      else if k < v then Tree.mem k l
      else Tree.mem k r

theorem mem_insert_self (k : Nat) (t : Tree) : Tree.mem k (Tree.insert k t) = true := by
  induction t with
  | empty => simp [Tree.insert, Tree.mem]
  | node l v r ihl ihr =>
      dsimp [Tree.insert]
      by_cases h1 : k < v
      · simp [h1, Tree.mem, Nat.ne_of_lt h1, ihl]
      · by_cases h2 : v < k
        · have hne : k ≠ v := Nat.ne_of_gt h2
          simp [h1, h2, Tree.mem, hne, ihr]
        · have heq : k = v := Nat.le_antisymm (Nat.le_of_not_lt h2) (Nat.le_of_not_lt h1)
          subst heq
          simp [h1, h2, Tree.mem]

theorem mem_insert_other (k x : Nat) (t : Tree) (hne : k ≠ x) : Tree.mem k (Tree.insert x t) = Tree.mem k t := by
  induction t with
  | empty =>
      simp [Tree.insert, Tree.mem, hne]
  | node l v r ihl ihr =>
      dsimp [Tree.insert]
      by_cases hx1 : x < v
      · simp only [hx1, ↓reduceIte, Tree.mem]
        by_cases hkv : k == v
        · simp [hkv]
        · by_cases hkl : k < v
          · simp [hkv, hkl, ihl]
          · simp [hkv, hkl]
      · by_cases hx2 : v < x
        · simp only [hx1, hx2, ↓reduceIte, Tree.mem]
          by_cases hkv : k == v
          · simp [hkv]
          · by_cases hkl : k < v
            · simp [hkv, hkl]
            · simp [hkv, hkl, ihr]
        · simp [hx1, hx2]

end BenchTask
'''
pathlib.Path(sys.argv[1], "MainTask.lean").write_text(GOLD, encoding="utf-8")
