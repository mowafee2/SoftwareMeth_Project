# What only you can write (and the question each one answers)
I will not invent times, reviews or reflections. Each item says what real input it needs.

| File | You must supply | How |
|---|---|---|
| kanban-log.md | real start/review/done times | `app/scripts/log-task.sh started "item"` at the moment you begin; `report` computes lead time. Items already finished have NO recorded time: say "not recorded" rather than guessing. |
| checkpoint-a.md | stakeholder influence/exposure | Who really decides about hours/prices? Who suffers most if booking fails? |
| checkpoint-b.md | retrospective + flow metrics | From your real log: how long did items wait in review? What would you change next iteration? |
| checkpoint-c.md | likelihood/impact/detection/recovery/cost per risk; quality story; what YOU reviewed | Use your own judgment; reviews you did not do must not be listed. |
| checkpoint-d.md | architecture position | Would you keep 3 services or merge into one modular monolith, and why? |
| checkpoint-e.md | Docker and CI evidence | Run Compose from a clean clone; push; save run URLs, screenshots, artifacts in `evidence/`. |
| ai-usage-log.md | what you checked/rejected/changed | Be specific: which tests you ran yourself, which of my claims you verified or disagreed with. |
| openspec/.../tasks.md | Review and Archive boxes | Tick only after you did them. |
