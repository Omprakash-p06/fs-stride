#!/usr/bin/env python3
"""Gate verification for Phase 4 (T13): G0, G1, G2.

Reads summary.json and raw.csv produced by fs_stride_analysis.cli analyze and
checks:
  G0 - atomic, 2t, cores: stride-8 median ns_per_op >= 1.5x stride-256 median
       and raw.csv cpus column confirms 2 distinct pinned CPUs.
  G1 - >= 80% of primary configs have sentinel mde90 <= 10% (or gate == "pass").
  G2 - all three control modes (volatile, rw-asymmetric, coupled-pair) present.

Usage:
    python3 scripts/check_gates.py <run_dir> [--allow-g1-fail]
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import sys
from pathlib import Path


def _load_json(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise TypeError(f"{path} must contain a JSON object")
    return data


def _load_raw(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def check_g0(run_dir: Path) -> tuple[bool, str]:
    """G0: atomic 2t cores stride-8 >= 1.5x slower than stride-256 and cpus pinned."""
    raw_path = run_dir / "raw.csv"
    if not raw_path.is_file():
        return False, "G0 FAIL: raw.csv not found"
    try:
        rows = _load_raw(raw_path)
    except (OSError, csv.Error) as exc:
        return False, f"G0 FAIL: unreadable raw.csv ({exc})"
    ns8: list[float] = []
    ns256: list[float] = []
    bad_cpus: list[str] = []
    for r in rows:
        try:
            if r.get("block", "0") == "0" or r["mode"] != "atomic":
                continue
            if int(r["threads"]) != 2 or r["placement"] != "cores":
                continue
            cpus_raw = r.get("cpus", "")
            cpu_parts = [c.strip() for c in cpus_raw.split(";") if c.strip()]
            if (
                len(cpu_parts) != 2
                or len(set(cpu_parts)) != 2
                or not all(c.isdigit() for c in cpu_parts)
            ):
                bad_cpus.append(cpus_raw)
            ns = float(r["ns_per_op"])
            s = int(r["stride"])
        except (KeyError, TypeError, ValueError):
            continue
        if not math.isfinite(ns) or ns <= 0.0:
            continue
        role = r.get("role", "test")
        if s == 8 and role == "test":
            ns8.append(ns)
        elif s == 256 and role == "ref":
            ns256.append(ns)
    if bad_cpus:
        return (
            False,
            f"G0 FAIL: invalid cpus pinning for atomic 2t cores (e.g. {bad_cpus[0]!r})",
        )
    if not ns8 or not ns256:
        return (
            False,
            (
                f"G0 FAIL: insufficient data (n8={len(ns8)}, n256={len(ns256)}); "
                "check that atomic 2t cores was included in the sweep"
            ),
        )
    med8 = statistics.median(ns8)
    med256 = statistics.median(ns256)
    ratio = med8 / med256
    passed = ratio >= 1.5
    return (
        passed,
        (
            f"G0 {'PASS' if passed else 'FAIL'}: stride-8/stride-256 = {ratio:.3f} "
            f"(median ns_per_op: 8B={med8:.2f} 256B={med256:.2f}, "
            f"need >= 1.5; {'OK' if passed else 'BELOW THRESHOLD'})"
        ),
    )


def _is_g1_conclusive(cfg: dict) -> bool:
    if "mde90_pct" in cfg and cfg["mde90_pct"] is not None:
        try:
            val = float(cfg["mde90_pct"])
            return math.isfinite(val) and val <= 10.0
        except (TypeError, ValueError):
            return False
    return cfg.get("gate") == "pass"


def check_g1(summary: dict) -> tuple[bool, str]:
    """G1: >= 80% of primary configs have sentinel mde90 <= 10%."""
    configs = summary.get("configs", [])
    if not isinstance(configs, list):
        return False, "G1 FAIL: configs must be a list"
    primary = [c for c in configs if isinstance(c, dict) and c.get("primary")]
    if not primary:
        return (
            False,
            "G1 FAIL: no primary configs in summary.json (require multi-thread cores/spread primary)",
        )
    conclusive = [c for c in primary if _is_g1_conclusive(c)]
    pct = len(conclusive) / len(primary) * 100.0
    passed = pct >= 80.0
    return (
        passed,
        (
            f"G1 {'PASS' if passed else 'FAIL'}: {len(conclusive)}/{len(primary)} "
            f"primary configs conclusive ({pct:.1f}%, need >= 80%; "
            f"{'OK' if passed else 'below threshold — pivot to H3 noise envelope'})"
        ),
    )


def check_g2(summary: dict) -> tuple[bool, str]:
    """G2: volatile, rw-asymmetric, and coupled-pair all recorded."""
    configs = summary.get("configs", [])
    if not isinstance(configs, list):
        return False, "G2 FAIL: configs must be a list"
    present = {
        c["mode"]
        for c in configs
        if isinstance(c, dict) and isinstance(c.get("mode"), str)
    }
    required = {"volatile", "rw-asymmetric", "coupled-pair"}
    missing = required - present
    passed = len(missing) == 0
    return (
        passed,
        (
            f"G2 {'PASS' if passed else 'FAIL'}: present={sorted(present)}, "
            f"{'all required modes recorded' if passed else f'missing={sorted(missing)}'}"
        ),
    )


def main(argv: list[str] | None = None) -> int:
    """Parse CLI args and verify Phase 4 gates G0, G1, G2."""
    parser = argparse.ArgumentParser(description="Verify Phase 4 G0/G1/G2 gates.")
    parser.add_argument("run_dir", type=Path, help="Benchmark results directory")
    parser.add_argument(
        "--allow-g1-fail",
        action="store_true",
        help="Exit 0 even if G1 fails (for H3 noise-envelope pivot runs), while still failing G0/G2.",
    )
    args = parser.parse_args(argv)
    summary_path = args.run_dir / "summary.json"
    if not summary_path.is_file():
        print(f"error: {summary_path} not found (run analysis first)", file=sys.stderr)
        return 1
    try:
        summary = _load_json(summary_path)
    except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
        print(f"error: invalid {summary_path}: {exc}", file=sys.stderr)
        return 1

    g0_pass, g0_msg = check_g0(args.run_dir)
    g1_pass, g1_msg = check_g1(summary)
    g2_pass, g2_msg = check_g2(summary)
    all_pass = g0_pass and g1_pass and g2_pass

    print(f"gate_g0={'pass' if g0_pass else 'fail'}")
    print(f"gate_g1={'pass' if g1_pass else 'fail'}")
    print(f"gate_g2={'pass' if g2_pass else 'fail'}")
    print(f"gates_all={'pass' if all_pass else 'fail'}")
    print("\n=== Phase 4 Gate Summary ===")
    print(g0_msg)
    print(g1_msg)
    print(g2_msg)
    print()

    if all_pass:
        print("All gates PASSED. Pilot data bundle is valid.")
        return 0
    print("One or more gates FAILED. See details above.")
    if not g0_pass:
        print("  G0 fail: kernel sanity check failed. Debug pinning before proceeding.")
    if not g1_pass:
        print(
            "  G1 fail: noise floor too high. Pivot headline claim to H3 noise envelope."
        )
    if args.allow_g1_fail and g0_pass and g2_pass:
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
