#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_PORT="${BACKEND_PORT:-8000}"
FRONTEND_PORT="${FRONTEND_PORT:-5173}"
PID_FILE="${ROOT_DIR}/.stack.pids"

stop_pid() {
  local pid="$1"
  local name="$2"

  if [[ -z "${pid}" ]] || ! kill -0 "${pid}" 2>/dev/null; then
    return 0
  fi

  echo "🛑 Stopping ${name} (PID: ${pid})..."
  kill -TERM "${pid}" 2>/dev/null || true

  for _ in {1..15}; do
    if ! kill -0 "${pid}" 2>/dev/null; then
      echo "✅ ${name} stopped."
      return 0
    fi
    sleep 1
  done

  echo "⚠️ ${name} did not stop gracefully. Forcing kill..."
  kill -KILL "${pid}" 2>/dev/null || true
  sleep 1

  if kill -0 "${pid}" 2>/dev/null; then
    echo "❌ Failed to stop ${name} (PID: ${pid})."
    return 1
  fi

  echo "✅ ${name} force-stopped."
  return 0
}

pids_from_port() {
  local port="$1"
  if command -v lsof >/dev/null 2>&1; then
    lsof -iTCP:"${port}" -sTCP:LISTEN -t 2>/dev/null || true
  else
    ss -ltnp 2>/dev/null | grep ":${port} " | sed -E 's/.*pid=([0-9]+).*/\1/' | tr '\n' ' '
  fi
}

BACKEND_PID=""
FRONTEND_PID=""

if [[ -f "${PID_FILE}" ]]; then
  # shellcheck disable=SC1090
  source "${PID_FILE}" || true
fi

stop_pid "${FRONTEND_PID:-}" "Frontend" || true
stop_pid "${BACKEND_PID:-}" "Backend" || true

# Fallback by port in case PID file is missing/stale
for pid in $(pids_from_port "${FRONTEND_PORT}"); do
  stop_pid "${pid}" "Frontend(port ${FRONTEND_PORT})" || true
done
for pid in $(pids_from_port "${BACKEND_PORT}"); do
  stop_pid "${pid}" "Backend(port ${BACKEND_PORT})" || true
done

rm -f "${PID_FILE}"

echo "✅ Stop operation completed."
