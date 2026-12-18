#!/usr/bin/env bash
set -euo pipefail
cp -r /tests/* /app/private_tests/ 2>/dev/null || true
cp private_tests/private_tests.rs tests/private_eval_suite.rs && cargo test --release --offline --test private_eval_suite
