#!/usr/bin/env bash
# Cinematech: install / upgrade on the server. Idempotent, safe to run again at any time.
#
# Run it from an administrator account (sudo rights); the code-related steps (git, pip, migrate,
# npm build) are executed as the `cinematech` user, systemd/nginx steps through sudo.
#
#   /opt/cinematech/deploy/deploy.sh                    # pull + dependencies + migrate + build + restart
#   INSTALL_CONFIG=1 /opt/cinematech/deploy/deploy.sh   # also (re)install the systemd + nginx files
#
# Variables (defaults in brackets): APP_USER [cinematech], BRANCH [current branch], SKIP_PULL, SKIP_FRONTEND,
# SOCKET [/run/cinematech.sock].
set -euo pipefail

APP_DIR="${APP_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
APP_USER="${APP_USER:-cinematech}"
BACKEND="$APP_DIR/backend"
FRONTEND="$APP_DIR/frontend"
SOCKET="${SOCKET:-/run/cinematech.sock}"

SUDO=""
[ "$(id -u)" -ne 0 ] && SUDO="sudo"

# Run a command as the application user (no-op wrapper when we already are that user)
as_app() {
    if [ "$(id -un)" = "$APP_USER" ]; then "$@"; else $SUDO -u "$APP_USER" "$@"; fi
}
log() { printf '\n==> %s\n' "$*"; }

as_app test -f "$BACKEND/.env" || { echo "Missing $BACKEND/.env (copy deploy/env.production.example)"; exit 1; }
BRANCH="${BRANCH:-$(as_app git -C "$APP_DIR" rev-parse --abbrev-ref HEAD)}"

# 1. Code ------------------------------------------------------------------------------------------
if [ -z "${SKIP_PULL:-}" ]; then
    log "git pull ($BRANCH)"
    as_app git -C "$APP_DIR" fetch --prune origin
    as_app git -C "$APP_DIR" pull --ff-only origin "$BRANCH"
fi

# 2. Backend ---------------------------------------------------------------------------------------
log "Python environment"
as_app test -d "$BACKEND/.venv" || as_app python3 -m venv "$BACKEND/.venv"
as_app "$BACKEND/.venv/bin/pip" install --quiet --upgrade pip
as_app "$BACKEND/.venv/bin/pip" install --quiet -r "$BACKEND/requirements.txt"

PY="$BACKEND/.venv/bin/python"
manage() { (cd "$BACKEND" && as_app "$PY" manage.py "$@"); }

DB_PATH="$(as_app bash -c "set -a; . '$BACKEND/.env'; printf '%s' \"\${DATABASE_PATH:-}\"")"
if [ -n "$DB_PATH" ] && as_app test -f "$DB_PATH"; then
    log "Database backup before migrating"
    as_app env DATABASE_PATH="$DB_PATH" "$APP_DIR/deploy/backup-db.sh" || echo "WARNING: backup failed, continuing"
fi

log "migrate"
manage migrate --noinput
log "collectstatic"
manage collectstatic --noinput
log "check"
manage check

# 3. Frontend (static build served by nginx, no Node process in production) ---------------------------
if [ -z "${SKIP_FRONTEND:-}" ]; then
    log "frontend build"
    (cd "$FRONTEND" && as_app npm ci && as_app npm run build)
fi

# 4. System configuration (optional) ----------------------------------------------------------------
if [ -n "${INSTALL_CONFIG:-}" ]; then
    log "systemd and nginx files"
    $SUDO cp "$APP_DIR"/deploy/systemd/cinematech-* /etc/systemd/system/
    $SUDO cp "$APP_DIR/deploy/nginx/cinematech-app.conf" "$APP_DIR/deploy/nginx/cinematech-headers.conf" /etc/nginx/snippets/
    # The site file holds your IP addresses: never overwritten once installed
    [ -f /etc/nginx/sites-available/cinematech ] || $SUDO cp "$APP_DIR/deploy/nginx/cinematech.conf" /etc/nginx/sites-available/cinematech
    $SUDO ln -sf /etc/nginx/sites-available/cinematech /etc/nginx/sites-enabled/cinematech
    $SUDO systemctl daemon-reload
    $SUDO systemctl enable --now cinematech-gunicorn.socket cinematech-backup.timer
fi

# 5. Restart ----------------------------------------------------------------------------------------
log "restart"
$SUDO nginx -t
$SUDO systemctl restart cinematech-gunicorn.service
$SUDO systemctl reload nginx

# 6. Health check -----------------------------------------------------------------------------------
log "health check"
ok=""
code=""
for _ in 1 2 3 4 5 6 7 8 9 10; do
    # Unauthenticated call to a protected endpoint: 401 proves Django answers through the socket.
    code="$($SUDO curl -s -o /dev/null -w '%{http_code}' --unix-socket "$SOCKET" \
        -H 'Host: localhost' -H 'X-Forwarded-Proto: https' http://localhost/api/home/ || true)"
    if [ "$code" = "401" ] || [ "$code" = "200" ]; then ok=1; break; fi
    sleep 1
done
if [ -z "$ok" ]; then
    echo "Health check FAILED (last HTTP code: ${code:-none}). See: journalctl -u cinematech-gunicorn -n 50"
    exit 1
fi
echo "Cinematech is up (HTTP $code from gunicorn)."
