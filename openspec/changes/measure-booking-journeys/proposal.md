# Proposal: measure whether guests can really book

Status: Explore, Specify, Apply, Verify done (2026-12-25) -> **Review: pending** -> **Archive: pending**

## Why
L19: a healthy process can still fail the user's task. This was true here. A release in which every booking failed passed all
health checks and `smoke-read.sh`, so `deploy.sh` would have kept it. The booking page answers HTTP 200 with a message when
`booking-api` is down, so no server-error alert noticed it either.

## What Changes
- `web` counts how each guest booking ends: confirmed, refused or failed.
- Two alerts use that count: one failure in 30 minutes, and less than 99% good answers in 7 days.
- A deployment follows one whole guest journey on the website before it counts as successful.
- If a failed release changed the database structure, the site is paused and a person decides. Before, the old code started by itself.

## Out of scope
Direct API clients, booking changes and owner bookings are not counted. No tracing of one request across services.
