#!/usr/bin/env bash
# IT-08 (T17): resolve_pins.sh proposes only releases >= 14 days old, prints a
# diff on a dry run without writing, and rewrites files with --apply.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/fs_stride_pins.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT
PYTHON="${PYTHON:-}"
if [ -z "$PYTHON" ]; then
    if [ -x "$ROOT/.venv/bin/python3" ]; then PYTHON="$ROOT/.venv/bin/python3"; else PYTHON=python3; fi
fi

fail() { echo "IT-08 FAIL: $1" >&2; exit 1; }

# Fixture repository layout and fake API trees (read through file:// URLs).
REPO="$TMP/repo"
API="$TMP/api"
mkdir -p "$REPO/scripts" "$REPO/.github/workflows" "$REPO/analysis" \
    "$API/repos/acme/act/git/ref/tags" "$API/pypi/foo"
cp "$ROOT/scripts/resolve_pins.sh" "$REPO/scripts/"
OLD_SHA="$(printf 'a%.0s' $(seq 40))"
NEW_SHA="$(printf 'b%.0s' $(seq 40))"
printf '      - uses: acme/act@%s # v1\n' "$OLD_SHA" >"$REPO/.github/workflows/x.yml"
printf 'foo==1.0\n' >"$REPO/analysis/requirements.lock"
cat >"$API/repos/acme/act/releases" <<EOF
[{"tag_name": "v2", "published_at": "2026-11-25T00:00:00Z", "draft": false, "prerelease": false},
 {"tag_name": "v1.5", "published_at": "2026-11-01T00:00:00Z", "draft": false, "prerelease": false},
 {"tag_name": "v1", "published_at": "2026-01-01T00:00:00Z", "draft": false, "prerelease": false}]
EOF
printf '{"object": {"type": "commit", "sha": "%s"}}' "$NEW_SHA" >"$API/repos/acme/act/git/ref/tags/v1.5"
cat >"$API/pypi/foo/json" <<'EOF'
{"releases": {
  "1.0": [{"upload_time_iso_8601": "2026-01-01T00:00:00Z"}],
  "1.1": [{"upload_time_iso_8601": "2026-11-01T00:00:00Z"}],
  "1.2rc1": [{"upload_time_iso_8601": "2026-11-02T00:00:00Z"}],
  "2.0": [{"upload_time_iso_8601": "2026-11-28T00:00:00Z"}]}}
EOF

# Windows Git Bash needs a drive-letter path in file:// URLs.
API_DIR="$(cd "$API" && { pwd -W 2>/dev/null || pwd; })"
export GITHUB_API="file:///${API_DIR#/}" PYPI_API="file:///${API_DIR#/}/pypi" NOW="2026-12-01T00:00:00Z" PYTHON
run() { (cd "$REPO" && bash scripts/resolve_pins.sh "$@"); }

out="$(run)" || fail "dry run must exit 0"
case "$out" in *"+ foo==1.1"*) ;; *) fail "expected foo==1.1, got: $out" ;; esac
case "$out" in *"acme/act@$NEW_SHA # v1.5"*) ;; *) fail "expected acme/act v1.5 pin, got: $out" ;; esac
case "$out" in *"v2"* | *"foo==2.0"* | *"rc1"*) fail "accepted a release younger than 14 days: $out" ;; esac
grep -q 'foo==1.0' "$REPO/analysis/requirements.lock" || fail "dry run modified requirements.lock"
grep -q "$OLD_SHA # v1" "$REPO/.github/workflows/x.yml" || fail "dry run modified the workflow"

run --apply >/dev/null || fail "--apply must exit 0"
grep -q 'foo==1.1' "$REPO/analysis/requirements.lock" || fail "--apply did not update requirements.lock"
grep -q "$NEW_SHA # v1.5" "$REPO/.github/workflows/x.yml" || fail "--apply did not update the workflow"

case "$(run)" in *"pins up to date"*) ;; *) fail "second run should report up to date" ;; esac
echo "IT-08 PASS"
