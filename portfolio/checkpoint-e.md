# Checkpoint E - Reproducibility, artifact identity, CI/CD, release (L17-L18)

## Run contract (L17)
**Needs:** Docker Desktop / Docker with Compose v2. Tested versions: `TODO(you)` record `docker --version` / `docker compose version` from YOUR machine.
```sh
cd app
cp .env.example .env            # PowerShell: Copy-Item .env.example .env   -> then replace every CHANGE_ME
docker compose up --build -d
docker compose ps
docker compose exec identity-api python manage.py createsuperuser   # owner account (demo data only)
```
**Expect:** site at http://127.0.0.1:8000/, owner login at http://127.0.0.1:8000/owner/login/ (the plan PDF says `/login/owner/` - that path is a typo; the app serves `/owner/login/`).
**Common problems:** compose stops with "Set BOOKING_DB_PASSWORD in .env" (fill the three passwords); changing DB passwords after first start has no effect because the init script only runs on an empty volume (`docker compose down -v` resets data); recreating `web` ends owner sessions.
**Status:** `observed` = tests and smoke scripts on a local non-Docker stack; **Docker Compose has NOT been run by me.** `TODO(you)`: run it from a clean clone and paste output into `evidence/compose-clean-run.txt`.

## Artifact identity
- Source: git commit SHA. Dependencies: `requirements.lock` per service (resolved 2026-11-28, tests re-run on those versions - observed).
- Base images: `python:3.12-alpine`, `postgres:16-alpine`, `nginx:stable-alpine` are **floating tags**; CI records image IDs/digests in `artifact-identity.txt`. `TODO(you)`: after your first real build, pin base images by digest.
- Build once, test the same image: CI builds with `docker compose build`, then `docker compose up --no-build` runs the identical images.

## CI/CD pipeline (L18) - `.github/workflows/ci.yml`
Push/PR -> **test** (PostgreSQL service, `REQUIRE_POSTGRES=1`, mutation check) -> **pull db image + build once** -> record identity -> **Trivy** gate -> run same images -> **smoke** (gateway Host/CSRF + booking e2e) -> logs/artifacts -> **release-gate** (manual approval via GitHub Environment `release`).
Status: `actionlint` passes (observed); **never executed on GitHub** (unknown).
Trivy policy (proposed): the gate blocks HIGH/CRITICAL findings that have a fix. `--ignore-unfixed` **hides** unfixed findings from the gate, so they are NOT reported by it; a separate report-only step (`trivy-report-all.log`, never blocks) lists them. Waivers in `.trivyignore` need reason + review date.
Release verification (observed with a stubbed docker, 6 scenarios; not run on GitHub): the release job fails if the expected image count is missing/zero, any image ID differs, or fewer images were verified than expected.
Smoke honesty: `smoke-gateway.sh` only proves Host/CSRF handling (it still passes if a backend is down - I verified this); `smoke-booking.py` is the one that proves the system works.

## Release strategy and recovery (proposed, not exercised)
Environments: local (dev), CI (test), optional local staging. No public production. **Continuous Delivery** with human approval; not Continuous Deployment.
**Build once, promote the same artifact:** after tests, scan and smoke pass, CI saves the exact tested images (`docker save`) as the `tested-images` artifact (14-day retention). The release job loads them and compares each image ID with `artifact-identity.txt`; a mismatch fails the job. Optional stronger version (not done): push to GitHub Container Registry tagged with the commit SHA and record the digest.
Stop on failing booking tests or smoke. Rollback: redeploy previous approved commit/artifact, after checking DB migration compatibility. Data recovery drill to try: `docker compose exec db pg_dump -U postgres booking > booking.sql`, restore into a fresh volume.

## Manual approval is NOT enforced by the workflow file
`environment: release` only names an environment. Approval exists only if the repo has it configured:
- [ ] GitHub repo -> Settings -> Environments -> `release` -> **Required reviewers** (add yourself or a classmate; on a private repo of a free account this feature may be unavailable - then say so and record the limitation).
- [ ] Save a screenshot of the setting and of a run waiting for approval in `evidence/`.
Until both boxes are ticked, treat the release gate as **proposed**.

## Gate demonstration (to do)
1. Green run: push the branch, save the run URL + downloaded artifacts in `evidence/`.
2. Red run: Actions -> ci -> Run workflow -> tick `inject_mutation`. Expected: `test` fails, later jobs do not run, no release. Save the URL. (Never merge/deploy it.)
