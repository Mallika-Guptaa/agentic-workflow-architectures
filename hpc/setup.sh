#!/usr/bin/env bash
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/common.sh"
if [[ -z "${PYTHON_BIN:-}" ]]; then
  for name in python3.12 python3.11 python3.13 python3; do
    if command -v "$name" >/dev/null 2>&1 && "$name" -c 'import sys;sys.exit(0 if (3,11)<=sys.version_info[:2]<(3,14) else 1)'; then
      PYTHON_BIN="$(command -v "$name")"
      break
    fi
  done
fi
if [[ -z "${PYTHON_BIN:-}" ]]; then
  echo "Python 3.11–3.13 is required (3.12 recommended). Set PYTHON_MODULE or PYTHON_BIN in hpc/site.env." >&2
  exit 2
fi
"$PYTHON_BIN" -c 'import sys; assert (3,11)<=sys.version_info[:2]<(3,14), "Python 3.11–3.13 required"'
"$PYTHON_BIN" "$ROOT/verify_package.py" --site-config-edited
# The model check works before installing any inference dependencies.
(cd "$ROOT/architecture" && "$PYTHON_BIN" -m pilot.qwen_model --cache "$HPC_MODEL_CACHE")
"$PYTHON_BIN" -m venv "$VENV"
"$VENV/bin/python" -m pip install --upgrade pip setuptools wheel
"$VENV/bin/python" -m pip install --prefer-binary -e "${ROOT}/architecture[qwen,plots]"
"$VENV/bin/python" -m pip check
"$VENV/bin/python" -m pip list --format=json > "$HPC_WORK_ROOT/installed-packages.json"
(cd "$ROOT/architecture" && "$VENV/bin/python" -m unittest discover -s tests -q)
(cd "$ROOT/architecture" && "$VENV/bin/python" -m pilot.qwen_model --cache "$HPC_MODEL_CACHE" --download)
"$VENV/bin/python" "$ROOT/hpc/preflight.py" --require-model --output "$HPC_WORK_ROOT/prepared.json"
echo "Preparation complete. Environment and verified model cache are in $HPC_WORK_ROOT"
