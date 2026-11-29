#!/usr/bin/env python3
"""Aggregate submitted machine bundles into docs/atlas.md + a knee-by-machine figure.

Walks data/ (or --input) for directories containing meta.json + summary.json +
raw.csv + report.md, validates each bundle against schemas, sanitizes
interpolated fields, and writes a cross-ISA atlas table plus a grouped bar
chart. Advisory: exits 0 on success; --check exits non-zero when fewer than
3 distinct (arch, cpu) bundles are present (ST-05).
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

try:
    import jsonschema
except ImportError:  # pragma: no cover - environment without jsonschema
    jsonschema = None  # type: ignore[assignment]

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "schemas"


def _sanitize(value, limit: int = 128) -> str:
    s = str(value)
    s = re.sub(r"[\x00-\x1f\x7f]", "", s)
    # Escape markdown/html special chars before truncation.
    s = (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("|", "\\|")
        .replace("`", "\\`")
        .replace("*", "\\*")
        .replace("_", "\\_")
        .replace("[", "\\[")
        .replace("]", "\\]")
    )
    s = s[:limit]
    return s


def _validate_bundle(bdir: Path) -> bool:
    if jsonschema is None:
        print(
            "warning: jsonschema unavailable; cannot validate bundles", file=sys.stderr
        )
        return False
    try:
        meta = json.loads((bdir / "meta.json").read_text(encoding="utf-8"))
        summary = json.loads((bdir / "summary.json").read_text(encoding="utf-8"))
        meta_schema = json.loads(
            (SCHEMAS / "meta.schema.json").read_text(encoding="utf-8")
        )
        summary_schema = json.loads(
            (SCHEMAS / "summary.schema.json").read_text(encoding="utf-8")
        )
        jsonschema.validate(meta, meta_schema)
        jsonschema.validate(summary, summary_schema)
    except (
        OSError,
        ValueError,
        json.JSONDecodeError,
        jsonschema.ValidationError,
        jsonschema.SchemaError,
    ):
        return False
    # raw.csv columns
    try:
        with (bdir / "raw.csv").open(newline="", encoding="utf-8") as fh:
            reader = csv.reader(fh)
            header = next(reader)
    except (OSError, StopIteration):
        return False
    required = {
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
    }
    return required.issubset(set(header))


def _primary_knee(summary: dict) -> tuple[int | None, float | None]:
    configs = summary.get("configs", [])
    primary = [c for c in configs if c.get("primary")]
    pool = (
        primary
        or [c for c in configs if c.get("mode") in {"atomic", "coupled-pair"}]
        or configs[:1]
    )
    if not pool:
        return None, None

    def _key(c):
        kb = c.get("knee_bytes")
        return (kb is None, kb if kb is not None else float("inf"))

    cfg = min(pool, key=_key)
    mde = cfg.get("mde90_pct")
    try:
        mde = float(mde) if mde is not None else None
    except (TypeError, ValueError):
        mde = None
    return cfg.get("knee_bytes"), mde


def collect_bundles(root: Path) -> list[dict]:
    bundles = []
    candidates = sorted(root.glob("*/")) + sorted(root.glob("data/*/"))
    seen_dirs = set()
    for bdir in candidates:
        bdir = bdir.resolve()
        if bdir in seen_dirs:
            continue
        seen_dirs.add(bdir)
        if not (bdir / "meta.json").is_file():
            continue
        if not (bdir / "summary.json").is_file():
            continue
        if not (bdir / "raw.csv").is_file():
            continue
        if not (bdir / "report.md").is_file():
            continue
        try:
            valid = _validate_bundle(bdir)
        except (OSError, ValueError, json.JSONDecodeError):
            valid = False
        if not valid:
            continue
        meta = json.loads((bdir / "meta.json").read_text(encoding="utf-8"))
        summary = json.loads((bdir / "summary.json").read_text(encoding="utf-8"))
        knee, mde90 = _primary_knee(summary)
        bundles.append(
            {
                "name": bdir.name,
                "arch": _sanitize(meta.get("arch", "unknown")),
                "cpu": _sanitize(meta.get("cpu_model", "unknown")),
                "kernel": _sanitize(meta.get("kernel", "unknown")),
                "threads": _sanitize(meta.get("omp_num_threads", "unknown")),
                "shared_host": bool(meta.get("shared_host", False)),
                "knee_bytes": knee,
                "mde90_pct": mde90,
            }
        )
    return bundles


def distinct_count(bundles: list[dict]) -> int:
    return len({(b["arch"], b["cpu"]) for b in bundles})


def write_atlas(bundles: list[dict], out_md: Path, out_png: Path) -> None:
    out_md.parent.mkdir(parents=True, exist_ok=True)
    machine_count = distinct_count(bundles)
    if machine_count < 3:
        missing = 3 - machine_count
        noun = "machine" if missing == 1 else "machines"
        coverage = (
            f"ST-05 coverage: **DEFERRED (NOT MET)** — {machine_count}/3 distinct "
            f"(arch, CPU) machines; collection is deferred pending {missing} "
            f"additional validated {noun}. The gate is not waived."
        )
        claim_scope = "Cross-machine claims are not supported by this coverage."
    else:
        coverage = (
            f"ST-05 coverage: **MET** — {machine_count} distinct (arch, CPU) machines."
        )
        claim_scope = (
            "Coverage does not establish results beyond the measured machines."
        )
    lines = [
        "# fs-stride measured-knee atlas",
        "",
        f"Generated from {len(bundles)} data bundle(s).",
        "Compiler conformance is tracked separately in `docs/limitations.md`.",
        "",
        coverage,
        claim_scope,
        "",
        "| Machine | Arch | CPU | Kernel | Threads | Knee (B) | MDE90 | Shared host |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for b in bundles:
        knee = b["knee_bytes"] if b["knee_bytes"] is not None else "n/a"
        mde = f"{b['mde90_pct']:.2f}%" if b["mde90_pct"] is not None else "n/a"
        tag = " (noise envelope only)" if b["shared_host"] else ""
        lines.append(
            f"| {b['name']}{tag} | {b['arch']} | {b['cpu']} | {b['kernel']} | "
            f"{b['threads']} | {knee} | {mde} | {b['shared_host']} |"
        )
    lines.append("")
    out_md.write_text("\n".join(lines), encoding="utf-8")

    # Figure
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except (ImportError, RuntimeError, OSError):
        return
    out_png.parent.mkdir(parents=True, exist_ok=True)
    labels = [b["name"] for b in bundles]
    knees = [b["knee_bytes"] if b["knee_bytes"] is not None else 0 for b in bundles]
    colors = ["#999999" if b["shared_host"] else "#1f77b4" for b in bundles]
    fig, ax = plt.subplots(figsize=(max(6, 1.2 * len(labels)), 4))
    ax.bar(labels, knees, color=colors)
    ax.set_ylabel("Knee (bytes)")
    ax.set_title("fs-stride measured knee by machine")
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    fig.savefig(out_png, dpi=150)
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate cross-machine atlas")
    parser.add_argument("--input", default=str(ROOT / "data"), help="data root")
    parser.add_argument("--out-md", default=str(ROOT / "docs" / "atlas.md"))
    parser.add_argument(
        "--out-png", default=str(ROOT / "docs" / "figs" / "knee_by_machine.png")
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="exit non-zero if <3 distinct (arch,cpu) bundles",
    )
    args = parser.parse_args()

    bundles = collect_bundles(Path(args.input))
    if args.check:
        n = distinct_count(bundles)
        if n < 3:
            print(f"ST-05 FAIL: need >=3 machines, found {n}", file=sys.stderr)
            return 1
        print(f"ST-05 PASS: {n} distinct (arch,cpu) bundles")
        return 0
    write_atlas(bundles, Path(args.out_md), Path(args.out_png))
    print(f"wrote {args.out_md} and {args.out_png} from {len(bundles)} bundle(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
