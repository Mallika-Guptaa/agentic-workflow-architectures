#!/usr/bin/env bash
#SBATCH --job-name=qwen-construct
set -euo pipefail
: "${HPC_PACKAGE_ROOT:?Submit with bash hpc/submit_construct.sh}"
source "$HPC_PACKAGE_ROOT/hpc/common.sh"
[[ -x "$VENV/bin/python" ]] || { echo "Prepare the GPU environment first." >&2; exit 2; }
[[ -x "$HPC_WORK_ROOT/science-venv/bin/python" ]] || { echo "Missing runtime/science-venv." >&2; exit 2; }
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export SCIENCE_PYTHON="$HPC_WORK_ROOT/science-venv/bin/python"
"$VENV/bin/python" "$ROOT/verify_package.py" --site-config-edited
"$VENV/bin/python" "$ROOT/hpc/preflight.py" --gpu --require-model --output "$ROOT/results/preflight-${SLURM_JOB_ID}.json"
# CONSTRUCT_ARGS: extra arguments, e.g. --agent-rounds 16 or --tasks L1-B:case30:clean
read -r -a extra <<< "${CONSTRUCT_ARGS:-}"
"$VENV/bin/python" -u "$ROOT/hpc/run_construct.py" --cache "$HPC_MODEL_CACHE" --output "$ROOT/results/construct-${SLURM_JOB_ID}" "${extra[@]}"
