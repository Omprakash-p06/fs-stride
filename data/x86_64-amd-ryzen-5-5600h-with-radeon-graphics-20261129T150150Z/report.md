# fs-stride Report: `omprakash-Victus-by-HP-Gaming-Laptop-15-fb0xxx-20261129T150150Z`

## Hardware & Environment

- **Host / Arch:** `omprakash-Victus-by-HP-Gaming-Laptop-15-fb0xxx` (`x86_64`, `AMD Ryzen 5 5600H with Radeon Graphics`)
- **Blocks (`B`):** 30 | **Gate:** MDE90 <= 10.0% | **Shared host:** False
- **Compiler / Atomic:** `gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0` / `403100:	f0 48 83 07 01       	lock addq $0x1,(%rdi)`

```text
# fs-stride environment log (AGENTS.md 4.7)
run_id=omprakash-Victus-by-HP-Gaming-Laptop-15-fb0xxx-20261129T150150Z
host=omprakash-Victus-by-HP-Gaming-Laptop-15-fb0xxx
arch=x86_64
nproc=12
LEVEL1_DCACHE_LINESIZE=64
kernel=7.0.0-44-generic
target_ms=50
blocks=30
strides=8,16,32,64,128,256,512
threads=1,2,4,6
modes=atomic,coupled-pair,volatile,rw-asymmetric
placements=cores
seed=42
sequential=0
OMP_NUM_THREADS=unset
OMP_PROC_BIND=unset
OMP_PLACES=unset
CC=gcc
cc_version=gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0
clang_version=unavailable
git_head=9ba661053527e396578ce2bed38c227e8774df4e
loadavg_start=3.49
```

## Noise Gate & Primary Results

| Mode | Threads | Placement | MDE90 (%) | Gate | Drift Alert | Knee (B) | Class |
| :--- | :---: | :--- | :---: | :--- | :---: | :---: | :--- |
| atomic | 6 | cores | 9.16 | pass | False | 64 | line64 |
| coupled-pair | 6 | cores | 0.83 | pass | False | 128 | pair128 |

## Exploratory Results

| Mode | Threads | Placement | MDE90 (%) | Gate | Drift Alert | Knee (B) | Class | Note |
| :--- | :---: | :--- | :---: | :--- | :---: | :---: | :--- | :--- |
| atomic | 1 | cores | 2.36 | pass | False | n/a | flat | - |
| atomic | 2 | cores | 6.46 | pass | False | 64 | line64 | - |
| atomic | 4 | cores | 2.89 | pass | False | 64 | line64 | - |
| coupled-pair | 4 | cores | 1.48 | pass | False | 256 | wider | - |
| rw-asymmetric | 1 | cores | 3.49 | pass | False | n/a | flat | - |
| rw-asymmetric | 2 | cores | 11.69 | inconclusive | False | n/a | inconclusive | sentinel mde90=11.69% > 10.0% |
| rw-asymmetric | 4 | cores | 9.78 | pass | False | 64 | line64 | - |
| rw-asymmetric | 6 | cores | 11.10 | inconclusive | False | n/a | inconclusive | sentinel mde90=11.10% > 10.0% |
| volatile | 1 | cores | 5.27 | pass | False | n/a | flat | - |
| volatile | 2 | cores | 5.73 | pass | False | 64 | line64 | - |
| volatile | 4 | cores | 10.19 | inconclusive | False | n/a | inconclusive | sentinel mde90=10.19% > 10.0% |
| volatile | 6 | cores | 14.32 | inconclusive | False | n/a | inconclusive | sentinel mde90=14.32% > 10.0% |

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
| crossbeam_utils | coupled-pair | 6 | cores | 128 | 128 | True |
| folly | coupled-pair | 6 | cores | 128 | 128 | True |
| hotspot_jvm | coupled-pair | 6 | cores | 128 | 128 | True |
| go_runtime | coupled-pair | 6 | cores | 128 | 64 | False |
| linux_kernel | coupled-pair | 6 | cores | 128 | 64 | False |
| cpp17_hardware_destructive_interference_size | coupled-pair | 6 | cores | 128 | 64 | False |
| cpython_qsbr | coupled-pair | 6 | cores | 128 | 128 | True |

## Limitations

- Write-only counter kernel; real programs have richer access patterns.
- `atomic` vs `volatile`: store-buffer forwarding may mask contention on some architectures (H4).
- Architecture coverage: measured on omprakash-Victus-by-HP-Gaming-Laptop-15-fb0xxx only; multi-ISA atlas pending.
- VM / shared-host noise: MDE90 gate marks noisy configs `inconclusive`.
- BIOS prefetcher state unknown unless ablated via `scripts/msr_ablate.sh`.
- Real-program heap adjacency differs from the contiguous benchmark buffer.
- Actual `n = 30` blocks on 1 machine; ST-05 requires >=3 machines for publishable claims.
