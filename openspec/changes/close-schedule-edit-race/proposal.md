# Proposal: a booking and a change of hours must not contradict each other

Status: Explore, Specify, Apply, Verify done (2026-12-25) -> **Review: pending** -> **Archive: pending**

## Why
Checkpoint A listed "races between a booking and an owner schedule edit" as **unknown**. A test now answers it: the race was real.
On a day that follows the weekly template, a guest could book 20:00 while the owner shortened that day to 18:00, and **both
succeeded**. The guest then holds a confirmed booking for a closed shop. Three of the four tested orders failed in the starting version (`portfolio/evidence/security-tests-before-fix.txt`).

Cause: the booking locked the weekly row, but the schedule edit did not. Each one checked the data before it could see the other's write.

## What Changes
- Everything that books on a template day, or creates the dated row of a day, first locks the weekly row of that weekday.
- The booking reads the day's hours again after it gets the lock.

## Out of scope
The overlap guarantee between bookings (unchanged: `Occupancy.minute` is unique) and what happens to bookings when the owner really must close.
