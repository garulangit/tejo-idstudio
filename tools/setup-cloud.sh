#!/usr/bin/env bash
# Setup provisioned by the cloud environment, also works in a new Linux checkout.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m venv .venv
PY=.venv/bin/python
"$PY" -m pip install -r requirements-kit.txt
if [[ -f requirements-dev.txt ]]; then "$PY" -m pip install -r requirements-dev.txt; fi
if [[ -f frontend/package-lock.json ]]; then npm --prefix frontend ci; fi
"$PY" tools/check_kit.py
if [[ -x /usr/bin/chromium ]]; then
  /usr/bin/chromium --version
elif [[ -f frontend/node_modules/.bin/playwright ]]; then
  (cd frontend && npx --no-install playwright install chromium) || echo 'Ulangi instalasi browser di runner Windows sebelum pengujian E2E.'
fi
