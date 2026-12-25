# AI usage log
Never paste secrets or real customer data into AI tools.

| Date | Task | AI output (summary) | What I reviewed / rejected / changed | Source of expected result (oracle) |
|---|---|---|---|---|
| 2026-11-28 | Implement plan L01-L18 changes on the zip | Removed cloud files on a branch, .env.example, dependency locks, rewritten concurrency tests, smoke scripts, CI workflow, draft portfolio | No review was recorded at that time | Plan PDF + running the tests (`evidence/*`) |
| 2026-12-25 | Compare the project with the lectures up to L23 and complete what is missing | Found and fixed: crashes on malformed input, a race between booking and schedule edit, a vulnerable Django version, shell scripts that a Windows checkout would break, a secret-key file that a local build could copy into the image. Added: security tests and logs, monitoring, backup and restore, deployment with rollback, documents for checkpoint E and L23 | Mohamed read the assistant's explanation of the changes, took a decision on each one and disagreed with one (`checkpoint-c.md`). The code was not read line by line. GitHub ran all tests again | Specs in `openspec/`; new tests failed on the old code first |
| 2026-12-25 | Compare with L19, L20 and the course's GitHub Actions example | Found: a release in which nobody can book passed the deployment checks; the old version started automatically even after a database change; the smoke test used up owner login attempts. Fixed all three; added the SLI/SLO, release strategy, decision table and `ci-cd-workflow.md` | Mohamed accepted the 99% target and approved the first release. He repeated one of the six scenarios, the fallback, on his computer; the others were not repeated by us | Lecture slides; six scenarios on the running system |

The review decisions in `checkpoint-c.md` were chosen by us from options that the assistant explained; the assistant wrote them down in English.

On Mohamed's request the assistant also **proposed and wrote** these answers, and Mohamed adopted them: the choice between three services and one (D2), keeping image tags, the
time limits for vulnerabilities, who may pause a release, accepting the PostgreSQL exception and the test gaps, the estimates, the stakeholder remark and the
quality story. Checkpoints A to E were drafted by the assistant from the code, the lectures and our answers. The barber's answers came from us.

## Known weakness of this AI use
L23 says that AI should not write both the code and the basis for judging it. On 25 Dec it wrote the code, the tests **and** the specs.
What reduces the risk: the tests were run on the old code and failed there, and the mutation check breaks the code on purpose.
What is still missing is our own review: read each `spec.md` first, decide whether that is the behaviour the shop needs, and only then look at the code.

## Mistakes of the assistant that were caught (examples)
- The first race test stopped with an error of its own; its failure had nothing to do with the bug. It was corrected before it counted as evidence.
- The first login alert stayed silent after a restart, because the counter starts at 0 again. Found by trying it on the running system, then fixed and tested.
- The first version of the journey count missed a complete outage of `booking-api`, because the page gave up one step earlier. Found by stopping the service while a guest was booking.
- We have not found further mistakes ourselves yet.

## Which evidence came from the assistant
All files in `evidence/` up to 25 December 2026 are sandbox runs made by the assistant (Claude), not by us. Runs on GitHub and on our
computers are saved next to them and replace them where they cover the same check.
