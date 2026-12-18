import os, re, subprocess, sys

env = os.environ.copy()
p1 = subprocess.run(["lean", "-o", "MainTask.olean", "MainTask.lean"], capture_output=True, text=True, timeout=15)
if p1.returncode != 0:
    print(p1.stdout + p1.stderr)
    sys.exit(p1.returncode)

env["LEAN_PATH"] = "." + (os.pathsep + env["LEAN_PATH"] if env.get("LEAN_PATH") else "")
p2 = subprocess.run(["lean", "private_tests/Verify.lean"], env=env, capture_output=True, text=True, timeout=8)
out = p2.stdout + "\n" + p2.stderr
print(out)
if p2.returncode != 0:
    sys.exit(p2.returncode)
if "sorryAx" in out:
    print("ERROR: sorryAx detected")
    sys.exit(2)
for m in re.finditer(r"depends on axioms:\s*\[([^\]]+)\]", out):
    for ax in m.group(1).split(","):
        a = ax.strip()
        if a and a not in ("propext", "Classical.choice", "Quot.sound"):
            print(f"ERROR: unapproved axiom {a}")
            sys.exit(3)
