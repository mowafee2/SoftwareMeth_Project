# Spec: booking journeys

## ADDED Requirements

### Requirement: the outcome the guest saw is counted
The website SHALL count every complete booking form of a guest exactly once, as confirmed, refused or failed.

#### Scenario: booking accepted
- WHEN the guest reaches the confirmation page with a booking code
- THEN the attempt is counted as confirmed

#### Scenario: a rule says no
- WHEN booking-api refuses the booking with a reason
- THEN the attempt is counted as refused

#### Scenario: no usable answer
- WHEN booking-api is down, too slow or answers with a server error
- THEN the attempt is counted as failed, although the page itself is shown normally

### Requirement: a release must let a guest book
A deployment SHALL succeed only after one guest journey worked on the website, unless there is no free slot to try.

#### Scenario: health checks pass but booking is broken
- GIVEN the database structure did not change
- WHEN the journey fails
- THEN the previous release starts again and the deployment fails

#### Scenario: the failed release changed the database structure
- WHEN the journey fails
- THEN the site goes offline and a person chooses between fallback and fall-forward
