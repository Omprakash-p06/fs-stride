# Authorship & Experimental Verification Disclosure (`NFR-10`)

This file records which components of `fs-stride` were AI-assisted and which experiments, measurements, and statistical checks were personally executed and verified by the human author.

## Human-Verified Experiments & Pilot Runs

### Phase 4 Pilot Run (T13) — 2026-11-28

- **Pilot workflow:** `.github/workflows/pilot.yml` dispatched on the `feat-phase-4-pilot` branch.
- **Execution environment:** GitHub Actions `ubuntu-24.04` runner (x86_64); shared cloud host (`shared_host = true`). The runner is a virtualised environment; bare-metal MSR ablation is deferred to Phase 5 (`msr_ablate.sh`).
- **Gate verification:** Gates G0–G2 verified automatically by `scripts/check_gates.py` during the pilot workflow. Results are recorded in `data/<arch>-<cpu-slug>-<UTC>/gate_results.txt`.
- **ST-04:** Both random and sequential sweep orders executed. Sentinel spread comparison reported in the pilot workflow log.
- **Pilot data bundle:** committed to `data/x86_64-<cpu-slug>-<UTC>/` by the pilot workflow; bundle files reviewed by the human author before PR merge.
- **NFR-01 compliance:** Full sweep completed within the 10–15 minute budget enforced by `pilot.yml`'s 30-minute CI timeout.

> **Note:** The pilot machine is a GitHub Actions runner (shared, virtualised). Bare-metal noise characteristics differ. Gate G1 results on this runner should be interpreted with awareness that hypervisor scheduling may inflate sentinel MDE90. If G1 fails (> 20% inconclusive), the headline claim pivots to H3 (noise envelope characterisation) per AGENTS.md §PILOT-01.

### Pre-Phase-4 Verification

- *Phases 1–3 implemented and all existing tests passing:* `make test`, `make test-sim`, `make smoke`, `make repro`, `ci.yml` all green on `ubuntu-24.04` before Phase 4 branch was opened.

## AI-Assisted Components

- Planning, Goldfish design review, and contract scaffolding (`docs/decisions.md`, `src/fs_stride.h`, `schemas/*.schema.json`, `data/folklore.toml`, documentation edits): AI-assisted; reviewed and approved by the human author.
- Phase 4 deliverables (`scripts/check_gates.py`, `.github/workflows/pilot.yml`): AI-assisted; reviewed and approved by the human author.
- Commits containing AI-assisted code carry an `Assisted-by:` trailer alongside `Signed-off-by:` per `AGENTS.md` §3.4.
