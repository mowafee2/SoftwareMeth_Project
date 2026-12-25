# Checkpoint D - Architecture, data, contracts (L13-L16)

## Current architecture (observed from code)
Gateway (nginx) -> `web` (Django templates, private SQLite sessions) -> `booking-api` and `identity-api` (Django REST) -> one PostgreSQL 16 server with two databases and two least-privilege roles (`app/db/init/01-init.sh`). Networks: `edge` (gateway-web), `app`, `data` (APIs-db only). See the diagram in checkpoint A and `app/README.md`.
Not ready for horizontal scaling: `web` sessions live in a container-local SQLite file.

## Essential vs accidental complexity (L13) - proposed classification
| Component | Essential? | Why |
|---|---|---|
| booking rules + PostgreSQL constraints | essential | the no-overlap guarantee |
| identity-api as a separate service | arguably accidental | one owner account; split adds a network hop + token check per owner call |
| gateway | mostly accidental for a local demo | one entry point/CSRF Host handling (it caused the 403 issue behind `smoke-gateway.sh`) |
| Kubernetes/Terraform/Jenkins | accidental for this course scope | removed; it belongs to the graduation project, not to this repository |
`TODO(you)`: argue your own position.

## Responsibility / Conway (L14)
Two developers working on everything together, so the service boundaries mirror course structure, not team boundaries. Redis was **not** added (optional in the plan); no evidence it is needed.

## Data model (L15)
```mermaid
erDiagram
  Service ||--o{ Booking : "PROTECT"
  Booking ||--o{ Occupancy : "1 row per minute"
  Schedule ||--o{ Block : "day"
  Block ||--o{ Occupancy : "1 row per minute"
  Schedule {
    date day UK
    bool closed
    time opens
    time closes
  }
  WeeklyHours {
    int weekday UK
    bool closed
    time opens
    time closes
  }
  Service {
    string name
    decimal price
    int duration
    bool active
  }
  Booking {
    string code UK
    string name
    string phone
    string service_name
    decimal price
    int duration
    datetime start
    datetime end
    string status
  }
  Block {
    datetime start
    datetime end
  }
  Occupancy {
    datetime minute UK
    int booking_id FK
    int block_id FK
  }
```
Key points (observed): `Occupancy.minute` is UNIQUE; a CHECK constraint makes each row belong to exactly one of booking/block; price, duration and service name are **copied onto the booking** so later service edits don't rewrite history; `WeeklyHours` is a template, a dated `Schedule` overrides it.
Data ownership: booking DB belongs to booking-api, identity DB to identity-api; cross-service data is only exchanged via HTTP.

## REST contracts (L15) - from `urls.py`
| Service | Public | Owner (needs `Authorization: Bearer`) |
|---|---|---|
| booking-api | `GET services/ schedules/ availability/ shop/`, `POST bookings/`, `POST bookings/lookup/`, `POST bookings/<code>/{change,cancel}/` | `.../owner/{bookings,schedules,weekly,services,blocks,shop}/...` |
| identity-api | `POST login/` | `POST logout/ password/`, `POST verify/` (used by booking-api) |
Responses use HTTP 400 for rule violations (conflict, window, duplicate person), 403 for missing/invalid owner token.
Gaps (proposed risks, not verified): `POST bookings/` has no idempotency key (a client retry after a timeout may hit the one-per-person rule); web->API timeout 6 s and verify timeout 4 s, no retries found in code.

## Trade-offs (L16): microservices vs modular monolith
Costs of the current split (observed/derived): extra network hops and timeouts, token verification on every owner request, three deployables to build/scan. Benefit: clear data ownership and role separation. Keeping booking + schedule + occupancy in ONE service is deliberate - the overlap guarantee needs a single transaction.
`TODO(you)`: record the alternative you would pick and why.
