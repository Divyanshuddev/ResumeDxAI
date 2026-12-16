#!/usr/bin/env bash
set -euo pipefail
set -m

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PG_BIN="/usr/lib/postgresql/16/bin"
PG_DATA="/tmp/resumedxai_pgdata"
PG_LOG="/tmp/resumedxai_pg.log"
PG_PORT=55432

BACKEND_PID=""
FRONTEND_PID=""

cleanup() {
  trap - EXIT INT TERM
  echo ""
  echo "Stopping ResumeDxAI services..."
  for pid in "$FRONTEND_PID" "$BACKEND_PID"; do
    if [[ -n "$pid" ]]; then
      kill -TERM -- -"$pid" 2>/dev/null || kill -TERM "$pid" 2>/dev/null || true
    fi
  done
  sleep 1
  for pid in "$FRONTEND_PID" "$BACKEND_PID"; do
    if [[ -n "$pid" ]]; then
      kill -KILL -- -"$pid" 2>/dev/null || kill -KILL "$pid" 2>/dev/null || true
    fi
  done
  if "$PG_BIN/pg_ctl" -D "$PG_DATA" status >/dev/null 2>&1; then
    "$PG_BIN/pg_ctl" -D "$PG_DATA" stop -m fast >/dev/null 2>&1 || true
  fi
}
trap cleanup EXIT INT TERM

# 1. Start local PostgreSQL only when Neon / remote DATABASE_URL is not configured
USE_REMOTE_DB=false
if [[ -f "$ROOT_DIR/.env.local" ]] && grep -qE '^DATABASE_URL=.*neon\.tech' "$ROOT_DIR/.env.local"; then
  USE_REMOTE_DB=true
  echo "Detected Neon DATABASE_URL in .env.local — skipping local PostgreSQL startup."
fi

if [[ "$USE_REMOTE_DB" == "false" ]]; then
  if [[ ! -f "$PG_DATA/PG_VERSION" ]]; then
    echo "Initializing PostgreSQL 16 data directory at $PG_DATA..."
    mkdir -p "$PG_DATA"
    "$PG_BIN/initdb" -D "$PG_DATA" -U postgres -A trust >/dev/null
    echo "port = $PG_PORT" >> "$PG_DATA/postgresql.conf"
    echo "unix_socket_directories = '/tmp'" >> "$PG_DATA/postgresql.conf"
  fi

  if ! pg_isready -h /tmp -p "$PG_PORT" >/dev/null 2>&1 && ! pg_isready -h 127.0.0.1 -p "$PG_PORT" >/dev/null 2>&1; then
    rm -f "$PG_DATA/postmaster.pid" "/tmp/.s.PGSQL.$PG_PORT" "/tmp/.s.PGSQL.$PG_PORT.lock"
    echo "Starting PostgreSQL 16 on port $PG_PORT..."
    "$PG_BIN/pg_ctl" -D "$PG_DATA" -l "$PG_LOG" start
  fi

  psql -h /tmp -p "$PG_PORT" -U postgres -tc "SELECT 1 FROM pg_database WHERE datname='resumedxai'" | grep -q 1 || \
    psql -h /tmp -p "$PG_PORT" -U postgres -c "CREATE DATABASE resumedxai;"
  psql -h /tmp -p "$PG_PORT" -U postgres -tc "SELECT 1 FROM pg_database WHERE datname='resumedxai_test'" | grep -q 1 || \
    psql -h /tmp -p "$PG_PORT" -U postgres -c "CREATE DATABASE resumedxai_test;"
fi

# 2. Run Alembic migrations
echo "Running Alembic migrations..."
cd "$ROOT_DIR/backend"
uv run alembic upgrade head

# 3. Start FastAPI backend
echo "Starting FastAPI backend at http://127.0.0.1:8000 ..."
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload &
BACKEND_PID=$!

# 4. Start Next.js frontend
echo "Starting Next.js frontend at http://127.0.0.1:3000 ..."
cd "$ROOT_DIR/frontend"
npm run dev -- -H 127.0.0.1 -p 3000 &
FRONTEND_PID=$!

echo ""
echo "ResumeDxAI is running!"
echo "  Frontend: http://127.0.0.1:3000"
echo "  Backend:  http://127.0.0.1:8000/docs"
echo "Press Ctrl+C to stop all services cleanly."
echo ""

wait "$BACKEND_PID" "$FRONTEND_PID"
