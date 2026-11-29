# Authorship & Experimental Verification Disclosure (`NFR-10`)

This file records which components of `fs-stride` were AI-assisted and which experiments, measurements, and statistical checks were personally executed and verified by the human author.

## Human-Verified Experiments & Pilot Runs

- *Pre-Phase-4 Verification:* Phases 1–3 (`T00`–`T12`) implemented and verified via `make test`, `make test-sim`, `make smoke`, `make repro`, and `ci.yml`.
- *Phase 4 Pilot Tooling (`T13` in progress):* `scripts/check_gates.py`, `.github/workflows/pilot.yml`, and `tests/unit/test_gates.py` verify Gates G0–G2 (`G0` kernel sanity, `G1` noise floor `>= 80%` primary conclusive, `G2` control modes present) and ST-04 random vs sequential order comparison.
- *Pending Empirical Bundle (`data/<arch>-<cpu-slug>-<UTC>/`):* Executing the full pilot sweep on a >= 4 physical-core Linux host (or dispatching `pilot.yml` on a >= 4 physical-core runner so `coupled-pair` can schedule 4+ threads without skipping) and committing the verified `data/` bundle remains required to complete Gate `T13` / `PILOT-01`. Once run, record machine model, date, kernel version, `run_id`, and `G0`–`G2` / `ST-04` outcomes here.

## AI-Assisted Components

- Planning, Goldfish design review, and contract scaffolding (`docs/decisions.md`, `src/fs_stride.h`, `schemas/*.schema.json`, `data/folklore.toml`, documentation edits): AI-assisted; reviewed and approved by the human author.
- Phase 4 gate & pilot workflow deliverables (`scripts/check_gates.py`, `.github/workflows/pilot.yml`, `tests/unit/test_gates.py`): AI-assisted; reviewed and approved by the human author.
- Commits containing AI-assisted code carry an `Assisted-by:` trailer alongside `Signed-off-by:` per `AGENTS.md` §3.4.
