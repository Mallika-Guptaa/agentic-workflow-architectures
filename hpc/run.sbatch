#!/usr/bin/env bash
#SBATCH --job-name=qwen-workflow
set -euo pipefail
: "${HPC_PACKAGE_ROOT:?Submit with bash hpc/submit.sh smoke or matrix}"
source "$HPC_PACKAGE_ROOT/hpc/common.sh"
: "${HPC_RUN_MODE:?Missing run mode}"
[[ -x "$VENV/bin/python" ]] || { echo "Prepare the environment first." >&2; exit 2; }
# Compute jobs use only the already verified local checkpoint.
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
"$VENV/bin/python" "$ROOT/verify_package.py" --site-config-edited
"$VENV/bin/python" "$ROOT/hpc/preflight.py" --gpu --require-model --output "$ROOT/results/preflight-${SLURM_JOB_ID}.json"
# DOMAINS is an intentionally space-separated list from our editable configuration.
read -r -a domain_args <<< "$DOMAINS"
"$VENV/bin/python" -u "$ROOT/hpc/run_pilot.py" --mode "$HPC_RUN_MODE" --domains "${domain_args[@]}" --repeats "$REPEATS" --cache "$HPC_MODEL_CACHE" --output "$ROOT/results/job-${SLURM_JOB_ID}"
