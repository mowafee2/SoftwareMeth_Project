# Runbook: deploy, watch, recover (L19, L20)

For whoever runs the system after me. All commands start in the repository folder. On Windows use Git Bash or WSL for the `.sh` scripts.

## Deploy
Normal way: push to `main`, wait for the tests, approve the `release` step in GitHub Actions. The `deploy` job then
backs up both databases, starts the tested images and follows one guest journey: open the page, book, see the code, cancel. If that fails it returns
to the previous release, or takes the site offline if the database structure changed. Each deployment leaves one cancelled booking named "Smoke ..." in the owner's list.

By hand, with the `release.env` file from the workflow run (artifact `release`):
```sh
docker login ghcr.io                          # needs a token that can read packages
sh app/scripts/deploy.sh path/to/release.env
sh app/scripts/deploy.sh --rollback           # back to the release before the current one
```
`app/.release/` remembers the current and the previous release and keeps a history.

**Connect a real machine (once):** private repository only. GitHub: Settings > Actions > Runners > New self-hosted runner, on a Linux machine
with Docker, with a label such as `shop`. On that machine create a folder, for example `/srv/ehgez/app`, and in it `.env` from
`.env.example`. In GitHub set the variables `DEPLOY_RUNNER=shop` and `DEPLOY_DIR=/srv/ehgez`. Without them the job is a rehearsal.

## Watch
| Where | What |
|---|---|
| http://127.0.0.1:9090/alerts | the alerts below. After a release, look for 30 minutes |
| http://127.0.0.1:9090/graph?g0.expr=booking:journeys:good_ratio_7d | share of good booking journeys, target 0.99 |
| `docker compose ps` (in `app/`) | health of every container |
| `docker compose logs booking-api identity-api \| grep event=` | security events: logins, refused access, owner changes |

Locally, start monitoring with `docker compose -f compose.yaml -f compose.monitoring.yaml up --build -d --wait`. A deployed release has it already.

| Alert | Means | First step |
|---|---|---|
| **BookingJourneyFailed** | a guest tried to book in the last 30 minutes and got no usable answer | new release: `docker compose stop gateway`, then "Decide"; otherwise read the logs of `web` and `booking-api` |
| **BookingObjectiveMissed** | less than 99% good journeys in 7 days | find and fix the cause before any new feature |
| ServiceDown | a service has not answered for 1 minute | `docker compose ps`, then its log |
| ServerErrors | a service answered 5xx in the last 5 minutes | read the traceback in its log |
| SlowResponses | 5% of requests need more than 1 second | compare services; look for waiting database locks |
| OwnerLoginFailures | 5 or more refused logins in 15 minutes | ask the owner; if it was not them, change the password |

**Limit:** nobody is notified. Someone must open the page. `TODO(Zyad)`: who looks, and how often?

## Back up and restore
```sh
sh app/scripts/backup.sh          # writes app/backups/<time>/booking.dump and identity.dump
sh app/scripts/restore-drill.sh   # restores the newest backup into a temporary database and compares row counts
```
Every deployment makes a backup first. Copy backups to a second machine; they contain customer data. `TODO(Zyad)`: how often, and how
much data may be lost? A daily backup means up to one day of bookings.

Real restore. It **replaces** the live data, so make a fresh backup first even if the data looks broken:
```sh
cd app
docker compose stop gateway web booking-api identity-api
docker compose exec -T db pg_restore -U postgres --clean --if-exists --no-owner --role=booking  -d booking  < backups/<time>/booking.dump
docker compose exec -T db pg_restore -U postgres --clean --if-exists --no-owner --role=identity -d identity < backups/<time>/identity.dump
docker compose start identity-api booking-api web gateway
sh scripts/smoke-read.sh
```

## Decide: fallback or fall-forward
`deploy.sh` falls back by itself when the database structure did not change. Otherwise it stops the site, and you decide:

1. **State:** can the old version read and write the current tables? A new table or a new column with a default: usually yes. Something renamed, removed or required: no.
2. **Contracts:** does `web` still understand the API answers of the version you want to start? All services change together in a release, so normally yes.
3. **Effects:** which bookings did guests make in the meantime? They were told a time. Nobody may remove them without a call.
4. **Choose:**

| Answer | Do |
|---|---|
| Old version can work with the current data | fallback: `sh app/scripts/deploy.sh app/.release/current.env` |
| It cannot, and the fault is understood | fall-forward: correct it, let CI build it, `sh app/scripts/deploy.sh release.env` |
| It cannot, and data is damaged | restore the backup made by this deployment, then fallback. Compare the bookings first |

5. **Verify:** `python3 app/scripts/smoke-booking.py`, then watch `BookingJourneyFailed` for 30 minutes. Write down what happened and what remains.

To go back later from a release that seemed fine: `sh app/scripts/deploy.sh --rollback`. Ask question 1 first.

## Incident steps
1. **Contain:** `docker compose stop gateway` takes the site offline and keeps the data. If the owner account may be stolen: `docker compose exec identity-api python manage.py changepassword <name>`, then end every open session: `docker compose exec db psql -U postgres -d identity -c 'delete from accounts_ownertoken'`.
2. **Keep evidence:** `docker compose logs --no-color > incident.log` before you restart anything.
3. **Tell** the owner; if customer data was exposed, the owner must check the legal duty to report it.
4. **Recover:** roll back or restore, then run `smoke-read.sh`.
5. **Learn:** write what happened, why it was possible, how it was noticed. Then add one test or one alert that would have caught it.

### Practice record
Practise a failed release at any time: `sh app/scripts/fallback-exercise.sh`. It deploys a good release and then one in which nobody can book, and checks that the good one comes back. Your data stays.

| Date | Exercise | Result |
|---|---|---|
| 2026-12-25 | broken release, automatic return to the previous one | worked in a sandbox with stand-in images: `evidence/compose-and-deploy-standin-2026-12-25.txt` |
| 2026-12-25 | restore drill, and a real restore after deleting all bookings | worked, same file |
| 2026-12-25 | release with green health in which nobody can book: automatic fallback | worked: `evidence/release-and-recovery-standin-2026-12-25.txt` |
| 2026-12-25 | broken release that changed the database: pause, fall-forward, later fallback by hand | worked, same file |
| 2026-12-25 | backup and restore drill by Mohamed on his computer | worked, 7 seconds: `evidence/compose-clean-run.txt` |
| 2026-12-25 | release in which nobody can book, by Mohamed on his computer | refused; the good release was running again: `evidence/fallback-on-our-computer.txt` |
