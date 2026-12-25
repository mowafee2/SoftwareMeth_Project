# Decision records (L16, L21)

One short record for each decision that is hard to undo or that someone would question later.
"Status: made" means the repository already works this way. **Owner of every decision:** Mohamed. How they were made: `ai-usage-log.md`.

## D1. Reduce the project to a local system
- **Status:** made, 28 Nov 2026
- **Options:** keep AWS, Kubernetes, Terraform and Jenkins / keep only Docker Compose and GitHub Actions
- **Chosen:** Compose and GitHub Actions. The cloud version stays outside this repository.
- **Why:** no part of the claim needs a cluster; every extra tool must be run, paid for and explained.
- **Review when:** more than one shop uses it, or it must be reachable from the internet.

## D2. Keep three services instead of merging them
- **Status:** decided, 25 Dec 2026
- **Options:** (a) keep web, booking-api and identity-api / (b) merge them into one Django application with separate modules
- **For (a):** already works; each service has its own data and database role. **Against:** every owner request needs a second network call; three images to build, scan and patch; a new failure (identity-api down means the owner is locked out).
- **For (b):** one process, no token check over the network, simpler deployment; fits a team of two. **Against:** a rewrite of working code, and one database role would see all data.
- **Fact that helps:** booking, schedule and occupancy must stay together in any design, because the no-overlap guarantee is one transaction.
- **Chosen:** (a) for this project. The services work and are tested, and a rewrite would add risk without helping a customer. We would **not** start this way again: for one shop and two developers, one application with separate modules (b) is enough, and the split mostly costs extra calls, images and failure cases.
- **Review when:** `identity-api` causes an outage, or a bigger change touches all three services at once.

## D3. A person approves every release
- **Status:** made in the workflow; approval active since the first release, 25 Dec 2026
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
The finished tasks were not estimated before they started, so no estimate is added afterwards. For the open ones, in hours:

| Task | Best | Normal | Worst | Real |
|---|---|---|---|---|
| Run with Docker from a clean clone (hidden work: Windows, ports, download) | 0.5 | 1 | 3 | |
| Manual test of the website | 0.5 | 1 | 2 | |
| Risk review from the shop's point of view | 1 | 2 | 3 | |
| Fallback exercise on our own machine | 1 | 2 | 5 | |
