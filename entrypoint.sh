#!/bin/bash
# Container entrypoint: starts a virtual display (for adapters/nh_dhhs.py's
# headless=False requirement - see the Dockerfile comment), materializes
# secrets from Railway env vars into the local files the code expects
# (secrets.json, the Google service account key), then runs whatever
# command was passed in (normally `python3 run_all.py`).
set -e

# --- Virtual display ---
# Railway's cron runs can start with /tmp left over from an earlier run, so
# a stale /tmp/.X99-lock makes Xvfb exit at once ("Server is already active
# for display 99") and every headed browser (nhprocure, arkansas_osp,
# nh_dhhs) then fails with "no XServer running". Nothing else in this
# container owns display 99, so clear the lock and socket before starting.
rm -f /tmp/.X99-lock /tmp/.X11-unix/X99
Xvfb :99 -screen 0 1280x1024x24 &
XVFB_PID=$!
export DISPLAY=:99
# Wait (up to 10s) for Xvfb to create its socket before Chromium uses it,
# and say so in the logs either way.
for _ in $(seq 1 20); do
    [ -S /tmp/.X11-unix/X99 ] && break
    sleep 0.5
done
if [ -S /tmp/.X11-unix/X99 ] && kill -0 "$XVFB_PID" 2>/dev/null; then
    echo "Xvfb ready on :99"
else
    echo "WARNING: Xvfb did not start - headed browsers will fail." >&2
fi

# --- Secrets from env vars, not local files ---
# secrets.json (41 portal credentials) and the Google service account key
# are gitignored and were never meant to live in the image - Railway
# supplies them as env vars (SECRETS_JSON / GOOGLE_SERVICE_ACCOUNT_JSON,
# each holding the raw file content), and this writes them out to the
# exact paths the code already expects, at container start, not build time.
if [ -n "$SECRETS_JSON" ]; then
    echo "$SECRETS_JSON" > /app/secrets.json
    chmod 600 /app/secrets.json
else
    echo "WARNING: SECRETS_JSON env var not set - portal logins will fail." >&2
fi

if [ -n "$GOOGLE_SERVICE_ACCOUNT_JSON" ]; then
    mkdir -p /app/.secrets
    echo "$GOOGLE_SERVICE_ACCOUNT_JSON" > /app/.secrets/service_account_key.json
    export SERVICE_ACCOUNT_KEY_PATH=/app/.secrets/service_account_key.json
else
    echo "WARNING: GOOGLE_SERVICE_ACCOUNT_JSON env var not set - Sheet writes will fail." >&2
fi

cleanup() {
    kill "$XVFB_PID" 2>/dev/null || true
}
trap cleanup EXIT

exec "$@"
