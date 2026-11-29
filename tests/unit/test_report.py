"""NFR-05 / NFR-08 report-content contract."""

from __future__ import annotations

import json

from fs_stride_analysis.cli import analyze_run

NFR08_ITEMS = (
    "Write-only counter kernel",
    "store-buffer forwarding",
    "Architecture coverage",
    "VM / shared-host noise",
    "BIOS prefetcher state unknown",
    "Real-program heap adjacency",
    "ST-05 requires >=3 machines",
)


def _report(make_run, **kwargs) -> str:
    run_dir = make_run(**kwargs)
    assert analyze_run(run_dir) == 0
    return (run_dir / "report.md").read_text(encoding="utf-8")


def test_nfr05_exploratory_table_reports_gate_and_drift(make_run):
    # threads=1 is not a primary config, so its row lands in the exploratory table.
    report = _report(make_run, threads=1)
    exploratory = report.split("## Exploratory Results", 1)[1].split("##", 1)[0]
    header = exploratory.strip().splitlines()[0]
    assert "Gate" in header
    assert "Drift Alert" in header
    assert "| atomic | 1 | cores |" in exploratory
    assert "single-thread baseline only" in exploratory


def test_nfr05_primary_table_reports_gate_and_drift(make_run):
    report = _report(make_run, threads=2)
    primary = report.split("## Noise Gate & Primary Results", 1)[1].split("##", 1)[0]
    header = primary.strip().splitlines()[0]
    assert "Gate" in header
    assert "Drift Alert" in header


def test_nfr08_lists_all_seven_limitations(make_run):
    report = _report(make_run)
    limitations = report.split("## Limitations", 1)[1]
    for item in NFR08_ITEMS:
        assert item in limitations, item
    bullets = [line for line in limitations.splitlines() if line.startswith("- ")]
    assert len(bullets) == len(NFR08_ITEMS)


def test_folklore_none_rendered_as_na(make_run):
    # threads=1 reports no knee, so the join has NULL measurements to render.
    report = _report(make_run, threads=1)
    folklore = report.split("## Folklore Comparison", 1)[1].split("##", 1)[0]
    assert "None" not in folklore
    assert "n/a" in folklore


def test_report_is_deterministic(make_run):
    run_dir = make_run()
    assert analyze_run(run_dir) == 0
    first = (run_dir / "report.md").read_text(encoding="utf-8")
    first_summary = (run_dir / "summary.json").read_text(encoding="utf-8")
    assert analyze_run(run_dir) == 0
    assert (run_dir / "report.md").read_text(encoding="utf-8") == first
    assert (run_dir / "summary.json").read_text(encoding="utf-8") == first_summary
    assert json.loads(first_summary)["strict_h1"] is False
