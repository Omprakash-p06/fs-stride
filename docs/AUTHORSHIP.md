# Authorship & Experimental Verification Disclosure (`NFR-10`)

This file records which components of `fs-stride` were AI-assisted and which experiments, measurements, and statistical checks were personally executed and verified by the human author.

## Human-Verified Experiments & Pilot Runs

- *Pre-Phase-4 Verification:* Phases 1–3 (`T00`–`T12`) implemented and verified via `make test`, `make test-sim`, `make smoke`, `make repro`, and `ci.yml`.
- *Phase 4 Gate Verification (`T13` tooling):* `scripts/check_gates.py` and `tests/unit/test_gates.py` verify Gates `G0`–`G2` (`G0` stride-8/256 latency ratio `>= 1.5x` and `cpus` pinning, `G1` noise floor `>= 80%` primary conclusive, `G2` `volatile` / `rw-asymmetric` / `coupled-pair` present).
- *Pending Empirical Pilot Bundle (`data/<arch>-<cpu-slug>-<UTC>/`):* Execute `MODES=atomic,coupled-pair,volatile,rw-asymmetric make sweep` (plus `--sequential` for `ST-04`) on a `>= 4` physical-core Linux host, verify with `scripts/check_gates.py`, submit via a `data/` PR per `AGENTS.md` §3.5, and record machine model, date, kernel version, `run_id`, and gate results here.

## Contributors (Phase 6 authorship)
All contributors are students of M S Ramaiah Institute of Technology, Department of Information Science and Engineering, Distributed Computing (subject code 23IS71). Mentor: Mrs. Sudha Kamshetty (sudha.k@msrit.edu).

| USN | Name | Email |
| :--- | :--- | :--- |
| 1MS24IS411 | Omprakash Panda | omprakash11273@gmail.com |
| 1MS24IS413 | Sindhu B L | sindhublava3105@gmail.com |
| 1MS24IS404 | Bhoomi Kumari A | 1ms24is404@msrit.edu |
| 1MS23IS146 | Veerendra Desai | veerendra.desai1107@gmail.com |
| 1MS23IS151 | Vittal G B | vittalgb2005@gmail.com |

## Empirical run recorded (2026-11-29)
- Machine: AMD Ryzen 5 5600H with Radeon Graphics (x86-64, hybrid? no — cpu_core not exposed; all cores treated as P-cores)
- Kernel: (record from meta.json)
- run_id: omprakash-Victus-by-HP-Gaming-Laptop-15-fb0xxx-20261129T095646Z
- Bundle: data/x86_64-amd-ryzen-5-5600h-with-radeon-graphics-20261129T095646Z
- Gate results: atomic knee 64 B (threads 2/4/6), inconclusive on thread 1 and 6 for several modes; coupled-pair knee 64 B at 4 threads; volatile flat at 1 thread.

## AI-Assisted Components

- Planning, Goldfish design review, and contract scaffolding (`docs/decisions.md`, `src/fs_stride.h`, `schemas/*.schema.json`, `data/folklore.toml`, documentation edits): AI-assisted; reviewed and approved by the human author.
- Phase 4 gate checker deliverables (`scripts/check_gates.py`, `tests/unit/test_gates.py`): AI-assisted; reviewed and approved by the human author.
- Phase 5 post-G1 sidecars and automation (`T14`–`T18`: `scripts/c2c_check.sh`, `scripts/msr_ablate.sh`, `scripts/validate_bundle.py`, `scripts/resolve_pins.sh`, `scripts/license_check.sh`, `.github/workflows/{release,validate-data}.yml`, `.github/dependabot.yml`, `make submit-bundle`, and `tests/integration/{oracle,msr_dryrun,pins,license}.sh`, `tests/unit/test_bundle.py`): AI-assisted (Claude Sonnet 5.5); pending review and approval by the human author. The `--confirm` MSR write/restore path and the `perf c2c` oracle were not run on bare metal; the human author must run them and record the machine here.
- Commits containing AI-assisted code carry an `Assisted-by:` trailer alongside `Signed-off-by:` per `AGENTS.md` §3.4.
