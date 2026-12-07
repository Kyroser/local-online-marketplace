#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="${PROJECT_DIR:-$HOME/mahaleyar}"
WSGI_TEMPLATE="$PROJECT_DIR/deploy/pythonanywhere_wsgi.py"

if [ ! -f "$WSGI_TEMPLATE" ]; then
    echo "ERROR: WSGI template not found at $WSGI_TEMPLATE"
    exit 1
fi

WSGI_FILE="$(ls /var/www/"${USER}"_pythonanywhere_com_wsgi.py 2>/dev/null || true)"
if [ -z "$WSGI_FILE" ]; then
    WSGI_FILE="$(ls /var/www/*_pythonanywhere_com_wsgi.py 2>/dev/null | head -n 1 || true)"
fi

if [ -z "$WSGI_FILE" ]; then
    echo "ERROR: No PythonAnywhere WSGI file found."
    echo "Create the web app first: Web tab -> Add a new web app -> Manual configuration -> Python 3.12."
    exit 1
fi

BACKUP_FILE="${WSGI_FILE}.bak.$(date +%Y%m%d-%H%M%S)"
cp "$WSGI_FILE" "$BACKUP_FILE"

sed "s|__PROJECT_DIR__|$PROJECT_DIR|g" "$WSGI_TEMPLATE" > "$WSGI_FILE"

echo "WSGI file updated: $WSGI_FILE"
echo "Backup saved: $BACKUP_FILE"
echo "Now set the virtualenv and static mappings in the Web tab, then click Reload."
