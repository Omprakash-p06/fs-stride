# Method

## Kernel modes

- `atomic`: `atomic_fetch_add_explicit(..., memory_order_relaxed)` per thread at byte offset `thread_id * stride`. Serializing RMW (`lock addq` / `ldadd`/`ldxr`); measures hardware coherency granularity (H2).
- `coupled-pair`: pairs of threads on distinct physical cores hammer the same counter at `pair_id * stride`, forcing L2 RFO misses; falsifies H1 (Intel L2 adjacent-line prefetcher).
- `volatile`: plain `volatile` load-add-store; control demonstrating store-buffer-forwarding masking (H4).
- `rw-asymmetric`: one volatile writer + several readers; realistic non-atomic contention.

## Timing protocol

Each cell runs `--target-ms` (default 50 ms) via a chunked loop: barrier → record start → execute K=65536 ops → barrier → check elapsed → repeat. Block 0 discarded as warm-up. Default B=30. `ns_per_op = elapsed_s * 1e9 * threads / total_ops`.

## Schedule

Seeded Fisher-Yates permutation of all cells plus one sentinel (`256_B`) per block. Seed recorded in `meta.json`.

## Statistics

Within-block paired log-ratio: `d[s,b] = ln(y[s,b] / y[256,b])`. One-sided paired t-test per stride, Holm-Bonferroni across the fixed primary family (m=5: 8,16,32,64,128 vs 256 on cores/spread at max threads; 512 exploratory) at family-wise α=0.01. Simultaneous 99% Bonferroni bands via `t.ppf(1 - 0.01/(2*m), B-1)`. Contended iff Holm p ≤ 0.01 and slowdown > 1%. Knee = smallest stride s* such that s* and all s > s* are uncontended.

## MDE90 gate

Configuration marked `inconclusive` if sentinel MDE at 90% power exceeds 10% (0.05 with `--strict-h1`).

## Topology pinning

`sched_setaffinity` driven by sysfs topology (`core_cpus_list`, fallback `thread_siblings_list`). Placements: `cores`, `smt-sibling` (exploratory), `spread`. E-cores excluded by default.

## Allocation

`posix_memalign(&ptr, 4096, round_up_4096(raw_size))` + `memset`. Warns when `threads * stride >= 4096`.

## Folklore join

Measured knees compared against 7 ecosystems (crossbeam, Folly, HotSpot, Go, Linux, C++17, CPython) per architecture.