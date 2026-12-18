#!/usr/bin/env bash
set -euo pipefail
cp -r /tests/* /app/private_tests/ 2>/dev/null || true
g++ -std=c++20 -O2 -Iinclude private_tests/private_tests.cpp -o build_priv && ./build_priv
