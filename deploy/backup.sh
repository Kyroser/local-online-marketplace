#!/usr/bin/env bash
set -euo pipefail

DATA_DIR="${DATA_DIR:-$HOME/mahaleyar-data}"
BACKUP_DIR="${BACKUP_DIR:-$HOME/mahaleyar-backups}"
DB_FILE="$DATA_DIR/db.sqlite3"
STAMP="$(date +%Y%m%d-%H%M%S)"

mkdir -p "$BACKUP_DIR"

if [ -f "$DB_FILE" ]; then
    python - "$DB_FILE" "$BACKUP_DIR/db-$STAMP.sqlite3" <<'PY'
import sqlite3
import sys

source = sqlite3.connect(sys.argv[1])
destination = sqlite3.connect(sys.argv[2])
with destination:
    source.backup(destination)
destination.close()
source.close()
PY
    echo "Database backup: $BACKUP_DIR/db-$STAMP.sqlite3"
else
    echo "No database found at $DB_FILE"
fi

if [ -d "$DATA_DIR/media" ]; then
    tar -czf "$BACKUP_DIR/media-$STAMP.tar.gz" -C "$DATA_DIR" media
    echo "Media backup: $BACKUP_DIR/media-$STAMP.tar.gz"
fi

find "$BACKUP_DIR" -maxdepth 1 -type f -mtime +14 -delete
echo
echo "Backups older than 14 days were removed."
echo "Download these files to your computer. A backup on the same host is not a full backup."
