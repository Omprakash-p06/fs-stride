#!/usr/bin/env bash
# IT-09 (T18): license_check.sh prints a license or `none` per neighbor.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SCRIPT="$ROOT/scripts/license_check.sh"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/fs_stride_lic.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT

fail() { echo "IT-09 FAIL: $1" >&2; exit 1; }

# 1. --offline prints all seven documented neighbors without network access.
out="$(GITHUB_API="file:///nonexistent" bash "$SCRIPT" --offline)" || fail "--offline must exit 0"
[ "$(printf '%s\n' "$out" | wc -l)" -eq 7 ] || fail "expected 7 neighbors, got: $out"
case "$out" in *"perfgo/perfgo: Apache-2.0"*) ;; *) fail "missing perfgo/perfgo license: $out" ;; esac
case "$out" in *"facebook/folly: Apache-2.0"*) ;; *) fail "missing folly license: $out" ;; esac

# 2. Online mode against fixture API trees (file:// URLs, no network).
API="$TMP/api"
mkdir -p "$API/repos/facebook/folly" "$API/repos/khale/false-sharing"
printf '{"license": {"spdx_id": "Apache-2.0"}}' >"$API/repos/facebook/folly/license"
printf '{"message": "Not Found"}' >"$API/repos/khale/false-sharing/license"
API_DIR="$(cd "$API" && { pwd -W 2>/dev/null || pwd; })"
out="$(GITHUB_API="file:///${API_DIR#/}" bash "$SCRIPT")" || fail "online mode must exit 0"
case "$out" in *"facebook/folly: Apache-2.0"*) ;; *) fail "expected folly Apache-2.0: $out" ;; esac
case "$out" in *"khale/false-sharing: none"*) ;; *) fail "expected 'none' for khale: $out" ;; esac
case "$out" in *"efeslab/huron: unknown"*) ;; *) fail "unreachable repo must be 'unknown': $out" ;; esac

echo "IT-09 PASS"
