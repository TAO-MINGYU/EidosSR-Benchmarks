#!/usr/bin/env bash
# Each solver has its own environment. Process one scalar target at a time.
set -euo pipefail
cd "$(dirname "$0")"
plan=false
for arg in "$@"; do
    if [[ "$arg" == --plan ]]; then plan=true; fi
done
for solver in eidossr pysr operon dsr ai_feynman_2 gplearn tf4sr; do
    budgets=(900)
    case "$solver" in eidossr|pysr|operon|dsr) budgets+=(600 300) ;; esac
    if [[ "$plan" == true ]]; then
        echo "$solver"
        python run.py "$solver" --seconds "${budgets[@]}" "$@"
    else
        ".venvs/$solver/bin/python" run.py "$solver" --seconds "${budgets[@]}" "$@"
    fi
done
