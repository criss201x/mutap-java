#!/usr/bin/env bash
# Progress of any F7 grid run, read straight from its ledger.
#
# Safe to run at any time and from the host: the ledger is written atomically
# after each cell (temp file + rename), so this never sees a half-written file
# and never disturbs the run. Read-only.
#
#   ./progreso.sh          once
#   ./progreso.sh -w       refresh every 60s (Ctrl-C to stop)
set -euo pipefail
cd "$(dirname "$0")"

show() {
  python3 - <<'PY'
import json, glob, os, datetime

EXPECTED = {"deepseek-coder-v2_16b": 45}   # generalisation arm: 5 subjects x 9
DEFAULT_TOTAL = 135                        # main grid: 15 subjects x 3 x 3

print(f"== {datetime.datetime.now().strftime('%H:%M:%S')} ==")
for path in sorted(glob.glob("out/f7_grid_ledger*.json")):
    name = os.path.basename(path).replace("f7_grid_ledger", "").replace(".json", "").strip("_")
    if "before_repair" in name or "INVALID" in name:
        continue        # archived snapshots of superseded runs, not live ones
    label = name or "qwen2.5-coder:14b"
    try:
        cells = json.load(open(path))["cells"]
    except Exception:
        print(f"  {label:24s} (ledger being written, retry)")
        continue
    total = EXPECTED.get(name, DEFAULT_TOTAL)
    ok = sum(1 for v in cells.values() if v["rc"] == 0)
    done = len(cells)
    bar = "#" * int(30 * done / total) + "." * (30 - int(30 * done / total))
    line = f"  {label:24s} [{bar}] {done:3d}/{total}  ok={ok} fail={done-ok}"
    if cells and done < total:
        avg = sum(v["minutes"] for v in cells.values()) / done
        last = max(cells.values(), key=lambda v: v["at"])
        line += f"  ~{(total-done)*avg/60:.1f}h left  last {last['at'][11:19]}Z"
    elif done >= total:
        line += "  COMPLETE"
    print(line)

# Whether anything is actually running right now: a finished-looking ledger and
# a dead container mean different things, so the answer should not be inferred
# from the counts alone.
import subprocess
try:
    up = subprocess.run(["docker", "ps", "--format", "{{.Status}}"],
                        capture_output=True, text=True, timeout=10).stdout.strip()
    print(f"  container: {up.splitlines()[0] if up else 'none running'}")
except Exception:
    print("  container: (needs sudo to check)")
PY
}

if [ "${1:-}" = "-w" ]; then
  while true; do clear; show; sleep 60; done
else
  show
fi
