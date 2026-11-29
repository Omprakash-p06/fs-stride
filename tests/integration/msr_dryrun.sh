#!/usr/bin/env bash
# IT-07: msr_ablate.sh dry-run changes nothing; unsupported CPUs exit 0 with
# the documented message; --confirm refuses to run without its prerequisites.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SCRIPT="$ROOT/scripts/msr_ablate.sh"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/fs_stride_msr.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT

fail() { echo "IT-07 FAIL: $1" >&2; exit 1; }

cpuinfo() { # vendor family model
    printf 'processor\t: 0\nvendor_id\t: %s\ncpu family\t: %s\nmodel\t\t: %s\n\nprocessor\t: 1\nvendor_id\t: %s\ncpu family\t: %s\nmodel\t\t: %s\n' \
        "$1" "$2" "$3" "$1" "$2" "$3" >"$TMP/cpuinfo_$1_$2"
    echo "$TMP/cpuinfo_$1_$2"
}

# Stub rdmsr/wrmsr leave a marker if they are ever invoked.
for t in rdmsr wrmsr; do
    printf '#!/bin/sh\ntouch "%s/touched"\necho 0\n' "$TMP" >"$TMP/$t"
    chmod +x "$TMP/$t"
done
run() { RDMSR="$TMP/rdmsr" WRMSR="$TMP/wrmsr" CPUINFO="$1" bash "$SCRIPT" "${@:2}"; }

# 1. Intel dry-run: prints intended write, touches nothing.
out="$(run "$(cpuinfo GenuineIntel 6 183)" --intel -- ./fs_stride)" || fail "intel dry-run must exit 0"
case "$out" in *"[dry-run]"*"0x1a4"*) ;; *) fail "dry-run output missing intended write: $out" ;; esac
[ ! -e "$TMP/touched" ] || fail "dry-run invoked rdmsr/wrmsr"

# 2. AMD Zen 2 (family 23): exit 0 with the unsupported message.
out="$(run "$(cpuinfo AuthenticAMD 23 49)" --amd)" || fail "zen2 must exit 0"
[ "$out" = "MSR 0xC0000108 not supported on this CPU; Zen 4/5 only" ] || fail "unexpected zen2 message: $out"

# 3. AMD Zen 4 (family 25, model 17) dry-run names the AMD MSR.
out="$(run "$(cpuinfo AuthenticAMD 25 17)" --amd)" || fail "zen4 dry-run must exit 0"
case "$out" in *"[dry-run]"*"0xc0000108"*) ;; *) fail "zen4 dry-run output missing MSR: $out" ;; esac

# 4. AMD flag on an Intel CPU is unsupported, also exit 0.
run "$(cpuinfo GenuineIntel 6 183)" --amd >/dev/null || fail "amd on intel must exit 0"

# 5. --confirm without a command is refused before any MSR access.
if run "$(cpuinfo GenuineIntel 6 183)" --intel --confirm >/dev/null 2>&1; then
    fail "--confirm without a command must fail"
fi

# 6. --confirm as non-root is refused before any MSR access.
if [ "$(id -u)" -ne 0 ]; then
    if run "$(cpuinfo GenuineIntel 6 183)" --intel --confirm -- true >/dev/null 2>&1; then
        fail "--confirm must require root"
    fi
fi
[ ! -e "$TMP/touched" ] || fail "refused run still invoked rdmsr/wrmsr"

echo "IT-07 PASS"
