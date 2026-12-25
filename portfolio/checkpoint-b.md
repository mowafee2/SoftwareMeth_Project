# Checkpoint B - SDLC, flow, feedback, specification (L05-L08)

## SDLC choice (L05)
**Incremental + Iterative:** start from the graduation project, deliver small changes (one branch/PR each), revise after feedback.
Reason: the system already exists, so a plan-driven rewrite adds cost without evidence. Decisions stay revisable (e.g. the
test design changed after a finding - see below).

## Flow (L06): Kanban, WIP limit 1
Columns: Backlog -> In Progress -> Review/Testing -> Done. Log real timestamps in `kanban-log.md`.
The first eight items have no start time, so no lead time can be computed for them. `TODO(Zyad)`: compute it from the items that were logged from the start.

## Feedback that changed a decision (L07) - observed
1. Reviewing the plan against the code showed the old concurrency test used identical customers (version before this repository; result in `evidence/mutation-check.txt`).
2. Hypothesis: that test cannot detect a broken overlap guard. Check: mutation run (`evidence/mutation-check.txt`).
3. Result: old test **passed** on broken code; new test **failed**. Decision: rewrite the test, keep the old scenario as a separately labelled case.

4. The old checkpoint A named one race as unknown. Asking "can a test answer this?" showed a real bug (`close-schedule-edit-race`). Decision: treat every line marked *unknown* as a candidate for the next item.
5. L23 asks for delivery into production and a complete test list. Decision: the pipeline no longer stops at a release candidate, and CI checks the list.
6. L19 says a green process does not prove a successful journey. We tried it: `deploy.sh` accepted such a release. Decision: every deployment now follows one guest journey.
7. We asked a barber (`evidence/barber-interview.md`). He confirmed the problem, but wants a warning where our website blocks him. Decision: the block stays in this version; the warning is the next candidate (`decisions.md`, D5).

`TODO(Zyad)`: retrospective, what we would do differently.

## Specification (L08)
Four changes in `openspec/changes/`, each with proposal, design, spec (Given/When/Then) and tasks; `openspec validate --all --strict` passes (observed):
- `strengthen-double-booking-test`: the test, not the product, was too weak
- `reject-malformed-input`: strange input crashed the public API
- `close-schedule-edit-race`: a booking and a change of hours could both succeed
- `measure-booking-journeys`: a release in which nobody could book passed every health check

Maintenance rule (spec-anchored): whoever changes a behaviour updates its spec in the same pull request.
Workflow used: Explore -> Specify -> Apply -> Verify -> Archive (Archive pending your review).
