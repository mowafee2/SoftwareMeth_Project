# Kanban log (WIP limit = 1)
Record real times. Lead time = Done - Started. Waiting = time in Review/Testing.

| # | Item | Started | Review/Testing | Done | Notes |
|---|---|---|---|---|---|
| 1 | Run contract: .env.example + pinned deps | TODO(you) | | | before this repository |
| 2 | Strengthen double-booking test | TODO(you) | | | before this repository |
| 3 | Smoke tests + CI workflow | TODO(you) | | | |
| 4 | Clean-copy run with real Docker | TODO(you) | | | not done yet |
| 5 | Review `reject-malformed-input` | TODO(you) | | | |
| 6 | Review `close-schedule-edit-race` | TODO(you) | | | |
| 7 | Review `measure-booking-journeys` | TODO(you) | | | |
| 8 | First green and red run on GitHub | TODO(you) | | | |

Items 1 to 3 were finished without recorded times. Write "not recorded" there; do not guess.
Use `sh app/scripts/log-task.sh started "item"`, then `review`, then `done`, at the moment it happens. `sh app/scripts/log-task.sh report` computes the times.
