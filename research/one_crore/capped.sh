#!/bin/bash
# Runs a command in its own memory-capped group, so a runaway job is killed alone and never takes the machine down.
# On 2026-12-26 an uncapped 40-worker run exhausted 62 GB and the kernel killed tmux sessions of two users.
#   ./capped.sh 20G python overlay.py
set -euo pipefail
M=$1; shift
exec systemd-run --user --scope --quiet -p MemoryMax="$M" -p MemorySwapMax=0 -p OOMPolicy=kill nice -n 10 "$@"
