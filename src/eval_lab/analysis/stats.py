"""Uncertainty estimation, pass@1 / pass^k, 2x2 Model-vs-Harness decomposition, and 1PL IRT."""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy.stats import spearmanr

from ..schema import FailureMode, TrialTrace


def wilson_ci(successes: int, total: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    if total <= 0:
        return 0.0, 0.0
    p = successes / total
    denom = 1.0 + (z * z) / total
    center = (p + (z * z) / (2.0 * total)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total)) / denom
    return round(max(0.0, center - half) * 100.0, 2), round(min(1.0, center + half) * 100.0, 2)


def _cell_key(trace: TrialTrace) -> str:
    return f"{trace.model_id} | {trace.harness_id}"


def cluster_bootstrap_ci(
    task_matrix: np.ndarray,
    stat_fn,
    n_boot: int = 2000,
    seed: int = 42,
) -> Tuple[float, float]:
    """Nonparametric cluster bootstrap resampling tasks with replacement."""
    n_tasks = task_matrix.shape[0]
    if n_tasks == 0:
        return 0.0, 0.0
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n_tasks, size=(n_boot, n_tasks))
    vals = np.array([stat_fn(task_matrix[row]) for row in idx], dtype=np.float64)
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return round(float(lo), 2), round(float(hi), 2)


def paired_permutation_pvalue(
    scores_a: Sequence[float],
    scores_b: Sequence[float],
    n_perm: int = 2000,
    seed: int = 42,
) -> float:
    """Two-sided paired sign-flip permutation p-value across per-task mean scores."""
    a = np.asarray(scores_a, dtype=np.float64)
    b = np.asarray(scores_b, dtype=np.float64)
    diff = a - b
    obs = abs(float(np.mean(diff)))
    if obs == 0.0 or len(diff) == 0:
        return 1.0
    rng = np.random.default_rng(seed)
    signs = rng.choice([-1.0, 1.0], size=(n_perm, len(diff)))
    perm_means = np.abs(np.mean(signs * diff[None, :], axis=1))
    pval = (np.sum(perm_means >= obs - 1e-12) + 1.0) / (n_perm + 1.0)
    return round(float(pval), 4)


def fit_rasch_irt(
    cell_task_rates: np.ndarray,
    task_ids: Sequence[str],
    tier_map: Dict[str, str],
    n_iter: int = 120,
    reg: float = 0.02,
) -> dict:
    """Fit regularized 1PL Rasch model P(solve | c, i) = sigmoid(theta_c - b_i)."""
    n_cells, n_tasks = cell_task_rates.shape
    if n_cells == 0 or n_tasks == 0:
        return {"items": [], "tier_spearman_rho": 0.0, "tier_spearman_p": 1.0}

    theta = np.zeros(n_cells, dtype=np.float64)
    b = np.zeros(n_tasks, dtype=np.float64)
    lr = 0.25

    for _ in range(n_iter):
        logits = theta[:, None] - b[None, :]
        probs = 1.0 / (1.0 + np.exp(-np.clip(logits, -12.0, 12.0)))
        err = cell_task_rates - probs
        grad_theta = np.sum(err, axis=1) - reg * theta
        grad_b = -np.sum(err, axis=0) - reg * b
        theta += lr * (grad_theta / max(n_tasks, 1))
        b += lr * (grad_b / max(n_cells, 1))
        theta -= np.mean(theta)
        b -= np.mean(b)

    items = []
    tier_num = {"easy": 1, "medium": 2, "hard": 3}
    xs = []
    ys = []
    for i, tid in enumerate(task_ids):
        emp_rate = float(np.mean(cell_task_rates[:, i])) * 100.0
        tier = tier_map.get(tid, "medium")
        items.append(
            {
                "task_id": tid,
                "difficulty_tier": tier,
                "irt_difficulty_b": round(float(b[i]), 3),
                "empirical_solve_rate_pct": round(emp_rate, 2),
            }
        )
        xs.append(tier_num.get(tier, 2))
        ys.append(float(b[i]))

    items.sort(key=lambda r: r["irt_difficulty_b"])
    rho, pval = (0.0, 1.0)
    if len(set(xs)) > 1 and np.std(ys) > 1e-9:
        res = spearmanr(xs, ys)
        rho = float(res.statistic)
        pval = float(res.pvalue)
    return {
        "cell_abilities_theta": [round(float(x), 3) for x in theta],
        "items": items,
        "tier_spearman_rho": round(rho, 4),
        "tier_spearman_p": round(pval, 4),
    }


def analyze_traces(traces: Sequence[TrialTrace]) -> dict:
    """Aggregate repeated-trial evaluation traces with CIs, 2x2 factorial effects, and IRT."""
    if not traces:
        return {"total_traces": 0, "cells": [], "factorial_2x2": None, "irt": None}

    by_cell: Dict[str, List[TrialTrace]] = defaultdict(list)
    tier_map: Dict[str, str] = {}
    lang_map: Dict[str, str] = {}
    cat_map: Dict[str, str] = {}
    task_ids_set: set[str] = set()

    for tr in traces:
        by_cell[_cell_key(tr)].append(tr)
        task_ids_set.add(tr.task_id)
        tier_map[tr.task_id] = tr.difficulty_tier.value
        lang_map[tr.task_id] = tr.language.value
        cat_map[tr.task_id] = tr.category.value

    task_ids = sorted(task_ids_set)
    task_idx = {tid: i for i, tid in enumerate(task_ids)}
    cell_summaries: List[dict] = []
    cell_task_vectors: Dict[str, np.ndarray] = {}

    for ckey in sorted(by_cell.keys()):
        ctrs = by_cell[ckey]
        model_id = ctrs[0].model_id
        harness_id = ctrs[0].harness_id
        n_trials = len(ctrs)
        solved_trials = sum(1 for t in ctrs if t.solved)
        pass_at_1 = round((solved_trials * 100.0) / max(n_trials, 1), 2)
        w_lo, w_hi = wilson_ci(solved_trials, n_trials)

        # Per-task grouping for pass^k and cluster bootstrap
        per_task: Dict[str, List[int]] = defaultdict(list)
        failures: Dict[str, int] = {m.value: 0 for m in FailureMode}
        for t in ctrs:
            per_task[t.task_id].append(1 if t.solved else 0)
            failures[t.failure_mode.value] = failures.get(t.failure_mode.value, 0) + 1

        vec = np.array(
            [float(np.mean(per_task[tid])) if tid in per_task else 0.0 for tid in task_ids],
            dtype=np.float64,
        )
        cell_task_vectors[ckey] = vec
        boot_lo, boot_hi = cluster_bootstrap_ci(vec, lambda r: float(np.mean(r)) * 100.0)

        consistent_tasks = sum(1 for tid in task_ids if per_task.get(tid) and all(x == 1 for x in per_task[tid]))
        pass_k = round((consistent_tasks * 100.0) / max(len(task_ids), 1), 2)

        mut_kills = [
            t.verification.mutation.mutation_score_pct
            for t in ctrs
            if t.solved and t.verification.mutation.ran and t.verification.mutation.mutants_applicable > 0
        ]
        hygiene_scores = [t.verification.patch_review.hygiene_score for t in ctrs if t.verification.patch_review]

        # Breakdown by language and category
        by_lang_solve = {}
        for lang_val in sorted(set(lang_map.values())):
            sub = [t for t in ctrs if t.language.value == lang_val]
            by_lang_solve[lang_val] = round(100.0 * sum(1 for s in sub if s.solved) / max(len(sub), 1), 2)

        by_cat_solve = {}
        for cat_val in sorted(set(cat_map.values())):
            sub = [t for t in ctrs if t.category.value == cat_val]
            by_cat_solve[cat_val] = round(100.0 * sum(1 for s in sub if s.solved) / max(len(sub), 1), 2)

        cell_summaries.append(
            {
                "cell": ckey,
                "model_id": model_id,
                "harness_id": harness_id,
                "total_trials": n_trials,
                "unique_tasks": len(per_task),
                "solved_trials": solved_trials,
                "pass_at_1_pct": pass_at_1,
                "wilson_95_ci_pct": [w_lo, w_hi],
                "cluster_boot_95_ci_pct": [boot_lo, boot_hi],
                "pass_pow_k_pct": pass_k,
                "consistent_tasks": consistent_tasks,
                "mean_tool_calls": round(sum(t.num_tool_calls for t in ctrs) / max(n_trials, 1), 2),
                "mean_tokens": round(sum(t.total_tokens for t in ctrs) / max(n_trials, 1), 1),
                "total_cost_usd": round(sum(t.cost_usd for t in ctrs), 4),
                "mean_cost_usd": round(sum(t.cost_usd for t in ctrs) / max(n_trials, 1), 5),
                "mean_latency_s": round(sum(t.latency_s for t in ctrs) / max(n_trials, 1), 2),
                "human_interventions": sum(t.human_interventions for t in ctrs),
                "mean_mutation_kill_pct": round(float(np.mean(mut_kills)), 2) if mut_kills else None,
                "mean_patch_hygiene": round(float(np.mean(hygiene_scores)), 2) if hygiene_scores else 100.0,
                "failure_modes": {k: v for k, v in failures.items() if v > 0},
                "solve_by_language_pct": by_lang_solve,
                "solve_by_category_pct": by_cat_solve,
            }
        )

    # 2x2 Model-vs-Harness Factorial Decomposition when >=2 models and >=2 harnesses exist
    models = sorted({c["model_id"] for c in cell_summaries})
    harnesses = sorted({c["harness_id"] for c in cell_summaries})
    factorial = None
    if len(models) == 2 and len(harnesses) == 2:
        m1, m2 = models[0], models[1]
        h1, h2 = harnesses[0], harnesses[1]
        keys = [f"{m1} | {h1}", f"{m1} | {h2}", f"{m2} | {h1}", f"{m2} | {h2}"]
        if all(k in cell_task_vectors for k in keys):
            mat = np.column_stack([cell_task_vectors[k] for k in keys]) * 100.0  # [n_tasks, 4]
            # columns: 0=(m1,h1), 1=(m1,h2), 2=(m2,h1), 3=(m2,h2)
            model_diff_per_task = ((mat[:, 0] + mat[:, 1]) - (mat[:, 2] + mat[:, 3])) / 2.0
            harness_diff_per_task = ((mat[:, 0] + mat[:, 2]) - (mat[:, 1] + mat[:, 3])) / 2.0
            inter_per_task = (mat[:, 0] - mat[:, 1]) - (mat[:, 2] - mat[:, 3])

            m_lo, m_hi = cluster_bootstrap_ci(model_diff_per_task, lambda x: float(np.mean(x)))
            h_lo, h_hi = cluster_bootstrap_ci(harness_diff_per_task, lambda x: float(np.mean(x)))
            i_lo, i_hi = cluster_bootstrap_ci(inter_per_task, lambda x: float(np.mean(x)))

            # ANOVA Sum of Squares decomposition on [n_tasks x 2 x 2]
            grand = float(np.mean(mat))
            ss_total = float(np.sum((mat - grand) ** 2))
            m1_mean = float(np.mean(mat[:, :2]))
            m2_mean = float(np.mean(mat[:, 2:]))
            h1_mean = float(np.mean(mat[:, [0, 2]]))
            h2_mean = float(np.mean(mat[:, [1, 3]]))
            task_means = np.mean(mat, axis=1)

            ss_task = 4.0 * float(np.sum((task_means - grand) ** 2))
            ss_model = 2.0 * len(task_ids) * ((m1_mean - grand) ** 2 + (m2_mean - grand) ** 2)
            ss_harness = 2.0 * len(task_ids) * ((h1_mean - grand) ** 2 + (h2_mean - grand) ** 2)
            cell_means = np.mean(mat, axis=0)
            ss_inter = len(task_ids) * float(
                (cell_means[0] - m1_mean - h1_mean + grand) ** 2
                + (cell_means[1] - m1_mean - h2_mean + grand) ** 2
                + (cell_means[2] - m2_mean - h1_mean + grand) ** 2
                + (cell_means[3] - m2_mean - h2_mean + grand) ** 2
            )
            ss_resid = max(0.0, ss_total - ss_task - ss_model - ss_harness - ss_inter)
            denom = max(ss_total, 1e-9)

            factorial = {
                "models": [m1, m2],
                "harnesses": [h1, h2],
                "model_main_effect_pct": round(float(np.mean(model_diff_per_task)), 2),
                "model_main_95_ci": [m_lo, m_hi],
                "model_perm_p": paired_permutation_pvalue(
                    (mat[:, 0] + mat[:, 1]) / 2.0, (mat[:, 2] + mat[:, 3]) / 2.0
                ),
                "harness_main_effect_pct": round(float(np.mean(harness_diff_per_task)), 2),
                "harness_main_95_ci": [h_lo, h_hi],
                "harness_perm_p": paired_permutation_pvalue(
                    (mat[:, 0] + mat[:, 2]) / 2.0, (mat[:, 1] + mat[:, 3]) / 2.0
                ),
                "interaction_effect_pct": round(float(np.mean(inter_per_task)), 2),
                "interaction_95_ci": [i_lo, i_hi],
                "variance_eta2_pct": {
                    "task_difficulty": round(100.0 * ss_task / denom, 2),
                    "model": round(100.0 * ss_model / denom, 2),
                    "harness": round(100.0 * ss_harness / denom, 2),
                    "model_x_harness_interaction": round(100.0 * ss_inter / denom, 2),
                    "residual_stochasticity": round(100.0 * ss_resid / denom, 2),
                },
            }

    # Pairwise comparisons across all ordered cell pairs
    pairwise = []
    ordered_keys = sorted(cell_task_vectors.keys())
    for i in range(len(ordered_keys)):
        for j in range(i + 1, len(ordered_keys)):
            ka, kb = ordered_keys[i], ordered_keys[j]
            diff_vec = (cell_task_vectors[ka] - cell_task_vectors[kb]) * 100.0
            d_lo, d_hi = cluster_bootstrap_ci(diff_vec, lambda x: float(np.mean(x)))
            pairwise.append(
                {
                    "cell_a": ka,
                    "cell_b": kb,
                    "delta_pct": round(float(np.mean(diff_vec)), 2),
                    "delta_95_ci": [d_lo, d_hi],
                    "perm_p_value": paired_permutation_pvalue(
                        cell_task_vectors[ka] * 100.0, cell_task_vectors[kb] * 100.0
                    ),
                }
            )

    cell_mat = np.vstack([cell_task_vectors[k] for k in ordered_keys])
    irt = fit_rasch_irt(cell_mat, task_ids, tier_map)

    return {
        "total_traces": len(traces),
        "unique_tasks": len(task_ids),
        "cells": cell_summaries,
        "factorial_2x2": factorial,
        "pairwise_comparisons": pairwise,
        "irt": irt,
        "task_cell_matrix": {
            "task_ids": task_ids,
            "cells": ordered_keys,
            "values_pct": [[round(float(x * 100.0), 1) for x in row] for row in cell_mat.tolist()],
        },
    }
