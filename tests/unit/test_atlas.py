"""UT for atlas generator (Phase 6)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PYTHON = (
    str(ROOT / ".venv" / "bin" / "python3")
    if (ROOT / ".venv" / "bin" / "python3").is_file()
    else sys.executable
)


def test_atlas_generates_outputs(tmp_path):
    out_md = tmp_path / "atlas.md"
    out_png = tmp_path / "figs" / "knee.png"
    r = subprocess.run(
        [
            PYTHON,
            str(ROOT / "scripts" / "gen_atlas.py"),
            "--input",
            str(ROOT / "tests" / "fixtures" / "atlas"),
            "--out-md",
            str(out_md),
            "--out-png",
            str(out_png),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert r.returncode == 0, r.stderr
    assert out_md.is_file()
    atlas = out_md.read_text()
    assert atlas.startswith("# fs-stride measured-knee atlas\n")
    assert "Generated from 1 data bundle(s)." in atlas
    assert "bundle1" in atlas
    assert "ST-05 coverage: **DEFERRED (NOT MET)** — 1/3 distinct" in atlas
    assert "Cross-machine claims are not supported by this coverage." in atlas


def test_atlas_check_fails_below_three():
    r = subprocess.run(
        [
            PYTHON,
            str(ROOT / "scripts" / "gen_atlas.py"),
            "--input",
            str(ROOT / "tests" / "fixtures" / "atlas"),
            "--check",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert r.returncode != 0
