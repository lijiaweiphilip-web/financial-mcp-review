#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
port=8772
if curl --silent --fail --max-time 2 "http://127.0.0.1:$port/" --output /dev/null; then
    exit 0
fi

nohup .venv/bin/python app.py "$port" > /tmp/financial-mcp-review.log 2>&1 &
for attempt in {1..20}; do
    if curl --silent --fail --max-time 2 "http://127.0.0.1:$port/" --output /dev/null; then
        echo "Financial MCP Review is ready on port $port."
        exit 0
    fi
    sleep 1
done

tail -n 20 /tmp/financial-mcp-review.log >&2
exit 1
