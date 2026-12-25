# Checkpoint A - Context, claim, systems and stakeholders (L01-L04)

Individual checkpoint of Mohamed Trabeya. Zyad Nabil writes his own in `checkpoint-a-zyad.md`.

## Context and scope (L01)
- **Problem (first assumed in our graduation project, now confirmed by one barber):** a single barbershop takes bookings by WhatsApp and writes them on paper; double bookings and manual scheduling. Source: `evidence/barber-interview.md`.
- **Users:** customers (no account; booking code + phone) and the shop owner (login).
- **Core behaviour in scope:** pick an available slot and confirm one booking with no overlap.
- **Out of scope now:** online payment, multiple shops, public AWS deployment, notifications.
- **Constraints:** local-only run (Docker Compose), course deadline, two developers, fictional data only.
- **Thin increment:** stronger evidence for the double-booking rule, a reproducible run and a CI/CD pipeline (not new features).
- **Starting point:** our graduation project, cut down on 28 November 2026. The first commit of this repository is that version.

## Claim (L04)
**Claim:** the system prevents overlapping bookings for different customers.
- *Supporting evidence (observed):* PostgreSQL concurrency tests, `portfolio/evidence/after-tests.txt` (20/20 repeat runs pass).
- *What would weaken it:* the OLD test used the same name+phone for both requests, so it could pass via the one-booking-per-person rule -
  shown by `evidence/mutation-check.txt` (old test passes on broken code, new test fails).
- *Was unknown, now answered:* a booking could race an owner's schedule edit and both succeeded. Fixed and tested on 25 Dec 2026 (`openspec/changes/close-schedule-edit-race/`).
- *Not covered (unknown):* more than 2 parallel clients; non-PostgreSQL databases.
- *Decision:* keep the claim, because the unique minute held in every test, and widen it: a booking must also stay inside the opening hours.

### Three claims, three kinds of evidence (L04)
| Kind | Claim | Evidence so far | What could make it fail |
|---|---|---|---|
| Problem | Booking by WhatsApp and paper causes double bookings and waiting | one barber in Mestre: several times a month, and the second customer waits (`evidence/barber-interview.md`) | other shops say it rarely happens |
| Behaviour | Overlapping bookings by different customers are never both accepted | tests above | two overlapping bookings in the database |
| Outcome | The shop has fewer conflicts and less phone work after using it | **none**, and correct software does not prove it | owners keep booking by phone |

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
| Other people in the shop's data (guests booked by someone else) | Privacy of name and phone | None | None: they cannot see or delete their data | Personal data exposed |

The barber has the highest influence in practice: if writing on paper stays easier for him, the system is not used. This is why his wish for a warning (`decisions.md`, D5) is the next candidate.

## Uncertainty
| Item | Status |
|---|---|
| Overlap prevented in the tested race (2 threads, PostgreSQL 16) | observed |
| Booking and schedule edit at the same time | observed: was broken, fixed |
| Compose files, deployment and recovery scripts | start, tests and restore observed on GitHub Actions with the real images; deployment observed on GitHub as a rehearsal; fallback observed on our own computer |
| Behaviour under real customer load | unknown |
