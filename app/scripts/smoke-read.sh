#!/bin/sh
# smoke-read.sh - read-only check through the gateway. Safe on a live system: it creates no booking.
# Proves: booking-api answers and reaches its database; identity-api answers; owner data stays closed.
# (smoke-booking.py also books and cancels: use that one in CI and local runs.)
# Usage: scripts/smoke-read.sh [base-url]
BASE="${1:-http://127.0.0.1:8000}"
check() { # label, expected status, curl arguments...
  L="$1"; WANT="$2"; shift 2
  GOT=$(curl -s -o /dev/null -m 15 -w '%{http_code}' "$@")
  [ "$GOT" = "$WANT" ] || { echo "SMOKE FAIL: $L: expected HTTP $WANT, got $GOT"; exit 1; }
  echo "  ok  $L -> $GOT"
}
check 'home page' 200 "$BASE/"
check 'services (booking database)' 200 "$BASE/api/booking/services/"
check 'unknown token refused (identity database)' 401 -X POST -H 'Authorization: Bearer smoke' "$BASE/api/identity/verify/"
check 'owner data without token refused' 403 "$BASE/api/booking/owner/bookings/"
check 'owner data with a bad token refused' 403 -H 'Authorization: Bearer smoke' "$BASE/api/booking/owner/bookings/"
echo 'SMOKE-READ OK'
