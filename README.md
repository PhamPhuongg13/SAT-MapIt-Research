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

The initial Python implementation remains in `src/cgra.py`. The verified baseline combines the Stage 2 complete fixed-II mapper (`src/cgra_fixed_ii_verified.py`), the Stage 3 exact allocator for `M_abstract` (`src/register_allocator_verified.py`), and the Stage 4 minimum-II search (`src/cgra_min_ii_verified.py`). The Research Supervisor approved Stage 4 implementation at `004336d2bdc4ef18011577fa86837024e236ab54`. Independent re-review approved it and scored the Research Report 92/100. [Stage 4 closure](docs/04_minimum_ii_correctness/CLOSURE_REPORT.md).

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

Run the Stage 4 example from the repository root with:

```bash
python -m src.cgra_min_ii_verified
```

## Repository structure

```text
SAT-MapIt-Research/
├── src/cgra.py             Initial SAT-MapIt reproduction implementation
├── docs/
│   ├── 01_mathematical_correctness/  Stage 1 reports and audit evidence
│   ├── 02_mapping_correctness/       Stage 2 reports and audit evidence
│   ├── 03_register_allocation/       Stage 3 reports and audit evidence
│   ├── 04_minimum_ii_correctness/    Stage 4 reports and audit evidence
│   └── README.md                     Documentation index
├── tests/                            Executable correctness tests
├── benchmarks/                       Reserved benchmark inputs
└── results/                          Execution logs and machine-readable evidence
```

## Research documentation

- [Documentation index](docs/README.md)
- [Stage 1 — Mathematical Correctness Report](docs/01_mathematical_correctness/RESEARCH_REPORT.md)
- [Stage 2 — Fixed-II Mapping Correctness Report](docs/02_mapping_correctness/RESEARCH_REPORT.md)
- [Stage 3 — Register Allocation](docs/03_register_allocation/RESEARCH_REPORT.md)
- [Stage 4 — Minimum II Correctness](docs/04_minimum_ii_correctness/RESEARCH_REPORT.md)
- [Research roadmap](docs/research_roadmap.md)
- [Paper notes](docs/paper_notes.md)

Preliminary analyses, detailed audit reports, counterexamples and closure reports remain preserved under each stage's `audit/` directory.

## Current limitations

Stage 4 certifies a minimum II for steady-state, unit-latency, homogeneous unit-capacity PEs with directed static connectivity, a finite IR budget, and the `M_abstract` OR semantics. An unresolved II stops the search. A cap gives a bounded result. The guarantee is limited to the steady-state kernel in `M_abstract`. Full assembly, multi-hop routing, prologue/epilogue, RTL execution, global termination, and a hard timeout for the whole pipeline are outside that guarantee. [Verified specification](docs/04_minimum_ii_correctness/VERIFIED_MINIMUM_II.md).
