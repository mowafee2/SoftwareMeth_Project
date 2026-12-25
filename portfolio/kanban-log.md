# Kanban log (WIP limit = 1)
Record real times. Lead time = Done - Started. Waiting = time in Review/Testing.

| # | Item | Started | Review/Testing | Done | Notes |
|---|---|---|---|---|---|
| 1 | Run contract: .env.example + pinned deps | not recorded | not recorded | 28 Nov 2026 | before this repository |
| 2 | Strengthen double-booking test | not recorded | not recorded | 28 Nov 2026 | before this repository |
| 3 | Smoke tests + CI workflow | not recorded | not recorded | 28 Nov 2026 | before this repository |
| 4 | Clean-copy run with real Docker | not recorded | | 25 Dec 2026 23:14 | time printed in `evidence/compose-clean-run.txt` |
| 5 | Review `reject-malformed-input` | not recorded | 25 Dec 2026 | 25 Dec 2026 19:00 | Mohamed's decision, time of commit 8d67c3e; Zyad's view is open for 6 and 7 |
| 6 | Review `close-schedule-edit-race` | not recorded | 25 Dec 2026 | 25 Dec 2026 19:00 | Mohamed's decision, time of commit 8d67c3e; Zyad's view is open for 6 and 7 |
| 7 | Review `measure-booking-journeys` | not recorded | 25 Dec 2026 | 25 Dec 2026 19:00 | Mohamed's decision, time of commit 8d67c3e; Zyad's view is open for 6 and 7 |
| 8 | First green run on GitHub | 25 Dec 2026 18:24 | | 25 Dec 2026 18:32 | times from GitHub: pull request opened, checks green; one stop by Trivy in between |
| 9 | Red run on GitHub | | | | TODO(Zyad) |

Where a start time was not written down, it says "not recorded"; we do not guess.
Use `sh app/scripts/log-task.sh started "item"`, then `review`, then `done`, at the moment it happens. `sh app/scripts/log-task.sh report` computes the times.
