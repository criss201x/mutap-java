#!/usr/bin/env bash
# Start / pause / resume the F7 generalisation arm (deepseek-coder-v2).
#
# Runs DETACHED, so it survives this terminal and any agent session: the grid is
# hours of compute and should not depend on who is watching. Pausing is a plain
# container stop -- the ledger is written atomically after every cell, so the
# worst case is losing the cell in flight, which re-runs whole rather than
# leaving a half-measured result.
#
#   ./brazo.sh start     launch (or resume) in the background
#   ./brazo.sh pause     stop after the current cell is lost; progress is kept
#   ./brazo.sh log       follow the live output
#   ./brazo.sh status    same as ./progreso.sh
set -euo pipefail
cd "$(dirname "$0")"

NAME=f7-deepseek-arm
MODEL=deepseek-coder-v2:16b
SEED=20260728
SUBJECTS='LocaleUtils.toLocale,PatternOptionBuilder.parsePattern,StringUtils.stripStart,CharSetUtils.squeeze,Conversion.intArrayToLong'

case "${1:-status}" in
  start)
    if sudo docker ps --format '{{.Names}}' | grep -qx "$NAME"; then
      echo "already running; ./brazo.sh log to follow it"; exit 0
    fi
    sudo docker rm -f "$NAME" >/dev/null 2>&1 || true
    # The seed must be passed explicitly every time: the driver refuses to run
    # against a ledger built under a different one, which is what keeps every
    # subject's signal/eval split identical across a pause.
    sudo docker compose -f docker/docker-compose.yml run -d --name "$NAME" \
      -e LLM_MODEL="$MODEL" \
      -e MUTAP_PARTITION_SEED="$SEED" \
      -e F7_SUBJECTS="$SUBJECTS" \
      runner f7-grid
    echo "started detached as $NAME"
    echo "  follow:  ./brazo.sh log      progress: ./progreso.sh      pause: ./brazo.sh pause"
    ;;
  pause|stop)
    sudo docker stop "$NAME" >/dev/null 2>&1 && echo "paused; completed cells are kept in the ledger" \
      || echo "not running"
    ;;
  log)
    sudo docker logs -f "$NAME"
    ;;
  status)
    ./progreso.sh
    ;;
  *)
    echo "usage: $0 {start|pause|log|status}" >&2; exit 2
    ;;
esac
