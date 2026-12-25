#!/bin/sh
# fallback-exercise.sh - practise a failed release on this computer (portfolio/runbook.md, practice record).
#   1. builds the current code and deploys it as a good release
#   2. makes a second release whose health checks stay green but in which no guest can book
#   3. deploys it: deploy.sh must refuse it and start the good release again
# Your data stays: the same database volume is used and backed up before each deployment.
# Usage: sh app/scripts/fallback-exercise.sh        Exit 0 = the fallback worked.
set -eu
cd "$(dirname "$0")/.."
fail() { echo "EXERCISE FAIL: $1"; exit 1; }
mkdir -p .release

digest() { # image name -> name@sha256:... (needs an image store that gives local images a digest)
  D=$(docker image inspect --format '{{range .RepoDigests}}{{println .}}{{end}}' "$1" | grep "^$2@" | head -1)
  [ -n "$D" ] || fail "no digest for $1. Docker Desktop: Settings > General > 'Use containerd for pulling and storing images'"
  echo "$D"
}
release_file() { # file, release name, web image
  {
    echo "RELEASE_SHA=$2"
    echo "GATEWAY_IMAGE=$(digest ehgez-gateway ehgez-gateway)"
    echo "WEB_IMAGE=$(digest "$3" "$3")"
    echo "BOOKING_API_IMAGE=$(digest ehgez-booking-api ehgez-booking-api)"
    echo "IDENTITY_API_IMAGE=$(digest ehgez-identity-api ehgez-identity-api)"
    echo "DB_IMAGE=$(digest postgres:16-alpine postgres)"
  } > "$1"
  [ "$(grep -c '@sha256:' "$1")" -eq 5 ] || fail "could not write $1"
}

echo "== 1. Build and deploy a good release"
docker compose build --quiet
release_file .release/exercise-good.env exercise-good ehgez-web
sh scripts/deploy.sh .release/exercise-good.env || fail "the good release did not start, so there is nothing to practise"
GOOD=$(docker inspect --format '{{.Config.Image}}' "$(docker compose ps -q web)")

echo "== 2. Make a release with green health checks in which every booking fails"
printf 'FROM ehgez-web\nRUN printf "\\ndef create_booking(*a, **k):\\n    raise Unavailable(\\"broken on purpose\\")\\n" >> pages/api.py\n' | docker build --quiet -t ehgez-web-broken - > /dev/null
release_file .release/exercise-broken.env exercise-broken ehgez-web-broken

echo "== 3. Deploy it. This must fail and return to the good release"
if sh scripts/deploy.sh .release/exercise-broken.env; then fail "the broken release was accepted"; fi
NOW=$(docker inspect --format '{{.Config.Image}}' "$(docker compose ps -q web)")
[ "$NOW" = "$GOOD" ] || fail "web runs $NOW instead of $GOOD"
echo "== History"
tail -2 .release/history.log
echo "EXERCISE OK: the broken release was refused and the good one is running again"
