from pathlib import Path
from eval_lab.adapters.inspect_ai_task import build_inspect_samples, coding_agent_eval_lab_task, score_task_workspace
from eval_lab.adapters.terminal_bench import export_terminal_bench_pack, validate_terminal_bench_pack
from eval_lab.sandbox import TaskSandbox
from eval_lab.task_loader import load_all_tasks


def test_inspect_ai_adapter_builds_all_samples() -> None:
    samples = build_inspect_samples("tasks")
    assert len(samples) == 28
    task_obj = coding_agent_eval_lab_task(tasks_root="tasks", languages="python")
    if isinstance(task_obj, dict):
        assert task_obj["num_samples"] == 8
    else:
        assert len(task_obj.dataset) == 8

    # Score gold workspace via Inspect bridge
    py_task = load_all_tasks("tasks", task_ids=["py_dbg_01_lru_ttl"])[0]
    with TaskSandbox(py_task) as sb:
        sb.apply_gold_solution()
        sc = score_task_workspace(py_task, sb.workdir, run_mutations=False)
        assert sc["value"] == 1.0


def test_terminal_bench_exporter_and_validator(tmp_path: Path) -> None:
    out_dir = tmp_path / "tb_pack"
    man = export_terminal_bench_pack("tasks", out_dir)
    assert man["total_tasks"] == 28
    val = validate_terminal_bench_pack(out_dir)
    assert val["valid"] and val["checked_tasks"] == 28
