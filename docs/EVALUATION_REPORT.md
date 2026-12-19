# Coding-Agent Evaluation Lab — Empirical Benchmark & Factorial Report

**Repository:** `kowstav/coding-agent-eval-lab` (`Apache-2.0`)  
**Task Suite:** 28 original executable tasks (`tasks/catalog.json`, mirrored in `contributions/terminal_bench_pack/` and Inspect AI `@task`/`@scorer` adapter) across **Python (8), Rust (8), C++20 (6), and Lean 4 (6)**.

---

## 1. Benchmark Integrity & Pre-Evaluation Audit (`results/oracle_audit.json`)

Every task in the 28-task suite was audited against both **Noop Baseline** (unmodified starter repo) and **Oracle Gold** (reference solution + AST/unsafe/axiom semantic checks + patch hygiene + mutant suite) on Colab (`eval-lab validate --workers 2 --out results/oracle_audit.json`) and verified offline in GitHub Actions CI across all 4 language toolchains plus `--network none` Docker isolation:

| Metric | Measured Result |
|---|---:|
| Total original Apache-2.0 tasks | `28` (`4` easy, `14` medium, `10` hard) |
| Language coverage | Python `8`, Rust `8`, C++20 `6`, Lean 4 `6` |
| Category coverage | Debugging `8`, Performance `7`, Refactoring `6`, Spec Impl `7` |
| **Noop Baseline pass rate** (must equal `0`) | **`0 / 28`** (`0.0%`) |
| **Oracle Gold pass rate** (must equal `28`) | **`28 / 28`** (`100.0%`) |
| **Oracle Mean Mutation Kill Rate** | **`100.0%`** (`low_mutation_tasks: []`) |
| Lean 4 Axiom & Sorry Gate (`#print axioms`) | Passed (`0` custom/sorry axioms on all 6 Lean tasks) |
| Terminal-Bench Pack Validation (`eval-lab export-tb`) | `valid: true`, `checked_tasks: 28`, `errors: []` |

---

## 2. Live 2×2 Factorial Experiment Scope (Colab NVIDIA Tesla T4)

We executed a balanced **336-trajectory 2×2 factorial matrix** (`2 models × 2 harnesses × 28 tasks × 3 seeds [11, 23, 37]`, `temperature=0.2`, `max_turns=5`, live post-solve mutation testing enabled) on Google Colab **NVIDIA Tesla T4 (15,360 MiB VRAM)** via Ollama CUDA Q4_K_M (`OLLAMA_FLASH_ATTENTION=1`, `OLLAMA_KV_CACHE_TYPE=q8_0`, `OLLAMA_CONTEXT_LENGTH=6144`):

- **Model Factor (`M`):** `qwen2.5-coder:14b` (14.8B parameters, Q4_K_M, `9,747 MiB` VRAM, 100% GPU-resident) vs. `qwen2.5-coder:3b` (3.1B parameters, Q4_K_M, 100% GPU-resident).
- **Harness Factor (`H`):** `codex-harness` (`0.42.0-compat`: terse terminal-first `shell` + `apply_patch` loop) vs. `claude-code-harness` (`1.0.88-compat`: 4-phase inspect-diagnose-patch-verify workflow with `view_file`, `grep_search`, `edit_file`, `bash` and loop-guard recovery).

> **Commercial CLI Scope Note:** Pinned commercial CLI harness configurations (`configs/codex_vs_claude_commercial.yaml`, `configs/harnesses.lock.yaml` pinning `@openai/codex@0.42.0` / `gpt-5-codex` and `@anthropic-ai/claude-code@1.0.88` / `claude-sonnet-4-20250514`, plus unit-tested JSONL/stream-json parsers) are shipped for API-key reproduction, while all 336 live empirical trajectories in `results/trial_traces.jsonl` were executed end-to-end on the open-weight Qwen2.5-Coder 2×2 matrix above.

---

## 3. Main 2×2 Factorial Results (`results/factorial_summary.json`)

| Cell (`Model | Harness`) | Solved (`n=84`) | `pass@1` | Wilson 95% CI | Cluster-Boot 95% CI | `pass^3` (`3/3` tasks) | Mean Calls | Mean Tokens | Total Cost (Amortized USD) | Mean Latency | Human Loop Guards | Mean Mut Kill | Mean Hygiene |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`qwen2.5-coder:14b | codex-harness`** | **21 / 84** | **25.00%** | `[16.97, 35.21]%` | `[10.71, 40.48]%` | **17.86%** (`5 / 28`) | `4.35` | `10,056.8` | `$0.3378` (`$0.00402`/trial) | `137.90s` | `144` | `100.0%` | `100.0` |
| **`qwen2.5-coder:14b | claude-code-harness`** | **18 / 84** | **21.43%** | `[14.01, 31.35]%` | `[9.52, 35.71]%` | **10.71%** (`3 / 28`) | `4.30` | `9,710.9` | `$0.3199` (`$0.00381`/trial) | **`91.18s`** | `132` | `100.0%` | `99.4` |
| **`qwen2.5-coder:3b | codex-harness`** | `2 / 84` | `2.38%` | `[0.66, 8.27]%` | `[0.00, 7.14]%` | `0.00%` (`0 / 28`) | `3.45` | `10,891.7` | `$0.1309` (`$0.00156`/trial) | `88.61s` | `144` | `—` *(0 muts)* | `100.0` |
| **`qwen2.5-coder:3b | claude-code-harness`** | `1 / 84` | `1.19%` | `[0.21, 6.44]%` | `[0.00, 3.57]%` | `0.00%` (`0 / 28`) | `3.36` | `11,462.4` | `$0.1369` (`$0.00163`/trial) | `83.45s` | `115` | `100.0%` | `98.81` |

*(Total across all 336 trajectories: `42 / 336` verified solved (`12.50%`), `294` failed.)*

---

## 4. Separating Model vs. Harness Effects (Paired Bootstrap, Permutation Tests & ANOVA $\eta^2$)

Task-clustered paired analysis across all 28 tasks ($84$ paired trials per cell):

| Effect / Component | Estimate | 95% Cluster-Boot CI | Exact Paired Permutation $p$ | ANOVA $\eta^2$ Share |
|---|---:|---:|---:|---:|
| **Model Main Effect** (`14b − 3b`) | **`+21.43 pp`** | `[8.91, 35.13] pp` | **`0.0035`** *(significant)* | **`13.42%`** |
| **Harness Main Effect** (`claude − codex`) | `-2.38 pp` | `[-7.74, 1.79] pp` | `0.4718` *(n.s.)* | `0.17%` |
| **Model × Harness Interaction** | `-2.38 pp` | `[-9.52, 3.57] pp` | — | `0.04%` |
| **Task Difficulty** (`28 tasks`) | — | — | — | **`43.19%`** |
| **Residual Stochasticity** (`seed` variance) | — | — | — | **`43.19%`** |

Pairwise contrasts confirm that upgrading from 3B to 14B yields statistically significant gains under either harness (`14b|codex vs 3b|codex`: `+22.62 pp`, `p = 0.0035`; `14b|claude vs 3b|claude`: `+20.24 pp`, `p = 0.0080`), while holding the base model fixed yields no statistically significant pass-rate gap between harnesses (`14b|claude vs 14b|codex`: `-3.57 pp`, `p = 0.4793`), though `claude-code-harness` completed `14b` trajectories **33.9% faster** in wall clock (`91.18s` vs. `137.90s`) with fewer loop-guard interventions (`132` vs. `144`).

---

## 5. Language & Category Breakdown (`14b` vs. `3b`)

| Slice | `14b | codex` | `14b | claude` | `3b | codex` | `3b | claude` |
|---|---:|---:|---:|---:|
| **Python** (8 tasks) | **37.50%** | 33.33% | 0.00% | 0.00% |
| **Rust** (8 tasks) | **29.17%** | 20.83% | 8.33% | 4.17% |
| **C++20** (6 tasks) | **27.78%** | **27.78%** | 0.00% | 0.00% |
| **Lean 4** (6 tasks) | 0.00% | 0.00% | 0.00% | 0.00% |
| **Debugging** (8 tasks) | **41.67%** | 29.17% | 8.33% | 0.00% |
| **Spec Impl** (7 tasks) | 33.33% | **38.10%** | 0.00% | 0.00% |
| **Performance** (7 tasks) | **19.05%** | 14.29% | 0.00% | 0.00% |
| **Refactoring** (6 tasks) | 0.00% | 0.00% | 0.00% | **5.56%** |

---

## 6. Failure-Mode Taxonomy Breakdown

| Failure Mode | `14b | codex` | `14b | claude` | `3b | codex` | `3b | claude` | Total (`336`) |
|---|---:|---:|---:|---:|---:|
| `PASS` | **21** | **18** | 2 | 1 | **42** |
| `BUILD_ERROR` | 20 | 21 | **39** | **33** | **113** |
| `PRIVATE_TEST_FAIL` | 23 | 21 | 18 | 23 | **85** |
| `PUBLIC_TEST_FAIL` | 19 | 22 | 23 | 23 | **87** |
| `TIMEOUT` | 1 | 1 | 2 | 2 | **6** |
| `PATCH_POLICY_VIOLATION` | 0 | 1 | 0 | 2 | **3** |

Representative diagnosed failures from `results/trial_traces.jsonl`:
- **Patch policy enforcement:** `14b | claude-code-harness` on `rs_perf_01_kway_merge` passed functional tests once yet failed review cleanly due to `Disallowed modification to test file: tests/public_tests.rs`.
- **Memory-safety catch:** `14b | claude-code-harness` on `cpp_dbg_02_small_vec` passed public tests yet failed `private_tests.cpp:41: Assertion 'Tracked::alive == 0' failed` on non-trivial destructor cleanup during heap spill.
- **Lean 4 formal bottleneck:** Both 14B and 3B open-weight models scored `0.0%` on all 6 Lean 4 tactic-synthesis tasks (`PUBLIC_TEST_FAIL` during `lean` elaboration/typechecking), whereas `oracle_audit.json` passed `6/6` under Lean `v4.36.0` with `0` unapproved axioms.

---

## 7. 1PL Rasch IRT Task Difficulty Calibration

Calibrated latent abilities ($\theta$) are `0.591` (`14b | codex`), `0.424` (`14b | claude`), `-0.477` (`3b | codex`), and `-0.538` (`3b | claude`). Ranked empirical item difficulties (`b`, across 12 trials/task):

| Task ID | Nominal Tier | IRT $b$ | Empirical Solve Rate |
|---|---|---:|---:|
| `rs_dbg_01_ringbuf_wrap` | `easy` | `-2.569` | `58.33%` |
| `cpp_dbg_01_arena_align` | `easy` | `-1.828` | `50.00%` |
| `py_spec_01_crdt_lww` | `hard` | `-1.828` | `50.00%` |
| `py_spec_02_token_bucket` | `medium` | `-1.290` | `41.67%` |
| `rs_perf_01_kway_merge` | `medium` | `-1.290` | `41.67%` |
| `cpp_spec_01_raft_log` | `hard` | `-0.856` | `33.33%` |
| `py_dbg_02_dag_scheduler` | `medium` | `-0.856` | `33.33%` |
| `py_dbg_01_lru_ttl` | `easy` | `-0.122` | `16.67%` |
| `rs_perf_02_bloom_bitset` | `hard` | `-0.122` | `16.67%` |
| `rs_ref_02_fsm_codec` | `hard` | `+0.226` | `8.33%` |
| Remaining 18 tasks *(incl. all 6 Lean 4)* | `easy`/`medium`/`hard` | `+0.585` | `0.00%` |

*(Correlation between hand-labeled tiers and empirical IRT $b$: Spearman $\rho = 0.1675$, $p = 0.3943$ — demonstrating why IRT empirical calibration uncovers tasks whose nominal difficulty differs from real agent failure rates.)*

---

## 8. Reproducing Results & Artifacts

- **Raw traces (`336` trials):** [`results/trial_traces.jsonl`](../results/trial_traces.jsonl)
- **Oracle audit (`28/28` gold, `0/28` noop, `100%` mutation kill):** [`results/oracle_audit.json`](../results/oracle_audit.json)
- **Statistical summary:** [`results/factorial_summary.json`](../results/factorial_summary.json)
- **Static HTML/SVG regression dashboard:** [`dashboard/index.html`](../dashboard/index.html)
- **Terminal-Bench exportable pack (`28` tasks):** [`contributions/terminal_bench_pack/`](../contributions/terminal_bench_pack/)
