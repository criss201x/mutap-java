#!/usr/bin/env bash
# Dispatch for the runner container. Phase-0 exposes the two gates; later phases
# add the orchestrator entry.
set -euo pipefail

cmd="${1:-help}"
case "$cmd" in
  bootstrap)
    shift
    exec /opt/mutap/docker/bootstrap.sh "$@"
    ;;
  gate-llm)
    exec python3 /opt/mutap/mutap_java/tests/test_fixture_llm.py
    ;;
  bash|sh)
    exec bash
    ;;
  help)
    cat <<'EOF'
mutap-on-chattester runner
  bootstrap [subject]   warm .m2 + green baseline (default: Zappos_zappos-json)
  gate-llm              deterministic LLM double returns a parseable Java method
  bash                  interactive shell
  <cmd...>              run an arbitrary command
EOF
    ;;
  *)
    exec "$@"
    ;;
esac
