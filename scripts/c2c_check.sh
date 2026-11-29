#!/usr/bin/env bash
# T14 / FR-17: optional `perf c2c` HITM oracle (atomic mode, stride 8 vs 256).
#
# Records cache-to-cache HITM counts for two strides and writes a JSON sidecar.
# Advisory only: it always exits 0, printing `skipped` when the PMU or perf is
# unavailable and `oracle disagrees` when the HITM drop is below 5x.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BIN="${FS_STRIDE_BIN:-$ROOT/fs_stride}"
PERF="${PERF:-perf}"
OUT="$ROOT/results/c2c.json"
THREADS=2
DROP_FACTOR=5

usage() {
    cat <<'EOF'
Usage: scripts/c2c_check.sh [options]

  --out FILE      JSON sidecar path (default: results/c2c.json)
  --threads N     Thread count for the atomic run (default 2)
  -h, --help      Show this help

Environment: FS_STRIDE_BIN (benchmark binary), PERF (perf executable).
EOF
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --out) OUT="$2"; shift 2 ;;
        --threads) THREADS="$2"; shift 2 ;;
        -h | --help) usage; exit 0 ;;
        *) echo "unknown argument: $1" >&2; exit 2 ;;
    esac
done

case "$THREADS" in ''|*[!0-9]*) echo "invalid --threads: '$THREADS'" >&2; exit 2 ;; esac
[ "$THREADS" -ge 2 ] || { echo "--threads must be >= 2" >&2; exit 2; }
[ -n "$OUT" ] || { echo "--out cannot be empty" >&2; exit 2; }

skip() {
    echo "skipped: $1"
    exit 0
}

command -v "$PERF" >/dev/null 2>&1 || skip "perf not installed"
[ -x "$BIN" ] || skip "benchmark binary not found at $BIN (run make build)"

TMP="$(mktemp -d "${TMPDIR:-/tmp}/fs_stride_c2c.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT

# Sum of local and remote HITM loads from `perf c2c report`.
hitm_for_stride() {
    local stride="$1" data="$TMP/stride_$1.data"
    "$PERF" c2c record -o "$data" -- "$BIN" --modes atomic --strides "$stride" \
        --threads "$THREADS" --placements cores --blocks 3 --target-ms 50 \
        >/dev/null 2>"$TMP/record_$stride.err" || return 1
    "$PERF" c2c report -i "$data" --stdio 2>/dev/null |
        awk -F: '/^[[:space:]]*Load (Local|Remote) HITM/ { gsub(/[[:space:],]/, "", $2); if ($2 ~ /^[0-9]+$/) s += $2 } END { print s + 0 }'
}

HITM_8="$(hitm_for_stride 8)" || skip "PMU unavailable for perf c2c record ($(head -n1 "$TMP/record_8.err" 2>/dev/null))"
HITM_256="$(hitm_for_stride 256)" || skip "PMU unavailable for perf c2c record ($(head -n1 "$TMP/record_256.err" 2>/dev/null))"
case "$HITM_8$HITM_256" in ''|*[!0-9]*) skip "unexpected non-integer HITM count ($HITM_8 / $HITM_256)" ;; esac

if [ "$HITM_8" -gt 0 ] && [ "$HITM_8" -ge $((DROP_FACTOR * HITM_256)) ]; then
    VERDICT="agrees"
else
    VERDICT="disagrees"
fi

mkdir -p "$(dirname "$OUT")"
printf '{"mode": "atomic", "threads": %s, "hitm_stride_8": %s, "hitm_stride_256": %s, "min_drop_factor": %s, "verdict": "%s"}\n' \
    "$THREADS" "$HITM_8" "$HITM_256" "$DROP_FACTOR" "$VERDICT" >"$OUT"

echo "oracle $VERDICT: HITM stride 8 = $HITM_8, stride 256 = $HITM_256 ($OUT)"
