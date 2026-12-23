#!/usr/bin/env bash
# Runs the benches and appends the results to bench-history.csv.
#
#   ./scripts/bench-history.sh [label]
#
# A run starts with a line `# <date> <git rev> <label>`, then has one line a bench: its name, and the least and mean
# time of a call in nanoseconds. 1.0.1's criterion figures are in rust-old/bench-history.csv.
set -euo pipefail
cd "$(dirname "$0")/.."

LABEL="${1:-}"
REV="$(git rev-parse --short HEAD 2>/dev/null || echo unknown)"
if ! git diff --quiet HEAD 2>/dev/null; then
    REV="${REV}-dirty"
fi

mkdir -p build
cyrius bench > build/bench.txt 2>&1 || { tail -20 build/bench.txt; exit 1; }
RUN=$(awk '
    function ns(t) {
        if (t ~ /ns$/) return t + 0
        if (t ~ /us$/) return t * 1000
        if (t ~ /ms$/) return t * 1000000
        return t * 1000000000
    }
    match($0, /^  [a-z0-9_]+: [0-9.]+[a-z]+ avg \(min=[0-9.]+[a-z]+/) {
        name = $1; sub(/:$/, "", name)
        least = $4; sub(/^\(min=/, "", least)
        printf "%s,%.0f,%.0f\n", name, ns(least), ns($2)
    }' build/bench.txt)
[ "$(printf '%s\n' "$RUN" | wc -l)" = "$(cat tests/*.bcyr | grep -c '^ *measure("')" ] \
    || { echo "bench-history: a bench is missing"; exit 1; }
[ -s bench-history.csv ] || echo "bench,least_ns,mean_ns" > bench-history.csv
{
    echo "# $(date -u +%Y-%m-%dT%H:%M:%SZ) ${REV} ${LABEL}"
    printf '%s\n' "$RUN"
} >> bench-history.csv
printf '%s\n' "$RUN"
