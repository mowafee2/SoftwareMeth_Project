# Spec: bookings and opening hours agree

## ADDED Requirements

### Requirement: no confirmed booking outside the opening hours
When a booking and a change of opening hours that would exclude it happen at the same time, the system SHALL accept exactly one of them.

#### Scenario: booking first
- GIVEN a day open 10:00 to 22:00 through the weekly template
- WHEN a guest books 20:00 to 21:00 and, before that commits, the owner shortens the day or the week to 18:00
- THEN the booking is confirmed and the change of hours is refused

#### Scenario: change of hours first
- WHEN the owner's change is written first and the booking arrives before it commits
- THEN the change is saved and the booking is refused
