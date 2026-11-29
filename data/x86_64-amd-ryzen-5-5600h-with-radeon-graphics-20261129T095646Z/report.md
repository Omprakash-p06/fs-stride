# fs-stride Report: `omprakash-Victus-by-HP-Gaming-Laptop-15-fb0xxx-20261129T095646Z`

## Hardware & Environment

- **Host / Arch:** `omprakash-Victus-by-HP-Gaming-Laptop-15-fb0xxx` (`x86_64`, `AMD Ryzen 5 5600H with Radeon Graphics`)
- **Blocks (`B`):** 30 | **Gate:** MDE90 <= 10.0% | **Shared host:** False
- **Compiler / Atomic:** `gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0` / `4670:	f0 48 83 07 01       	lock addq $0x1,(%rdi)`

```text
# fs-stride environment log (AGENTS.md 4.7)
run_id=omprakash-Victus-by-HP-Gaming-Laptop-15-fb0xxx-20261129T095646Z
host=omprakash-Victus-by-HP-Gaming-Laptop-15-fb0xxx
arch=x86_64
nproc=12
LEVEL1_DCACHE_LINESIZE=64
kernel=7.0.0-44-generic
target_ms=50
blocks=30
strides=8,16,32,64,128,256,512
threads=1,2,4,6
modes=atomic,volatile,coupled-pair
placements=cores
seed=42
sequential=0
OMP_NUM_THREADS=unset
OMP_PROC_BIND=unset
OMP_PLACES=unset
CC=gcc
cc_version=gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0
clang_version=unavailable
git_head=42d9850ff55676bd791bd4117d39c9ff6b9ff825
loadavg_start=0.56
```

## Noise Gate & Primary Results

| Mode | Threads | Placement | MDE90 (%) | Gate | Drift Alert | Knee (B) | Class |
| :--- | :---: | :--- | :---: | :--- | :---: | :---: | :--- |
| atomic | 6 | cores | 3.98 | pass | False | 64 | line64 |
| coupled-pair | 6 | cores | 14.60 | inconclusive | False | n/a | inconclusive |

## Exploratory Results

| Mode | Threads | Placement | MDE90 (%) | Knee (B) | Class | Note |
| :--- | :---: | :--- | :---: | :---: | :--- | :--- |
| atomic | 1 | cores | 5.62 | n/a | flat | - |
| atomic | 2 | cores | 2.68 | 64 | line64 | - |
| atomic | 4 | cores | 6.27 | 64 | line64 | - |
| coupled-pair | 4 | cores | 2.67 | 64 | line64 | - |
| volatile | 1 | cores | 5.63 | n/a | flat | - |
| volatile | 2 | cores | 9.89 | 64 | line64 | - |
| volatile | 4 | cores | 15.74 | n/a | inconclusive | sentinel mde90=15.74% > 10.0% |
| volatile | 6 | cores | 15.81 | n/a | inconclusive | sentinel mde90=15.81% > 10.0% |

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
| crossbeam_utils | coupled-pair | 6 | cores | n/a | 128 | None |
| folly | coupled-pair | 6 | cores | n/a | 128 | None |
| hotspot_jvm | coupled-pair | 6 | cores | n/a | 128 | None |
| go_runtime | coupled-pair | 6 | cores | n/a | 64 | None |
| linux_kernel | coupled-pair | 6 | cores | n/a | 64 | None |
| cpp17_hardware_destructive_interference_size | coupled-pair | 6 | cores | n/a | 64 | None |
| cpython_qsbr | coupled-pair | 6 | cores | n/a | 128 | None |

## Limitations

- Measured on 1 machine (`omprakash-Victus-by-HP-Gaming-Laptop-15-fb0xxx`) across `B = 30` randomized blocks (block 0 discarded as warm-up).
- No PMU counters or causal MSR prefetcher ablation attached unless run via Phase 2 sidecars.
