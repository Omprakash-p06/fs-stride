# Changelog

All notable changes to `fs-stride` are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-11-30

### Added
- C11/OpenMP microbenchmark (`fs_stride`) with four regimes: `atomic`, `coupled-pair`, `volatile`, and `rw-asymmetric`.
- `sysfs`-driven `sched_setaffinity` pinning (`cores`, `smt-sibling`, `spread`) and page-rounded `posix_memalign` counter allocation.
- Seeded Fisher-Yates block schedule with `256_B` sentinel rows and 50 ms time-capped chunked execution (`K = 65,536`).
- Paired-block statistical analysis pipeline (`fs_stride_analysis`) with Holm–Bonferroni FWER control ($\alpha = 0.01$), 99% Bonferroni CIs, $\text{MDE}_{90}$ noise gate, and `faster-wider` guard.
- Machine 1 (AMD Ryzen 5 5600H, 3 bundles) and Machine 2 (11th Gen Intel Core i7-11800H, 1 bundle) datasets under `data/`.
- Automated atlas generation (`scripts/gen_atlas.py`) and IEEE conference paper (`paper/main.tex`, `paper/refs.bib`).

### Known Limitations & Honest Test Status
- **ST-05 (Machine coverage)**: 2/3 distinct `(arch, CPU)` machines collected; 1 additional machine required before `v1.0.0`.
- **IT-03 (Repeatability)** and **ST-04 (Randomized-order variance)**: Not met on Machine 1 (`docs/limitations.md`); `make repro` (`IT-02`) requires turbo-off / `performance` governor on Machine 2 to avoid `inconclusive` vs. `flat` class drift.
