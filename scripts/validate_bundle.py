#!/usr/bin/env python3
"""Validate (and optionally package) a data bundle (T16, FR-19, AGENTS.md 3.5).

Checks that a run directory has meta.json, raw.csv, summary.json and report.md,
that the JSON files match schemas/*.schema.json, and that every configuration
in raw.csv has a `256_B` sentinel row. Reads data only; never executes it.

Usage:
    python3 scripts/validate_bundle.py DIR [DIR ...]
    python3 scripts/validate_bundle.py RUN_DIR --package data/
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import sys
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[1]
FILES = ("meta.json", "raw.csv", "summary.json", "report.md")


def validate(bundle: Path) -> list[str]:
    errors = [f"missing {name}" for name in FILES if not (bundle / name).is_file()]
    if errors:
        return errors
    for name in ("meta", "summary"):
        schema = json.loads(
            (ROOT / "schemas" / f"{name}.schema.json").read_text("utf-8")
        )
        try:
            jsonschema.validate(
                json.loads((bundle / f"{name}.json").read_text("utf-8")), schema
            )
        except (jsonschema.ValidationError, json.JSONDecodeError) as exc:
            errors.append(f"{name}.json invalid: {str(exc).splitlines()[0]}")
    with (bundle / "raw.csv").open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    configs = {(r["mode"], r["threads"], r["placement"]) for r in rows}
    sentinels = {
        (r["mode"], r["threads"], r["placement"])
        for r in rows
        if r["role"] == "sentinel" and r["stride"] == "256"
    }
    errors += [f"no 256_B sentinel for config {c}" for c in sorted(configs - sentinels)]
    if not configs:
        errors.append("raw.csv has no rows")
    return errors


def package_name(bundle: Path) -> str:
    """Return ARCH-CPU-UTC for a validated run directory."""
    meta = json.loads((bundle / "meta.json").read_text("utf-8"))
    run_id = json.loads((bundle / "summary.json").read_text("utf-8"))["run_id"]
    cpu = re.sub(r"[^a-z0-9]+", "-", meta["cpu_model"].lower()).strip("-")
    return f"{meta['arch']}-{cpu}-{run_id.rsplit('-', 1)[-1]}"


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("bundles", nargs="+", type=Path)
    parser.add_argument("--package", type=Path, metavar="DATA_DIR")
    args = parser.parse_args(argv)
    failed = False
    for bundle in args.bundles:
        errors = validate(bundle)
        for err in errors:
            print(f"{bundle}: {err}", file=sys.stderr)
        failed |= bool(errors)
        if not errors and args.package:
            dest = args.package / package_name(bundle)
            dest.mkdir(parents=True, exist_ok=False)
            for name in FILES:
                shutil.copy2(bundle / name, dest / name)
            print(f"packaged {dest}")
        elif not errors:
            print(f"{bundle}: OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
