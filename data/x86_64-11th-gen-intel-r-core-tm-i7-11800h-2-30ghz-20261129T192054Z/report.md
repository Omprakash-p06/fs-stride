# fs-stride Report: `rowan-ASUS-TUF-Gaming-F15-FX506HE-FX506HE-20261129T192054Z`

## Hardware & Environment

- **Host / Arch:** `rowan-ASUS-TUF-Gaming-F15-FX506HE-FX506HE` (`x86_64`, `11th Gen Intel(R) Core(TM) i7-11800H @ 2.30GHz`)
- **Blocks (`B`):** 30 | **Gate:** MDE90 <= 10.0% | **Shared host:** False
- **Compiler / Atomic:** `gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0` / `4670:	f0 48 83 07 01       	lock addq $0x1,(%rdi)`

```text
# fs-stride environment log (AGENTS.md 4.7)
run_id=rowan-ASUS-TUF-Gaming-F15-FX506HE-FX506HE-20261129T192054Z
host=rowan-ASUS-TUF-Gaming-F15-FX506HE-FX506HE
arch=x86_64
nproc=16
LEVEL1_DCACHE_LINESIZE=64
kernel=7.0.0-44-generic
target_ms=50
blocks=30
strides=8,16,32,64,128,256,512
threads=1,2,4,8
modes=atomic,coupled-pair,volatile,rw-asymmetric
placements=cores
seed=42
sequential=0
OMP_NUM_THREADS=unset
OMP_PROC_BIND=unset
OMP_PLACES=unset
CC=/usr/bin/gcc
cc_version=gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0
clang_version=unavailable
git_head=ae7704bc1ce5febb366b964229cf90cbe58b940f
loadavg_start=0.66
```

## Noise Gate & Primary Results

| Mode | Threads | Placement | MDE90 (%) | Gate | Drift Alert | Knee (B) | Class |
| :--- | :---: | :--- | :---: | :--- | :---: | :---: | :--- |
| atomic | 8 | cores | 2.68 | pass | True | 64 | line64 |
| coupled-pair | 8 | cores | 4.57 | pass | False | 256 | wider |

## Exploratory Results

| Mode | Threads | Placement | MDE90 (%) | Gate | Drift Alert | Knee (B) | Class | Note |
| :--- | :---: | :--- | :---: | :--- | :---: | :---: | :--- | :--- |
| atomic | 1 | cores | 0.61 | pass | False | n/a | flat | - |
| atomic | 2 | cores | 0.69 | pass | False | 64 | line64 | - |
| atomic | 4 | cores | 1.16 | pass | False | 64 | line64 | - |
| coupled-pair | 4 | cores | 6.09 | pass | False | 128 | pair128 | - |
| rw-asymmetric | 1 | cores | 12.13 | inconclusive | False | n/a | inconclusive | sentinel mde90=12.13% > 10.0% |
| rw-asymmetric | 2 | cores | 7.47 | pass | False | 64 | line64 | - |
| rw-asymmetric | 4 | cores | 3.13 | pass | False | 32 | line64 | - |
| rw-asymmetric | 8 | cores | 2.41 | pass | False | 32 | line64 | - |
| volatile | 1 | cores | 3.71 | pass | False | n/a | flat | - |
| volatile | 2 | cores | 8.59 | pass | False | 64 | line64 | - |
| volatile | 4 | cores | 2.85 | pass | False | 64 | line64 | - |
| volatile | 8 | cores | 2.71 | pass | False | 64 | line64 | - |

## Folklore Comparison

| Ecosystem | Mode | Threads | Placement | Measured (B) | Folklore (B) | Agree |
| :--- | :--- | :---: | :--- | :---: | :---: | :--- |
| crossbeam_utils | atomic | 8 | cores | 64 | 128 | False |
| folly | atomic | 8 | cores | 64 | 128 | False |
| hotspot_jvm | atomic | 8 | cores | 64 | 128 | False |
| go_runtime | atomic | 8 | cores | 64 | 64 | True |
| linux_kernel | atomic | 8 | cores | 64 | 64 | True |
| cpp17_hardware_destructive_interference_size | atomic | 8 | cores | 64 | 64 | True |
| cpython_qsbr | atomic | 8 | cores | 64 | 128 | False |
| crossbeam_utils | coupled-pair | 8 | cores | 256 | 128 | False |
| folly | coupled-pair | 8 | cores | 256 | 128 | False |
| hotspot_jvm | coupled-pair | 8 | cores | 256 | 128 | False |
| go_runtime | coupled-pair | 8 | cores | 256 | 64 | False |
| linux_kernel | coupled-pair | 8 | cores | 256 | 64 | False |
| cpp17_hardware_destructive_interference_size | coupled-pair | 8 | cores | 256 | 64 | False |
| cpython_qsbr | coupled-pair | 8 | cores | 256 | 128 | False |

## Limitations

- Write-only counter kernel; real programs have richer access patterns.
- `atomic` vs `volatile`: store-buffer forwarding may mask contention on some architectures (H4).
- Architecture coverage: measured on rowan-ASUS-TUF-Gaming-F15-FX506HE-FX506HE only; multi-ISA atlas pending.
- VM / shared-host noise: MDE90 gate marks noisy configs `inconclusive`.
- BIOS prefetcher state unknown unless ablated via `scripts/msr_ablate.sh`.
- Real-program heap adjacency differs from the contiguous benchmark buffer.
- Actual `n = 30` blocks on 1 machine; ST-05 requires >=3 machines for publishable claims.
