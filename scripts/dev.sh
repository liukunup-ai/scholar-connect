#!/usr/bin/env bash

set -euo pipefail

if [ ! -d "backend" ] || [ ! -d "frontend" ]; then
  echo "[dev] Please run from the repository root (backend/ and frontend/ must exist)." >&2
  exit 1
fi

# Start frontend in background
( cd frontend && npm run dev ) &
FRONTEND_PID=$!

cleanup() {
  kill "$FRONTEND_PID" 2>/dev/null || true
}

trap cleanup INT TERM

# Start dependencies and auxiliary services
# We exclude 'frontend' to run it locally
docker compose up -d postgres redis rustfs mailcatcher worker beat

# Explicitly run prestart to ensure database migrations/initialization complete
docker compose up prestart

# Start backend with docker compose watch
# Note: This runs in the foreground
docker compose watch backend