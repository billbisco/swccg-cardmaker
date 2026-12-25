#!/bin/bash
# Put the card maker live on the swccg.com VPS. Run as root from the git checkout: /opt/swccg-cardmaker/deploy.sh
#
#   deploy.sh                 deploy origin/main
#   deploy.sh --ref <ref>     deploy another branch, tag or commit (going back: --ref <older commit>)
#   deploy.sh --check         build and test it, but leave the live one alone
#   deploy.sh --force         even if that commit is already live
#
# The new version runs in its own container and must pass webapp/smoke.py before the live one is stopped. If it fails
# there, or after the switch, the old version stays or comes back. Exit 0 = live, 1 = refused (old version is live).
# Do not put a time limit around it: how long a build takes depends on what else the server is doing.
#   service -> container swccg_cardmaker, 127.0.0.1:17010, nginx proxies /cardmaker/api/
#   static UI -> /var/www/swccg.com/cardmaker/
#   remaster art -> /opt/swccg-cardmaker-src/src (the OVS transcriptions' slips/scans, not in git: copyright + size)
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
REF=origin/main; CHECK=; FORCE=; ARGS=("$@")
while [ $# -gt 0 ]; do case "$1" in --ref) REF=$2; shift 2;; --check) CHECK=1; shift;; --force) FORCE=1; shift;; *) echo "unknown option $1" >&2; exit 2;; esac; done
T0=$(date +%s); say() { echo "[$(( $(date +%s) - T0 ))s] $*"; }; die() { say "REFUSED: $*"; exit 1; }
LIVE=swccg_cardmaker; CAND=swccg_cardmaker_candidate; PREV=swccg_cardmaker_previous; DATA=/opt/swccg-cardmaker-data; CDATA=/opt/swccg-cardmaker-candidate

if [ -z "${CM_DEPLOY_UPDATED:-}" ]; then
  exec 9>/run/lock/swccg-cardmaker-deploy.lock; flock -n 9 || { say "waiting for another card maker deploy"; flock 9; }
  [ -z "$(git status --porcelain)" ] || { git status --short; die "this checkout has local changes; commit them to the repo or remove them"; }
  git fetch -q --tags origin; git rev-parse -q --verify "$REF^{commit}" >/dev/null || REF="origin/$REF"
  git checkout -q --detach "$REF"
  CM_DEPLOY_UPDATED=1 exec "$(readlink -f "$0")" ${ARGS[@]+"${ARGS[@]}"}    # go on with that version's own script
fi
SHA=$(git rev-parse HEAD); SHORT=${SHA:0:12}
say "commit $(git log -1 --format='%h %s')"
now=$(curl -s -m 10 http://127.0.0.1:17010/api/health | grep -o '"commit": "[0-9a-f]*"' | cut -d'"' -f4 || true)
if [ "$now" = "$SHA" ] && [ -z "$FORCE$CHECK" ]; then say "already live"; exit 0; fi

BASE=swccg-cardmaker-base:$( (cat webapp/Dockerfile.base; git rev-parse HEAD:assets/fonts/NotoSansJP) | sha256sum | cut -c1-12)
echo "$SHA" > BUILD_COMMIT; chmod -R a+rX assets webapp cards gempdata ./*.py BUILD_COMMIT    # the service user (10010) must be able to read them
if ! docker image inspect "$BASE" >/dev/null 2>&1; then
  say "building $BASE (only when its Dockerfile or fonts change)"
  docker build -q -f webapp/Dockerfile.base -t "$BASE" . 2>/dev/null || die "the base image did not build"
fi
docker build -q --build-arg BASE="$BASE" -f webapp/Dockerfile -t "swccg-cardmaker:c-$SHORT" . >/dev/null 2>&1 || die "the image did not build (run: docker build --build-arg BASE=$BASE -f webapp/Dockerfile .)"
say "image built"

run() {    # name, host port, data folder, restart policy
  docker run -d --name "$1" --restart "$4" --memory 1500m --cpus 2 --shm-size 256m -p "127.0.0.1:$2:8790" -v "$3:/data" \
    -v /opt/swccg-holotable:/holotable:ro -v /opt/swccg-cardmaker-src/src:/app/src:ro "swccg-cardmaker:c-$SHORT" >/dev/null; }
drop_candidate() { docker rm -f $CAND >/dev/null 2>&1 || true; rm -rf "$CDATA"; }
trap drop_candidate EXIT
drop_candidate; mkdir -p "$CDATA" "$DATA"; chown 10010:10010 "$CDATA" "$DATA"
run $CAND 17019 "$CDATA" no
if ! docker exec $CAND python3 webapp/smoke.py --commit "$SHA"; then timeout 20 docker logs --tail 25 $CAND 2>&1 || true; die "the new version failed its test"; fi
drop_candidate; say "tested"
[ -z "$CHECK" ] || { say "check only: the live version was not changed"; exit 0; }

restore() { say "the new version did not come up; putting the old one back"; docker rm -f $LIVE >/dev/null 2>&1 || true
  if docker inspect $PREV >/dev/null 2>&1; then docker rename $PREV $LIVE; docker start $LIVE >/dev/null; fi; die "old version restored"; }
docker rm -f $PREV >/dev/null 2>&1 || true
if docker inspect $LIVE >/dev/null 2>&1; then docker rename $LIVE $PREV; docker stop -t 5 $PREV >/dev/null; fi
run $LIVE 17010 "$DATA" unless-stopped || restore
ok=; for _ in $(seq 60); do curl -s -m 5 http://127.0.0.1:17010/api/health | grep -q "$SHA" && { ok=1; break; }; sleep 1; done
[ -n "$ok" ] || restore
mkdir -p /var/www/swccg.com/cardmaker; cp -r webapp/static/. /var/www/swccg.com/cardmaker/; chmod -R a+rX /var/www/swccg.com/cardmaker
docker rm -f $PREV >/dev/null 2>&1 || true
docker tag "swccg-cardmaker:c-$SHORT" swccg-cardmaker:latest
# keep the three newest builds for going back (they share the base image's layers)
docker images swccg-cardmaker --format '{{.CreatedAt}}|{{.Tag}}' | grep '|c-' | sort -r | tail -n +4 | cut -d'|' -f2 | while read -r t; do docker rmi "swccg-cardmaker:$t" >/dev/null 2>&1 || true; done
say "LIVE $SHORT  https://swccg.com/cardmaker/"
