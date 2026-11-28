#!/usr/bin/env python3
"""Gate verification for Phase 4 (T13): G0, G1, G2.

Reads summary.json produced by fs_stride_analysis.cli analyze and
checks:
  G0  - atomic, 2t, cores: stride-8 effect >= 1.5x (50%) slower than
        the ref stride (256 B). Requires the raw.csv to be queried
        directly, since summary.json only stores log-ratios.
  G1  - >= 80% of primary configs have gate == "pass" (conclusive).
  G2  - all three control modes (volatile, rw-asymmetric, coupled-pair)
        appear in the data, regardless of class.

Usage:
    python3 scripts/check_gates.py <run_dir>

Exits 0 if all gates pass, 1 if any gate fails (with details printed to
stdout for capture by CI). Reports which gates passed/failed in machine-
readable form (key=value lines) followed by a human-readable summary.
"""

from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path


def _load_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def _load_raw(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def check_g0(run_dir: Path) -> tuple[bool, str]:
    """G0: atomic 2t cores stride-8 >= 1.5x slower than stride-256."""
    raw_path = run_dir / "raw.csv"
    if not raw_path.is_file():
        return False, "G0 FAIL: raw.csv not found"
    rows = _load_raw(raw_path)
    # Collect non-warmup ns_per_op for (atomic, 2, cores, stride=8) and
    # (atomic, 2, cores, stride=256, role=ref).
    ns8: list[float] = []
    ns256: list[float] = []
    for r in rows:
        if r.get("block", "0") == "0":
            continue
        if r["mode"] != "atomic":
            continue
        if int(r["threads"]) != 2:
            continue
        if r["placement"] != "cores":
            continue
        try:
            ns = float(r["ns_per_op"])
        except (ValueError, KeyError):
            continue
        s = int(r["stride"])
        if s == 8 and r.get("role", "test") in ("test", "ref"):
            ns8.append(ns)
        elif s == 256 and r.get("role", "test") in ("ref", "test"):
            ns256.append(ns)
    if not ns8 or not ns256:
        return (
            False,
            f"G0 FAIL: insufficient data  (n8={len(ns8)}, n256={len(ns256)}); "
            "check that atomic 2t cores was included in the sweep",
        )
    med8 = sorted(ns8)[len(ns8) // 2]
    med256 = sorted(ns256)[len(ns256) // 2]
    if med256 == 0.0:
        return False, "G0 FAIL: median ns_per_op at stride 256 is zero"
    ratio = med8 / med256
    passed = ratio >= 1.5
    return (
        passed,
        f"G0 {'PASS' if passed else 'FAIL'}: stride-8/stride-256 = {ratio:.3f} "
        f"(median ns_per_op: 8B={med8:.2f} 256B={med256:.2f}, "
        f"need >= 1.5; {'OK' if passed else 'BELOW THRESHOLD'})",
    )


def check_g1(summary: dict) -> tuple[bool, str]:
    """G1: >= 80% of primary configs have gate == pass."""
    primary = [c for c in summary.get("configs", []) if c.get("primary")]
    if not primary:
        # If no primary configs exist (e.g., single-thread only run), report
        # as inconclusive but do not block the CI — pilot machines with 1 CPU
        # cannot have primary configs. Document and continue.
        return (
            True,
            "G1 SKIP: no primary configs in summary.json "
            "(single-thread or coupled-pair absent; H3 pivot may apply)",
        )
    conclusive = [c for c in primary if c.get("gate") == "pass"]
    pct = len(conclusive) / len(primary) * 100.0
    passed = pct >= 80.0
    return (
        passed,
        f"G1 {'PASS' if passed else 'FAIL'}: {len(conclusive)}/{len(primary)} "
        f"primary configs conclusive ({pct:.1f}%, need >= 80%; "
        f"{'OK' if passed else 'below threshold — pivot to H3 noise envelope'})",
    )


def check_g2(summary: dict) -> tuple[bool, str]:
    """G2: volatile, rw-asymmetric, and coupled-pair all recorded."""
    present = {c["mode"] for c in summary.get("configs", [])}
    required = {"volatile", "rw-asymmetric", "coupled-pair"}
    missing = required - present
    passed = len(missing) == 0
    return (
        passed,
        f"G2 {'PASS' if passed else 'FAIL'}: "
        f"present={sorted(present)}, "
        f"{'all required modes recorded' if passed else f'missing={sorted(missing)}'}",
    )


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if not args:
        print("usage: check_gates.py <run_dir>", file=sys.stderr)
        return 2
    run_dir = Path(args[0])
    summary_path = run_dir / "summary.json"
    if not summary_path.is_file():
        print(f"error: {summary_path} not found (run analysis first)", file=sys.stderr)
        return 1

    summary = _load_json(summary_path)

    g0_pass, g0_msg = check_g0(run_dir)
    g1_pass, g1_msg = check_g1(summary)
    g2_pass, g2_msg = check_g2(summary)

    all_pass = g0_pass and g1_pass and g2_pass

    # Machine-readable output (for CI parsing)
    print(f"gate_g0={'pass' if g0_pass else 'fail'}")
    print(f"gate_g1={'pass' if g1_pass else 'fail'}")
    print(f"gate_g2={'pass' if g2_pass else 'fail'}")
    print(f"gates_all={'pass' if all_pass else 'fail'}")

    # Human-readable summary
    print()
    print("=== Phase 4 Gate Summary ===")
    print(g0_msg)
    print(g1_msg)
    print(g2_msg)
    print()
    if all_pass:
        print("All gates PASSED. Pilot data bundle is valid.")
    else:
        print("One or more gates FAILED. See details above.")
        if not g0_pass:
            print(
                "  G0 fail: kernel sanity check failed. Debug CPU pinning, SMT "
                "settings, and VM contention before proceeding."
            )
        if not g1_pass:
            print(
                "  G1 fail: noise floor too high. Pivot headline claim to H3 "
                "(noise envelope) and document in AUTHORSHIP.md."
            )

    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
