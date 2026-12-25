# Security across the process (L23)

What is protected: customer names and phone numbers, the owner account, and the truth of the booking calendar.

## Threat model
```mermaid
flowchart LR
  subgraph T0[Untrusted: internet or local network]
    C[Guest browser]
    X[Attacker]
    O[Owner browser]
  end
  subgraph T1[edge and app networks]
    G[nginx gateway]
    W[web + private session file]
    B[booking-api]
    I[identity-api]
  end
  subgraph T2[data network]
    D1[(booking DB: names, phones)]
    D2[(identity DB: password and token hashes)]
  end
  C -->|1| G
  X -->|1| G
  O -->|1| G
  G --> W
  G -->|2 direct API access| B
  G -->|2 direct API access| I
  W --> B
  W --> I
  B -->|3 is this token valid?| I
  B -->|4 role booking| D1
  I -->|4 role identity| D2
```
Boundary 1 is where untrusted input enters. Boundary 2 matters because the gateway publishes both APIs: an attacker can skip the
web pages, so every rule must hold in the APIs themselves. The number of each threat below names the boundary it crosses.

| # | What can go wrong | Response | Check |
|---|---|---|---|
| T1 (2) | A stranger calls an owner endpoint directly | Token verified by identity-api on every call; refused if identity-api is down | `test_every_owner_endpoint_denies_...`, `..._fails_closed_...` |
| T2 (2) | A guest reads or cancels another guest's booking | Needs a 96-bit random code **and** the phone; same 404 for either mistake | `test_wrong_phone_or_code_gives_the_same_404_...` |
| T3 (1) | Guessing the owner password | 10 failures lock the login for 15 minutes; alert after 5 | `test_ten_failures_lock_and_expiry`, alert `OwnerLoginFailures` |
| T4 (1) | Malformed input crashes a service or stores bad data | One input check per API, 4xx answer | `MalformedInputTests` |
| T5 (1) | HTML in a customer name runs in the owner's browser | Django templates escape it | `test_booking_name_html_escaped` |
| T6 (1) | Another site submits a form as the owner | CSRF token on every form | `test_csrf_enforced_on_posts`, `smoke-gateway.sh` |
| T7 (4) | One service is taken over and reads the other's data | One database role per service, no access to the other database | tried by hand, refused both ways: end of `evidence/compose-and-deploy-standin-2026-12-25.txt`; rule in `app/db/init/01-init.sh` |
| T8 | A vulnerable or malicious dependency | Exact versions, weekly `pip-audit`, Trivy, actions pinned to commits | CI jobs `security`, `build-scan-smoke` |
| T9 | A password is committed to git | `.env` ignored; gitleaks searches the whole history | CI job `security` |
| T10 | An attack goes unnoticed | Security log and alerts | `SecurityLogTests`, `runbook.md` |

## Abuse cases next to the user stories
| User story | Abuse case | Acceptance rule |
|---|---|---|
| As a guest, I cancel my booking with its code and my phone | As an attacker, I have a code but not the phone | 404, nothing changes |
| As the owner, I see all bookings | As an attacker, I call `/api/booking/owner/bookings/` without the login page | 403, and the attempt is logged |
| As the owner, I log in | As an attacker, I try many passwords | locked after 10, alert after 5 |
| As a guest, I book one appointment per day | As a prankster, I fill the whole calendar with invented names and phones | **not prevented**, see R1 |

Definition of Done, extra line: every endpoint has a test for allowed and for denied access. `test_matrix_covers_every_owner_route` enforces it.

## OWASP Top 10:2025
| Risk | Here |
|---|---|
| A01 Access control | T1, T2; full matrix in `test-cases.md` |
| A02 Misconfiguration | `DEBUG` off by default; only the gateway is published, on 127.0.0.1; no default passwords. No TLS (R3) |
| A03 Supply chain | T8. On 25 Dec 2026 `pip-audit` found 7 known vulnerabilities in Django 5.2.19; updated to 5.2.20 |
| A04 Cryptography | Django password hashing; only SHA-256 hashes of random tokens are stored |
| A05 Injection | Django ORM only, no hand-written SQL in the services |
| A06 Insecure design | abuse cases above; R1 is a known design gap |
| A07 Authentication | T3; tokens end after 12 hours, at logout and at a password change |
| A08 Integrity | tested images are deployed by digest |
| A09 Logging | security log, alerts. Nobody is called (R4) |
| A10 Error handling | errors show no details to the visitor; the traceback goes to the log only |

## Remaining risks
| # | Risk | Why it stays | Accepted by |
|---|---|---|---|
| R1 | Fake bookings can fill the calendar: no phone verification and no limit per visitor | SMS costs money and is out of scope; a limit in nginx is the cheapest next step | `TODO(Zyad)` |
| R2 | Anyone can lock the owner out for 15 minutes with 10 wrong passwords | One lock for the single account is simple; the alternative (lock per address) is weaker against many addresses | `TODO(Zyad)` |
| R3 | HTTP without TLS | Runs on 127.0.0.1 only. Must be solved before any public use | `TODO(Zyad)` |
| R4 | An alert is visible only to someone who opens the Prometheus page | No mail or chat account is connected | `TODO(Zyad)` |
| R5 | The lookup limit uses a key sent by the caller, so a direct API client can avoid it | Guessing a 96-bit code is not realistic, so the limit is a second barrier only | `TODO(Zyad)` |
| R6 | Booking codes appear in access logs; backups hold names and phones unencrypted | A code alone opens nothing; backups are readable by the owner's account only | `TODO(Zyad)` |
| R7 | No dynamic scan of the running system | Declared in `test-cases.md` | `TODO(Zyad)` |
