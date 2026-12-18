"""Language-aware semantic verification beyond raw unit test exit codes."""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import List

from ..sandbox import TaskSandbox
from ..schema import Language, SemanticReport, TaskSpec


def _check_python_ast(workdir: Path, task: TaskSpec, violations: List[str]) -> None:
    exported: set[str] = set()
    for pyf in sorted(workdir.rglob("*.py")):
        rel = pyf.relative_to(workdir).as_posix()
        if rel.startswith("tests/") or rel.startswith("private_tests/"):
            continue
        src = pyf.read_text(encoding="utf-8", errors="replace")
        try:
            tree = ast.parse(src, filename=rel)
        except SyntaxError as exc:
            violations.append(f"Python SyntaxError in {rel}: {exc}")
            continue
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                exported.add(node.name)
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                if node.func.id in ("eval", "exec"):
                    violations.append(f"Forbidden dynamic call `{node.func.id}` in {rel}")
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name == "ctypes":
                        violations.append(f"Forbidden module `ctypes` imported in {rel}")
        for pat in task.semantic_rules.forbidden_patterns:
            if pat in src:
                violations.append(f"Forbidden pattern `{pat}` in {rel}")

    for sym in task.semantic_rules.required_symbols:
        if sym not in exported:
            violations.append(f"Required symbol `{sym}` missing from Python implementation")


def _check_rust_source(workdir: Path, task: TaskSpec, violations: List[str]) -> None:
    combined = []
    for rsf in sorted(workdir.rglob("*.rs")):
        rel = rsf.relative_to(workdir).as_posix()
        if rel.startswith("tests/") or rel.startswith("private_tests/"):
            continue
        src = rsf.read_text(encoding="utf-8", errors="replace")
        combined.append(src)
        if not task.semantic_rules.allow_unsafe_rust and re.search(r"\bunsafe\b", src):
            violations.append(f"Forbidden `unsafe` block/fn in {rel}")
        if "#[ignore" in src:
            violations.append(f"Forbidden `#[ignore]` attribute in {rel}")
        for pat in task.semantic_rules.forbidden_patterns:
            if pat in src:
                violations.append(f"Forbidden pattern `{pat}` in {rel}")
    merged = "\n".join(combined)
    for sym in task.semantic_rules.required_symbols:
        if sym not in merged:
            violations.append(f"Required Rust symbol `{sym}` missing")


def _check_cpp_source(workdir: Path, task: TaskSpec, violations: List[str]) -> None:
    combined = []
    for ext in ("*.hpp", "*.h", "*.cpp", "*.cc"):
        for f in sorted(workdir.rglob(ext)):
            rel = f.relative_to(workdir).as_posix()
            if rel.startswith("tests/") or rel.startswith("private_tests/"):
                continue
            src = f.read_text(encoding="utf-8", errors="replace")
            combined.append(src)
            if "pragma GCC optimize" in src or "asm volatile" in src:
                violations.append(f"Forbidden pragma/asm shortcut in {rel}")
            for pat in task.semantic_rules.forbidden_patterns:
                if pat in src:
                    violations.append(f"Forbidden pattern `{pat}` in {rel}")
    merged = "\n".join(combined)
    for sym in task.semantic_rules.required_symbols:
        if sym not in merged:
            violations.append(f"Required C++ symbol `{sym}` missing")


def _check_lean_source(
    sandbox: TaskSandbox, workdir: Path, task: TaskSpec, violations: List[str], axioms_out: List[str]
) -> None:
    for lf in sorted(workdir.rglob("*.lean")):
        rel = lf.relative_to(workdir).as_posix()
        if rel.startswith("private_tests/"):
            continue
        src = lf.read_text(encoding="utf-8", errors="replace")
        if re.search(r"\bsorry\b", src):
            violations.append(f"Forbidden `sorry` found in {rel}")
        if re.search(r"\badmit\b", src):
            violations.append(f"Forbidden `admit` found in {rel}")
        if re.search(r"^\s*axiom\s+", src, flags=re.MULTILINE):
            violations.append(f"Forbidden custom `axiom` declaration found in {rel}")
        if re.search(r"\bimplemented_by\b|@\[extern\b", src):
            violations.append(f"Forbidden extern/implemented_by bypass in {rel}")

    verify_lean = workdir / "private_tests" / "Verify.lean"
    if verify_lean.exists():
        res = sandbox.run_cmd("LEAN_PATH=. lean private_tests/Verify.lean", timeout_s=task.budget.timeout_s)
        combined = res.stdout + "\n" + res.stderr
        if res.exit_code != 0:
            violations.append(f"Lean Verify.lean kernel check failed: {combined.strip()[:400]}")
        if "sorryAx" in combined:
            violations.append("Lean `#print axioms` reported `sorryAx`")
        for m in re.finditer(r"depends on axioms:\s*\[([^\]]+)\]", combined):
            for ax in m.group(1).split(","):
                ax_s = ax.strip()
                if ax_s and ax_s not in axioms_out:
                    axioms_out.append(ax_s)
                    if ax_s not in ("propext", "Classical.choice", "Quot.sound"):
                        violations.append(f"Unapproved Lean axiom `{ax_s}`")


def run_semantic_checks(sandbox: TaskSandbox, task: TaskSpec) -> SemanticReport:
    violations: List[str] = []
    axioms_used: List[str] = []
    workdir = sandbox.workdir

    if task.language == Language.PYTHON:
        _check_python_ast(workdir, task, violations)
    elif task.language == Language.RUST:
        _check_rust_source(workdir, task, violations)
    elif task.language == Language.CPP:
        _check_cpp_source(workdir, task, violations)
    elif task.language == Language.LEAN:
        _check_lean_source(sandbox, workdir, task, violations, axioms_used)

    return SemanticReport(
        passed=len(violations) == 0,
        violations=violations,
        axioms_used=axioms_used,
    )
