# fs-stride Report: `omprakash-Victus-by-HP-Gaming-Laptop-15-fb0xxx-20261129T175549Z`

## Hardware & Environment

- **Host / Arch:** `omprakash-Victus-by-HP-Gaming-Laptop-15-fb0xxx` (`x86_64`, `AMD Ryzen 5 5600H with Radeon Graphics`)
- **Blocks (`B`):** 60 | **Gate:** MDE90 <= 10.0% | **Shared host:** False
- **Compiler / Atomic:** `gcc (GCC) 14.4.0` / `403100:	f0 48 83 07 01       	lock addq $0x1,(%rdi)`

```text
# fs-stride environment log (AGENTS.md 4.7)
run_id=omprakash-Victus-by-HP-Gaming-Laptop-15-fb0xxx-20261129T175549Z
host=omprakash-Victus-by-HP-Gaming-Laptop-15-fb0xxx
arch=x86_64
nproc=12
LEVEL1_DCACHE_LINESIZE=64
kernel=7.0.0-44-generic
target_ms=50
blocks=60
strides=8,16,32,64,128,256,512
threads=1,2,4,6
modes=atomic,coupled-pair,volatile,rw-asymmetric
placements=cores
seed=42
sequential=1
OMP_NUM_THREADS=unset
OMP_PROC_BIND=unset
OMP_PLACES=unset
CC=/home/omprakash/.local/gcc-14.4.0/bin/gcc
cc_version=gcc (GCC) 14.4.0
clang_version=unavailable
git_head=bed4a4011dd53f854f23d9a81076f1cc642f0e9a
loadavg_start=2.56
```

## Noise Gate & Primary Results

| Mode | Threads | Placement | MDE90 (%) | Gate | Drift Alert | Knee (B) | Class |
| :--- | :---: | :--- | :---: | :--- | :---: | :---: | :--- |
| atomic | 6 | cores | 3.76 | pass | False | 64 | line64 |
| coupled-pair | 6 | cores | 0.52 | pass | False | n/a | irregular |

## Exploratory Results

| Mode | Threads | Placement | MDE90 (%) | Gate | Drift Alert | Knee (B) | Class | Note |
| :--- | :---: | :--- | :---: | :--- | :---: | :---: | :--- | :--- |
| atomic | 1 | cores | 0.47 | pass | True | n/a | flat | - |
| atomic | 2 | cores | 0.44 | pass | True | 64 | line64 | - |
| atomic | 4 | cores | 0.73 | pass | False | 64 | line64 | - |
| coupled-pair | 4 | cores | 0.23 | pass | False | 64 | line64 | - |
| rw-asymmetric | 1 | cores | 0.17 | pass | False | n/a | flat | - |
| rw-asymmetric | 2 | cores | 0.75 | pass | False | 64 | line64 | - |
| rw-asymmetric | 4 | cores | 1.13 | pass | False | 64 | line64 | - |
| rw-asymmetric | 6 | cores | 10.79 | inconclusive | True | n/a | inconclusive | sentinel mde90=10.79% > 10.0% |
| volatile | 1 | cores | 0.40 | pass | False | n/a | flat | - |
| volatile | 2 | cores | 0.53 | pass | False | 64 | line64 | - |
| volatile | 4 | cores | 1.09 | pass | False | 64 | line64 | - |
| volatile | 6 | cores | 8.23 | pass | False | 64 | line64 | - |

## Folklore Comparison

| Ecosystem | Mode | Threads | Placement | Measured (B) | Folklore (B) | Agree |
| :--- | :--- | :---: | :--- | :---: | :---: | :--- |
| crossbeam_utils | atomic | 6 | cores | 64 | 128 | False |
| folly | atomic | 6 | cores | 64 | 128 | False |
| hotspot_jvm | atomic | 6 | cores | 64 | 128 | False |
| go_runtime | atomic | 6 | cores | 64 | 64 | True |
| linux_kernel | atomic | 6 | cores | 64 | 64 | True |
| cpp17_hardware_destructive_interference_size | atomic | 6 | cores | 64 | 64 | True |
| cpython_qsbr | atomic | 6 | cores | 64 | 128 | False |
| crossbeam_utils | coupled-pair | 6 | cores | n/a | 128 | n/a |
| folly | coupled-pair | 6 | cores | n/a | 128 | n/a |
| hotspot_jvm | coupled-pair | 6 | cores | n/a | 128 | n/a |
| go_runtime | coupled-pair | 6 | cores | n/a | 64 | n/a |
| linux_kernel | coupled-pair | 6 | cores | n/a | 64 | n/a |
| cpp17_hardware_destructive_interference_size | coupled-pair | 6 | cores | n/a | 64 | n/a |
| cpython_qsbr | coupled-pair | 6 | cores | n/a | 128 | n/a |

## Limitations

- Write-only counter kernel; real programs have richer access patterns.
- `atomic` vs `volatile`: store-buffer forwarding may mask contention on some architectures (H4).
- Architecture coverage: measured on omprakash-Victus-by-HP-Gaming-Laptop-15-fb0xxx only; multi-ISA atlas pending.
- VM / shared-host noise: MDE90 gate marks noisy configs `inconclusive`.
- BIOS prefetcher state unknown unless ablated via `scripts/msr_ablate.sh`.
- Real-program heap adjacency differs from the contiguous benchmark buffer.
- Actual `n = 60` blocks on 1 machine; ST-05 requires >=3 machines for publishable claims.
