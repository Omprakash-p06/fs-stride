# Authorship & Experimental Verification Disclosure (`NFR-10`)

This file records which components of `fs-stride` were AI-assisted and which experiments, measurements, and statistical checks were personally executed and verified by the human author.

## Human-Verified Experiments & Pilot Runs

- *Pre-Phase-4 Verification:* Phases 1–3 (`T00`–`T12`) implemented and verified via `make test`, `make test-sim`, `make smoke`, `make repro`, and `ci.yml`.
- *Phase 4 Gate Verification (`T13` tooling):* `scripts/check_gates.py` and `tests/unit/test_gates.py` verify Gates `G0`–`G2` (`G0` stride-8/256 latency ratio `>= 1.5x` and `cpus` pinning, `G1` noise floor `>= 80%` primary conclusive, `G2` `volatile` / `rw-asymmetric` / `coupled-pair` present).
- *Phase 4 Pilot Bundle (`T13`):* Executed on bare metal on 2026-11-29; see "Empirical run recorded" below for the command, gate output, and per-configuration results.

## Empirical run recorded (2026-11-29)

- Machine: AMD Ryzen 5 5600H with Radeon Graphics (x86-64, 6 physical cores / 12 threads, SMT on, single socket). `/sys/devices/cpu_core` is not exposed on this CPU; all cores are treated as P-cores.
- Kernel: `7.0.0-44-generic`. Governor: `powersave` (the host has no passwordless root, so `performance` could not be selected). AC connected, battery at 100%, `loadavg_start = 1.08`, `hypervisor: none`.
- Host: `omprakash-Victus-by-HP-Gaming-Laptop-15-fb0xxx`
- run_id: `omprakash-Victus-by-HP-Gaming-Laptop-15-fb0xxx-20261129T105809Z`
- Bundle: `data/x86_64-amd-ryzen-5-5600h-with-radeon-graphics-20261129T105809Z` (`meta.json`, `raw.csv`, `summary.json`, `report.md`, `env.log`)
- Command: `MODES=atomic,coupled-pair,volatile,rw-asymmetric make sweep`
- Configuration: `B = 30` (31 blocks, block 0 warm-up), strides `8..512` B, threads `1,2,4,6`, `cores`, seed `42`, 50 ms cells, randomized order (`sequential=0`).

### Gate results (`scripts/check_gates.py`, exit 0)

| Gate | Result |
| :--- | :--- |
| `G0` kernel sanity | **PASS** — stride-8/stride-256 median ratio `11.100` (need `>= 1.5`); `cpus` shows 2 distinct pinned CPUs |
| `G1` noise floor | **PASS** — `2/2` primary configs conclusive (100%, need `>= 80%`): `atomic t=6` `mde90 = 5.94%`, `coupled-pair t=6` `mde90 = 0.66%` |
| `G2` controls | **PASS** — `atomic`, `coupled-pair`, `volatile`, `rw-asymmetric` all recorded |
| `G3` coverage (`ST-05`) | **Incomplete** — 1 machine; `>= 3` required before publishable atlas claims |

`ST-04` (random vs `--sequential` order) has **not** been run; it remains the only outstanding statistical-validation item.

### Measured classifications

| Mode | Threads | MDE90 (%) | Knee (B) | Class |
| :--- | :---: | ---: | ---: | :--- |
| atomic | 1 | 2.00 | n/a | flat |
| atomic | 2 | 2.42 | 64 | line64 |
| atomic | 4 | 2.56 | 64 | line64 |
| atomic | 6 (primary) | 5.94 | 64 | line64 |
| coupled-pair | 4 | 1.12 | 128 | pair128 |
| coupled-pair | 6 (primary) | 0.66 | 128 | pair128 |
| volatile | 1 | 5.33 | n/a | flat |
| volatile | 2 | 6.28 | 64 | line64 |
| volatile | 4 | 15.51 | n/a | inconclusive |
| volatile | 6 | 19.78 | n/a | inconclusive |
| rw-asymmetric | 1 | 4.44 | n/a | flat |
| rw-asymmetric | 2 | 4.99 | 64 | line64 |
| rw-asymmetric | 4 | 13.69 | n/a | inconclusive |
| rw-asymmetric | 6 | 20.37 | n/a | inconclusive |

No configuration raised `drift_alert`. `volatile` and `rw-asymmetric` at `t = 4,6` exceed the 10% noise gate, so their effects stay descriptive-only.

### Discrepancy to carry into the paper

The `coupled-pair` knee here is `128` B (`pair128`), not the `64` B previously recorded for this machine in run `...20261129T095646Z` (`line64` at `t = 4`, `inconclusive` at `t = 6`). The cause is a small but consistent adjacent-stride effect at 64 B:

- `coupled-pair t=4, stride 64`: `+1.15%`, 99% CI `[0.33, 1.98]`, `p_holm = 5.1e-05`, 25/30 blocks positive, `sd = 0.0132`.
- `coupled-pair t=6, stride 64`: `+1.41%`, 99% CI `[0.72, 2.11]`, `p_holm = 1.3e-07`, 27/30 blocks positive, `sd = 0.0111`.

Both clear the pre-registered 1% effect floor (`docs/decisions.md` #9) because this run's sentinel noise was low, whereas the previous run's `sd = 0.039` could not resolve a ~1% effect. Per `AGENTS.md` §5.4 the 1% floor was **not** relaxed or raised to restore the earlier label. Whether `pair128` or `line64` is the stable `coupled-pair` answer on Zen 3 needs the 3-machine `ST-05` coverage and `IT-03` repeatability runs; `atomic` continues to measure a clean 64 B coherency knee.

This run **replaces** the earlier `...20261129T095646Z` bundle, which failed `G1` and `G2` (2 outlier sentinel blocks at the tail of `coupled-pair t=6` inflated its MDE90 to 14.60%, and `rw-asymmetric` was not swept).

## Contributors (Phase 6 authorship)
All contributors are students of M S Ramaiah Institute of Technology, Department of Information Science and Engineering, Distributed Computing (subject code 23IS71). Mentor: Mrs. Sudha Kamshetty (sudha.k@msrit.edu).

| USN | Name | Email |
| :--- | :--- | :--- |
| 1MS24IS411 | Omprakash Panda | omprakash11273@gmail.com |
| 1MS24IS413 | Sindhu B L | sindhublava3105@gmail.com |
| 1MS24IS404 | Bhoomi Kumari A | 1ms24is404@msrit.edu |
| 1MS23IS146 | Veerendra Desai | veerendra.desai1107@gmail.com |
| 1MS23IS151 | Vittal G B | vittalgb2005@gmail.com |

## AI-Assisted Components

- Planning, Goldfish design review, and contract scaffolding (`docs/decisions.md`, `src/fs_stride.h`, `schemas/*.schema.json`, `data/folklore.toml`, documentation edits): AI-assisted; reviewed and approved by the human author.
- Phase 4 gate checker deliverables (`scripts/check_gates.py`, `tests/unit/test_gates.py`): AI-assisted; reviewed and approved by the human author.
- Report-contract fixes (`analysis/fs_stride_analysis/cli.py`, `analysis/fs_stride_analysis/report.py`) plus regression tests (`tests/unit/test_report.py`, `tests/unit/test_cli.py`): AI-assisted. They make the generated `report.md` satisfy `NFR-05` (Gate/Drift Alert on every row, `n/a` instead of `None`) and `NFR-08` (all seven Limitations), and stop exploratory stride `512` from being flagged contended (`docs/decisions.md` #8/#11). No class or knee changes result from these fixes.
- `scripts/validate_bundle.py`: AI-assisted `env.log` passthrough so a packaged bundle can regenerate its own report (`FR-16`), with `tests/unit/test_bundle.py` coverage. `env.log` is optional, not a required data-PR artifact.
- Phase 5 post-G1 sidecars and automation (`T14`–`T18`: `scripts/c2c_check.sh`, `scripts/msr_ablate.sh`, `scripts/resolve_pins.sh`, `scripts/license_check.sh`, `.github/workflows/{release,validate-data}.yml`, `.github/dependabot.yml`, `make submit-bundle`, and `tests/integration/{oracle,msr_dryrun,pins,license}.sh`): AI-assisted (Claude Sonnet 5.5); pending review and approval by the human author. The `--confirm` MSR write/restore path and the `perf c2c` oracle were not run on bare metal; the human author must run them and record the machine here.
- Commits containing AI-assisted code carry an `Assisted-by:` trailer alongside `Signed-off-by:` per `AGENTS.md` §3.4.
