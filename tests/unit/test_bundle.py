"""T16 / FR-19: scripts/validate_bundle.py validation and packaging."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest
from fs_stride_analysis.cli import analyze_run

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "validate_bundle.py"
spec = importlib.util.spec_from_file_location("validate_bundle", SCRIPT)
vb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vb)


@pytest.fixture
def bundle(make_run):
    run_dir = make_run()
    assert analyze_run(run_dir) == 0
    return run_dir


def test_valid_bundle_passes(bundle):
    assert vb.validate(bundle) == []


def test_missing_file_is_reported(bundle):
    (bundle / "report.md").unlink()
    assert vb.validate(bundle) == ["missing report.md"]


def test_bad_meta_schema_is_reported(bundle):
    (bundle / "meta.json").write_text(json.dumps({"schema_version": "2.0"}), "utf-8")
    assert any(e.startswith("meta.json invalid") for e in vb.validate(bundle))


def test_missing_sentinel_is_reported(bundle):
    lines = (bundle / "raw.csv").read_text("utf-8").splitlines()
    kept = [ln for ln in lines if ",sentinel," not in ln]
    (bundle / "raw.csv").write_text("\n".join(kept) + "\n", "utf-8")
    assert any("no 256_B sentinel" in e for e in vb.validate(bundle))


def test_package_creates_arch_cpu_utc_dir(bundle, tmp_path):
    summary = json.loads((bundle / "summary.json").read_text("utf-8"))
    summary["run_id"] = "host-20261201T000000Z"
    (bundle / "summary.json").write_text(json.dumps(summary), "utf-8")
    data = tmp_path / "data"
    data.mkdir()
    assert vb.main([str(bundle), "--package", str(data)]) == 0
    dest = data / "x86_64-test-cpu-20261201T000000Z"
    assert sorted(p.name for p in dest.iterdir()) == sorted(vb.FILES)


def test_package_copies_env_log_when_present(bundle, tmp_path):
    summary = json.loads((bundle / "summary.json").read_text("utf-8"))
    summary["run_id"] = "host-20261201T000001Z"
    (bundle / "summary.json").write_text(json.dumps(summary), "utf-8")
    (bundle / "env.log").write_text("host=testhost\n", "utf-8")
    data = tmp_path / "data"
    data.mkdir()
    assert vb.main([str(bundle), "--package", str(data)]) == 0
    dest = data / "x86_64-test-cpu-20261201T000001Z"
    assert (dest / "env.log").read_text("utf-8") == "host=testhost\n"
    assert sorted(p.name for p in dest.iterdir()) == sorted(
        [*vb.FILES, *vb.OPTIONAL_FILES]
    )


def test_cli_fails_on_invalid_bundle(bundle):
    (bundle / "raw.csv").unlink()
    assert vb.main([str(bundle)]) == 1


def test_missing_raw_column_is_reported(bundle):
    lines = (bundle / "raw.csv").read_text("utf-8").splitlines()
    # Drop last column (loadavg1) from header and rows.
    dropped = [ln.rsplit(",", 1)[0] for ln in lines]
    (bundle / "raw.csv").write_text("\n".join(dropped) + "\n", "utf-8")
    errs = vb.validate(bundle)
    assert any("missing column" in e and "loadavg1" in e for e in errs)


def test_package_existing_dest_fails_cleanly(bundle, tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    assert vb.main([str(bundle), "--package", str(data)]) == 0
    assert vb.main([str(bundle), "--package", str(data)]) == 1
