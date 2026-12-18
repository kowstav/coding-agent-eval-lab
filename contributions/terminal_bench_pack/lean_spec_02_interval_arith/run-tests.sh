#!/usr/bin/env bash
set -euo pipefail
cp -r /tests/* /app/private_tests/ 2>/dev/null || true
python3 private_tests/check_lean.py
