import pathlib, sys
GOLD = '''namespace BenchTask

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
  | .lit n => [.push n]
  | .add a b => compile a ++ compile b ++ [.add]
  | .mul a b => compile a ++ compile b ++ [.mul]

theorem exec_append (p q : List Instr) (s : List Int) :
    exec (p ++ q) s = (exec p s).bind (exec q) := by
  induction p generalizing s with
  | nil => simp [exec]
  | cons i p ih =>
      cases i with
      | push n => simp [exec, ih]
      | add =>
          cases s with
          | nil => simp [exec]
          | cons b s' =>
              cases s' with
              | nil => simp [exec]
              | cons a s'' => simp [exec, ih]
      | mul =>
          cases s with
          | nil => simp [exec]
          | cons b s' =>
              cases s' with
              | nil => simp [exec]
              | cons a s'' => simp [exec, ih]

theorem compile_correct (e : Expr) (s : List Int) :
    exec (compile e) s = some (eval e :: s) := by
  induction e generalizing s with
  | lit n => simp [compile, eval, exec]
  | add a b iha ihb =>
      simp [compile, eval, exec_append, iha, ihb, exec]
  | mul a b iha ihb =>
      simp [compile, eval, exec_append, iha, ihb, exec]

end BenchTask
'''
pathlib.Path(sys.argv[1], "MainTask.lean").write_text(GOLD, encoding="utf-8")
