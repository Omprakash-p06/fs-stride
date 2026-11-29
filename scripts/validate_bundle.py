#!/usr/bin/env python3
"""Validate (and optionally package) a data bundle (T16, FR-19, AGENTS.md 3.5).

Checks that a run directory has meta.json, raw.csv, summary.json and report.md,
that the JSON files match schemas/*.schema.json, that raw.csv satisfies the
14-column schemas/raw.schema.json contract, and that every configuration has a
`256_B` sentinel row. Reads data only; never executes it.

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
# Copied when present so a bundle can regenerate its own report (FR-16); not
# required, because pre-existing bundles predate this and AGENTS.md 3.5 lists
# only the five required artifacts.
OPTIONAL_FILES = ("env.log",)
RAW_COLS = (
    "run_id",
    "host",
    "mode",
    "stride",
    "threads",
    "placement",
    "block",
    "order",
    "role",
    "total_ops",
    "elapsed_s",
    "ns_per_op",
    "cpus",
    "loadavg1",
)
CPUS_RE = re.compile(r"^[0-9]+(;[0-9]+)*$")


def _validate_raw(bundle: Path) -> list[str]:
    try:
        with (bundle / "raw.csv").open(encoding="utf-8", newline="") as fh:
            reader = csv.DictReader(fh)
            cols = reader.fieldnames or []
            missing = [c for c in RAW_COLS if c not in cols]
            if missing:
                return [f"raw.csv missing column(s): {', '.join(missing)}"]
            rows = list(reader)
    except (OSError, csv.Error) as exc:
        return [f"raw.csv unreadable: {exc}"]
    if not rows:
        return ["raw.csv has no rows"]
    configs: set[tuple[str, str, str]] = set()
    sentinels: set[tuple[str, str, str]] = set()
    for idx, r in enumerate(rows, start=2):
        try:
            stride = int(r["stride"])
            threads = int(r["threads"])
            block = int(r["block"])
            elapsed = float(r["elapsed_s"])
            ns_per_op = float(r["ns_per_op"])
        except (TypeError, ValueError):
            return [f"raw.csv invalid numeric value at line {idx}"]
        if stride < 8 or stride % 8 != 0 or threads < 1 or block < 0:
            return [f"raw.csv out-of-range field at line {idx}"]
        if elapsed <= 0.0 or ns_per_op <= 0.0:
            return [f"raw.csv non-positive timing at line {idx}"]
        if r["role"] not in {"ref", "test", "sentinel"}:
            return [f"raw.csv invalid role at line {idx}: {r['role']!r}"]
        if not CPUS_RE.fullmatch(r["cpus"]):
            return [f"raw.csv invalid cpus field at line {idx}: {r['cpus']!r}"]
        key = (r["mode"], r["threads"], r["placement"])
        configs.add(key)
        if r["role"] == "sentinel" and stride == 256:
            sentinels.add(key)
    return [f"no 256_B sentinel for config {c}" for c in sorted(configs - sentinels)]


def validate(bundle: Path) -> list[str]:
    """Return a list of validation error strings (empty if bundle is valid)."""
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
    errors.extend(_validate_raw(bundle))
    return errors


def package_name(bundle: Path) -> str:
    """Return sanitized ARCH-CPU-UTC for a validated run directory."""
    meta = json.loads((bundle / "meta.json").read_text("utf-8"))
    run_id = json.loads((bundle / "summary.json").read_text("utf-8"))["run_id"]
    arch = re.sub(r"[^A-Za-z0-9_.-]+", "-", str(meta["arch"])).strip("-") or "unknown"
    cpu = re.sub(r"[^a-z0-9]+", "-", str(meta["cpu_model"]).lower()).strip("-") or "cpu"
    utc = re.sub(r"[^A-Za-z0-9_-]+", "", run_id.rsplit("-", 1)[-1]) or "run"
    return f"{arch}-{cpu}-{utc}"


def main(argv: list[str]) -> int:
    """Validate and optionally package one or more benchmark run directories."""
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
            try:
                dest.mkdir(parents=True, exist_ok=False)
            except FileExistsError:
                print(f"{bundle}: destination already exists: {dest}", file=sys.stderr)
                failed = True
                continue
            for name in FILES:
                shutil.copy2(bundle / name, dest / name)
            for name in OPTIONAL_FILES:
                if (bundle / name).is_file():
                    shutil.copy2(bundle / name, dest / name)
            print(f"packaged {dest}")
        elif not errors:
            print(f"{bundle}: OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
