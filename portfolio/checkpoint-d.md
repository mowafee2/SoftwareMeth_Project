# Checkpoint D - Architecture, data, contracts (L13-L16)

## Current architecture (observed from code)
Gateway (nginx) -> `web` (Django templates, private SQLite sessions) -> `booking-api` and `identity-api` (Django REST) -> one PostgreSQL 16 server with two databases and two least-privilege roles (`app/db/init/01-init.sh`). Networks: `edge` (gateway-web), `app`, `data` (APIs-db only). Diagram: checkpoint A; with trust boundaries: `security.md`.
Not ready for horizontal scaling: `web` sessions live in a container-local SQLite file.

## Essential vs accidental complexity (L13) - proposed classification
| Component | Essential? | Why |
|---|---|---|
| booking rules + PostgreSQL constraints | essential | the no-overlap guarantee |
| identity-api as a separate service | arguably accidental | one owner account; split adds a network hop + token check per owner call |
| gateway | mostly accidental for a local demo | one entry point/CSRF Host handling (it caused the 403 issue behind `smoke-gateway.sh`) |
| Kubernetes/Terraform/Jenkins | accidental for this course scope | removed; it belongs to the graduation project, not to this repository |
Our position: only the booking rules with their constraints are essential. The rest is a cost we took over from the graduation project and keep on purpose, for the reason in `decisions.md`, D2.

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
Malformed input gives 400 with an `error` text, also for bodies that are not objects.
Gap: `POST bookings/` has no idempotency key (a client retry after a timeout may hit the one-per-person rule); web->API timeout 6 s and verify timeout 4 s, no retries found in code.

## Trade-offs (L16): microservices vs modular monolith
Costs of the current split (observed/derived): extra network hops and timeouts, token verification on every owner request, three deployables to build/scan. Benefit: clear data ownership and role separation. Keeping booking + schedule + occupancy in ONE service is deliberate - the overlap guarantee needs a single transaction.
Our position: `decisions.md`, D2.

## Main flow: a guest books a slot
```mermaid
sequenceDiagram
  participant G as Guest browser
  participant W as web
  participant B as booking-api
  participant D as booking DB
  G->>W: choose service, day, slot, name, phone
  W->>B: POST /api/booking/bookings/
  B->>D: BEGIN, lock the day (dated row, else weekly row)
  B->>D: check hours, one booking per person
  B->>D: insert booking + one row per minute (UNIQUE)
  alt all minutes free
    D-->>B: COMMIT
    B-->>W: 201 + code
    W-->>G: confirmation with the code
  else a minute is taken or a rule is broken
    D-->>B: ROLLBACK
    B-->>W: 400 + reason
    W-->>G: reason, choose another slot
  end
```

## The five questions of L16
1. **What breaks without this component?** Without `identity-api` as a separate service nothing a user sees would break; the login could be a module of `booking-api`. Without `gateway` the browser would need three addresses. Without the `Occupancy` table the no-overlap guarantee would depend on application code alone.
2. **Who decides the truth when copies disagree?** The booking database. `web` keeps a copy of the guest's booking in the session, which can be old if the owner changes it. It is only displayed: a change or a cancel is always decided by `booking-api`.
3. **What makes a retry safe after a timeout?** For booking: the same slot cannot be taken twice, so a blind retry gives a refusal, not a second booking. The guest may then see "already booked" although the first request worked, and does not get the code. An idempotency key would solve that; it is not built.
4. **Can the contract change without changing everyone?** `web` is the only consumer of both APIs. Adding a field is safe. Renaming one breaks `web/pages/api.py`, and the web tests would **not** notice, because they use stand-ins for the APIs. Only the smoke tests would.
5. **How would we notice that the design no longer fits?** Alert `SlowResponses`, or refused bookings caused by waiting. Trigger to reconsider: a second barber, because "one row per minute" assumes one chair.

## Next likely change
A second barber. `Occupancy.minute` must become unique per barber, and hours, blocks and the one-booking-per-day rule need an owner decision each. The migration can add a "first barber" to all old rows, so old data stays valid.
