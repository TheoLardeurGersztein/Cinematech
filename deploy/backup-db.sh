#!/usr/bin/env bash
# Daily consistent copy of the SQLite database (online, WAL aware). Run by cinematech-backup.timer.
# Keeps KEEP_DAYS days of copies in BACKUP_DIR.
set -euo pipefail

DB="${DATABASE_PATH:-/var/lib/cinematech/db.sqlite3}"
BACKUP_DIR="${BACKUP_DIR:-/var/backups/cinematech}"
KEEP_DAYS="${KEEP_DAYS:-14}"

mkdir -p "$BACKUP_DIR"
stamp="$(date +%F)"
sqlite3 "$DB" ".backup '$BACKUP_DIR/db-$stamp.sqlite3.tmp'"
mv "$BACKUP_DIR/db-$stamp.sqlite3.tmp" "$BACKUP_DIR/db-$stamp.sqlite3"
find "$BACKUP_DIR" -maxdepth 1 -name 'db-*.sqlite3' -mtime "+$KEEP_DAYS" -delete
echo "Backup written: $BACKUP_DIR/db-$stamp.sqlite3"
