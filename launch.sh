#!/usr/bin/env bash
# Starts the Meeting Transcriber server, opens it as a standalone app window,
# and shuts the server down when the window is closed.

set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Start server in background
cd "$DIR"
python3 main.py server >> server.log &
SERVER_PID=$!

# Wait until the server is accepting connections (up to 10s)
for i in $(seq 1 20); do
    if curl -sf http://localhost:8000 > /dev/null 2>&1; then
        break
    fi
    sleep 0.5
done

echo "server is up"

# Prefer Chromium/Chrome app mode (standalone window, blocks until closed).
# Fall back to xdg-open if neither is installed.
if command -v google-chrome-stable &>/dev/null; then
    BROWSER="google-chrome-stable"
elif command -v google-chrome &>/dev/null; then
    BROWSER="google-chrome"
elif command -v chromium-browser &>/dev/null; then
    BROWSER="chromium-browser"
elif command -v chromium &>/dev/null; then
    BROWSER="chromium"
else
    BROWSER=""
fi

if [ -n "$BROWSER" ]; then
    "$BROWSER" \
        --app=http://localhost:8000 \
        --no-first-run \
        --disable-default-apps \
        2>/dev/null
else
    # No Chromium/Chrome: open in default browser and wait for server to be killed manually
    xdg-open http://localhost:8000
    wait $SERVER_PID
fi

# Window closed — shut down the server
kill $SERVER_PID 2>/dev/null
wait $SERVER_PID 2>/dev/null
