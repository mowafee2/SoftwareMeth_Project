# Checkpoint E - Build, CI/CD, release, monitoring, recovery (L17-L20)

## Run contract (L17)
**Needs:** Docker with Compose 2.24.4 or newer. Versions used: GitHub Actions: Docker 28.0.4, Compose 2.38.2. Mohamed's computer: Docker 29.10.1, Compose 5.8.1.
```sh
cd app
cp .env.example .env            # PowerShell: Copy-Item .env.example .env   -> then replace every CHANGE_ME
docker compose up --build -d --wait
docker compose exec identity-api python manage.py createsuperuser   # owner account (demo data only)
```
`--wait` returns when all five services are healthy. **Expect** the site at http://127.0.0.1:8000/ and the owner login at http://127.0.0.1:8000/owner/login/.

| Problem | Reason and fix |
|---|---|
| "Set BOOKING_DB_PASSWORD in .env" | fill the three passwords |
| New database password has no effect | the init script runs only on an empty volume. `docker compose down -v` starts over and **deletes all data** |
| Owner is logged out after an update | sessions live inside the `web` container |
| A service is `unhealthy` | `docker compose logs <service>` |
| Port 8000 is in use | stop the other program, or change the left number in `compose.yaml`, gateway, `ports` |

**Status:** GitHub Actions built the real images, started the system and ran the smoke tests and the restore drill (`evidence/github-first-green-run.txt`).
Mohamed started it from a fresh clone on Windows with the same result (`evidence/compose-clean-run.txt`).

## Artifact identity
- Source: commit SHA. Python packages: exact versions in `requirements.lock`.
- Images: built once in CI, identified by digest, and deployed by that digest (`release.env`). PostgreSQL is deployed with the digest that was tested.
- The base images in the Dockerfiles are still moving tags (`python:3.12-alpine`, `nginx:stable-alpine`): two builds of the same commit can differ.
  Decision: we keep the tags, so that every build gets the newest security fixes. What we deploy is fixed by digest, and Trivy checks each build. Price: an old commit cannot be rebuilt bit by bit.

## CI/CD (L18)
Full description with diagram, triggers and jobs: `ci-cd-workflow.md`.

| Gate | Risk it answers | Who reacts |
|---|---|---|
| tests, mutation check | the claim is broken | author of the change |
| gitleaks | a password in the history | author; the password must also be changed |
| bandit, pip-audit, Trivy | known weak code or packages | Mohamed: CRITICAL within 2 days, HIGH within 7 days, or an exception with a review date |
| smoke, restore drill | the parts do not work together; a backup is useless | author |
| approval | wrong moment, risky migration | Mohamed |
| guest journey during the deployment | everything is "healthy" but nobody can book | `deploy.sh`, then the release owner |

- **Trivy policy:** blocks HIGH and CRITICAL findings that have a fix. Findings without a fix, and `gosu` inside the PostgreSQL image, appear only in the report `trivy-report-all.log`. Exceptions go into `.trivyignore` with a reason and a review date.
- **First real finding (pull request 1, 25 Dec 2026):** the gate stopped the build because of three HIGH findings in `busybox` of the nginx image. The gateway image now installs Alpine's updates. One of the three also exists in the official PostgreSQL image, which we do not build: exception with review date in `.trivyignore`. We accept it until the review date, because nothing in that container calls the affected program.
- **Trivy version:** 0.69.3 on purpose. Versions 0.69.4 to 0.69.6 were malicious (advisory GHSA-69fq-xp46-6x23, March 2026).
- **Not enforced by the file itself:** the approval (Settings > Environments > `release` > Required reviewers) and the rule that a red check blocks a merge (Settings > Branches). The approval is active: the first release waited until Mohamed approved it. `main` is protected since the same day by a ruleset: changes only by pull request, `test`, `security` and `build-scan-smoke` must pass, no force push. A review by the other member is not required yet. Approval setting: `evidence/github-release-approval-setting.png`. The picture still shows that administrators may skip the approval; Mohamed switched this off later on 25 Dec 2026. Remaining limit: Mohamed can approve his own change.

## Release strategy (L19)
**Chosen: replace everything at once, after approval, with a guest journey as the check.** Deployment and release are the same moment here.

| Strategy | Why not now |
|---|---|
| Rolling | there is one instance of each service, so nothing to replace in batches; `web` keeps sessions in its own container |
| Blue-green | best next step: it would check the new version before guests reach it. It needs a second set of containers and a traffic switch, and both versions would share one database |
| Canary | a barbershop has few bookings per day. A 5% group would be empty for hours and prove nothing |
| Feature flag | useful when one risky behaviour can be guarded. No current change needs it |

**How exposure is limited:** a person chooses the time; the check starts right after the new version is up; a failure ends the exposure without waiting for anybody.
**Limit:** during the restart the site is away for some seconds, and until the check ends guests can meet a broken version.
**Reconsider** when a release must happen during busy hours, or a second machine exists: then blue-green.

"Production" is one machine in the shop (`decisions.md`, D4). Until it is connected, the deploy job is a **rehearsal** and nothing stays online. We show the rehearsal: no machine in a shop is connected.

## The user signal: SLI and SLO (L19, L20)
| | |
|---|---|
| Eligible journeys | a guest submits a complete booking form on the website |
| Good outcome | the guest sees a booking code, **or** a clear refusal (slot taken, one booking per day) |
| Bad outcome | no usable answer: service down, too slow, or an error. A stored booking without a visible code is also bad |
| **SLI** | good journeys / eligible journeys, metric `booking_journeys_total` |
| **SLO** | at least 99% good over 7 days. Agreed by Mohamed; not yet discussed with a shop owner. One failure among 50 attempts already breaks it |
| After a release | window 30 minutes, threshold one failed journey, action: pause and decide |
| Owner | Mohamed may pause and decides; Zyad verifies with one booking by hand |

**Why not health checks:** when `booking-api` is stopped, the booking page still answers 200. The journey count noticed it, the page status did not (scenario 6 in the evidence).
**Not measured:** guests who give up before submitting, direct API clients, and *why* a journey failed. For that, read the logs of the three services at that time; there is no shared request ID to follow one booking through them (gap).

Other alerts (service down, server errors, slow answers, wrong owner passwords): `runbook.md`. All alerts are visible on a page only; nobody is notified.

## Recovery (L20)
Observe, pause, assess, act, verify. The decision table and commands are in `runbook.md`, section "Decide".

| Situation | Response | What it cannot undo |
|---|---|---|
| New version broken, database structure unchanged | **fallback**, automatic | bookings made or refused by the broken version |
| New version broken **and** structure changed | automatic **pause**, then a person chooses | the migration itself |
| Old code cannot read the new data | **fall-forward** with a corrected release | time offline until it is ready |
| Data damaged | restore the backup made before the deployment | every booking after that backup |

Rule for migrations: a release may add (with a default) but not rename or remove. Removing comes one release later, when no old version needs it.

## Completeness checklist (L20)
| Question | Demonstrated | Missing | Remaining risk and owner |
|---|---|---|---|
| **Reproduce:** exact inputs and artifact? | locked packages, images by digest, real images built and started on GitHub and on Mohamed's computer | a second computer | base images are moving tags, accepted. Mohamed |
| **Integrate:** did a check change a release action? | the mutation turns the test red; Trivy stopped a real build on GitHub; a broken release was refused by `deploy.sh` | a refused merge was not demonstrated | a fallback was seen on our computer and in a sandbox, not on GitHub |
| **Release:** are exposure, signal and owner explicit? | strategy, SLI, alerts tested on the running system | real guests; the SLO is not agreed with a shop owner | a sample of one journey does not represent every guest |
| **Recover:** is the route verified? | fallback, pause, fall-forward, restore: six scenarios | pause and fall-forward practised by us; loss of the machine | backups are on the same machine |
| **Bound:** what is not proven? | gaps in `test-cases.md` and `security.md` | load, real browsers, clock change | test gaps: accepted by Mohamed for a course project, not for real use. Security risks: Zyad, `security.md` |

Evidence: `evidence/release-and-recovery-standin-2026-12-25.txt`, `evidence/compose-and-deploy-standin-2026-12-25.txt`.

## Demonstrations to do on GitHub
1. **Green:** done, `evidence/github-first-green-run.txt`. A real stop by a gate: `evidence/github-trivy-gate-stopped-build.txt`.
2. **Red:** Actions > ci > Run workflow > tick `inject_mutation`. Expected: `test` fails, nothing is built or released. Save the link.
3. **Recovery:** done on Mohamed's computer, `evidence/fallback-on-our-computer.txt`. Repeat with `sh app/scripts/fallback-exercise.sh`.
