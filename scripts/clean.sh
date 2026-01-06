#!/usr/bin/env bash

set -euo pipefail

# Stop docker compose stack if available (best-effort)
if command -v docker-compose >/dev/null 2>&1; then
  docker-compose down -v --remove-orphans || true
elif command -v docker >/dev/null 2>&1; then
  docker compose down -v --remove-orphans || true
fi

# Remove Python bytecode caches
if [ -d "backend" ]; then
  find backend -type d -name "__pycache__" -prune -exec rm -rf {} + 2>/dev/null || true
fi

# Remove backend virtual environment (uv default)
if [ -d "backend/.venv" ]; then
  rm -rf backend/.venv
fi

# Clean frontend artifacts
if [ -d "frontend/dist" ]; then
  rm -rf frontend/dist
fi

if [ -d "frontend/node_modules" ]; then
  rm -rf frontend/node_modules
fi

echo "[clean] Done."