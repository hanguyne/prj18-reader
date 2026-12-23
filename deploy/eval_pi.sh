#!/usr/bin/env bash
# eval_pi.sh - accuracy and latency tables of all captures made with
#   bash deploy/run_pi.sh --bench 5 --page <page>
# See eval/eval_device.py and docs/huong-dan-chay.md.
set -euo pipefail
cd "$(dirname "$0")/.."
exec .venv/bin/python eval/eval_device.py "$@"
