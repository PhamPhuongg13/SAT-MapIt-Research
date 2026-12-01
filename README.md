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

The initial Python implementation remains preserved in `src/cgra.py`. Stage 1 mathematical correctness and Stage 2 fixed-II mapping correctness are complete and approved. `src/cgra_verified.py` contains the verified fixed-domain formulation; `src/cgra_fixed_ii_verified.py` contains the corrected fixed-II mapper with a proven sufficient finite horizon. Optimization has not started.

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
├── docs/
│   ├── 01_mathematical_correctness/  Stage 1 reports and audit evidence
│   ├── 02_mapping_correctness/       Stage 2 reports and audit evidence
│   └── README.md                     Documentation index
├── tests/                            Executable correctness tests
├── benchmarks/                       Reserved benchmark inputs
└── results/                          Execution logs and machine-readable evidence
```

## Research documentation

- [Documentation index](docs/README.md)
- [Stage 1 — Mathematical Correctness Report](docs/01_mathematical_correctness/RESEARCH_REPORT.md)
- [Stage 2 — Fixed-II Mapping Correctness Report](docs/02_mapping_correctness/RESEARCH_REPORT.md)
- [Research roadmap](docs/research_roadmap.md)
- [Paper notes](docs/paper_notes.md)

Preliminary analyses, detailed audit reports, counterexamples and closure reports remain preserved under each stage's `audit/` directory.

## Current limitations

The Stage 2 correctness guarantee applies only to fixed-II, unit-latency, direct-connectivity, one-period-delay, register-oblivious SAT mapping. The original critical-path KMS is not globally complete; the corrected mapper is existence-complete in the stated model through a proven sufficient horizon. Finite register allocation, multi-hop routing, hardware executability, minimum-II optimality, scalability, and performance remain outside the approved scope.
