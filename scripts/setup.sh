#!/usr/bin/env bash

set -euo pipefail

# Backend dependencies
if [ -d "backend" ]; then
  cd backend
  if command -v uv >/dev/null 2>&1; then
    uv sync
  else
    echo "[setup] 'uv' not found, please install uv and run 'uv sync' in ./backend manually." >&2
  fi
  cd - >/dev/null 2>&1
fi

# Frontend dependencies
if [ -d "frontend" ]; then
  cd frontend
  if command -v npm >/dev/null 2>&1; then
    npm install
  else
    echo "[setup] 'npm' not found, please install Node.js/npm and run 'npm install' in ./frontend manually." >&2
  fi
  cd - >/dev/null 2>&1
fi

echo "[setup] Done."