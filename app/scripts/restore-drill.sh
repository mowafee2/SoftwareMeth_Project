#!/bin/sh
# restore-drill.sh - prove that a backup can be restored, WITHOUT touching the live databases.
# Restores each dump into a temporary database in the same PostgreSQL server, compares the row
# count of every table with the live database, then removes the temporary database.
# Usage: app/scripts/restore-drill.sh [backups/<time>]      (default: the newest backup)
# Run it right after backup.sh: rows added to the live system since the backup count as a difference.
set -eu
cd "$(dirname "$0")/.."
DIR="${1:-$(ls -d backups/*/ 2>/dev/null | sort | tail -1)}"
[ -n "$DIR" ] || { echo "RESTORE DRILL FAIL: no backup found, run scripts/backup.sh first"; exit 1; }
sql() { docker compose exec -T -e PGOPTIONS='-c client_min_messages=warning' db psql -U postgres -v ON_ERROR_STOP=1 -At -d "$1" -c "$2"; }
counts() {
  sql "$1" "select table_name || '=' || (xpath('/row/n/text()', query_to_xml(format('select count(*) as n from public.%I', table_name), false, true, '')))[1]::text
            from information_schema.tables where table_schema='public' and table_type='BASE TABLE' order by 1"
}
START=$(date +%s)
for DB in booking identity; do
  TMP="restore_drill_$DB"
  sql postgres "drop database if exists $TMP" > /dev/null
  sql postgres "create database $TMP" > /dev/null
  docker compose exec -T db pg_restore -U postgres --exit-on-error --no-owner -d "$TMP" < "${DIR%/}/$DB.dump"
  LIVE=$(counts "$DB"); COPY=$(counts "$TMP")
  sql postgres "drop database $TMP" > /dev/null
  [ -n "$COPY" ] || { echo "RESTORE DRILL FAIL: $DB restored without any table"; exit 1; }
  if [ "$LIVE" != "$COPY" ]; then
    echo "RESTORE DRILL FAIL: $DB differs from the live database"; echo "live:"; echo "$LIVE"; echo "restored:"; echo "$COPY"; exit 1
  fi
  echo "$DB: $(echo "$COPY" | wc -l) tables, row counts equal ($(echo "$COPY" | tr '\n' ' '))"
done
echo "RESTORE DRILL OK: $DIR restored in $(( $(date +%s) - START ))s"
