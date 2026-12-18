#!/usr/bin/env bash
set -euo pipefail
python3 /app/../apply_gold.py /app || python3 apply_gold.py /app
