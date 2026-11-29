# Limitations

- Does not detect false sharing in arbitrary programs; measures effective padding distance on this machine/kernel. Use `perf c2c`, Sheriff, Predator, Cheetah, or Huron for program-level detection.
- `volatile` (plain-store) false sharing may be masked by store-buffer forwarding (H4 finding).
- Cloud-VM noise: shared runners often yield `inconclusive` (MDE90 gate). These stay `inconclusive` in the table.
- Apple M1–M4: `CTR_EL0` reports 64 B L1D lines but L2/SLC are 128 B; Regime A measures a 128 B knee.
- SMT-sibling placement is exploratory only.
- Hybrid CPUs default to P-cores only.
- Prefetcher behavior when BIOS disables it is not covered (H1 tested observationally by default).
- Heap adjacency in real programs differs from the contiguous kernel buffer (controlled experiment).
- Requires ≥3 distinct machines for publishable atlas claims (ST-05).
- The `coupled-pair` knee is not yet repeatable on the pilot machine: three repeats gave `wider` (256 B), `pair128`, and `pair128`, so `IT-03` currently fails for that mode. `atomic` repeats 3/3 as `line64`.