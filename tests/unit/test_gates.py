"""Unit tests for scripts/check_gates.py (Phase 4 G0/G1/G2 verification)."""

from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location(
    "check_gates", Path(__file__).resolve().parents[2] / "scripts" / "check_gates.py"
)
assert _SPEC and _SPEC.loader
check_gates = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(check_gates)


def _write_run(
    run_dir: Path,
    ns8: float,
    ns256: float,
    g1_pass: bool = True,
    include_g2: bool = True,
    cpus: str = "0;1",
) -> None:
    run_dir.mkdir(parents=True, exist_ok=True)
    with (run_dir / "raw.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(
            [
                "mode",
                "stride",
                "threads",
                "placement",
                "block",
                "role",
                "ns_per_op",
                "cpus",
            ]
        )
        w.writerow(["atomic", 8, 2, "cores", 0, "test", 1.0, cpus])
        for blk in (1, 2):
            w.writerow(["atomic", 8, 2, "cores", blk, "test", ns8, cpus])
            w.writerow(["atomic", 256, 2, "cores", blk, "ref", ns256, cpus])
            w.writerow(["atomic", 256, 2, "cores", blk, "sentinel", ns256, cpus])
    configs = [
        {
            "mode": "atomic",
            "threads": 4,
            "placement": "cores",
            "primary": True,
            "gate": "pass" if g1_pass else "inconclusive",
        },
    ]
    if include_g2:
        configs.extend(
            [
                {
                    "mode": "coupled-pair",
                    "threads": 4,
                    "placement": "cores",
                    "primary": True,
                    "gate": "pass" if g1_pass else "inconclusive",
                },
                {
                    "mode": "volatile",
                    "threads": 4,
                    "placement": "cores",
                    "primary": False,
                    "gate": "pass",
                },
                {
                    "mode": "rw-asymmetric",
                    "threads": 4,
                    "placement": "cores",
                    "primary": False,
                    "gate": "pass",
                },
            ]
        )
    (run_dir / "summary.json").write_text(
        json.dumps({"configs": configs}), encoding="utf-8"
    )


def test_gates_all_pass(tmp_path: Path) -> None:
    _write_run(tmp_path, ns8=20.0, ns256=2.0, g1_pass=True, include_g2=True)
    assert check_gates.main([str(tmp_path)]) == 0


def test_g0_fails_below_threshold_or_bad_cpus(tmp_path: Path) -> None:
    _write_run(tmp_path, ns8=2.2, ns256=2.0, g1_pass=True, include_g2=True)
    ok, _ = check_gates.check_g0(tmp_path)
    assert not ok
    assert check_gates.main([str(tmp_path), "--allow-g1-fail"]) == 1

    bad_dir = tmp_path / "bad_cpus"
    _write_run(bad_dir, ns8=20.0, ns256=2.0, cpus="0;0")
    ok_cpu, msg = check_gates.check_g0(bad_dir)
    assert not ok_cpu and "cpus" in msg


def test_g1_empty_primary_fails(tmp_path: Path) -> None:
    _write_run(tmp_path, ns8=20.0, ns256=2.0, g1_pass=True, include_g2=False)
    ok, _ = check_gates.check_g1(
        {"configs": [{"mode": "volatile", "primary": False, "gate": "pass"}]}
    )
    assert not ok


def test_allow_g1_fail_still_checks_g0_and_g2(tmp_path: Path) -> None:
    _write_run(tmp_path, ns8=20.0, ns256=2.0, g1_pass=False, include_g2=True)
    assert check_gates.main([str(tmp_path)]) == 1
    assert check_gates.main([str(tmp_path), "--allow-g1-fail"]) == 0

    _write_run(tmp_path, ns8=20.0, ns256=2.0, g1_pass=False, include_g2=False)
    assert check_gates.main([str(tmp_path), "--allow-g1-fail"]) == 1


def test_g1_uses_ten_percent_threshold_even_under_strict_h1() -> None:
    ok, _ = check_gates.check_g1(
        {
            "configs": [
                {
                    "mode": "atomic",
                    "primary": True,
                    "gate": "inconclusive",
                    "mde90_pct": 7.5,
                }
            ]
        }
    )
    assert ok


def test_malformed_or_missing_artifacts_return_clean_failure(tmp_path: Path) -> None:
    assert check_gates.main([str(tmp_path)]) == 1
    (tmp_path / "summary.json").write_text("{bad json", encoding="utf-8")
    assert check_gates.main([str(tmp_path)]) == 1

    corrupt_dir = tmp_path / "corrupt"
    corrupt_dir.mkdir()
    (corrupt_dir / "summary.json").write_text(
        json.dumps({"configs": [{"mode": "atomic", "primary": True, "gate": "pass"}]}),
        encoding="utf-8",
    )
    (corrupt_dir / "raw.csv").write_text(
        "mode,stride,threads,placement,block,role,ns_per_op,cpus\n"
        "atomic,8,2,cores,1,test,nan,0;1\n",
        encoding="utf-8",
    )
    ok, _ = check_gates.check_g0(corrupt_dir)
    assert not ok
