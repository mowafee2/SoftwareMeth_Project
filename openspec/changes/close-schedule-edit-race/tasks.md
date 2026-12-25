# Tasks
- [x] Explore: reproduce the race on the unmodified code (3 of 4 orders failed)
- [x] Specify: `specs/booking/spec.md`
- [x] Apply: `lock_weekly()` and its callers in `booking-api/booking/domain.py`
- [x] Verify: `ScheduleEditRaceTests`, 20 repeated runs together with the older concurrency tests (`portfolio/evidence/full-tests-2026-12-25.txt`)
- [ ] Review (YOURS): explain in your own words why the second read after the lock is needed
- [ ] Archive (after Review): `openspec archive close-schedule-edit-race`, record the decision in `portfolio/checkpoint-c.md`
