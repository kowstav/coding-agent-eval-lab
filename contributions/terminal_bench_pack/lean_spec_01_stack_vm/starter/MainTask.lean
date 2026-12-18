namespace BenchTask

inductive Expr where
  | lit : Int → Expr
  | add : Expr → Expr → Expr
  | mul : Expr → Expr → Expr
  deriving Repr, DecidableEq

inductive Instr where
  | push : Int → Instr
  | add : Instr
  | mul : Instr
  deriving Repr, DecidableEq

def eval : Expr → Int
  | .lit n => n
  | .add a b => eval a + eval b
  | .mul a b => eval a * eval b

def exec : List Instr → List Int → Option (List Int)
  | [], s => some s
  | .push n :: is, s => exec is (n :: s)
  | .add :: is, b :: a :: s => exec is ((a + b) :: s)
  | .mul :: is, b :: a :: s => exec is ((a * b) :: s)
  | _ :: _, _ => none

def compile : Expr → List Instr
  | _ => []

theorem exec_append (p q : List Instr) (s : List Int) :
    exec (p ++ q) s = (exec p s).bind (exec q) := by
  sorry

theorem compile_correct (e : Expr) (s : List Int) :
    exec (compile e) s = some (eval e :: s) := by
  sorry

end BenchTask
