# Limitations

- Does not detect false sharing in arbitrary programs; measures effective padding distance on this machine/kernel. Use `perf c2c`, Sheriff, Predator, Cheetah, or Huron for program-level detection.
- `volatile` (plain-store) false sharing may be masked by store-buffer forwarding (H4 finding).
- Cloud-VM noise: shared runners often yield `inconclusive` (MDE90 gate). These stay `inconclusive` in the table.
- Apple M1–M4: `CTR_EL0` reports 64 B L1D lines but L2/SLC are 128 B; Regime A measures a 128 B knee.
- SMT-sibling placement is exploratory only.
- Hybrid CPUs default to P-cores only.
- Prefetcher behavior when BIOS disables it is not covered (H1 tested observationally by default).
- Heap adjacency in real programs differs from the contiguous kernel buffer (controlled experiment).
- **Machine coverage (G3/ST-05): deferred and not met.** Four bundles are now archived under `data/` across two distinct machines: Machine 1 (AMD Ryzen 5 5600H, x86_64; 3 bundles) and Machine 2 (11th Gen Intel Core i7-11800H @ 2.30GHz, x86_64; 1 bundle `x86_64-11th-gen-intel-r-core-tm-i7-11800h-2-30ghz-20261129T192054Z`). Coverage is **2/3 distinct machines**; one additional validated `(arch, CPU)` dataset is still required, the gate is not waived, and full cross-ISA claims remain deferred.
- **GCC 14.4 B=60 machine-1 diagnostics:** The randomized run `x86_64-amd-ryzen-5-5600h-with-radeon-graphics-20261129T174917Z` and sequential run `x86_64-amd-ryzen-5-5600h-with-radeon-graphics-20261129T175549Z` were both schema-valid and pass G0–G2. They are archived as run-level diagnostics, not evidence of stable knees. At six threads, both classify `atomic` as `line64` and `coupled-pair` as `irregular` (no knee).
- **Repeatability (IT-03): not met.** The latest three-run GCC 14.4 check classified `coupled-pair t=4` as `pair128`, `line64`, and `pair128`; the required same class in all three runs was not achieved. Earlier GCC 14.4 repeats also varied for `atomic t=1` and `coupled-pair t=4`. Do not generalize these run-level labels into stable knees; the registered criterion is unchanged.
- **Randomized-order criterion (ST-04): not met on the B=60 comparison.** Across 14 configurations, the median sample standard deviation of block-level paired log sentinel/reference ratios (blocks 1–60; block 0 excluded) was 3.19% for random order and 1.13% for sequential order. Random order had smaller spread in only 3/14 configurations. The earlier GCC 14.4 B=30 comparison also failed the criterion (11.24% random vs 4.91% sequential).
- **Toolchain provenance:** The original stored pilot `x86_64-amd-ryzen-5-5600h-with-radeon-graphics-20261129T150150Z` records GCC 13.3.0, below the required minimum. The two newly archived machine-1 diagnostics record GCC 14.4.0, `boost=0`, and the `performance` governor. Do not edit the older bundle's metadata to make it appear compliant. `c2c_check.sh` and `msr_ablate.sh --amd` remain unavailable for this Zen 3 host and skip cleanly.
