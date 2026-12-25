# Spec: no overlapping bookings under concurrency

## Requirement: overlapping reservations by different customers
The system SHALL accept at most one of any set of concurrent reservations whose time ranges overlap.

### Scenario: two different customers, same slot
- GIVEN an available 60-minute appointment at 12:00 and a service with `duration=60`
- WHEN customer A (`01000000001`) and customer B (`01000000002`) reserve it concurrently
- THEN exactly one reservation succeeds and exactly one is rejected
- AND the rejected request fails with the conflict message (not the one-booking-per-person message)
- AND exactly 1 booking and 60 occupancy rows exist

### Scenario: partial overlap
- WHEN A reserves 12:00-13:00 and B reserves 12:30-13:30 concurrently
- THEN exactly one succeeds; 1 booking and 60 occupancy rows exist

### Scenario (control): non-overlapping adjacent slots
- WHEN A reserves 12:00-13:00 and B reserves 13:00-14:00 concurrently
- THEN both succeed; 2 bookings and 120 occupancy rows exist

## Known limitations
Tests run in threads against one PostgreSQL instance; they raise the chance of overlap but cannot prove every
interleaving is covered. Only `reserve()` is raced; other write paths are not covered by this change.
