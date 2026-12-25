# Design: strengthen the double-booking test

Written on 2026-12-25, after the change, from the code that exists. It explains the choices; it did not guide them.

- **Real threads against real PostgreSQL**, not a mock: the guarantee is made by a row lock and a unique constraint, and both exist only in the database.
- **A barrier releases both requests together.** This makes an overlap likely, not certain. The mutation check answers "would we notice?" without needing every interleaving.
- **Two different customers.** With one customer, the one-booking-per-person rule could reject the second request and hide a broken overlap guard.
- **The mutation adds random microseconds to the unique minute**, so the constraint never fires while everything else keeps working. The test must then fail with both requests accepted.

Rejected: a load-testing tool (more setup, less control over who races whom) and SQLite (its locking differs from production).

## Known limitations
Tests run in threads against one PostgreSQL instance; they raise the chance of overlap but cannot prove every
interleaving is covered. Only `reserve()` is raced; other write paths are not covered by this change.
(2026-12-25: the race with owner schedule edits is now covered by `close-schedule-edit-race`.)
