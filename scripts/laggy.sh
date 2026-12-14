#!/usr/bin/env bash
# Laggy mode: run the local stack with cloud-like database latency, to find the bugs that
# only show up after a deploy (slow screens, timeouts, races, too many queries).
#
#   scripts/laggy.sh on [preset]   route the API's database traffic through Toxiproxy
#   scripts/laggy.sh preset NAME   switch preset while it runs
#   scripts/laggy.sh status        show the current delay
#   scripts/laggy.sh off           back to a direct, fast database
#
# Presets (delay added to every database reply):
#   same-region    4 ms +-2   API and database in the same cloud region
#   cross-region  40 ms +-10  database in another region, or behind a slow connector
#   far          120 ms +-30  another continent
#   outage        database unreachable: new connections are refused
#
# For lag between the browser and the API, use the browser's network throttling
# (Chrome DevTools > Network > Slow 4G).
set -euo pipefail
cd "$(dirname "$0")/.."

FILES=(-f compose.yaml)
[ -f compose.override.yaml ] && FILES+=(-f compose.override.yaml)
LAGGY=("${FILES[@]}" -f compose.laggy.yaml)
API=http://localhost:8474/proxies/postgres

apply() {
  local latency jitter enabled=true
  case "$1" in
    same-region) latency=4 jitter=2 ;;
    cross-region) latency=40 jitter=10 ;;
    far) latency=120 jitter=30 ;;
    outage) latency=0 jitter=0 enabled=false ;;
    *) echo "Unknown preset: $1 (same-region, cross-region, far, outage)" >&2; exit 1 ;;
  esac
  curl -fsS -o /dev/null -X DELETE "$API/toxics/lag" 2>/dev/null || true
  curl -fsS -o /dev/null -X POST "$API" -H 'Content-Type: application/json' -d "{\"enabled\": $enabled}"
  if [ "$latency" -gt 0 ]; then
    curl -fsS -o /dev/null -X POST "$API/toxics" -H 'Content-Type: application/json' \
      -d "{\"name\":\"lag\",\"type\":\"latency\",\"stream\":\"downstream\",\"attributes\":{\"latency\":$latency,\"jitter\":$jitter}}"
  fi
  echo "Laggy mode: $1"
}

case "${1:-}" in
  on)
    docker compose "${LAGGY[@]}" up -d --wait toxiproxy backend
    apply "${2:-cross-region}"
    ;;
  preset)
    apply "${2:?usage: scripts/laggy.sh preset NAME}"
    ;;
  status)
    curl -fsS "$API" && echo
    ;;
  off)
    docker compose "${FILES[@]}" up -d --wait backend
    docker compose "${LAGGY[@]}" rm -sf toxiproxy
    echo "Laggy mode off: the API talks to the database directly."
    ;;
  *)
    sed -n '2,20p' "$0"
    exit 1
    ;;
esac
