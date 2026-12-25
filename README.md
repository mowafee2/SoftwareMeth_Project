# Ehgez Dorak (احجز دورك) - course edition (Development Methodology, L01-L18)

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
docker compose up --build -d
docker compose exec identity-api python manage.py createsuperuser
```
Site http://127.0.0.1:8000/ - owner login http://127.0.0.1:8000/owner/login/. Details: `app/README.md`.

## Test it
```sh
# needs a PostgreSQL the booking role can create test databases on
cd app/booking-api  && REQUIRE_POSTGRES=1 DB_HOST=127.0.0.1 DB_PASSWORD=... python manage.py test
cd app/identity-api && DB_ENGINE=sqlite python manage.py test
cd app/web          && python manage.py test
cd app && ./scripts/mutation-check.sh      # proves the double-booking test can fail
```
Against a running stack: `app/scripts/smoke-gateway.sh` and `python3 app/scripts/smoke-booking.py`.

## Verification status (honest)
| Item | Status |
|---|---|
| 86 tests (52 booking on PostgreSQL 16, 8 identity, 26 web) | passed locally (observed), see `portfolio/evidence/` |
| Mutation check, smoke scripts on a non-Docker 3-process stack | passed locally (observed) |
| Docker Compose run, image builds | **not run yet** (no Docker where this was prepared) |
| GitHub Actions workflow | passes `actionlint`; **not run on GitHub yet** |
| Trivy scan | **not run yet** |

## Layout
`app/` services + compose, `.github/workflows/ci.yml`, `openspec/` change spec, `portfolio/` checkpoints A-E and evidence,
`monitoring/` retained Prometheus/Grafana manifests (optional, Kubernetes-oriented, not part of the local run).
Limits: single shop/barber, fictional Egyptian rules, HTTP on localhost, no payments or notifications.
