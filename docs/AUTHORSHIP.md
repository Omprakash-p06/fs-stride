# Authorship & Experimental Verification Disclosure (`NFR-10`)

This file records which components of `fs-stride` were AI-assisted and which experiments, measurements, and statistical checks were personally executed and verified by the human author.

## Human-Verified Experiments & Pilot Runs

- *Pre-Phase-4 Verification:* Phases 1–3 (`T00`–`T12`) implemented and verified via `make test`, `make test-sim`, `make smoke`, `make repro`, and `ci.yml`.
- *Phase 4 Gate Verification (`T13` tooling):* `scripts/check_gates.py` and `tests/unit/test_gates.py` verify Gates `G0`–`G2` (`G0` stride-8/256 latency ratio `>= 1.5x` and `cpus` pinning, `G1` noise floor `>= 80%` primary conclusive, `G2` `volatile` / `rw-asymmetric` / `coupled-pair` present).
- *Pending Empirical Pilot Bundle (`data/<arch>-<cpu-slug>-<UTC>/`):* Execute `MODES=atomic,coupled-pair,volatile,rw-asymmetric make sweep` (plus `--sequential` for `ST-04`) on a `>= 4` physical-core Linux host, verify with `scripts/check_gates.py`, submit via a `data/` PR per `AGENTS.md` §3.5, and record machine model, date, kernel version, `run_id`, and gate results here.

## AI-Assisted Components

- Planning, Goldfish design review, and contract scaffolding (`docs/decisions.md`, `src/fs_stride.h`, `schemas/*.schema.json`, `data/folklore.toml`, documentation edits): AI-assisted; reviewed and approved by the human author.
- Phase 4 gate checker deliverables (`scripts/check_gates.py`, `tests/unit/test_gates.py`): AI-assisted; reviewed and approved by the human author.
- Phase 5 post-G1 sidecars and automation (`T14`–`T18`: `scripts/c2c_check.sh`, `scripts/msr_ablate.sh`, `scripts/validate_bundle.py`, `scripts/resolve_pins.sh`, `scripts/license_check.sh`, `.github/workflows/{release,validate-data}.yml`, `.github/dependabot.yml`, `make submit-bundle`, and `tests/integration/{oracle,msr_dryrun,pins,license}.sh`, `tests/unit/test_bundle.py`): AI-assisted (Claude Sonnet 5.5); pending review and approval by the human author. The `--confirm` MSR write/restore path and the `perf c2c` oracle were not run on bare metal; the human author must run them and record the machine here.
- Commits containing AI-assisted code carry an `Assisted-by:` trailer alongside `Signed-off-by:` per `AGENTS.md` §3.4.
