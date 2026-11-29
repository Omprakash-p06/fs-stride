#!/usr/bin/env bash
# T18 / Spec v2.0 Section 15: print the license of each reuse-boundary neighbor
# (`none` when GitHub reports no license file).
#
#   --offline   print the licenses documented in Spec v2.0 Section 15 instead
#               of querying the GitHub license API.
#
# Environment: GITHUB_API (default https://api.github.com), GITHUB_TOKEN (optional).
set -euo pipefail

GITHUB_API="${GITHUB_API:-https://api.github.com}"
OFFLINE=0

case "${1:-}" in
    "") ;;
    --offline) OFFLINE=1 ;;
    -h | --help) echo "Usage: scripts/license_check.sh [--offline]"; exit 0 ;;
    *) echo "unknown argument: ${1:-}" >&2; exit 2 ;;
esac

# slug|license documented in Spec v2.0 Section 15
NEIGHBORS=(
    "khale/false-sharing|none (no license file)"
    "joemario/perf-c2c-usage-files|unconfirmed"
    "perfgo/examples|Apache-2.0"
    "crossbeam-rs/crossbeam|MIT OR Apache-2.0"
    "facebook/folly|Apache-2.0"
    "plasma-umass/sheriff|GPL-2.0 / unverified"
    "efeslab/huron|none stated"
)

auth=()
[ -z "${GITHUB_TOKEN:-}" ] || auth=(-H "Authorization: Bearer $GITHUB_TOKEN")

for entry in "${NEIGHBORS[@]}"; do
    slug="${entry%%|*}"
    documented="${entry#*|}"
    if [ "$OFFLINE" -eq 1 ]; then
        echo "$slug: $documented (documented)"
        continue
    fi
    rc=0
    body="$(curl -fsS "${auth[@]}" "$GITHUB_API/repos/$slug/license" 2>/dev/null)" || rc=$?
    if [ "$rc" -eq 22 ]; then # HTTP 404: no license file
        echo "$slug: none"
    elif [ "$rc" -ne 0 ]; then
        echo "$slug: unknown (lookup failed; documented: $documented)"
    else
        spdx="$(printf '%s' "$body" | sed -n 's/.*"spdx_id"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' | head -n1)"
        case "$spdx" in
            "") echo "$slug: none" ;;
            NOASSERTION) echo "$slug: unrecognized (custom license file)" ;;
            *) echo "$slug: $spdx" ;;
        esac
    fi
done
