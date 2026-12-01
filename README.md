# SAT-MapIt Research

An independent research repository for reproducing and validating the SAT-MapIt approach to modulo-scheduling mapping on coarse-grained reconfigurable arrays (CGRAs).

## Paper

Tirelli et al., “SAT-based Exact Modulo Scheduling Mapping for Resource-Constrained CGRAs,” 2024. DOI: [10.1145/3663675](https://doi.org/10.1145/3663675).

## Research objectives

- Reproduce the paper’s SAT-based mapping formulation.
- Verify the encoding against the intended scheduling and resource constraints.
- Establish a trustworthy baseline before exploring scalability and performance.

This repository is an ongoing reproduction and correctness-verification effort. It does not claim a new validated method or superiority over commercial solvers.

## Current implementation status

The initial Python implementation remains preserved in `src/cgra.py`. Mathematical Correctness Audit Round 1 and Round 2 are complete, and the corrected fixed-domain formulation in `src/cgra_verified.py` is approved with explicit modeling limitations. Optimization has not started.

## Installation and usage

Use Python 3. Install the declared dependency:

```bash
python -m pip install -r requirements.txt
```

Run the script with:

```bash
python src/cgra.py
```

The current script contains its own example invocation. Its inputs and output are implementation-specific and may change as reproduction proceeds.

## Repository structure

```text
SAT-MapIt-Research/
├── src/cgra.py             Initial SAT-MapIt reproduction implementation
├── docs/                   Research notes, analysis, and roadmap
├── tests/                  Reserved for correctness tests
├── benchmarks/             Reserved for benchmark inputs and harnesses
└── results/                Reserved for experiment results
```

## Research documentation

- [Official Mathematical Correctness Research Report](docs/SAT_MapIt_Correctness_Research_Report.md)
- [Research roadmap](docs/research_roadmap.md)
- [Paper notes](docs/paper_notes.md)

The preliminary correctness analysis and detailed audit reports remain preserved for reproducibility.

## Current limitations

The correctness lock applies only to fixed-domain, unit-latency, one-period-delay, register-oblivious SAT mapping. Global KMS completeness, finite register allocation, multi-hop routing, hardware executability, minimum-II optimality, scalability, and performance remain outside the approved scope.
