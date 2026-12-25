# Spec: malformed input

## ADDED Requirements

### Requirement: unusable input is a client error
The APIs SHALL answer unusable input with a 4xx status and SHALL store nothing.

#### Scenario: body is not an object
- WHEN a client posts a JSON list or a text to any endpoint that takes a body
- THEN the answer is 400 and no data changes

#### Scenario: value cannot be interpreted
- WHEN a booking request holds a NUL character, a date outside the years 2000 to 2999, or a name that is not text
- THEN the answer is 400 and no booking is created

#### Scenario: guest request with a wrong code or phone
- WHEN the code or the phone of a booking does not match, whatever its type
- THEN the answer is 404 and is the same for a wrong code and for a wrong phone

#### Scenario: service outside the limits
- WHEN the owner saves a service with price 0 or less, or a duration outside 15 to 480 minutes
- THEN the answer is 400 and names the field

### Requirement: phone numbers have one stored form
The booking API SHALL store phone numbers in ASCII digits only.

#### Scenario: Arabic digits
- WHEN a guest types the phone in Arabic-Indic digits
- THEN it is stored as the same number in ASCII digits

#### Scenario: look-alike digits
- WHEN the phone contains digits of another script
- THEN the booking is refused
