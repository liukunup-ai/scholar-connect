#!/usr/bin/env bash

set -euo pipefail

if [ ! -d "frontend" ]; then
  echo "[setup] Please run from the repository root (frontend/ directory not found)." >&2
  exit 1
fi

echo "Installing frontend dependencies..."
(cd frontend && npm install)
