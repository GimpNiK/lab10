#!/usr/bin/env bash
set -euo pipefail

DEFAULT_HOST="$(awk '/^nameserver /{print $2; exit}' /etc/resolv.conf 2>/dev/null || echo localhost)"
HOST="${HOST:-$DEFAULT_HOST}"

FASTAPI_PORT="${FASTAPI_PORT:-8000}"
GIN_PORT="${GIN_PORT:-8081}"
FASTAPI_PATH="${FASTAPI_PATH:-/api/echo}"
GIN_PATH="${GIN_PATH:-/api/echo}"

MSG="${MSG:-bench_from_wsl}"
DURATION="${DURATION:-10s}"
THREADS="${THREADS:-4}"
CONNECTIONS="${CONNECTIONS:-50}"

FASTAPI_URL="http://${HOST}:${FASTAPI_PORT}${FASTAPI_PATH}?msg=${MSG}"
GIN_URL="http://${HOST}:${GIN_PORT}${GIN_PATH}?msg=${MSG}"

echo "=== WSL benchmark: FastAPI vs Gin ==="
echo "HOST=${HOST}"
echo "FASTAPI_URL=${FASTAPI_URL}"
echo "GIN_URL=${GIN_URL}"
echo "DURATION=${DURATION}, THREADS=${THREADS}, CONNECTIONS=${CONNECTIONS}"
echo

if ! command -v wrk >/dev/null 2>&1; then
  echo "ERROR: wrk not found in PATH"
  exit 1
fi

check_endpoint() {
  local name="$1"
  local url="$2"
  echo "--- Check ${name}: ${url}"
  if command -v curl >/dev/null 2>&1; then
    if curl -fsS "${url}" >/dev/null 2>&1; then
      echo "OK"
    else
      echo "WARN: endpoint not reachable"
    fi
  else
    echo "curl not found, skip precheck"
  fi
  echo
}

run_wrk() {
  local name="$1"
  local url="$2"
  echo "====== ${name} ======"
  echo "wrk -t${THREADS} -c${CONNECTIONS} -d${DURATION} --latency ${url}"
  wrk -t"${THREADS}" -c"${CONNECTIONS}" -d"${DURATION}" --latency "${url}"
  echo
}

check_endpoint "FastAPI" "${FASTAPI_URL}"
check_endpoint "Gin" "${GIN_URL}"

run_wrk "FastAPI" "${FASTAPI_URL}"
run_wrk "Gin" "${GIN_URL}"

echo "Done."

