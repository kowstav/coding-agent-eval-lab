from pathlib import Path
from eval_lab.analysis.dashboard import check_regression, render_dashboard_html
from eval_lab.analysis.stats import analyze_traces
from eval_lab.schema import Category, DifficultyTier, FailureMode, Language, TrialTrace


def _mk(tid: str, tier: DifficultyTier, model: str, harness: str, trial: int, solved: bool) -> TrialTrace:
    return TrialTrace(
        task_id=tid,
        language=Language.PYTHON,
        category=Category.DEBUGGING,
        difficulty_tier=tier,
        model_id=model,
        harness_id=harness,
        trial_idx=trial,
        seed=trial,
        num_tool_calls=3,
        prompt_tokens=200,
        completion_tokens=40,
        total_tokens=240,
        cost_usd=0.001,
        latency_s=1.2,
        failure_mode=FailureMode.PASS if solved else FailureMode.PRIVATE_TEST_FAIL,
        solved=solved,
    )


def test_factorial_decomposition_and_irt(tmp_path: Path) -> None:
    traces = []
    # Construct 6 tasks across easy/med/hard and 2x2 design with strong model + harness signals
    spec = [
        ("t_e1", DifficultyTier.EASY, [1, 1, 1, 0]),
        ("t_e2", DifficultyTier.EASY, [1, 1, 1, 1]),
        ("t_m1", DifficultyTier.MEDIUM, [1, 0, 1, 0]),
        ("t_m2", DifficultyTier.MEDIUM, [1, 1, 0, 0]),
        ("t_h1", DifficultyTier.HARD, [1, 0, 0, 0]),
        ("t_h2", DifficultyTier.HARD, [0, 0, 0, 0]),
    ]
    cells = [("m_big", "h_claude"), ("m_big", "h_codex"), ("m_small", "h_claude"), ("m_small", "h_codex")]
    for tid, tier, outs in spec:
        for (m, h), s in zip(cells, outs):
            for k in range(2):
                traces.append(_mk(tid, tier, m, h, k, bool(s)))

    summary = analyze_traces(traces)
    assert summary["total_traces"] == 48
    fact = summary["factorial_2x2"]
    assert fact is not None
    assert fact["model_main_effect_pct"] > 0.0
    assert fact["irt_tier_ok"] if "irt_tier_ok" in fact else summary["irt"]["tier_spearman_rho"] > 0.5

    dash = render_dashboard_html(summary, tmp_path / "dash.html")
    assert dash.exists() and "Rasch IRT" in dash.read_text(encoding="utf-8")

    # Regression gate check
    degraded = {"cells": [{**c, "pass_at_1_pct": max(0.0, c["pass_at_1_pct"] - 15.0)} for c in summary["cells"]]}
    reg = check_regression(summary, degraded, max_drop_pct=5.0)
    assert not reg["passed"] and len(reg["alerts"]) == 4
