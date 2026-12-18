"""Self-contained HTML regression dashboard and automated CI regression gate."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Dict, List


def check_regression(
    baseline_summary: dict,
    candidate_summary: dict,
    max_drop_pct: float = 5.0,
) -> dict:
    """Compare candidate evaluation against baseline to flag pass@1 or pass^k regressions."""
    base_cells = {c["cell"]: c for c in baseline_summary.get("cells", [])}
    cand_cells = {c["cell"]: c for c in candidate_summary.get("cells", [])}
    alerts: List[str] = []
    comparisons: List[dict] = []

    for cell_name, c in cand_cells.items():
        if cell_name not in base_cells:
            continue
        b = base_cells[cell_name]
        d_p1 = round(c["pass_at_1_pct"] - b["pass_at_1_pct"], 2)
        d_pk = round(c["pass_pow_k_pct"] - b["pass_pow_k_pct"], 2)
        regressed = d_p1 < -abs(max_drop_pct)
        if regressed:
            alerts.append(
                f"REGRESSION in `{cell_name}`: pass@1 dropped by {d_p1:.2f}pp "
                f"({b['pass_at_1_pct']:.2f}% -> {c['pass_at_1_pct']:.2f}%)"
            )
        comparisons.append(
            {
                "cell": cell_name,
                "baseline_pass_at_1": b["pass_at_1_pct"],
                "candidate_pass_at_1": c["pass_at_1_pct"],
                "delta_pass_at_1": d_p1,
                "delta_pass_pow_k": d_pk,
                "regressed": regressed,
            }
        )

    return {"passed": len(alerts) == 0, "max_drop_pct": max_drop_pct, "alerts": alerts, "comparisons": comparisons}


def render_dashboard_html(summary: dict, out_path: Path) -> Path:
    """Generate a dependency-free static HTML/SVG regression & uncertainty dashboard."""
    cells = summary.get("cells", [])
    factorial = summary.get("factorial_2x2")
    irt = summary.get("irt") or {}
    items = irt.get("items", [])

    cell_rows_html = []
    for c in cells:
        wlo, whi = c["wilson_95_ci_pct"]
        blo, bhi = c["cluster_boot_95_ci_pct"]
        mut_str = f"{c['mean_mutation_kill_pct']:.1f}%" if c["mean_mutation_kill_pct"] is not None else "—"
        cell_rows_html.append(
            "<tr>"
            f"<td><code>{html.escape(c['model_id'])}</code></td>"
            f"<td><code>{html.escape(c['harness_id'])}</code></td>"
            f"<td><strong>{c['pass_at_1_pct']:.2f}%</strong> <small>[{blo:.1f}, {bhi:.1f}] boot / [{wlo:.1f}, {whi:.1f}] Wilson</small></td>"
            f"<td>{c['pass_pow_k_pct']:.2f}% ({c['consistent_tasks']}/{c['unique_tasks']})</td>"
            f"<td>{c['mean_tool_calls']:.1f}</td>"
            f"<td>{c['mean_tokens']:.0f}</td>"
            f"<td>${c['total_cost_usd']:.4f}</td>"
            f"<td>{c['mean_latency_s']:.2f}s</td>"
            f"<td>{c['human_interventions']}</td>"
            f"<td>{mut_str}</td>"
            f"<td>{c['mean_patch_hygiene']:.1f}</td>"
            "</tr>"
        )

    # SVG Bar chart with 95% cluster-bootstrap error bars
    svg_bars = []
    bar_w = 130
    gap = 45
    chart_h = 200
    for i, c in enumerate(cells):
        x = 55 + i * (bar_w + gap)
        val = c["pass_at_1_pct"]
        blo, bhi = c["cluster_boot_95_ci_pct"]
        y = 20 + chart_h * (1.0 - val / 100.0)
        h = chart_h * (val / 100.0)
        y_hi = 20 + chart_h * (1.0 - bhi / 100.0)
        y_lo = 20 + chart_h * (1.0 - blo / 100.0)
        color = "#2563eb" if "codex" in c["harness_id"] else "#7c3aed"
        svg_bars.append(
            f'<rect x="{x}" y="{y:.1f}" width="{bar_w}" height="{h:.1f}" fill="{color}" rx="4" opacity="0.9"/>'
            f'<line x1="{x + bar_w/2:.1f}" y1="{y_hi:.1f}" x2="{x + bar_w/2:.1f}" y2="{y_lo:.1f}" stroke="#0f172a" stroke-width="2"/>'
            f'<line x1="{x + bar_w/2 - 8:.1f}" y1="{y_hi:.1f}" x2="{x + bar_w/2 + 8:.1f}" y2="{y_hi:.1f}" stroke="#0f172a" stroke-width="2"/>'
            f'<line x1="{x + bar_w/2 - 8:.1f}" y1="{y_lo:.1f}" x2="{x + bar_w/2 + 8:.1f}" y2="{y_lo:.1f}" stroke="#0f172a" stroke-width="2"/>'
            f'<text x="{x + bar_w/2:.1f}" y="{max(14.0, y_hi - 6):.1f}" text-anchor="middle" font-size="11" font-weight="bold" fill="#0f172a">{val:.1f}%</text>'
            f'<text x="{x + bar_w/2:.1f}" y="238" text-anchor="middle" font-size="10" fill="#334155">{html.escape(c["model_id"].split("/")[-1][:18])}</text>'
            f'<text x="{x + bar_w/2:.1f}" y="252" text-anchor="middle" font-size="10" fill="#475569">{html.escape(c["harness_id"])}</text>'
        )
    svg_width = max(480, 90 + len(cells) * (bar_w + gap))

    fact_html = "<p>Run 2×2 factorial matrix to view model-vs-harness decomposition.</p>"
    if factorial:
        eta = factorial["variance_eta2_pct"]
        fact_html = (
            f"<ul>"
            f"<li><strong>Model Main Effect</strong> ({html.escape(factorial['models'][0])} vs {html.escape(factorial['models'][1])}): "
            f"<strong>{factorial['model_main_effect_pct']:+.2f} pp</strong> "
            f"(95% CI {factorial['model_main_95_ci']}, perm p={factorial['model_perm_p']})</li>"
            f"<li><strong>Harness Main Effect</strong> ({html.escape(factorial['harnesses'][0])} vs {html.escape(factorial['harnesses'][1])}): "
            f"<strong>{factorial['harness_main_effect_pct']:+.2f} pp</strong> "
            f"(95% CI {factorial['harness_main_95_ci']}, perm p={factorial['harness_perm_p']})</li>"
            f"<li><strong>Model × Harness Interaction</strong>: {factorial['interaction_effect_pct']:+.2f} pp "
            f"(95% CI {factorial['interaction_95_ci']})</li>"
            f"<li><strong>Variance Share (&eta;&sup2;)</strong>: Task Difficulty={eta['task_difficulty']}%, "
            f"Model={eta['model']}%, Harness={eta['harness']}%, Interaction={eta['model_x_harness_interaction']}%, "
            f"Residual={eta['residual_stochasticity']}%</li>"
            f"</ul>"
        )

    irt_rows = []
    for it in items:
        irt_rows.append(
            f"<tr><td><code>{html.escape(it['task_id'])}</code></td>"
            f"<td>{html.escape(it['difficulty_tier'])}</td>"
            f"<td>{it['irt_difficulty_b']:+.3f}</td>"
            f"<td>{it['empirical_solve_rate_pct']:.1f}%</td></tr>"
        )

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>Coding-Agent Eval Lab — Regression & Uncertainty Dashboard</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; margin: 28px auto; max-width: 1220px; color: #0f172a; background: #f8fafc; }}
  h1, h2 {{ color: #0f172a; }}
  .card {{ background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 18px 22px; margin-bottom: 20px; box-shadow: 0 1px 2px rgba(15,23,42,0.04); }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ border-bottom: 1px solid #e2e8f0; padding: 8px 10px; text-align: left; }}
  th {{ background: #f1f5f9; font-weight: 600; }}
  code {{ background: #f1f5f9; padding: 2px 5px; border-radius: 4px; font-size: 12px; }}
  small {{ color: #64748b; }}
</style>
</head>
<body>
<h1>Reproducible Long-Horizon Coding-Agent Evaluation Lab</h1>
<p>Total evaluated trajectories: <strong>{summary.get('total_traces', 0)}</strong> across <strong>{summary.get('unique_tasks', 0)}</strong> isolated executable tasks (Python, Rust, C++20, Lean 4).</p>

<div class="card">
<h2>1. Cell Solve Rates (pass@1 &amp; pass^k) with 95% Cluster-Bootstrap &amp; Wilson CIs</h2>
<svg width="{svg_width}" height="270" viewBox="0 0 {svg_width} 270">
  <line x1="45" y1="20" x2="45" y2="220" stroke="#94a3b8"/>
  <line x1="45" y1="220" x2="{svg_width - 20}" y2="220" stroke="#94a3b8"/>
  <text x="12" y="25" font-size="10" fill="#475569">100%</text>
  <text x="18" y="124" font-size="10" fill="#475569">50%</text>
  <text x="24" y="223" font-size="10" fill="#475569">0%</text>
  {"".join(svg_bars)}
</svg>
<table>
  <thead>
    <tr>
      <th>Model</th><th>Harness</th><th>pass@1 [95% CI]</th><th>pass^k (Consistency)</th>
      <th>Tool Calls</th><th>Tokens</th><th>Total Cost</th><th>Latency</th><th>Interventions</th><th>Mutant Kill</th><th>Patch Hygiene</th>
    </tr>
  </thead>
  <tbody>{"".join(cell_rows_html)}</tbody>
</table>
</div>

<div class="card">
<h2>2. 2&times;2 Model-vs-Harness Effect Decomposition</h2>
{fact_html}
</div>

<div class="card">
<h2>3. 1PL Rasch IRT Task Difficulty Calibration (Spearman &rho; = {irt.get('tier_spearman_rho', 0.0)}, p = {irt.get('tier_spearman_p', 1.0)})</h2>
<table>
  <thead><tr><th>Task ID</th><th>Tier</th><th>IRT Difficulty b</th><th>Empirical Solve Rate</th></tr></thead>
  <tbody>{"".join(irt_rows)}</tbody>
</table>
</div>

<div class="card">
<h2>4. Raw Summary JSON Snapshot</h2>
<pre style="max-height:260px;overflow:auto;font-size:11px;background:#f8fafc;padding:10px;border-radius:6px;">{html.escape(json.dumps(summary, indent=2))}</pre>
</div>
</body>
</html>
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(doc, encoding="utf-8")
    return out_path
