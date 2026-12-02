#!/usr/bin/env bash
#SBATCH --job-name=qwen-prepare
set -euo pipefail
: "${HPC_PACKAGE_ROOT:?Submit with bash hpc/submit.sh prepare}"
bash "$HPC_PACKAGE_ROOT/hpc/setup.sh"
