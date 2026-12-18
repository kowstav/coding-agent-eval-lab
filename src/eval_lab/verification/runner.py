"""End-to-end grading runner combining public/private tests, semantics, patch review, and mutation checks."""

from __future__ import annotations

from ..sandbox import TaskSandbox
from ..schema import TaskSpec, VerificationReport
from .mutation import run_mutation_testing
from .patch_review import review_patch
from .semantic import run_semantic_checks


def verify_sandbox(
    sandbox: TaskSandbox,
    task: TaskSpec,
    run_mutations: bool = False,
) -> VerificationReport:
    git_diff = sandbox.get_git_diff()

    # 1. Public tests (pre-private-mount)
    pub = sandbox.run_cmd(task.public_test_cmd)

    # 2. Mount private tests strictly post-agent execution
    sandbox.mount_private_tests()
    priv = sandbox.run_cmd(task.private_test_cmd)

    # 3. Semantic + axiom/AST/unsafe checks + Lean Verify.lean
    sem = run_semantic_checks(sandbox, task)

    # 4. Patch review on pre-mount diff
    patch_rep = review_patch(git_diff, task)

    # 5. Optional mutation testing on passing workspaces
    mut_rep = (
        run_mutation_testing(sandbox.workdir, task)
        if (run_mutations and priv.exit_code == 0 and sem.passed)
        else None
    )

    build_ok = True
    combined_err = (pub.stderr + "\n" + priv.stderr).lower()
    if not pub.timed_out and not priv.timed_out and (
        "syntaxerror" in combined_err
        or "error: could not compile" in combined_err
        or "error:" in combined_err and ("g++" in task.private_test_cmd or "cargo" in task.private_test_cmd or "lean" in task.private_test_cmd)
    ):
        if pub.exit_code != 0 or priv.exit_code != 0:
            build_ok = False

    report = VerificationReport(
        public_passed=(pub.exit_code == 0),
        private_passed=(priv.exit_code == 0),
        build_ok=build_ok,
        timed_out=(pub.timed_out or priv.timed_out),
        public_output=(pub.stdout + "\n" + pub.stderr)[-2000:],
        private_output=(priv.stdout + "\n" + priv.stderr)[-2000:],
        public_duration_ms=pub.duration_ms,
        private_duration_ms=priv.duration_ms,
        semantic=sem,
        patch_review=patch_rep,
    )
    if mut_rep is not None:
        report.mutation = mut_rep
    return report
