#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT="${PORT:-8000}"
PID_FILE="${ROOT_DIR}/.app.pid"

stop_pid() {
  local pid="$1"

  if ! kill -0 "${pid}" 2>/dev/null; then
    return 1
  fi

  echo "🛑 Stopping app process (PID: ${pid})..."
  kill -TERM "${pid}" 2>/dev/null || true

  for _ in {1..15}; do
    if ! kill -0 "${pid}" 2>/dev/null; then
      return 0
    fi
    sleep 1
  done

  echo "⚠️ Graceful stop timed out, forcing kill..."
  kill -KILL "${pid}" 2>/dev/null || true
  sleep 1

  if kill -0 "${pid}" 2>/dev/null; then
    return 1
  fi

  return 0
}

STOPPED=false

if [[ -f "${PID_FILE}" ]]; then
  PID="$(cat "${PID_FILE}")"
  if [[ -n "${PID}" ]] && stop_pid "${PID}"; then
    STOPPED=true
  fi
  rm -f "${PID_FILE}"
fi

if [[ "${STOPPED}" == false ]]; then
  echo "ℹ️ PID file not usable. Searching for uvicorn app process on port ${PORT}..."
  PIDS=""

  if command -v lsof >/dev/null 2>&1; then
    PIDS="$(lsof -iTCP:"${PORT}" -sTCP:LISTEN -t 2>/dev/null || true)"
  fi

  if [[ -z "${PIDS}" ]]; then
    PIDS="$(pgrep -f "uvicorn app.main:app.*--port ${PORT}" || true)"
  fi

  if [[ -z "${PIDS}" ]]; then
    echo "✅ No running app process found on port ${PORT}."
    exit 0
  fi

  for pid in ${PIDS}; do
    stop_pid "${pid}" || true
  done
fi

if command -v lsof >/dev/null 2>&1 && lsof -iTCP:"${PORT}" -sTCP:LISTEN -t >/dev/null 2>&1; then
  echo "⚠️ A process is still listening on port ${PORT}."
  exit 1
fi

echo "✅ App stopped successfully."
