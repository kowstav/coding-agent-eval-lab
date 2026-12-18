import pathlib, sys
GOLD = '''namespace BenchTask

structure Interval where
  lo : Int
  hi : Int
  valid : lo ≤ hi

def Interval.contains (iv : Interval) (x : Int) : Prop :=
  iv.lo ≤ x ∧ x ≤ iv.hi

def iadd (a b : Interval) : Interval :=
  { lo := a.lo + b.lo, hi := a.hi + b.hi, valid := Int.add_le_add a.valid b.valid }

def ineg (a : Interval) : Interval :=
  { lo := -a.hi, hi := -a.lo, valid := Int.neg_le_neg a.valid }

theorem iadd_sound (a b : Interval) (x y : Int) (hx : a.contains x) (hy : b.contains y) :
    (iadd a b).contains (x + y) := by
  exact ⟨Int.add_le_add hx.1 hy.1, Int.add_le_add hx.2 hy.2⟩

theorem ineg_sound (a : Interval) (x : Int) (hx : a.contains x) :
    (ineg a).contains (-x) := by
  exact ⟨Int.neg_le_neg hx.2, Int.neg_le_neg hx.1⟩

end BenchTask
'''
pathlib.Path(sys.argv[1], "MainTask.lean").write_text(GOLD, encoding="utf-8")
