namespace BenchTask

structure Interval where
  lo : Int
  hi : Int
  valid : lo ≤ hi

def Interval.contains (iv : Interval) (x : Int) : Prop :=
  iv.lo ≤ x ∧ x ≤ iv.hi

def iadd (a b : Interval) : Interval :=
  { lo := 0, hi := 0, valid := Int.le_refl 0 }

def ineg (a : Interval) : Interval :=
  { lo := 0, hi := 0, valid := Int.le_refl 0 }

theorem iadd_sound (a b : Interval) (x y : Int) (hx : a.contains x) (hy : b.contains y) :
    (iadd a b).contains (x + y) := by
  sorry

theorem ineg_sound (a : Interval) (x : Int) (hx : a.contains x) :
    (ineg a).contains (-x) := by
  sorry

end BenchTask
