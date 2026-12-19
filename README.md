# Reproducible Long-Horizon Coding-Agent Evaluation Lab

An Apache-2.0 reproducible evaluation laboratory for long-horizon software engineering agents across **Python, Rust, C++20, and Lean 4**, with **Inspect AI** & **Terminal-Bench** integration, **Codex vs. Claude Code** harness wrappers, **semantic checks**, **mutation testing**, **automated patch review**, **10-class failure taxonomy**, **task-clustered bootstrap uncertainty**, **2×2 Model-vs-Harness factorial decomposition**, and **1PL Rasch IRT task difficulty**.

## Architecture

| Component | Path | Purpose |
|---|---|---|
| 28 Original Tasks | [`tasks/`](tasks/) & [`tasks/catalog.json`](tasks/catalog.json) | 8 Python, 8 Rust, 6 C++20, 6 Lean 4 offline-executable tasks across debugging, performance, refactoring, spec impl |
| Sandbox & Budgets | [`src/eval_lab/sandbox.py`](src/eval_lab/sandbox.py) | Git-tracked isolated workspaces, `--network none` Docker option, post-agent private-test mounting |
| Multi-Layer Verification | [`src/eval_lab/verification/`](src/eval_lab/verification/runner.py) | AST/unsafe/axiom semantic checks (`Verify.lean`), mutation kill rate, patch review |
| Codex & Claude Harnesses | [`src/eval_lab/harnesses/`](src/eval_lab/harnesses/base.py) | Pinned CLI (`@openai/codex@0.42.0`, `@anthropic-ai/claude-code@1.0.88`) + open-weight protocol harnesses |
| Inspect AI & Terminal-Bench | [`src/eval_lab/adapters/`](src/eval_lab/adapters/terminal_bench.py) | Native `@task`/`@scorer` integration & validated 28-task [`contributions/terminal_bench_pack/`](contributions/terminal_bench_pack/) |
| Uncertainty, IRT & Dashboard | [`src/eval_lab/analysis/`](src/eval_lab/analysis/stats.py) | `pass@1`, `pass^k`, cluster-bootstrap 95% CIs, 2×2 ANOVA $\eta^2$, Rasch IRT, static [`dashboard/index.html`](dashboard/index.html) |

## Verified Benchmark & Colab T4 Factorial Summary

- **Pre-Evaluation Audit ([`results/oracle_audit.json`](results/oracle_audit.json)):** `28 / 28` Oracle Gold solved (`100.0%`), `0 / 28` Noop Baseline solved (`0.0%`), `100.0%` mean mutation kill rate across Python, Rust, C++20, and Lean 4 (all verified in GitHub Actions CI, including `--network none` Docker sandboxing).
- **Live 336-Trajectory 2×2 Open-Weight T4 Matrix ([`results/factorial_summary.json`](results/factorial_summary.json)):** `qwen2.5-coder:14b` vs. `qwen2.5-coder:3b` (`Q4_K_M`, Colab Tesla T4) × `codex-harness` vs. `claude-code-harness` (`k=3` seeds `[11, 23, 37]`, `temperature=0.2`, `max_turns=5`):

| Cell | Solved | `pass@1` | Cluster-Boot 95% CI | `pass^3` | Mean Tokens | Mean Latency | Amortized Cost |
|---|---:|---:|---:|---:|---:|---:|---:|
| `qwen2.5-coder:14b \| codex-harness` | **21 / 84** | **25.00%** | `[10.71, 40.48]%` | **17.86%** | `10,056.8` | `137.90s` | `$0.3378` |
| `qwen2.5-coder:14b \| claude-code-harness` | **18 / 84** | **21.43%** | `[9.52, 35.71]%` | **10.71%** | `9,710.9` | `91.18s` | `$0.3199` |
| `qwen2.5-coder:3b \| codex-harness` | `2 / 84` | `2.38%` | `[0.00, 7.14]%` | `0.00%` | `10,891.7` | `88.61s` | `$0.1309` |
| `qwen2.5-coder:3b \| claude-code-harness` | `1 / 84` | `1.19%` | `[0.00, 3.57]%` | `0.00%` | `11,462.4` | `83.45s` | `$0.1369` |

- **Model vs. Harness Decomposition:** Model scaling contributes **`+21.43 pp`** (`95% CI [8.91, 35.13]`, paired permutation $p = 0.0035$, $\eta^2 = 13.42\%$), whereas the harness main effect is `-2.38 pp` (`95% CI [-7.74, 1.79]`, $p = 0.4718$, $\eta^2 = 0.17\%$), with `task_difficulty` ($\eta^2 = 43.19\%$) and stochastic variance ($\eta^2 = 43.19\%$) dominating.
- **Commercial CLI Configs:** Pinned commercial evaluation configs (`configs/codex_vs_claude_commercial.yaml`, `configs/harnesses.lock.yaml`) are provided for API-key reproduction but were not invoked against paid proprietary endpoints.

See [`docs/BENCHMARK_SPEC.md`](docs/BENCHMARK_SPEC.md), [`docs/CONTRIBUTION_GUIDE.md`](docs/CONTRIBUTION_GUIDE.md), [`docs/EVALUATION_REPORT.md`](docs/EVALUATION_REPORT.md), and [`dashboard/index.html`](dashboard/index.html).
