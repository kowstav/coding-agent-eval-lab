# Benchmark Specification

## 1. Design Principles
- **Multi-Language & Multi-Category Coverage**: `28` original Apache-2.0 executable tasks spanning **Python (8)**, **Rust (8)**, **C++20 (6)**, and **Lean 4 (6)** across `debugging` (7), `performance` (7), `refactoring` (6), and `spec_impl` (8).
- **Private Test Isolation & Offline Execution**: Agents receive only `starter/` (git-initialized at commit `base`) plus `public_test_cmd`. Private suites under `private_tests/` (and `Verify.lean` in Lean tasks) are mounted strictly post-agent execution, inside `--network none` Docker containers or CPU/time-bounded workspaces.
- **Beyond Exit Codes**:
  1. **Semantic Verification** (`src/eval_lab/verification/semantic.py`): Python AST ban on `eval`/`exec`/`ctypes`; Rust `#[ignore]` and unapproved `unsafe` ban; C++ pragma-optimization bypass check; Lean 4 `Verify.lean` signature typecheck + `#print axioms` purity (`propext`, `Classical.choice`, `Quot.sound` only, `sorryAx` forbidden).
  2. **Mutation Testing** (`src/eval_lab/verification/mutation.py`): Injects concrete semantic mutants (`mutations.json`) into passing workspaces to verify private test strength.
  3. **Automated Patch Review** (`src/eval_lab/verification/patch_review.py`): Enforces `forbid_public_test_edits`, checks diff footprint, and computes patch hygiene scores (`0..100`).
- **Model vs. Harness Separation**: A 2×2 factorial design crosses candidate coding models (`Qwen/Qwen2.5-Coder-3B-Instruct`, `Qwen/Qwen2.5-Coder-1.5B-Instruct`, or commercial `gpt-5-codex` vs `claude-sonnet-4-20250514`) with pinned `codex-harness` (`@openai/codex@0.42.0` protocol/CLI) vs `claude-code-harness` (`@anthropic-ai/claude-code@1.0.88` protocol/CLI) across `k=3` repeated trials per task (`pass@1`, `pass^k`, cluster-bootstrap 95% CIs, ANOVA variance decomposition $\eta^2$, and 1PL Rasch IRT difficulty $b_i$).
