#!/usr/bin/env bash
# Usage: bash hpc/submit_construct.sh [TIME] [extra run_construct.py args...]
#   bash hpc/submit_construct.sh 02:00:00
#   bash hpc/submit_construct.sh 02:00:00 --agent-rounds 16
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/common.sh"
time_limit="${1:-02:00:00}"; shift || true
export CONSTRUCT_ARGS="$*"
args=(--parsable --export=ALL --chdir="$ROOT" --nodes=1 --ntasks=1 --output="$ROOT/logs/%x-%j.out" --error="$ROOT/logs/%x-%j.err"
      --partition="$GPU_PARTITION" --gres="gpu:$GPUS" --cpus-per-task="$CPUS" --mem="$MEMORY" --time="$time_limit")
[[ -n "$ACCOUNT" ]] && args+=(--account="$ACCOUNT")
[[ -n "$GPU_CONSTRAINT" ]] && args+=(--constraint="$GPU_CONSTRAINT")
job="$(sbatch "${args[@]}" "$ROOT/hpc/construct.sbatch")"
echo "Construction job: ${job%%;*}  (args: ${CONSTRUCT_ARGS:-default smoke})"
