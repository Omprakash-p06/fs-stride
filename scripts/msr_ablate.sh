#!/usr/bin/env bash
# T15 / FR-18: optional causal prefetcher ablation via MSR writes.
#
# Never called from the default path. Dry-run by default; `--confirm`, root,
# and a command to wrap are required to write. Original MSR values are
# restored on EXIT, INT and TERM.
#
#   --intel  MSR 0x1A4 bit 1 (L2 adjacent-line prefetcher disable)
#   --amd    MSR 0xC0000108 PrefetchControl (Zen 4/5 only); the bit mask must
#            be supplied via AMD_PREFETCH_MASK because the docs do not fix it.
set -euo pipefail

CPUINFO="${CPUINFO:-/proc/cpuinfo}"
RDMSR="${RDMSR:-rdmsr}"
WRMSR="${WRMSR:-wrmsr}"
TARGET=""
CONFIRM=0

usage() {
    cat <<'EOF'
Usage: scripts/msr_ablate.sh (--intel | --amd) [--confirm] [-- COMMAND...]

  --intel     Disable the L2 adjacent-line prefetcher (MSR 0x1A4 bit 1)
  --amd       Write MSR 0xC0000108 (Zen 4/5 only; needs AMD_PREFETCH_MASK)
  --confirm   Actually write MSRs (requires root, msr module, COMMAND)
  -h, --help  Show this help

Without --confirm the script prints the intended writes and changes nothing.
EOF
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --intel) TARGET=intel; shift ;;
        --amd) TARGET=amd; shift ;;
        --confirm) CONFIRM=1; shift ;;
        -h | --help) usage; exit 0 ;;
        --) shift; break ;;
        *) echo "unknown argument: $1" >&2; exit 2 ;;
    esac
done

if [ -z "$TARGET" ]; then
    usage >&2
    exit 2
fi

cpuinfo_field() { awk -F': *' -v k="$1" '$1 ~ "^"k"[ \t]*$" { print $2; exit }' "$CPUINFO"; }
VENDOR="$(cpuinfo_field vendor_id)"
FAMILY="$(cpuinfo_field "cpu family")"
MODEL="$(cpuinfo_field model)"
mapfile -t CPU_IDS < <(awk -F': *' '/^processor[ \t]*:/ { gsub(/[ \t]/, "", $2); print $2 }' "$CPUINFO")
[ "${#CPU_IDS[@]}" -gt 0 ] || { echo "no processors found in $CPUINFO" >&2; exit 1; }

if [ "$TARGET" = intel ]; then
    if [ "$VENDOR" != GenuineIntel ]; then
        echo "MSR 0x1A4 not supported on this CPU; Intel only"
        exit 0
    fi
    MSR=0x1a4
    MASK=0x2
else
    # Zen 4: family 0x19 models 0x10-0x1f, 0x60-0x7f, 0xa0-0xaf; Zen 5: family 0x1a.
    zen45=0
    if [ "$VENDOR" = AuthenticAMD ]; then
        if [ "${FAMILY:-0}" = 26 ]; then
            zen45=1
        elif [ "${FAMILY:-0}" = 25 ] &&
            { [ "${MODEL:-0}" -ge 16 ] && [ "${MODEL:-0}" -le 31 ] ||
                [ "${MODEL:-0}" -ge 96 ] && [ "${MODEL:-0}" -le 127 ] ||
                [ "${MODEL:-0}" -ge 160 ] && [ "${MODEL:-0}" -le 175 ]; }; then
            zen45=1
        fi
    fi
    if [ "$zen45" -ne 1 ]; then
        echo "MSR 0xC0000108 not supported on this CPU; Zen 4/5 only"
        exit 0
    fi
    MSR=0xc0000108
    MASK="${AMD_PREFETCH_MASK:-}"
fi

if [ "$CONFIRM" -ne 1 ]; then
    echo "[dry-run] would set MSR $MSR |= ${MASK:-<AMD_PREFETCH_MASK unset>} on ${#CPU_IDS[@]} CPUs, run: ${*:-<no command>}, then restore the original values"
    echo "[dry-run] no MSR was read or written; pass --confirm to apply"
    exit 0
fi

[ "$#" -gt 0 ] || { echo "--confirm requires a command after --" >&2; exit 2; }
[ -n "$MASK" ] || { echo "AMD_PREFETCH_MASK must be set for --amd --confirm" >&2; exit 2; }
case "$MASK" in
    0x[0-9a-fA-F]* | [0-9]*) ;;
    *) echo "invalid MSR bitmask: '$MASK'" >&2; exit 2 ;;
esac
case "${MASK#0x}" in *[!0-9a-fA-F]* | '') echo "invalid MSR bitmask: '$MASK'" >&2; exit 2 ;; esac
[ "$(id -u)" -eq 0 ] || { echo "--confirm requires root" >&2; exit 1; }
if ! command -v "$RDMSR" >/dev/null 2>&1 || ! command -v "$WRMSR" >/dev/null 2>&1; then
    echo "rdmsr/wrmsr (msr-tools) not found; modprobe msr" >&2
    exit 1
fi

SAVED=()
# shellcheck disable=SC2329,SC2317
restore() {
    local cpu
    for cpu in "${!SAVED[@]}"; do
        "$WRMSR" -p "$cpu" "$MSR" "0x${SAVED[$cpu]}" || echo "restore failed on cpu $cpu" >&2
    done
    SAVED=()
}
trap restore EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

for cpu in "${CPU_IDS[@]}"; do
    old="$("$RDMSR" -p "$cpu" -x "$MSR")"
    old="${old#0x}"
    old="${old//[[:space:]]/}"
    SAVED[cpu]="$old"
    "$WRMSR" -p "$cpu" "$MSR" "$(printf '0x%x' $((0x$old | MASK)))"
done

rc=0
"$@" || rc=$?
exit "$rc"
