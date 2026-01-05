#!/usr/bin/env bash

set -euo pipefail

if [ ! -d "backend" ] || [ ! -d "frontend" ]; then
  echo "[dev] Please run from the repository root (backend/ and frontend/ must exist)." >&2
  exit 1
fi

# Start backend and frontend in parallel for local development
( cd backend && bash scripts/start-dev.sh ) &
BACKEND_PID=$!

( cd frontend && npm run dev ) &
FRONTEND_PID=$!

cleanup() {
  kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
}

trap cleanup INT TERM

wait "$BACKEND_PID" "$FRONTEND_PID"