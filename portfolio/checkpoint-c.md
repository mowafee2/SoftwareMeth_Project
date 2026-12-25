# Checkpoint C - Quality, risk, review, AI use (L09-L12)

## Risk-control map (L09)
Likelihood, impact, cost and difficulty are judgments, not measurements. `TODO(Zyad)`: check them from the shop's point of view, change what you see differently, then delete this sentence.

| # | Risk / who is hurt | Likelihood / impact | Noticed when / hard to repair? | Control (cost) and evidence | Status | Remaining risk |
|---|---|---|---|---|---|---|
| 1 | Overlapping booking / customer, barber | medium / high | at the visit / needs a call to a customer | unique minute + day lock, concurrency tests, mutation check (medium). `evidence/full-tests-2026-12-25.txt` | observed | only 2 parallel clients tested |
| 2 | Confirmed booking outside the opening hours / customer | low / medium | at the visit / needs a call | weekly lock, `ScheduleEditRaceTests`, boundary tests (low) | observed; it was a real bug | clock change not tested |
| 3 | Lost bookings / customer, owner | low / high | at once, or late if nobody looks / impossible without a backup | **non-test control:** backup before every deployment, restore drill in CI (medium). `runbook.md` | observed with stand-in images | everything after the last backup; backup on the same machine |
| 4 | Stranger acts as the owner / owner, customers | medium / high | maybe never / tokens can be ended at once | token check on every call, lockout, access matrix, security log (low). `security.md` | observed | stolen token, no TLS |
| 5 | Vulnerable dependency or image / everyone | high / high | days to months / usually a version update | **non-test control:** `pip-audit` weekly, Trivy, exact versions (low) | `pip-audit` observed: found and fixed 7 in Django 5.2.19. Trivy observed: it stopped the first build on GitHub (`evidence/github-trivy-gate-stopped-build.txt`) | findings without a fix are listed, not blocked |
| 6 | System looks healthy but nobody can book / customer, owner | low / high | days, if nobody counts outcomes / fallback | journey count with alerts, guest journey in every deployment (low) | observed: the old checks accepted such a release | guests who give up before submitting |
| 7 | Calendar filled with fake bookings / owner | low / high | the same day / delete by hand | none | **not controlled** | accepted or not: `security.md`, R1 |

**Most important:** risk 1, because it breaks the claim itself. A double booking is also what the barber complained about.

## Executable evidence (L10)
Complete list with expected results and declared gaps: `test-cases.md`. Who ran the sandbox: `ai-usage-log.md`.

| What | Result | Where |
|---|---|---|
| 112 tests: booking-api 69 (PostgreSQL 16), identity-api 12, web 31 | pass, no skips | sandbox, 25 Dec 2026 |
| Concurrency and race tests, 20 runs | 20 of 20 pass | sandbox |
| New security and race tests on the **old** code | the ones that describe a defect fail (29 failures); the access tests already passed: `evidence/security-tests-before-fix.txt` | sandbox |
| Six release and recovery scenarios with stand-in images: `evidence/release-and-recovery-standin-2026-12-25.txt` | as specified | sandbox |
| Mutation check | detected through the double-booking assertion | sandbox |
| Compose, deployment, automatic rollback, restore, alerts | worked with **stand-in** base images: `evidence/compose-and-deploy-standin-2026-12-25.txt` | sandbox |
| Tests, build with the real images, Trivy, smoke tests, restore drill | pass: `evidence/github-first-green-run.txt` | GitHub Actions, 25 Dec 2026 |
| Start from a fresh clone, read-only smoke tests, backup and restore on Mohamed's computer | pass; the test suites and Trivy were not repeated there: `evidence/compose-clean-run.txt` | Windows, 25 Dec 2026 |

Where the expected results come from: the specs in `openspec/`, not the code under test.

## Code review and AI use (L11)
- Review via Pull Request using `.github/pull_request_template.md`; Mohamed reviews Zyad's pull requests and Zyad reviews Mohamed's. Pull request 1 was merged by Mohamed alone.
- AI usage is logged in `ai-usage-log.md`. It also says what was **not** checked.

### Review record
| Pull request / change | Reviewed by | Accepted, changed or rejected, and why |
|---|---|---|
| `strengthen-double-booking-test` | Mohamed | Accepted. Two different customers is the right test. Open wish: race more than two at the same time (listed as a gap in `test-cases.md`) |
| `reject-malformed-input` | Mohamed | Accepted. Refusing is right, but the message should say exactly what is wrong. Not changed now |
| `close-schedule-edit-race` | Mohamed; Zyad: `TODO(Zyad)` | Accepted as it is, with a different preference: allow the owner to change the hours after a warning, because he knows his shop and may have an emergency. Not changed now, see `decisions.md`, D5 |
| `measure-booking-journeys` | Mohamed; Zyad: `TODO(Zyad)` | Accepted. 99% is the right target: every failure is worth a look |
| pipeline, monitoring, backup | Mohamed | Accepted: merged after green checks, and the first release was approved by hand. Backup, restore and fallback also worked on his computer (`evidence/fallback-on-our-computer.txt`) |

Questions to start a review: Is the 400 for a phone in other digits right for our customers? Is waiting for the weekly lock acceptable? Would you approve a deployment that ends in an automatic rollback?

## Definition of Done (L12)
A task is Done when: spec is clear; risk-related tests pass with no unjustified skip; review + decision recorded; README updated if behaviour/run steps changed; residual risk written down; every endpoint has a test for allowed and denied access; every new test is in `test-cases.md`.

## Quality story
Our main promise is that two customers never get the same time. The first test for it was green, but it proved little: it sent the same
customer twice, so another rule refused the second booking. When the protection was removed on purpose, that test still passed. The new
test uses two different customers and fails when the protection is missing. The same way of asking "would we notice?" then found a real bug
that our notes had only called "unknown": a customer could book 20:00 while the owner closed the day at 18:00. Still not covered: more than
two bookings at once, many visitors, and a check of the pages in a real browser by a machine.
