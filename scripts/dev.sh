#!/usr/bin/env bash
# 同时启动前后端开发服务。Ctrl+C 结束。
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cleanup() {
  [[ -n "${BACK_PID:-}" ]] && kill "$BACK_PID" 2>/dev/null || true
  [[ -n "${WEB_PID:-}" ]] && kill "$WEB_PID" 2>/dev/null || true
}
trap cleanup EXIT

echo "启动后端 → http://127.0.0.1:8000"
(cd "$ROOT/backend" && python -m uvicorn app.main:app --reload --port 8000) &
BACK_PID=$!

echo "启动前端 → http://127.0.0.1:5173"
(cd "$ROOT/web" && npm run dev) &
WEB_PID=$!

wait
