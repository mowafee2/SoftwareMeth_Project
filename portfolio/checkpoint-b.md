# Checkpoint B - SDLC, flow, feedback, specification (L05-L08)

## SDLC choice (L05)
**Incremental + Iterative (proposed):** start from the graduation project, deliver small changes (one branch/PR each), revise after feedback.
Reason: the system already exists, so a plan-driven rewrite adds cost without evidence. Decisions stay revisable (e.g. the
test design changed after a finding - see below).

## Flow (L06): Kanban, WIP limit 1
Columns: Backlog -> In Progress -> Review/Testing -> Done. Log real timestamps in `kanban-log.md`.
`TODO(you)`: after ~5 items compute lead time and throughput from YOUR log; do not estimate.

## Feedback that changed a decision (L07) - observed
1. Reviewing the plan against the code showed the old concurrency test used identical customers (version before this repository; result in `evidence/mutation-check.txt`).
2. Hypothesis: that test cannot detect a broken overlap guard. Check: mutation run (`evidence/mutation-check.txt`).
3. Result: old test **passed** on broken code; new test **failed**. Decision: rewrite the test, keep the old scenario as a separately labelled case.
`TODO(you)`: add the retrospective sentence in your own words (what you'd do differently).

## Specification (L08)
See `openspec/changes/strengthen-double-booking-test/` (proposal, spec with Given/When/Then, tasks).
Workflow used: Explore -> Specify -> Apply -> Verify -> Archive (Archive pending your review).
