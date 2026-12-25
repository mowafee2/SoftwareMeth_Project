# Checkpoint C - Quality, risk, review, AI use (L09-L12)

## Risk-control map (L09)
Priorities/costs are PROPOSED starting estimates. `TODO(you)`: fill likelihood, impact, detection delay, recovery difficulty, cost for your context.

| # | Risk / who is hurt | Priority / cost (proposed) | Control and evidence | Status | Residual risk |
|---|---|---|---|---|---|
| 1 | Overlapping booking / customer, barber | high / medium | PostgreSQL concurrency tests + unique `Occupancy.minute` + day-row lock. `evidence/after-tests.txt`, `evidence/mutation-check.txt` | **observed** (local) | untested interleavings, only `reserve()` raced |
| 2 | Lost bookings / customer | high / medium | Persistence via `postgres_data` volume; backup/restore drill | **proposed** (nothing run) | volume loss without a backup |
| 3 | Unauthorised owner access / owner | high / low | Existing API tests: owner endpoints need a verified token (`ApiTests.test_owner_endpoints_require_verified_token`), identity lockout tests | observed (unit, mocked identity) | stolen token, misconfigured env |
| 4 | Booking outside working hours / barber | medium / low | Boundary tests (`test_duration_end_boundary_and_grid`, hours-conflict tests) | observed | timezone/DST edge cases unknown |
| 5 | Vulnerable dependencies/images / everyone | high / low-medium | Trivy gate in CI (non-test control) | **proposed** (CI not yet run) | false positives; unfixed CVEs pass the gate (listed only in the report-only step) |

## Executable evidence (L10) - observed locally
| Level | What | Result |
|---|---|---|
| Unit/integration | booking-api 52 tests on PostgreSQL 16 | OK (baseline 49 + 3 net new) |
| Unit | identity-api 8, web 26 | OK |
| Concurrency | 5 tests, repeated 20x | 20/20 OK |
| Mutation check v2 | precondition passes, mutant fails via the double-booking assertion; DB down = INCONCLUSIVE | `evidence/mutation-check-v2.txt` |
| Oracle for overlap | spec: exactly 1 booking + 60 occupancy rows | `openspec/.../spec.md` |
| E2E (no Docker) | `scripts/smoke-booking.py` on a 3-process stack | OK |
Not observed: any Docker Compose run, any GitHub Actions run.

## Code review and AI use (L11)
- Review via Pull Request using `.github/pull_request_template.md`; no independent reviewer exists, so use a **self-review** and say so.
- AI usage is logged in `ai-usage-log.md`. `TODO(you)`: the "what I checked/changed" column must reflect what YOU actually did.

## Definition of Done (L12, proposed)
A task is Done when: spec is clear; risk-related tests pass with no unjustified skip; review + decision recorded; README updated if behaviour/run steps changed; residual risk written down.

## Quality story - `TODO(you)` (3-5 sentences, your words)
Suggested spine: weak test found -> mutation showed false confidence -> stronger test + control -> what still isn't covered.
