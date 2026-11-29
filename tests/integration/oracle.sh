#!/usr/bin/env bash
# IT-06: scripts/c2c_check.sh prints `skipped` without perf, and reports the
# HITM verdict from a stub perf. Never fails the build on a disagreement.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SCRIPT="$ROOT/scripts/c2c_check.sh"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/fs_stride_oracle.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT

fail() { echo "IT-06 FAIL: $1" >&2; exit 1; }

printf '#!/bin/sh\nexit 0\n' >"$TMP/fs_stride"
chmod +x "$TMP/fs_stride"

# 1. perf missing -> skipped, exit 0.
out="$(PERF="$TMP/no-such-perf" FS_STRIDE_BIN="$TMP/fs_stride" bash "$SCRIPT" --out "$TMP/a.json")" ||
    fail "missing perf must exit 0"
case "$out" in skipped*) ;; *) fail "expected 'skipped', got: $out" ;; esac

# 2. Stub perf: `record` stores the stride, `report` prints HITM counts.
cat >"$TMP/perf" <<'EOF'
#!/bin/sh
case "$2" in
    record)
        while [ "$1" != "-o" ]; do shift; done
        printf '%s' "$2" >"$2"
        ;;
    report)
        data="$4"
        case "$(cat "$data")" in
            *stride_8*) h=${HITM_8} ;;
            *) h=${HITM_256} ;;
        esac
        printf '  Load Local HITM                   :       %s\n  Load Remote HITM                  :          0\n' "$h"
        ;;
esac
EOF
chmod +x "$TMP/perf"

out="$(HITM_8=5000 HITM_256=100 PERF="$TMP/perf" FS_STRIDE_BIN="$TMP/fs_stride" bash "$SCRIPT" --out "$TMP/b.json")" ||
    fail "agreeing oracle must exit 0"
case "$out" in "oracle agrees"*) ;; *) fail "expected 'oracle agrees', got: $out" ;; esac
grep -q '"hitm_stride_8": 5000' "$TMP/b.json" || fail "sidecar missing stride-8 HITM count"

out="$(HITM_8=300 HITM_256=100 PERF="$TMP/perf" FS_STRIDE_BIN="$TMP/fs_stride" bash "$SCRIPT" --out "$TMP/c.json")" ||
    fail "disagreeing oracle must exit 0"
case "$out" in "oracle disagrees"*) ;; *) fail "expected 'oracle disagrees', got: $out" ;; esac

out="$(HITM_8="1,000" HITM_256=100 PERF="$TMP/perf" FS_STRIDE_BIN="$TMP/fs_stride" bash "$SCRIPT" --out "$TMP/d.json")" ||
    fail "comma-formatted HITM must parse cleanly"
grep -q '"hitm_stride_8": 1000' "$TMP/d.json" || fail "failed to parse comma HITM count"

if PERF="$TMP/perf" FS_STRIDE_BIN="$TMP/fs_stride" bash "$SCRIPT" --threads bad >/dev/null 2>&1; then
    fail "non-numeric --threads must be rejected"
fi

echo "IT-06 PASS"
