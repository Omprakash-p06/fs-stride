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
| `G3` coverage (`ST-05`) | **Deferred — NOT MET** — three run bundles are stored, all from one distinct machine; two additional machine bundles are unavailable. The gate is not waived and no cross-machine claim is made. |

The stored pilot's `G0`–`G2` outcomes are not conforming validation: its recorded compiler was GCC 13.3, below the required GCC 14.4 minimum. Two later human-executed GCC 14.4 B=60 runs on the same host pass `G0`–`G2` and schema validation; they are archived as diagnostics, not evidence that `IT-03` or `ST-04` passes.

The original GCC 13.3 pilot `ST-04` comparison (random vs `--sequential`) used the same `performance` governor and configuration; its sequential run is `omprakash-Victus-by-HP-Gaming-Laptop-15-fb0xxx-20261129T114354Z` (`bash scripts/run_all.sh --sequential`). **PASS for that comparison only**: the median per-configuration sentinel standard deviation was `5.18%` with randomized order versus `6.65%` with sequential order. Median `|sentinel mean|` was similar (`0.57%` vs `0.58%`). The sequential run is a diagnostic only and is not committed as a data bundle; it lives under `results/`. The later GCC 14.4 comparison does not meet the `ST-04` criterion (reported below).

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

### Coupled-pair pilot classification and repeatability status

Strides 8–32 B show full sharing-degree contention (`+103%` to `+119%`), stride 64 B shows a small but consistent adjacent-stride effect, and stride 128 B is clean or faster than the 256 B reference:

- `t=4, stride 64`: `+1.68%`, 99% CI `[0.83, 2.53]`, `p_holm = 2.2e-07`.
- `t=6, stride 64`: `+1.45%`, 99% CI `[0.78, 2.13]`, `p_holm = 4.6e-08`.
- `t=6, stride 128`: `-3.67%`, 99% CI `[-4.34, -3.00]`, not contended.

In the single pilot bundle, both clear the pre-registered 1% effect floor (`docs/decisions.md` #9), so the observed classification is `128` B under the published rule. This is a run-level classification, not by itself evidence of a stable mode-wide knee. The floor was **not** relaxed or raised (`AGENTS.md` §5.4).

Three runs now bracket this result on the same machine and the same `src/` tree:

| Run | Governor | `coupled-pair t=4` | `coupled-pair t=6` | 64 B effect |
| :--- | :--- | :--- | :--- | :--- |
| `...20261129T095646Z` | powersave | `line64` (64 B) | `inconclusive` (MDE90 14.60%) | `+0.35%` / `+0.70%` |
| `...20261129T105809Z` | powersave | `pair128` (128 B) | `pair128` (128 B) | `+1.15%` / `+1.41%` |
| `...20261129T112301Z` (random) | performance | `pair128` (128 B) | `pair128` (128 B) | `+1.68%` / `+1.45%` |
| `...20261129T114354Z` (`--sequential`) | performance | `pair128` (128 B) | `irregular` (faster-wider at 512 B) | `+1.02%` / `+0.62%` |
| 3 × `make repro` (GCC 13.3, IT-03) | performance | `wider` (256 B) / `pair128` / `pair128` | `pair128` ×3 | not recorded |
| `...20261129T133449Z` (additional full sweep; GCC 13.3) | performance | `line64` (64 B) | `line64` (64 B) | not carried |
| `...gcc14.4-revalidation-20261129T141200Z` | performance | `line64` (64 B) | `line64` (64 B) | not carried |
| 3 × `repro.sh` (GCC 14.4, IT-03) | performance | `pair128` / `line64` / `line64` | `line64` ×3 | not recorded |
| `...gcc14.4-gates-20261129T142201Z` | performance | `line64` (64 B) | `line64` (64 B) | not carried |

The earlier `line64` label came from a run whose sentinel `sd` (0.039) could not resolve a ~1% effect. The original GCC 13.3 `make repro` failure was specifically `coupled-pair t=4`: `wider` (256 B), `pair128`, and `pair128`. The pilot and those three repeats classified `t=6` as `pair128`; the sequential-order diagnostic was `irregular` because stride 512 B came out `-1.28%` (99% CI `[-2.08, -0.48]`) faster than the 256 B reference, whereas in the randomized run it was `-0.93%` (99% CI `[-1.98, 0.12]`, not significant).

An earlier GCC 14.4 B=30 three-run `IT-03` check **failed** first at `atomic t=1` (`flat`, `inconclusive`, `inconclusive`). It also classified `atomic t=4` as `inconclusive`, `line64`, `line64`, and `coupled-pair t=4` as `pair128`, `line64`, `line64`; `coupled-pair t=6` was `line64` in all three. The separate B=30 full-mode run classified both coupled-pair thread counts as `line64`, unlike the stored pilot's six-thread `pair128`. These are run-level classifications, not evidence of stable mode-wide knees. The latest GCC 14.4 `IT-03` result and B=60 diagnostic comparison are recorded below. `IT-03` is not relaxed, and no effect floor or block count was changed. This repeatability problem is independent of machine coverage.

The machine-1 archive now contains three run bundles: the original GCC 13.3 pilot (`...20261129T150150Z`) and two GCC 14.4 B=60 diagnostics (`...20261129T174917Z` randomized and `...20261129T175549Z` sequential). All are the same `(arch, CPU)` machine, so G3/ST-05 remains **deferred and unmet** at 1/3; storing multiple runs does not add machine coverage. The B=60 runs are archived to preserve their observations, not to claim stable knees or a passing ST-04 result. Earlier AI-executed GCC 14.4 validations remain in `results/` and are not the two human-executed bundles listed below.

## Human-executed GCC 14.4 B=60 diagnostics (2026-11-29)

The human author ran both full-mode sweeps on machine-1 (AMD Ryzen 5 5600H, x86_64, kernel `7.0.0-44-generic`, `performance` governor, boost disabled, GCC 14.4.0, seed 42, 50 ms target, 60 analyzed blocks, all four modes, strides 8–512 B, threads 1/2/4/6, `cores` placement). Their `meta.json`, `env.log`, `raw.csv`, `summary.json`, and `report.md` are archived in the two bundle directories named above.

| Run | G0 ratio | G1 primary configs | G2 modes | Six-thread atomic | Six-thread coupled-pair |
| :--- | ---: | :--- | :--- | :--- | :--- |
| Random (`...20261129T174917Z`) | 11.433 | 2/2 conclusive | all 4 | `line64`, 64 B, MDE90 4.65% | `irregular`, no knee, MDE90 1.42% |
| Sequential (`...20261129T175549Z`) | 11.370 | 2/2 conclusive | all 4 | `line64`, 64 B, MDE90 3.76% | `irregular`, no knee, MDE90 0.52% |

Both bundles pass schema validation and G0–G2. The separate three-run `make repro` check still fails IT-03 because `coupled-pair t=4` classified as `pair128`, `line64`, `pair128`, violating the same-class-in-3/3 assertion. The `line64`/`pair128` distinction is determined by the contended status around the 64-B boundary; the rule requires both Holm-adjusted significance and an effect above 1%. Prior reported 64-B effects are near that floor, consistent with boundary sensitivity, but the runs do not establish its underlying cause. Recomputing ST-04 from the 14 configurations gives median sample SDs of paired log sentinel/reference ratios of 3.19% (random) and 1.13% (sequential); random spread is smaller in 3/14 configurations, so the criterion fails because random order did not show the smaller spread. One sweep per ordering cannot identify why the direction differs. ST-05 remains 1/3 because all three archived bundles share the same `(arch, CPU)` pair; two additional distinct machines are required. These findings do not change B=30 as the documented default, the registered tests, or any thresholds.

## AI-executed GCC 14.4 validation (2026-11-29)

An AI assistant built GCC 14.4 from the official signed source release and ran local validation. This is not a measurement personally executed by the human author and has not been promoted into `data/`.

- `results/gcc14.4-gates-20261129T142201Z`: full 14-configuration sweep (`atomic`, `coupled-pair`, `volatile`, `rw-asymmetric`), `B = 30`, 50 ms target, seed 42. Metadata records GCC 14.4.0, `performance` governor, and the GCC 14.4 `libgomp` runtime. Schema validation passed; `G0` passed at 11.028x, `G1` passed with 2/2 primary configurations conclusive, and `G2` passed with all four modes present.
- `results/gcc14.4-revalidation-20261129T141200Z`: default-mode 10-configuration sweep; schema validation passed.
- `results/gcc14.4-sequential-20261129T142837Z`: 14-configuration `--sequential` sweep; schema validation passed. Comparing it with the random-order full-mode run, the sample standard deviation of each configuration's 30 block-level paired log sentinel/reference ratios (blocks 1–30; warm-up block 0 excluded), multiplied by 100, had a median of 11.24% for random order vs 4.91% for sequential order. Median absolute sentinel mean was 1.54% vs 0.69%. Random order did not show the smaller sentinel spread required by `ST-04`.
- `make lint CC=/home/omprakash/.local/gcc-14.4.0/bin/gcc` and `make test-sim` passed. The full GCC 14.4 `repro.sh` run passed `IT-02` but failed `IT-03`; the output classifications are recorded above. Clang was unavailable, so `IT-04` was not reached.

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
