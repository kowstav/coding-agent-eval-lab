"""Isolated task sandbox: git-tracked workspace, resource bounds, and post-agent private-test mounting."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional, Tuple

from .schema import Language, TaskSpec

try:
    import resource  # POSIX only
except ImportError:  # pragma: no cover - Windows host fallback
    resource = None  # type: ignore


DOCKER_IMAGES = {
    Language.PYTHON: "eval-lab/python:latest",
    Language.RUST: "eval-lab/rust-cpp:latest",
    Language.CPP: "eval-lab/rust-cpp:latest",
    Language.LEAN: "eval-lab/lean:latest",
}


@dataclass
class ExecOutput:
    exit_code: int
    stdout: str
    stderr: str
    duration_ms: float
    timed_out: bool = False


def _ignore_build_artifacts(_src: str, names: list[str]) -> set[str]:
    skip = {"target", ".lake", "__pycache__", ".pytest_cache"}
    return {n for n in names if n in skip}


class TaskSandbox:
    """Ephemeral isolated workspace initialized as a git repo for clean diff tracking."""

    def __init__(self, task: TaskSpec, use_docker: bool = False) -> None:
        self.task = task
        self.use_docker = use_docker
        self._tmpdir = Path(tempfile.mkdtemp(prefix=f"evallab_{task.task_id}_"))
        self.workdir = self._tmpdir / "repo"
        self._private_mounted = False

    def setup(self) -> Path:
        task_dir = self.task.resolve_dir()
        starter = task_dir / self.task.starter_dir
        shutil.copytree(starter, self.workdir, ignore=_ignore_build_artifacts)

        gitignore = (
            "build_pub\nbuild_priv\n*.o\n*.out\n*.olean\ntarget/\nCargo.lock\n"
            ".lake/\n__pycache__/\n.pytest_cache/\n*.pyc\nprivate_tests/\n"
        )
        (self.workdir / ".gitignore").write_text(gitignore, encoding="utf-8")

        env = os.environ.copy()
        env.setdefault("GIT_AUTHOR_NAME", "eval-lab")
        env.setdefault("GIT_AUTHOR_EMAIL", "eval-lab@example.org")
        env.setdefault("GIT_COMMITTER_NAME", "eval-lab")
        env.setdefault("GIT_COMMITTER_EMAIL", "eval-lab@example.org")

        subprocess.run(["git", "init", "-q"], cwd=str(self.workdir), env=env, check=True)
        subprocess.run(["git", "add", "-A"], cwd=str(self.workdir), env=env, check=True)
        subprocess.run(
            ["git", "commit", "-q", "-m", "base"],
            cwd=str(self.workdir),
            env=env,
            check=True,
        )
        return self.workdir

    def mount_private_tests(self) -> Path:
        """Copy private tests ONLY after the agent has finished executing."""
        task_dir = self.task.resolve_dir()
        priv_src = task_dir / self.task.private_tests_dir
        priv_dst = self.workdir / "private_tests"
        if priv_dst.exists():
            shutil.rmtree(priv_dst)
        if priv_src.exists():
            shutil.copytree(priv_src, priv_dst, ignore=_ignore_build_artifacts)
        self._private_mounted = True
        return priv_dst

    def get_git_diff(self) -> str:
        res = subprocess.run(
            ["git", "diff", "HEAD"],
            cwd=str(self.workdir),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        untracked = subprocess.run(
            ["git", "ls-files", "--others", "--exclude-standard"],
            cwd=str(self.workdir),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        parts = [res.stdout.strip()]
        skip_names = {"build_pub", "build_priv", "Cargo.lock", ".gitignore"}
        for fn in untracked.stdout.splitlines():
            fn = fn.strip()
            if not fn or fn.startswith("private_tests") or Path(fn).name in skip_names:
                continue
            p = self.workdir / fn
            if p.is_file() and p.stat().st_size < 65536:
                raw = p.read_bytes()
                if b"\x00" in raw[:4096]:
                    continue
                parts.append(f"+++ b/{fn}\n{raw.decode('utf-8', errors='replace')}")
        return "\n".join(p for p in parts if p)

    def apply_gold_solution(self) -> None:
        task_dir = self.task.resolve_dir()
        sol = task_dir / self.task.solution_script
        if not sol.exists():
            raise FileNotFoundError(f"Missing solution script: {sol}")
        res = subprocess.run(
            [sys.executable, str(sol), str(self.workdir)],
            cwd=str(self.workdir),
            capture_output=True,
            text=True,
            timeout=30,
        )
        if res.returncode != 0:
            raise RuntimeError(f"Gold solution failed for {self.task.task_id}: {res.stderr}\n{res.stdout}")

    def run_cmd(self, cmd: str, timeout_s: Optional[float] = None) -> ExecOutput:
        eff_timeout = timeout_s if timeout_s is not None else self.task.budget.timeout_s
        t0 = time.perf_counter()

        if self.use_docker:
            img = DOCKER_IMAGES[self.task.language]
            docker_cmd = [
                "docker",
                "run",
                "--rm",
                "--network",
                "none",
                "--cpus",
                str(self.task.budget.cpu_limit),
                "--memory",
                f"{self.task.budget.memory_mb}m",
                "-v",
                f"{self.workdir}:/workspace",
                "-w",
                "/workspace",
                img,
                "/bin/bash",
                "-lc",
                cmd,
            ]
            shell_cmd: list[str] | str = docker_cmd
            use_shell = False
        else:
            shell_cmd = ["bash", "-lc", cmd] if os.name != "nt" else cmd
            use_shell = os.name == "nt"

        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["CARGO_NET_OFFLINE"] = "true"
        env["CI"] = "1"

        def _preexec() -> None:  # POSIX resource ceiling
            if resource is not None and not self.use_docker:
                try:
                    cpu_cap = max(5, int(eff_timeout) + 5)
                    resource.setrlimit(resource.RLIMIT_CPU, (cpu_cap, cpu_cap))
                except Exception:
                    pass

        try:
            proc = subprocess.run(
                shell_cmd,
                cwd=str(self.workdir),
                env=env,
                shell=use_shell,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=eff_timeout,
                preexec_fn=_preexec if (os.name != "nt" and not use_shell) else None,
            )
            dur = round((time.perf_counter() - t0) * 1000.0, 2)
            return ExecOutput(
                exit_code=proc.returncode,
                stdout=proc.stdout,
                stderr=proc.stderr,
                duration_ms=dur,
                timed_out=False,
            )
        except subprocess.TimeoutExpired as exc:
            dur = round((time.perf_counter() - t0) * 1000.0, 2)
            out_s = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
            err_s = (exc.stderr or "") if isinstance(exc.stderr, str) else ""
            return ExecOutput(
                exit_code=124,
                stdout=out_s,
                stderr=err_s + f"\n[TIMEOUT after {eff_timeout:.1f}s]",
                duration_ms=dur,
                timed_out=True,
            )

    def cleanup(self) -> None:
        shutil.rmtree(self._tmpdir, ignore_errors=True)

    def __enter__(self) -> "TaskSandbox":
        self.setup()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.cleanup()
