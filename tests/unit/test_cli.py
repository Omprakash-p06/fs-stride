"""NT-01 to NT-03 and CLI exit-code contract."""

from __future__ import annotations

import json
import logging

from fs_stride_analysis.cli import analyze_run, main
from fs_stride_analysis.io import load_raw


def test_nt01_missing_raw_data(tmp_path, capsys):
    assert analyze_run(tmp_path) == 1
    assert "run fs_stride first" in capsys.readouterr().err


def test_nt02_missing_column_names_it(make_run, capsys):
    run_dir = make_run(drop_col="mode")
    try:
        load_raw(run_dir / "raw.csv")
    except ValueError as exc:
        assert "missing column: mode" in str(exc)
    else:
        raise AssertionError("expected ValueError for a missing column")

    # A schema error is not an affinity failure, so the CLI must exit 1.
    assert analyze_run(run_dir) == 1
    assert "missing column: mode" in capsys.readouterr().err


def test_nt03_single_thread_has_no_knee(make_run, caplog):
    run_dir = make_run(threads=1)
    with caplog.at_level(logging.WARNING, logger="fs_stride_analysis.classify"):
        assert analyze_run(run_dir) == 0
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    assert summary["configs"][0]["knee_bytes"] is None
    assert "threads=1 only" in caplog.text


def test_exploratory_512_is_never_marked_contended(make_run):
    # Decisions #8/#11: 512 B is outside the Holm family, so it carries no
    # p_holm and must not be marked contended even when it is slower than 256 B.
    run_dir = make_run(threads=2, ns={64: 100.0, 512: 200.0})
    assert analyze_run(run_dir) == 0
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    cell = next(
        c for c in summary["cells"] if c["stride"] == 512 and c["role"] == "test"
    )
    assert cell["contended"] is False
    assert cell["p_holm"] is None
    assert cell["effect_pct"] > 1.0
    cfg = summary["configs"][0]
    assert (cfg["class"], cfg["knee_bytes"]) == ("line64", 64)


def test_significant_512_speedup_is_irregular(make_run, caplog):
    # 512 < 256 speedup stays a separate left-tail check (Decisions #11).
    run_dir = make_run(threads=2, ns={512: 70.0})
    with caplog.at_level(logging.WARNING, logger="fs_stride_analysis.classify"):
        assert analyze_run(run_dir) == 0
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    cfg = summary["configs"][0]
    assert cfg["class"] == "irregular"
    assert cfg["knee_bytes"] is None
    assert cfg["reason"] == "faster-wider at stride 512"
    assert "faster-wider detected at stride 512" in caplog.text


def test_cli_bad_argument_exits_2():
    assert main(["bogus"]) == 2
    assert main(["analyze"]) == 2


def test_cli_sim_exit_code():
    assert main(["sim"]) == 0
