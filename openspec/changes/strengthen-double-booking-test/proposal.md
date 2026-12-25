# Proposal: strengthen the double-booking concurrency test

Status: Explore (done) -> Specify (done) -> Apply (done) -> Verify (done locally) -> **Review: pending (you)** -> **Archive: pending (you)**

## Why
Claim (L04): *the system prevents overlapping bookings for different customers.*
The existing `test_two_parallel_requests_only_one_wins` sent both parallel requests with the SAME name
and SAME phone. The domain rule "one booking per person per day" (`booking/domain.py`, `reserve()`)
can reject the second request on its own, so the test could pass without exercising slot-overlap protection.
This is weak EVIDENCE, not a proven bug: the code uses a transaction, a day-row lock and a unique
`Occupancy.minute` constraint.

## What changes
- The named test now races two DIFFERENT customers for the SAME slot, released together by a barrier.
- It asserts the loser failed with the overlap/conflict message, not the same-person message.
- Added: partial-overlap case, a control (different slots must both succeed), and the original
  same-person scenario kept as its own labelled test.
- `REQUIRE_POSTGRES=1` turns a silent skip into a failure (used by CI).
- `scripts/mutation-check.sh` proves the new test fails when overlap protection is broken. It first requires the unmodified code to pass, and only accepts a failure through the double-booking assertion; a DB outage gives INCONCLUSIVE (exit 2), never "detected".

## Out of scope
Other race types (e.g. schedule edited while booking), load testing, changing production code or DB permissions.
