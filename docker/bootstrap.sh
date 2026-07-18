#!/usr/bin/env bash
# Phase-0 Gate 1: warm the Maven cache and prove a green baseline on a pristine
# subject inside the container. Copies the (read-only mounted) subject into an
# ephemeral /work sandbox so the host tree is never touched.
set -euo pipefail

SUBJECT="${1:-Zappos_zappos-json}"
SRC="/opt/thirdparty/ChatTester/Repos/${SUBJECT}"
WORK="/work/Repos/${SUBJECT}"

echo "== Warm-up & baseline: ${SUBJECT} =="
if [ ! -d "$SRC" ]; then
  echo "ERROR: subject not mounted at $SRC" >&2
  echo "       check the ChatTester bind mount in docker-compose.yml" >&2
  exit 2
fi

rm -rf "$WORK"
mkdir -p "$(dirname "$WORK")"
cp -r "$SRC" "$WORK"
cd "$WORK"

# Ephemeral git sandbox (reset point), independent of our repo.
git init -q
git add -A
git -c user.email=sandbox@mutap -c user.name=sandbox commit -q -m "sandbox baseline" || true

echo "-- resolving dependencies (needs network on first run; then cached in m2-cache)"
mvn -q -Dcheckstyle.skip=true dependency:go-offline test-compile

echo "-- offline test (baseline lifecycle on JDK 8)"
mvn -o -q -Dcheckstyle.skip=true test

echo "BASELINE OK: ${SUBJECT} compiles and the test lifecycle runs green on JDK 8."
