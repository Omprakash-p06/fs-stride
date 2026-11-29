#!/usr/bin/env python3
"""ST-05 coverage gate: >=3 distinct (arch,cpu) validated bundles under data/."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    from validate_bundle import validate  # type: ignore
except ImportError:  # pragma: no cover - minimal environment without jsonschema
    validate = None  # type: ignore[assignment]


def _valid(bdir: Path) -> bool:
    if not (bdir / "meta.json").is_file():
        return False
    if validate is None:
        return False
    try:
        return not validate(bdir)
    except (OSError, ValueError):
        return False


def main() -> int:
    data_root = ROOT / "data"
    seen: set[tuple[str, str]] = set()
    names: list[str] = []
    candidates = sorted(data_root.glob("*/")) + sorted(data_root.glob("data/*/"))
    seen_dirs: set[Path] = set()
    for bdir in candidates:
        bdir = bdir.resolve()
        if bdir in seen_dirs:
            continue
        seen_dirs.add(bdir)
        if not _valid(bdir):
            continue
        names.append(bdir.name)
        meta = json.loads((bdir / "meta.json").read_text(encoding="utf-8"))
        seen.add((str(meta.get("arch")), str(meta.get("cpu_model"))))
    n = len(seen)
    print(f"ST-05 coverage: {n} distinct (arch,cpu) bundle(s)")
    for name in names:
        print(f"  - {name}")
    if n < 3:
        print(f"ST-05 FAIL: need >=3 machines, found {n}", file=sys.stderr)
        return 1
    print("ST-05 PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
