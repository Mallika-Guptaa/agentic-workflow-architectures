#!/usr/bin/env bash
set -euo pipefail
ROOT="${HPC_PACKAGE_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
export HPC_PACKAGE_ROOT="$ROOT"
source "$ROOT/hpc/site.env"
if [[ -n "${PYTHON_MODULE:-}" ]]; then
  if ! type module >/dev/null 2>&1; then
    echo "The requested Python module is unavailable. Load your site environment first." >&2
    exit 2
  fi
  module load "$PYTHON_MODULE"
fi
# All installations/caches stay beside this package in hpc-share, not in home.
export HPC_WORK_ROOT="${HPC_WORK_ROOT:-$ROOT/runtime}"
export HPC_MODEL_CACHE="${HPC_MODEL_CACHE:-$HPC_WORK_ROOT/models}"
export HF_HOME="$HPC_WORK_ROOT/cache/huggingface"
export TORCH_HOME="$HPC_WORK_ROOT/cache/torch"
export XDG_CACHE_HOME="$HPC_WORK_ROOT/cache/xdg"
export PIP_CACHE_DIR="$HPC_WORK_ROOT/cache/pip"
export MPLCONFIGDIR="$HPC_WORK_ROOT/cache/matplotlib"
export TMPDIR="$HPC_WORK_ROOT/tmp"
export PYTHONNOUSERSITE=1
export TOKENIZERS_PARALLELISM=false
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-$CPUS}"
export MKL_NUM_THREADS="$OMP_NUM_THREADS"
export MPLBACKEND=Agg
VENV="$HPC_WORK_ROOT/venv"
mkdir -p "$ROOT/logs" "$ROOT/results" "$TMPDIR" "$HPC_MODEL_CACHE" "$PIP_CACHE_DIR" "$MPLCONFIGDIR"

# Prefer GPU libraries installed in this environment.
for task_cuda_lib in "$VENV"/lib/python*/site-packages/nvidia/*/lib; do
  if [[ -d "$task_cuda_lib" ]]; then
    export LD_LIBRARY_PATH="$task_cuda_lib:${LD_LIBRARY_PATH:-}"
  fi
done
