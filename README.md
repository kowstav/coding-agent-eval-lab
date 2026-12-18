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
| Uncertainty, IRT & Dashboard | [`src/eval_lab/analysis/`](src/eval_lab/analysis/stats.py) | `pass@1`, `pass^k`, cluster-bootstrap 95% CIs, 2×2 ANOVA $\eta^2$, Rasch IRT, static HTML/SVG dashboard |

See [`docs/BENCHMARK_SPEC.md`](docs/BENCHMARK_SPEC.md) and [`docs/CONTRIBUTION_GUIDE.md`](docs/CONTRIBUTION_GUIDE.md) for methodology; [`docs/EVALUATION_REPORT.md`](docs/EVALUATION_REPORT.md) will be populated once the Colab T4 2×2 factorial matrix finishes.
