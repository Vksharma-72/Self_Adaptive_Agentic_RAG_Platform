#!/usr/bin/env bash
set -euo pipefail

echo "▶ Starting full application (backend + frontend)..."

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_PORT="${BACKEND_PORT:-8000}"
FRONTEND_PORT="${FRONTEND_PORT:-5173}"
PID_FILE="${ROOT_DIR}/.stack.pids"
BACKEND_LOG="${ROOT_DIR}/backend.log"
FRONTEND_LOG="${ROOT_DIR}/frontend.log"

activate_env() {
  if [[ -f "${ROOT_DIR}/rag/bin/activate" ]]; then
    # shellcheck disable=SC1091
    source "${ROOT_DIR}/rag/bin/activate"
  elif [[ -f "${ROOT_DIR}/venv/bin/activate" ]]; then
    # shellcheck disable=SC1091
    source "${ROOT_DIR}/venv/bin/activate"
  else
    echo "❌ No virtual environment found. Expected rag/ or venv/."
    exit 1
  fi
}

port_in_use() {
  local port="$1"
  if command -v lsof >/dev/null 2>&1; then
    lsof -iTCP:"${port}" -sTCP:LISTEN -t >/dev/null 2>&1
  else
    ss -ltn 2>/dev/null | grep -q ":${port} "
  fi
}

wait_for_http() {
  local url="$1"
  local service="$2"
  local timeout="${3:-60}"

  for _ in $(seq 1 "${timeout}"); do
    if curl -fsS "${url}" >/dev/null 2>&1; then
      echo "✅ ${service} is running at ${url}"
      return 0
    fi
    sleep 1
  done

  echo "❌ ${service} did not become ready in ${timeout}s"
  return 1
}

if [[ -f "${PID_FILE}" ]]; then
  # shellcheck disable=SC1090
  source "${PID_FILE}" || true
  if [[ -n "${BACKEND_PID:-}" ]] && kill -0 "${BACKEND_PID}" 2>/dev/null; then
    echo "❌ Backend appears already running with PID ${BACKEND_PID}. Run ./stop.sh first."
    exit 1
  fi
  if [[ -n "${FRONTEND_PID:-}" ]] && kill -0 "${FRONTEND_PID}" 2>/dev/null; then
    echo "❌ Frontend appears already running with PID ${FRONTEND_PID}. Run ./stop.sh first."
    exit 1
  fi
  rm -f "${PID_FILE}"
fi

if port_in_use "${BACKEND_PORT}"; then
  echo "❌ Backend port ${BACKEND_PORT} is already in use."
  exit 1
fi
if port_in_use "${FRONTEND_PORT}"; then
  echo "❌ Frontend port ${FRONTEND_PORT} is already in use."
  exit 1
fi

activate_env

if [[ ! -d "${ROOT_DIR}/frontend/node_modules" ]]; then
  echo "📦 Installing frontend dependencies..."
  (cd "${ROOT_DIR}/frontend" && npm install)
fi

echo "🚀 Starting backend (FastAPI) on port ${BACKEND_PORT}..."
nohup uvicorn app.main:app --host 0.0.0.0 --port "${BACKEND_PORT}" > "${BACKEND_LOG}" 2>&1 &
BACKEND_PID=$!

if ! wait_for_http "http://127.0.0.1:${BACKEND_PORT}/openapi.json" "Backend" 60; then
  echo "Check backend logs: ${BACKEND_LOG}"
  kill -TERM "${BACKEND_PID}" 2>/dev/null || true
  exit 1
fi

echo "🚀 Starting frontend (Vite) on port ${FRONTEND_PORT}..."
(
  cd "${ROOT_DIR}/frontend"
  nohup npm run dev -- --host 0.0.0.0 --port "${FRONTEND_PORT}" > "${FRONTEND_LOG}" 2>&1 &
  echo $! > "${ROOT_DIR}/.frontend.tmp.pid"
)
FRONTEND_PID="$(cat "${ROOT_DIR}/.frontend.tmp.pid")"
rm -f "${ROOT_DIR}/.frontend.tmp.pid"

if ! wait_for_http "http://127.0.0.1:${FRONTEND_PORT}" "Frontend" 60; then
  echo "Check frontend logs: ${FRONTEND_LOG}"
  kill -TERM "${FRONTEND_PID}" 2>/dev/null || true
  kill -TERM "${BACKEND_PID}" 2>/dev/null || true
  exit 1
fi

cat > "${PID_FILE}" <<EOF
BACKEND_PID=${BACKEND_PID}
FRONTEND_PID=${FRONTEND_PID}
BACKEND_PORT=${BACKEND_PORT}
FRONTEND_PORT=${FRONTEND_PORT}
EOF

echo
echo "🎉 Full application is running"
echo "Frontend : http://127.0.0.1:${FRONTEND_PORT}"
echo "Backend  : http://127.0.0.1:${BACKEND_PORT}"
echo "API Docs : http://127.0.0.1:${BACKEND_PORT}/docs"
echo
echo "Logs:"
echo "  ${BACKEND_LOG}"
echo "  ${FRONTEND_LOG}"
echo
echo "Stop command: ./stop.sh"