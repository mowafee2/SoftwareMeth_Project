#!/bin/sh
# log-task.sh - append a REAL timestamped Kanban event to portfolio/kanban-events.csv.
# Usage: ./app/scripts/log-task.sh <started|review|done|blocked> "<item>" ["note"]
# Run it at the moment the thing happens; do not back-fill guesses. Then run
# ./app/scripts/log-task.sh report   to compute lead time per item from what was actually logged.
set -eu
F="$(cd "$(dirname "$0")/../.." && pwd)/portfolio/kanban-events.csv"
[ -f "$F" ] || echo "timestamp_utc,event,item,note" > "$F"
if [ "$1" = report ]; then
  python3 - "$F" <<'PY'
import csv, sys
from datetime import datetime
rows = list(csv.DictReader(open(sys.argv[1], encoding='utf-8')))
t = lambda r: datetime.fromisoformat(r['timestamp_utc'].replace('Z', '+00:00'))
for item in dict.fromkeys(r['item'] for r in rows):
    ev = {r['event']: t(r) for r in rows if r['item'] == item}
    if 'started' in ev and 'done' in ev:
        lead = ev['done'] - ev['started']
        wait = (ev['done'] - ev['review']) if 'review' in ev else None
        print(f"{item}: lead time {lead}" + (f", in review/testing {wait}" if wait is not None else ""))
    else:
        print(f"{item}: not finished (events: {', '.join(ev)})")
PY
  exit 0
fi
echo "$(date -u +%FT%TZ),$1,\"$2\",\"${3:-}\"" >> "$F"; echo "logged: $1 - $2"
