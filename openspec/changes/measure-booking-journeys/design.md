# Design: booking journeys

- **Counted in `web`, not in `booking-api`:** only `web` knows what the guest saw. If `booking-api` is down it cannot count its own failures.
- **"Refused" is a good outcome:** the rule "slot is taken" is the system doing its job. Counting it as failure would punish busy days.
- **A timeout is a failure** even if the booking was stored, because the guest has no code.
- **The deployment check books through the real form**, on the latest free slot, and cancels at once. Cost: one cancelled "Smoke" booking per deployment in the owner's list, and that slot is blocked for a moment.
- **No free slot is "not checked", not "failed".** A fully booked shop must not cause a rollback.

Alternative rejected: a synthetic booking every few minutes. It would fill the owner's list and block real slots.
