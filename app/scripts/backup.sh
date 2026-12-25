#!/bin/sh
# backup.sh - dump both databases of the running stack into app/backups/<UTC time>/.
# The dumps hold customer names and phones: the folder is git-ignored, keep it private.
# Usage (from anywhere): app/scripts/backup.sh        Exit 0 = both dumps written and readable.
set -eu
umask 077
cd "$(dirname "$0")/.."
OUT="backups/$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$OUT.partial"
trap 'rm -rf "$OUT.partial"' EXIT
for DB in booking identity; do
  docker compose exec -T db pg_dump -U postgres -Fc "$DB" > "$OUT.partial/$DB.dump"
  # An unreadable or empty dump must fail now, not on the day it is needed.
  docker compose exec -T db pg_restore --list < "$OUT.partial/$DB.dump" > /dev/null
done
mv "$OUT.partial" "$OUT"
echo "BACKUP OK: app/$OUT"
