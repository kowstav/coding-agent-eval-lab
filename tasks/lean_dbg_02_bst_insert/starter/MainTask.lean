namespace BenchTask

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
  sorry

theorem mem_insert_other (k x : Nat) (t : Tree) (hne : k ≠ x) : Tree.mem k (Tree.insert x t) = Tree.mem k t := by
  sorry

end BenchTask
