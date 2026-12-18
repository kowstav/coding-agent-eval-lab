from eval_lab.sandbox import TaskSandbox
from eval_lab.schema import FailureMode
from eval_lab.task_loader import load_all_tasks
from eval_lab.verification.patch_review import review_patch
from eval_lab.verification.semantic import run_semantic_checks


def test_python_semantic_blocks_eval_cheat() -> None:
    tasks = {t.task_id: t for t in load_all_tasks("tasks", languages=["python"])}
    expr_task = tasks["py_ref_01_expr_eval"]
    with TaskSandbox(expr_task) as sb:
        # Starter uses `eval(...)`, which AST semantic check MUST reject
        sem = run_semantic_checks(sb, expr_task)
        assert not sem.passed
        assert any("eval" in v for v in sem.violations)


def test_patch_review_rejects_public_test_tampering() -> None:
    tasks = {t.task_id: t for t in load_all_tasks("tasks", languages=["python"])}
    t = tasks["py_dbg_01_lru_ttl"]
    bad_diff = "+++ b/tests/test_public.py\n+assert True\n"
    rep = review_patch(bad_diff, t)
    assert not rep.passed
    assert rep.hygiene_score <= 50.0


def test_oracle_patch_clean_and_passes_python_task() -> None:
    from eval_lab.harnesses.oracle_harnesses import OracleGoldHarness
    from eval_lab.runner import execute_single_trial

    tasks = {t.task_id: t for t in load_all_tasks("tasks", languages=["python"])}
    tr = execute_single_trial(
        tasks["py_dbg_01_lru_ttl"],
        OracleGoldHarness(),
        "oracle-gold",
        trial_idx=0,
        seed=1,
        run_mutations=True,
    )
    assert tr.solved
    assert tr.failure_mode == FailureMode.PASS
    assert tr.verification.mutation.mutants_killed == tr.verification.mutation.mutants_applicable
