import MainTask

namespace VerifyCheck

def _chk1 : ∀ (a b : BenchTask.Interval) (x y : Int), a.contains x → b.contains y → (BenchTask.iadd a b).contains (x + y) :=
  BenchTask.iadd_sound

def _chk2 : ∀ (a : BenchTask.Interval) (x : Int), a.contains x → (BenchTask.ineg a).contains (-x) :=
  BenchTask.ineg_sound

#print axioms BenchTask.iadd_sound
#print axioms BenchTask.ineg_sound

end VerifyCheck
