#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
port=8772
url="http://127.0.0.1:$port/"
log=/tmp/financial-mcp-review.log
ready() { curl --silent --fail --max-time 2 "$url" --output /dev/null; }

if ready; then
    echo "Financial MCP Review is ready at $url"
    exit 0
fi

if [[ ! -x .venv/bin/python ]]; then
    python -m venv .venv
fi
requirements_hash=$(sha256sum requirements.txt | cut -d ' ' -f 1)
if [[ ! -f .venv/requirements.sha256 ]] || [[ $(cat .venv/requirements.sha256) != "$requirements_hash" ]]; then
    .venv/bin/python -m pip install -r requirements.txt
    printf '%s\n' "$requirements_hash" > .venv/requirements.sha256
fi

# Detach from the lifecycle shell and its terminal.
setsid --fork .venv/bin/python app.py "$port" </dev/null >>"$log" 2>&1
for attempt in {1..35}; do
    if ready; then
        echo "Financial MCP Review is ready at $url"
        exit 0
    fi
    sleep 1
done

tail -n 40 "$log" >&2
exit 1
