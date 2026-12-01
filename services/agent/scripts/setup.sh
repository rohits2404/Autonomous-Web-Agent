#!/usr/bin/env bash
# Create local venv and install the agent package (avoids PEP 668 system Python errors).
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ -n "${CONDA_DEFAULT_ENV:-}" ]] && [[ "${CONDA_DEFAULT_ENV}" != "" ]]; then
  echo "Tip: run 'conda deactivate' if pip still targets the wrong Python."
fi

if [[ ! -d .venv ]]; then
  python3 -m venv .venv
  echo "Created .venv"
fi

# shellcheck source=/dev/null
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e .
playwright install chromium

echo ""
echo "Done. Activate before every session:"
echo "  source services/agent/.venv/bin/activate"