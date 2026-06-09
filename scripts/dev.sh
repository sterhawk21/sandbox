#!/usr/bin/env bash
# Run the hub agent (backend) and the Vite dev server (frontend) together.
# Ctrl-C stops both.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cleanup() { kill 0 2>/dev/null || true; }
trap cleanup EXIT INT TERM

echo "→ backend  http://127.0.0.1:8000"
(
  cd "$ROOT/backend"
  [ -d .venv ] && source .venv/bin/activate
  exec uvicorn hub.main:app --reload
) &

echo "→ frontend http://localhost:5173"
(
  cd "$ROOT/frontend"
  exec npm run dev
) &

wait
