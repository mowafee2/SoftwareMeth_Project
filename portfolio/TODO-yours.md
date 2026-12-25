# What only you can do

An assistant cannot invent your runs, times, reviews or opinions. Find every open place with `grep -rn "TODO(you)" .`

## 1. Review
- [ ] Read the pull request commit by commit: first the `specs/` file of a change, then its code
- [ ] Write in `checkpoint-c.md`, review record, who reviewed what, and what you accepted, changed or rejected
- [ ] Zyad: `git config user.name` and `user.email` with your own data, so that your commits carry your name

## 2. Run it
- [ ] Docker from a clean clone -> `evidence/compose-clean-run.txt` and your versions in `checkpoint-e.md`
- [x] Green run on GitHub saved
- [ ] Save the red demo run (`checkpoint-e.md`, last section)
- [ ] GitHub settings: Zyad as collaborator, approval for `release`, required checks for `main`, access for the instructor

## 3. Write it in your own words
| File | Question |
|---|---|
| `general-notes.md` | Student IDs, and what each of you did |
| `checkpoint-a.md` | Does a real barber confirm the problem? Are influence and exposure right? |
| `checkpoint-b.md`, `kanban-log.md` | Real times from `log-task.sh`; what would you do differently? |
| `checkpoint-c.md` | Are the risk values yours? What did you accept, change, reject? The quality story |
| `checkpoint-d.md`, `decisions.md` D2 | Three services or one? Why? |
| `security.md` | Who accepts R1 to R7? |
| `checkpoint-e.md` | Who may pause a release? Is 99% the right target? Rehearsal or real machine? |
| `runbook.md` | Who looks at the alerts? How many lost bookings are acceptable? |
| `ai-usage-log.md` | What did you check, correct and learn? General sentences may cost points (L23) |

Then tick Review and Archive in the four `openspec/changes/*/tasks.md`, after you did them.
