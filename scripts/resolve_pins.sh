#!/usr/bin/env bash
# T17 / AGENTS.md 13.5: propose dependency pin updates, accepting only releases
# at least MIN_AGE_DAYS (14) old. Dry run by default: prints a diff and changes
# nothing. `--apply` rewrites the workflow action SHAs and analysis/requirements.lock.
#
# Environment: GITHUB_API (default https://api.github.com), PYPI_API (default
# https://pypi.org/pypi), GITHUB_TOKEN (optional), NOW (ISO-8601, for tests).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

case "${1:-}" in
    "" | --apply) ;;
    -h | --help) echo "Usage: scripts/resolve_pins.sh [--apply]"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
esac

exec "${PYTHON:-python3}" - "${1:-}" <<'PY'
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

MIN_AGE_DAYS = 14
GITHUB_API = os.environ.get("GITHUB_API", "https://api.github.com")
PYPI_API = os.environ.get("PYPI_API", "https://pypi.org/pypi")
NOW = datetime.fromisoformat(os.environ.get("NOW", datetime.now(timezone.utc).isoformat()).replace("Z", "+00:00"))
CUTOFF = NOW - timedelta(days=MIN_AGE_DAYS)
APPLY = sys.argv[1] == "--apply"


def get(url):
    req = urllib.request.Request(url)
    if os.environ.get("GITHUB_TOKEN") and url.startswith(GITHUB_API):
        req.add_header("Authorization", f"Bearer {os.environ['GITHUB_TOKEN']}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def when(stamp):
    return datetime.fromisoformat(stamp.replace("Z", "+00:00"))


def newest_action_release(repo):
    try:
        data = get(f"{GITHUB_API}/repos/{repo}/releases")
    except (urllib.error.URLError, json.JSONDecodeError, OSError) as exc:
        print(f"warning: failed to resolve GitHub releases for {repo}: {exc}", file=sys.stderr)
        return None
    releases = [r for r in data if not r.get("draft") and not r.get("prerelease")]
    eligible = [r for r in releases if r.get("published_at") and when(r["published_at"]) <= CUTOFF]
    return max(eligible, key=lambda r: when(r["published_at"]))["tag_name"] if eligible else None


def tag_sha(repo, tag):
    obj = get(f"{GITHUB_API}/repos/{repo}/git/ref/tags/{tag}")["object"]
    if obj["type"] == "tag":  # annotated tag: dereference to the commit
        obj = get(f"{GITHUB_API}/repos/{repo}/git/tags/{obj['sha']}")["object"]
    return obj["sha"]


def newest_pypi_release(name):
    try:
        data = get(f"{PYPI_API}/{name}/json")
    except (urllib.error.URLError, json.JSONDecodeError, OSError) as exc:
        print(f"warning: failed to resolve PyPI releases for {name}: {exc}", file=sys.stderr)
        return None
    best = None
    for version, files in data.get("releases", {}).items():
        files = [f for f in files if not f.get("yanked") and f.get("upload_time_iso_8601")]
        if not files or re.search(r"[a-zA-Z]", version):
            continue
        uploaded = min(when(f["upload_time_iso_8601"]) for f in files)
        if uploaded <= CUTOFF and (best is None or uploaded > best[0]):
            best = (uploaded, version)
    return best[1] if best else None


changes = []  # (path, old line, new line)
use_re = re.compile(r"^(\s*-?\s*uses:\s*)([\w.-]+/[\w.-]+)@([0-9a-f]{40})(\s*#\s*)(\S+)\s*$")
for path in sorted(Path(".github/workflows").glob("*.yml")):
    for line in path.read_text(encoding="utf-8").splitlines():
        m = use_re.match(line)
        if not m:
            continue
        prefix, repo, sha, sep, current = m.groups()
        tag = newest_action_release(repo)
        if tag and tag != current:
            try:
                new_sha = tag_sha(repo, tag)
            except (urllib.error.URLError, json.JSONDecodeError, KeyError, OSError) as exc:
                print(f"warning: failed to resolve tag SHA for {repo}@{tag}: {exc}", file=sys.stderr)
                continue
            changes.append((path, line, f"{prefix}{repo}@{new_sha}{sep}{tag}"))

lock = Path("analysis/requirements.lock")
for line in lock.read_text(encoding="utf-8").splitlines():
    m = re.match(r"^([A-Za-z0-9_.-]+)==(\S+)$", line)
    if m and (latest := newest_pypi_release(m.group(1))) and latest != m.group(2):
        changes.append((lock, line, f"{m.group(1)}=={latest}"))

if not changes:
    print("pins up to date (releases older than 14 days only)")
for path, old, new in changes:
    print(f"--- {path}\n- {old}\n+ {new}")
if APPLY:
    for path in {c[0] for c in changes}:
        repl = {old: new for p, old, new in changes if p == path}
        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
        out_lines = []
        for ln in lines:
            nl = "\n" if ln.endswith("\n") else ""
            raw = ln[:-1] if nl else ln
            out_lines.append(f"{repl.get(raw, raw)}{nl}")
        path.write_text("".join(out_lines), encoding="utf-8")
    print(f"applied {len(changes)} update(s)")
elif changes:
    print(f"dry run: {len(changes)} update(s) proposed; rerun with --apply to write")
PY
