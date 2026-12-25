# Proposal: refuse malformed input instead of crashing

Status: Explore, Specify, Apply, Verify done (2026-12-25) -> **Review: pending** -> **Archive: pending**

## Why
Sending unusual but easy-to-write input to the public API returned HTTP 500, without any login. Examples in the starting version (first commit):
`GET schedules/?days=abc`, `POST bookings/` with a JSON list, a name containing a NUL character, a start date in the year 1.
An owner saving a service with price 0 also got a 500. Evidence: `portfolio/evidence/security-tests-before-fix.txt`.

A 500 hides the reason from the user, fills the logs, and would make the new `ServerErrors` alert useless.
Django also hid the traceback of these errors, because `DEBUG` is off and no log handler was configured.

Two wrong acceptances were found in the same check: a name sent as a list was stored as text (`['x']`), and a phone
written with Persian digits was stored as typed, so it did not match the same phone in ASCII digits (one-booking-per-phone rule).

## What Changes
- booking-api and identity-api answer 400 (or 404 for an unknown booking) to input they cannot use.
- The booking page of `web` no longer crashes on an impossible service or date in the address.
- Unexpected errors are logged with their traceback. Security events get their own log lines.

## Out of scope
Rate limiting per IP address, request size limits, changes to valid requests or to the error texts users already see.
