#!/bin/bash
# The single final run (DESIGN.md, B3). Refuses to run twice or from an uncommitted tree.
set -euo pipefail
cd "$(dirname "$0")"
PY=/home/qa/runtime/.venv/bin/python
[ -e out/FINAL_RUN.json ] && { echo "final run already done"; exit 1; }
[ -z "$(git status --porcelain -- '*.py' '*.sh' '*.md')" ] || { echo "uncommitted changes"; exit 1; }
git describe --exact-match --tags HEAD
export ONE_CRORE_FINAL=1
printf '{"commit": "%s", "tag": "%s", "started": "%s"}\n' "$(git rev-parse HEAD)" "$(git describe --tags)" "$(date -u +%FT%TZ)" > out/FINAL_RUN.json
$PY -W ignore run_equity.py
$PY -W ignore run_derivatives.py
$PY -W ignore kills_derivatives.py > out/final_kills_derivatives.txt
$PY -W ignore kills_all.py > out/final_kills.txt
$PY -W ignore evaluate.py > out/final_evaluate.txt
$PY -W ignore report_equity.py > out/final_report_equity.txt
$PY -W ignore report_derivatives.py > out/final_report_derivatives.txt
find out -newer out/FINAL_RUN.json -type f \( -name '*.csv' -o -name '*.txt' -o -name '*.parquet' \) | sort | xargs sha256sum > out/FINAL_RUN.sha256
echo "finished $(date -u +%FT%TZ)"
