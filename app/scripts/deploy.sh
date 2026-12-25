#!/bin/sh
# deploy.sh - run one tested release on this machine, and go back by itself if it does not work.
#
#   app/scripts/deploy.sh path/to/release.env     deploy that release
#   app/scripts/deploy.sh --rollback              return to the release before the current one
#
# release.env is produced by CI (job release): the commit and the digest of every tested image.
# Steps: check input -> pull -> back up the databases -> start -> health checks -> one whole guest journey.
# If a check fails (exit 1):
#   the database structure is unchanged -> FALLBACK: the previous release starts again by itself
#   the candidate changed the structure  -> PAUSE: the site goes offline and a person decides, because the
#                                           old code may not be able to read the new data (L19, L20)
# Neither one reverses a migration or removes a booking. The decision table is in portfolio/runbook.md.
set -eu
cd_app() { cd "$(dirname "$0")/.."; }
STATE=.release

say() { echo "deploy: $*"; }
die() { echo "DEPLOY FAIL: $*" >&2; exit 1; }

case "${1:-}" in
  --rollback) cd_app; NEW="$STATE/previous.env"; [ -f "$NEW" ] || die "no previous release recorded" ;;
  '') die "usage: deploy.sh release.env | --rollback" ;;
  *) [ -f "$1" ] || die "no such file: $1"
     NEW="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"; cd_app ;;
esac
[ -f .env ] || die "app/.env is missing (copy .env.example and set the passwords)"
if grep -q '=CHANGE_ME' .env; then die "app/.env still contains CHANGE_ME values"; fi

# Only images named by digest: a tag could point to something that was never tested.
for v in GATEWAY_IMAGE WEB_IMAGE BOOKING_API_IMAGE IDENTITY_API_IMAGE DB_IMAGE; do
  grep -Eq "^$v=[^[:space:]]+@sha256:[0-9a-f]{64}\$" "$NEW" || die "$v is missing or not a digest in $NEW"
done

mkdir -p "$STATE"
cp "$NEW" "$STATE/candidate.env"
release() { F="$1"; shift; docker compose --env-file .env --env-file "$F" -f compose.yaml -f compose.release.yaml -f compose.monitoring.yaml "$@"; }
migrations() { # every migration applied to either database; empty if the database is not running
  for DB in booking identity; do
    docker compose exec -T db psql -U postgres -d "$DB" -Atc 'select app, name from django_migrations order by 1, 2' 2>/dev/null || true
  done
}
journey() { # a green health check does not prove that a guest can book
  RC=0
  if python3 -c '' 2>/dev/null; then
    python3 ./scripts/smoke-booking.py "${BASE_URL:-http://127.0.0.1:8000}" || RC=$?
  else # no Python on this computer (often on Windows): use the one in the web image, on the gateway's network
    G="$(docker compose ps -q gateway)"
    docker run --rm -i --network "container:$G" --entrypoint python "$(docker inspect --format '{{.Config.Image}}' "$(docker compose ps -q web)")" \
      - http://127.0.0.1:8000 < ./scripts/smoke-booking.py || RC=$?
  fi
  if [ "$RC" -eq 3 ]; then say "WARNING: no free slot, so the guest journey was not checked. Try one booking by hand."; RC=0; fi
  return "$RC"
}
start() { release "$1" up -d --no-build --wait --wait-timeout 180 && sh ./scripts/smoke-gateway.sh "${BASE_URL:-http://127.0.0.1:8000}" && sh ./scripts/smoke-read.sh "${BASE_URL:-http://127.0.0.1:8000}" && journey; }

say "candidate: $(grep '^RELEASE_SHA=' "$STATE/candidate.env" || echo 'RELEASE_SHA unknown')"
release "$STATE/candidate.env" pull --policy missing --quiet || die "could not pull the images; the running system was not touched"
if [ -n "$(docker compose ps -q --status running db 2>/dev/null)" ]; then
  sh ./scripts/backup.sh || die "backup failed; the running system was not touched"
fi
BEFORE="$(migrations)"

if start "$STATE/candidate.env"; then
  if [ -f "$STATE/current.env" ] && ! cmp -s "$STATE/current.env" "$STATE/candidate.env"; then
    mv "$STATE/current.env" "$STATE/previous.env"
  fi
  mv "$STATE/candidate.env" "$STATE/current.env"
  echo "$(date -u +%FT%TZ) deployed $(grep '^RELEASE_SHA=' "$STATE/current.env" || true)" >> "$STATE/history.log"
  say "OK: the release is live"
  exit 0
fi

release "$STATE/candidate.env" logs --tail 40 || true
echo "$(date -u +%FT%TZ) FAILED $(grep '^RELEASE_SHA=' "$STATE/candidate.env" || true)" >> "$STATE/history.log"
if [ -n "$BEFORE" ] && [ "$BEFORE" != "$(migrations)" ]; then
  release "$STATE/candidate.env" stop gateway || true
  die "the candidate failed AFTER it changed the database structure. The site is offline on purpose (paused).
  Read 'Decide: fallback or fall-forward' in portfolio/runbook.md, then choose one:
    fallback      sh app/scripts/deploy.sh app/$STATE/current.env     (only if the old code can read the new structure)
    fall-forward  sh app/scripts/deploy.sh path/to/fixed-release.env"
fi
if [ -f "$STATE/current.env" ]; then
  say "the candidate failed its checks; starting the previous release again"
  start "$STATE/current.env" || die "the candidate failed AND the previous release did not start: follow the incident steps in portfolio/runbook.md"
  die "the candidate failed its checks; the previous release is running again"
fi
die "the candidate failed its checks and there is no earlier release to return to"
