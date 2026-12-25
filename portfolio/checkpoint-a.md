# Checkpoint A - Context, claim, systems and stakeholders (L01-L04)

## Context and scope (L01)
- **Problem (observed in README/code):** a single barbershop takes bookings by phone/WhatsApp; double bookings and manual scheduling.
- **Users:** walk-in customers (no account; booking code + phone) and the shop owner (login).
- **Core behaviour in scope:** pick an available slot and confirm one booking with no overlap.
- **Out of scope now:** online payment, multiple shops, public AWS deployment, notifications.
- **Constraints:** local-only run (Docker Compose), course deadline, two developers, fictional data only.
- **Thin increment (proposed):** the strengthened double-booking evidence + a reproducible run + a CI pipeline (not new features).
- **Starting point:** our graduation project, cut down on 28 November 2026. The first commit of this repository is that version.

## Claim (L04)
**Claim:** the system prevents overlapping bookings for different customers.
- *Supporting evidence (observed):* PostgreSQL concurrency tests, `portfolio/evidence/after-tests.txt` (20/20 repeat runs pass).
- *What would weaken it:* the OLD test used the same name+phone for both requests, so it could pass via the one-booking-per-person rule -
  shown by `evidence/mutation-check.txt` (old test passes on broken code, new test fails).
- *Not covered (unknown):* races between a booking and an owner schedule edit; more than 2 parallel clients; non-PostgreSQL databases.

## System map (L02)
```mermaid
flowchart LR
  C[Customer browser] -->|HTTP| G[Nginx gateway]
  O[Owner browser] -->|HTTP| G
  G --> W[web: Django UI + SQLite sessions]
  G --> B[booking-api]
  G --> I[identity-api]
  W -->|JSON| B
  W -->|JSON| I
  B -->|token verify| I
  B --> DB[(PostgreSQL: booking DB)]
  I --> DB2[(PostgreSQL: identity DB)]
```
Waiting / feedback in the flow (observed in code): web->API timeout 6 s, booking->identity verify timeout 4 s,
no retry logic found; a conflict returns HTTP 400 and the UI asks the customer to pick another slot (feedback loop).
Customer change/cancel is allowed until 2 h before the appointment (`CUSTOMER_CUTOFF_MINUTES`).

## Stakeholder map (L03) - draft
| Stakeholder | Interest | Influence | Decision rights | Exposure if it fails |
|---|---|---|---|---|
| Customer | Get a slot, no surprise conflicts | Low | Chooses slot | Lost time, no-show at shop |
| Barber / owner | Full chair, correct hours/prices | High | Hours, prices, cancellations | Lost income, idle time |
| Developers (us) | Passing course, maintainable system | High (technical) | Architecture and test decisions | Grade, rework |
| Instructor | Evidence of method use | High (grading) | Acceptance of portfolio | - |

`TODO(you)`: adjust influence/exposure to your real context; add anyone I missed.

## Uncertainty
| Item | Status |
|---|---|
| Overlap prevented in the tested race (2 threads, PostgreSQL 16) | observed |
| Behaviour with Docker Compose end to end | **unknown until you run it** |
| Behaviour under real customer load | unknown |
