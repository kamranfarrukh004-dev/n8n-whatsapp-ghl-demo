#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH="$HOME/.homebrew/opt/node@22/bin:$HOME/.homebrew/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
BASE="$PWD"
RUNTIME="$BASE/.runtime"
if [ -x "$BASE/../../work/runtime/node_modules/.bin/n8n" ]; then RUNTIME="$(cd ../../work/runtime && pwd)"; fi
mkdir -p "$RUNTIME" "$BASE/.local"
N8N="$RUNTIME/node_modules/.bin/n8n"
if [ ! -x "$N8N" ]; then
  echo 'Installing n8n locally. First launch needs internet.'
  if [ -d "$HOME/.homebrew/opt/libuv" ]; then
    export LIBRARY_PATH="$(printf '%s:' "$HOME"/.homebrew/opt/{libuv,simdjson,simdutf,brotli,c-ares,libnghttp2,libnghttp3,libngtcp2,sqlite,uvwasi,zstd,openssl@3,icu4c@78}/lib)"
  fi
  npm_config_python=/usr/bin/python3 npm install --prefix "$RUNTIME" --no-audit --no-fund --legacy-peer-deps n8n@1.123.112
fi
export N8N_USER_FOLDER="$BASE/.local" N8N_PORT=5679 N8N_HOST=127.0.0.1 N8N_LISTEN_ADDRESS=127.0.0.1 N8N_PROTOCOL=http
export N8N_DIAGNOSTICS_ENABLED=false N8N_VERSION_NOTIFICATIONS_ENABLED=false N8N_TEMPLATES_ENABLED=false N8N_PERSONALIZATION_ENABLED=false N8N_RUNNERS_ENABLED=false N8N_SECURE_COOKIE=false
export N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS=true N8N_BLOCK_ENV_ACCESS_IN_NODE=true N8N_COMMUNITY_PACKAGES_ENABLED=false
export WEBHOOK_URL="http://127.0.0.1:5679/" N8N_EDITOR_BASE_URL="http://127.0.0.1:5679/"
URL=http://127.0.0.1:8787/
if curl -fsS "${URL}state" >/dev/null 2>&1 && curl -fsS "${WEBHOOK_URL}healthz" >/dev/null 2>&1; then
  echo "Already running at $URL"
  if [ -z "${NO_BROWSER:-}" ]; then open "$URL"; fi
  exit 0
fi
python3 - <<'PY'
import socket
for port in (5679,8787):
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        s.bind(('127.0.0.1',port))
PY
if [ ! -f .local/installed ]; then
  echo 'Importing the local workflow...'
  "$N8N" import:workflow --input="$BASE/workflow.json"
  "$N8N" update:workflow --id=MarinaDemo123456 --active=true
  touch .local/installed
fi
echo 'Starting n8n and the simulator...'
python3 server.py >> .local/mock.log 2>&1 &
MOCK=$!
"$N8N" start >> .local/n8n.log 2>&1 &
ENGINE=$!
trap 'kill "$MOCK" "$ENGINE" 2>/dev/null || true' EXIT
trap 'exit 0' INT TERM HUP
for ((i=0;i<120;i++)); do
  if ! kill -0 "$ENGINE" "$MOCK" 2>/dev/null; then break; fi
  if curl -fsS "${WEBHOOK_URL}healthz/readiness" >/dev/null 2>&1 && curl -fsS "${URL}state" >/dev/null 2>&1; then
    echo "Demo ready at $URL — keep this window open. Stop with Control+C."
    if [ -z "${NO_BROWSER:-}" ]; then open "$URL"; fi
    wait "$ENGINE"
    exit
  fi
  sleep 1
done
tail -25 .local/n8n.log .local/mock.log
exit 1
