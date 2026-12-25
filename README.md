# Ehgez Dorak (احجز دورك) - Development Methodology, Ca' Foscari

By Mohamed Trabeya and Zyad Nabil.

Arabic-language booking system for one barbershop: customers pick a free slot with just a name and phone;
the owner manages hours, services and bookings. Built as three Django services (web, booking-api, identity-api),
an nginx gateway and PostgreSQL 16, run locally with Docker Compose.

## What this repository is
- **Starting point:** our graduation project, reduced to what this course needs (local Docker Compose, tests, CI). The first commit
  is that version, from 28 November 2026. The earlier cloud version (AWS, Kubernetes, Terraform, Jenkins) is not in this repository.
- **Course work** (all later commits, and the preparation described in `portfolio/`): stronger double-booking test, run contract, CI/CD,
  specifications and portfolio. Who did what, and where AI helped: `portfolio/general-notes.md`, `portfolio/ai-usage-log.md`.

## Run it
```sh
cd app
cp .env.example .env              # PowerShell: Copy-Item .env.example .env; then replace every CHANGE_ME
docker compose up --build -d --wait
docker compose exec identity-api python manage.py createsuperuser
```
Site http://127.0.0.1:8000/ - owner login http://127.0.0.1:8000/owner/login/. Details: `app/README.md`; problems: `portfolio/checkpoint-e.md`.
Deploy, monitor, back up, roll back: `portfolio/runbook.md`.

## Test it
```sh
# needs a PostgreSQL the booking role can create test databases on
cd app/booking-api  && REQUIRE_POSTGRES=1 DB_HOST=127.0.0.1 DB_PASSWORD=... python manage.py test
cd app/identity-api && DB_ENGINE=sqlite python manage.py test
cd app/web          && python manage.py test
cd app && sh scripts/mutation-check.sh      # proves the double-booking test can fail
```
Against a running stack: `sh app/scripts/smoke-gateway.sh`, `sh app/scripts/smoke-read.sh`, `python3 app/scripts/smoke-booking.py`.
Every test with its expected result, and what is not tested: `portfolio/test-cases.md`.

## Verification status (honest)
| Item | Status |
|---|---|
| 112 tests (69 booking on PostgreSQL 16, 12 identity, 31 web), mutation check | passed in a sandbox, 25 Dec 2026: `portfolio/evidence/` |
| Compose, deployment, fallback, pause, fall-forward, restore, alerts | worked in a sandbox with **stand-in base images** |
| Tests, build with the real images, Trivy, smoke tests, restore drill on GitHub Actions | passed, 25 Dec 2026: `portfolio/evidence/github-first-green-run.txt` |
| Release and deployment on GitHub, after approval | passed as a rehearsal, 25 Dec 2026: `portfolio/evidence/github-first-release-and-deployment.txt` |
| Start, smoke tests, backup, restore and fallback on Mohamed's computer (Windows) | passed, 25 Dec 2026: `portfolio/evidence/compose-clean-run.txt`, `fallback-on-our-computer.txt` |

## Layout
`app/` services + compose, `.github/workflows/ci.yml`, `openspec/` change spec, `portfolio/` checkpoints A-E and evidence,
`monitoring/local/` Prometheus for Compose; the rest of `monitoring/` is the unused Kubernetes version.
Limits: single shop/barber, fictional Egyptian rules, HTTP on localhost, no payments or notifications. Full list: `portfolio/security.md`.
