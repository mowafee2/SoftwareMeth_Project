#!/bin/sh
# mutation-check.sh - shows the double-booking test can fail for the RIGHT reason.
#
# 1. PRECONDITION: the unmodified copy must pass the test. If it does not (database down, bad
#    credentials, missing dependency...), we stop with "INCONCLUSIVE" - a broken environment must
#    never be reported as "mutation detected".
# 2. MUTANT: break the unique-minute protection in a temp copy (never in the repo) and run the same test.
#    "Detected" requires ALL of: the test exited non-zero, the output names this exact test as a FAIL
#    (a test failure, not an ERROR), and the assertion shows BOTH requests succeeded (['ok', 'ok']).
#
# Needs a reachable PostgreSQL (DB_HOST, DB_PASSWORD, ...). Run from app/: ./scripts/mutation-check.sh
# Exit codes: 0 = detected, 1 = NOT detected (test is weak), 2 = inconclusive (environment problem).
set -u
SRC="$(cd "$(dirname "$0")/../booking-api" && pwd)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
TEST=booking.tests.ConcurrencyTests.test_two_parallel_requests_only_one_wins
cp -r "$SRC" "$TMP/mut"; cd "$TMP/mut" || exit 2

echo "== 1/2 precondition: unmodified code must pass =="
if ! REQUIRE_POSTGRES=1 python3 manage.py test "$TEST" >"$TMP/clean.log" 2>&1; then
  cat "$TMP/clean.log"
  echo "INCONCLUSIVE: the test fails even WITHOUT the mutation (environment or real bug). Fix that first."
  exit 2
fi
echo "ok: passes on unmodified code"

python3 - <<'PY' || exit 2
p = 'booking/domain.py'
s = open(p, encoding='utf-8').read()
old = "Occupancy(minute=m,booking=booking)"
assert old in s, 'mutation target not found - domain.py changed; update this script'
s = s.replace(old, "Occupancy(minute=m+timedelta(microseconds=__import__('random').randint(1,999999)),booking=booking)")
open(p, 'w', encoding='utf-8').write(s)
PY

echo "== 2/2 mutant: overlap protection deliberately broken =="
REQUIRE_POSTGRES=1 python3 manage.py test "$TEST" >"$TMP/mut.log" 2>&1
RC=$?
cat "$TMP/mut.log"
if [ "$RC" -eq 0 ]; then
  echo "MUTATION NOT DETECTED: test passed on broken code"; exit 1
fi
if grep -q "^FAIL: test_two_parallel_requests_only_one_wins" "$TMP/mut.log" \
   && grep -q "\['ok', 'ok'\]" "$TMP/mut.log"; then
  echo "MUTATION DETECTED: the double-booking assertion failed (both requests succeeded), as intended"; exit 0
fi
echo "INCONCLUSIVE: the test failed, but NOT through the double-booking assertion (see log above)"; exit 2
