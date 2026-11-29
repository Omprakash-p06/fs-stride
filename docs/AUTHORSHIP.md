# Authorship & Experimental Verification Disclosure (`NFR-10`)

This file records which components of `fs-stride` were AI-assisted and which experiments, measurements, and statistical checks were personally executed and verified by the human author.

## Human-Verified Experiments & Pilot Runs

- *Pre-Phase-4 Verification:* Phases 1–3 (`T00`–`T12`) implemented and verified via `make test`, `make test-sim`, `make smoke`, `make repro`, and `ci.yml`.
- *Phase 4 Gate Verification (`T13` tooling):* `scripts/check_gates.py` and `tests/unit/test_gates.py` verify Gates `G0`–`G2` (`G0` stride-8/256 latency ratio `>= 1.5x` and `cpus` pinning, `G1` noise floor `>= 80%` primary conclusive, `G2` `volatile` / `rw-asymmetric` / `coupled-pair` present).
- *Phase 4 Pilot Bundle (`T13`):* Executed on bare metal on 2026-11-29 with the `performance` scaling governor selected by the human author; see "Empirical run recorded" below.

## Empirical run recorded (2026-11-29)

- Machine: AMD Ryzen 5 5600H with Radeon Graphics (x86-64, 6 physical cores / 12 threads, SMT on, single socket). `/sys/devices/cpu_core` is not exposed on this CPU; all cores are treated as P-cores.
- Kernel: `7.0.0-44-generic`. **Governor: `performance`** on all 12 logical CPUs (`sudo cpupower frequency-set -g performance`), frequency boost enabled, `CPU(s) scaling MHz: 89%`. AC connected, battery at 100%, `hypervisor: none`.
- Host: `omprakash-Victus-by-HP-Gaming-Laptop-15-fb0xxx`
- run_id: `omprakash-Victus-by-HP-Gaming-Laptop-15-fb0xxx-20261129T112301Z`
- Bundle: `data/x86_64-amd-ryzen-5-5600h-with-radeon-graphics-20261129T112301Z` (`meta.json`, `raw.csv`, `summary.json`, `report.md`, `env.log`)
- Command: `MODES=atomic,coupled-pair,volatile,rw-asymmetric make sweep`
- Configuration: `B = 30` (31 blocks, block 0 warm-up), strides `8..512` B, threads `1,2,4,6`, `cores`, seed `42`, 50 ms cells, randomized order (`sequential=0`).

### Gate results (`scripts/check_gates.py`, exit 0)

| Gate | Result |
| :--- | :--- |
| `G0` kernel sanity | **PASS** — stride-8/stride-256 median ratio `11.208` (need `>= 1.5`); `cpus` shows 2 distinct pinned CPUs |
| `G1` noise floor | **PASS** — `2/2` primary configs conclusive (100%, need `>= 80%`): `atomic t=6` `mde90 = 3.77%`, `coupled-pair t=6` `mde90 = 0.79%` |
| `G2` controls | **PASS** — `atomic`, `coupled-pair`, `volatile`, `rw-asymmetric` all recorded |
| `G3` coverage (`ST-05`) | **Incomplete** — 1 machine; `>= 3` required before publishable atlas claims |

`ST-04` (random vs `--sequential` order) was run under the same `performance` governor and configuration, in run `omprakash-Victus-by-HP-Gaming-Laptop-15-fb0xxx-20261129T114354Z` (`bash scripts/run_all.sh --sequential`). **PASS**: the median per-configuration sentinel standard deviation is `5.18%` with randomized order versus `6.65%` with sequential order, so randomization reduces the sentinel spread as `ST-04` predicts. Median `|sentinel mean|` was unchanged (`0.57%` vs `0.58%`). The sequential run is a diagnostic only and is not committed as a data bundle; it lives under `results/`.

### Measured classifications

| Mode | Threads | MDE90 (%) | Knee (B) | Class |
| :--- | :---: | ---: | ---: | :--- |
| atomic | 1 | 3.04 | n/a | flat |
| atomic | 2 | 3.16 | 64 | line64 |
| atomic | 4 | 2.49 | 64 | line64 |
| atomic | 6 (primary) | 3.77 | 64 | line64 |
| coupled-pair | 4 | 1.42 | 128 | pair128 |
| coupled-pair | 6 (primary) | 0.79 | 128 | pair128 |
| volatile | 1 | 6.36 | n/a | flat |
| volatile | 2 | 13.72 | n/a | inconclusive |
| volatile | 4 | 7.55 | 64 | line64 |
| volatile | 6 | 12.28 | n/a | inconclusive |
| rw-asymmetric | 1 | 3.44 | n/a | flat |
| rw-asymmetric | 2 | 4.81 | 64 | line64 |
| rw-asymmetric | 4 | 11.97 | n/a | inconclusive |
| rw-asymmetric | 6 | 11.31 | n/a | inconclusive |

`drift_alert` was raised on two exploratory configurations only: `rw-asymmetric t=1` (two-sided sentinel mean `+2.76%`, `p = 0.0013`) and `rw-asymmetric t=4` (lag-1 autocorrelation `r1 = -0.418`, threshold `0.365`). Neither is a primary configuration, so `G1` is unaffected; both are reported in `report.md`.

`volatile` and `rw-asymmetric` at `t = 4,6` exceed the 10% noise gate, so their effects stay descriptive-only.

### The `coupled-pair` knee is `pair128`, and it reproduces

Strides 8–32 B show full sharing-degree contention (`+103%` to `+119%`), stride 64 B shows a small but consistent adjacent-stride effect, and stride 128 B is clean or faster than the 256 B reference:

- `t=4, stride 64`: `+1.68%`, 99% CI `[0.83, 2.53]`, `p_holm = 2.2e-07`.
- `t=6, stride 64`: `+1.45%`, 99% CI `[0.78, 2.13]`, `p_holm = 4.6e-08`.
- `t=6, stride 128`: `-3.67%`, 99% CI `[-4.34, -3.00]`, not contended.

Both clear the pre-registered 1% effect floor (`docs/decisions.md` #9), so the knee is `128` B under the published rule. The floor was **not** relaxed or raised (`AGENTS.md` §5.4).

Three runs now bracket this result on the same machine and the same `src/` tree:

| Run | Governor | `coupled-pair t=4` | `coupled-pair t=6` | 64 B effect |
| :--- | :--- | :--- | :--- | :--- |
| `...20261129T095646Z` | powersave | `line64` (64 B) | `inconclusive` (MDE90 14.60%) | `+0.35%` / `+0.70%` |
| `...20261129T105809Z` | powersave | `pair128` (128 B) | `pair128` (128 B) | `+1.15%` / `+1.41%` |
| `...20261129T112301Z` (random) | performance | `pair128` (128 B) | `pair128` (128 B) | `+1.68%` / `+1.45%` |
| `...20261129T114354Z` (`--sequential`) | performance | `pair128` (128 B) | `irregular` (faster-wider at 512 B) | `+1.02%` / `+0.62%` |
| 3 × `make repro` (IT-03, `/tmp`) | performance | `wider` (256 B) / `pair128` / `pair128` | `pair128` ×3 | not recorded |

The earlier `line64` label came from a run whose sentinel `sd` (0.039) could not resolve a ~1% effect, not from a different machine state; with the governor pinned, the effect is larger and unmistakable. `atomic` measures a stable 64 B coherency knee in every run (3/3), while the `coupled-pair` primary class is **order-sensitive at the ~1% scale**: randomized order gives `pair128` twice, and sequential order gives `irregular` because stride 512 B came out `-1.28%` (99% CI `[-2.08, -0.48]`) faster than the 256 B reference, whereas in the randomized run it was `-0.93%` (99% CI `[-1.98, 0.12]`, not significant). The `512 < 256` guard therefore behaved correctly.

The repeatability test now exists and **fails**: `make repro` ran three full sweeps and `IT-03` reported `classes disagree across runs: ['wider(mde90=1.36%,knee=256)', 'pair128(mde90=1.89%,knee=128)', 'pair128(mde90=1.12%,knee=128)']` for `coupled-pair t=4`. The knee moves by one stride step but the class does not repeat 3/3, so `IT-03` is a **known failing test** and is not relaxed. `atomic` stayed `line64` (64 B) in 3/3 runs, and `volatile` stayed `flat`/`line64`/`inconclusive` consistently. The physical conclusion is that the `coupled-pair` knee sits near the 1% floor and **must not** be claimed as a microarchitectural result until this instability is understood and `ST-05` coverage exists.

Only the `...112301Z` bundle is kept under `data/`; the two powersave bundles it supersedes were removed so the atlas does not carry a gate-failing or superseded record for this machine. `make atlas` generates `docs/atlas.md` and `docs/figs/knee_by_machine.png` from that bundle (1 machine; `G3`/`ST-05` still requires two more).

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
