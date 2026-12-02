#!/usr/bin/env bash
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/common.sh"
mode="${1:-smoke}"
case "$mode" in prepare|smoke|matrix) ;; *) echo "Usage: bash hpc/submit.sh [prepare|smoke|matrix]" >&2; exit 2;; esac
if ! command -v sbatch >/dev/null 2>&1; then
  echo "Slurm is unavailable. On the OSU submit host, run: module load slurm" >&2
  exit 2
fi
base=(--parsable --export=ALL --chdir="$ROOT" --nodes=1 --ntasks=1 --output="$ROOT/logs/%x-%j.out" --error="$ROOT/logs/%x-%j.err")
if [[ -n "$ACCOUNT" ]]; then base+=(--account="$ACCOUNT"); fi
submit_prepare() {
  sbatch "${base[@]}" --partition="$PREP_PARTITION" --cpus-per-task=4 --mem=16G --time="$PREP_TIME" "$ROOT/hpc/prepare.sbatch"
}
if [[ "$mode" == prepare ]]; then
  job="$(submit_prepare)"; echo "Preparation job: ${job%%;*}"; exit 0
fi
if [[ ! -x "$VENV/bin/python" || ! -f "$HPC_WORK_ROOT/prepared.json" ]]; then
  prep="$(submit_prepare)"; prep="${prep%%;*}"
  echo "Preparation job: $prep"
  base+=(--dependency="afterok:$prep" --kill-on-invalid-dep=yes)
fi
export HPC_RUN_MODE="$mode"
time_limit="$SMOKE_TIME"
if [[ "$mode" == matrix ]]; then time_limit="$MATRIX_TIME"; fi
gpu=(--partition="$GPU_PARTITION" --gres="gpu:$GPUS" --cpus-per-task="$CPUS" --mem="$MEMORY" --time="$time_limit")
if [[ -n "$GPU_CONSTRAINT" ]]; then gpu+=(--constraint="$GPU_CONSTRAINT"); fi
job="$(sbatch "${base[@]}" "${gpu[@]}" "$ROOT/hpc/run.sbatch")"
echo "GPU $mode job: ${job%%;*}"
echo "Queued batch jobs continue if you close the laptop. Check with: bash hpc/status.sh"
