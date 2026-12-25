# Decision records (L16, L21)

One short record for each decision that is hard to undo or that someone would question later.
"Status: made" means the repository already works this way. **Owner of every decision: `TODO(you)`** (confirm, or change it and say why).

## D1. Reduce the project to a local system
- **Status:** made, 28 Nov 2026
- **Options:** keep AWS, Kubernetes, Terraform and Jenkins / keep only Docker Compose and GitHub Actions
- **Chosen:** Compose and GitHub Actions. The cloud version stays outside this repository.
- **Why:** no part of the claim needs a cluster; every extra tool must be run, paid for and explained.
- **Review when:** more than one shop uses it, or it must be reachable from the internet.

## D2. Keep three services instead of merging them
- **Status:** `TODO(you)`: this is your position to take
- **Options:** (a) keep web, booking-api and identity-api / (b) merge them into one Django application with separate modules
- **For (a):** already works; each service has its own data and database role. **Against:** every owner request needs a second network call; three images to build, scan and patch; a new failure (identity-api down means the owner is locked out).
- **For (b):** one process, no token check over the network, simpler deployment; fits a team of two. **Against:** a rewrite of working code, and one database role would see all data.
- **Fact that helps:** booking, schedule and occupancy must stay together in any design, because the no-overlap guarantee is one transaction.
- **Review when:** `TODO(you)`

## D3. A person approves every release
- **Status:** made in the workflow; active only after the approval is configured in GitHub
- **Options:** deploy every green build / wait for approval
- **Chosen:** approval, then everything after it is automatic, including the return to the previous version.
- **Why:** an unnoticed error costs real appointments, and releases are rare, so waiting costs little.
- **Review when:** releases become frequent and the checks have caught every problem for a while.

## D4. "Production" is one machine in the shop
- **Status:** proposed; until a machine is connected, the deployment job runs as a rehearsal on a temporary GitHub machine
- **Options:** cloud server / self-hosted runner on the shop's computer / no deployment
- **Chosen:** self-hosted runner. No monthly cost, and the customer data stays in the shop.
- **Risk accepted:** if that machine breaks, the service stops. Backups must be copied to a second place.
- **Review when:** guests must book from outside the shop's network. That also needs TLS.

## D5. Refuse a change of hours that contradicts a booking
- **Status:** made in the graduation project, completed on 25 Dec 2026 for simultaneous requests
- **Options:** cancel the bookings automatically / refuse and let the owner decide
- **Chosen:** refuse. A guest never loses an appointment without a person deciding it.
- **User feedback, 25 Dec 2026:** a barber in Mestre wants a warning, not a block (`evidence/barber-interview.md`).
- **Different view in the team:** Mohamed would also allow the change after a warning, because the owner knows his shop. We keep the refusal for this version, because a warning needs a new screen and a rule for the affected guests. It is the next candidate for a change.
- **Review when:** owners say they cannot close quickly in an emergency. Next step then: a warning with the list of affected bookings, and the owner confirms.

## D6. Replace all at once, checked by a guest journey
- **Status:** made, 25 Dec 2026
- **Options:** rolling / blue-green / canary / feature flag / replace all at once. Comparison: `checkpoint-e.md`
- **Chosen:** replace all at once. One machine, one instance, few bookings per day.
- **Accepted:** some seconds offline, and a short time in which guests can meet a broken version.
- **Review when:** releases must happen in busy hours; then blue-green.

## D7. Pause instead of automatic fallback when the database changed
- **Status:** made, 25 Dec 2026
- **Options:** always start the old version / always wait for a person / decide by whether a migration ran
- **Chosen:** decide by migration. Old code on a new structure can damage data; an offline site only costs time.
- **Review when:** pauses happen for harmless migrations.

## Estimate for the remaining work (L21)
Give best, normal and worst in hours **before** you start, then write the real time next to it.

| Task | Best | Normal | Worst | Real |
|---|---|---|---|---|
| Run with Docker from a clean clone | `TODO(you)` | | | |
| First green run on GitHub (hidden work: image scan findings, permissions) | `TODO(you)` | | | |
| Review the four OpenSpec changes in pull requests | `TODO(you)` | | | |
| Fill the personal parts of the portfolio | `TODO(you)` | | | |
