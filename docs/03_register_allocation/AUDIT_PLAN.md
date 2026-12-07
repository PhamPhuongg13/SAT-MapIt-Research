# Stage 3 — Register Allocation Correctness Audit Plan

## 1. Provenance & Repository Baseline

- **Repository:** `SAT-MapIt-Research`
- **Audit Branch:** `research/register-allocation-correctness-audit`
- **Base Commit (Stage 3 Original Reproduction):** `fa077f8587607218b04e26cc41c9184c56e49ce5`
- **Official SAT-MapIt Reference Commit:** `82c30993b087fb1b836f7e5d485bcc6db04b6fe7`
- **Paper:** Tirelli et al., *SAT-based Exact Modulo Scheduling Mapping for Resource-Constrained CGRAs*, ACM JETC 20(3), Article 8 (2024), DOI `10.1145/3663675` (`SAT-MapIt.pdf`).
- **Baseline Tests:** `148 passed, 1 skipped` (Stage 1 + Stage 2 tests with `SAT_MAPIT_OFFICIAL_DIR=/tmp/sat-mapit-official`).

### Audited Artifacts & SHA256 Checksums

| File | Role | SHA256 |
|---|---|---|
| `src/register_allocator_original.py` | Stage 3 original reproduction (preserved untouched) | `e8fde3463a51b4398d3d72dfc35246843d695aeca22f20d639c15a2b7c3524ed` |
| `src/register_allocator.py` | Researcher's learning implementation (preserved untouched) | `03cfa2717f63f308a416e9caf86c7419e7fec9e5d2ac5a227e5b1b558652ee3e` |
| `src/cgra_original.py` | Stage 1 baseline (uncommitted whitespace preserved) | `f85748f362d1aaf942c2d37ccb82b3bc0132e9d7433d9bd0062126932e6581f1` |
| `src/cgra_verified.py` | Stage 1 verified SAT formulation | `835e6e64310ef278fb4402123c1f54ebdec59fdd6dd1c224a64cc4102ee2af66` |
| `src/cgra_fixed_ii_verified.py` | Stage 2 verified fixed-II mapper | `0091f67c078030547bfd5c353d780c7176c585b625a76355301f31346d89dd9f` |
| `src/fixed_ii_reference.py` | Stage 2 independent mapping validator | `6069d0ecc2848dde50641ff09df1adc66873be88d4286a5809f789cc3295e33f` |

## 2. Audit Objectives & Scope

1. Verify whether the paper's Register Allocation (RA) model (Section 4.3, Section 6) is sound and complete under documented CGRA hardware semantics.
2. Audit the official SAT-MapIt RA (`mapper/RegisterAllocator.py`, `mapper/interference.py`, `mapper/instruction.py`, `mapper/mapper.py`) against the paper, `src/register_allocator_original.py`, and `src/register_allocator.py`.
3. Build independent reference models:
   - Dynamic token-provenance execution simulator (`RA-08`) supporting explicit architectural modes (Read-Before-Write vs Write-Before-Read; Single-Destination ISA vs Simultaneous OR+IR).
   - Brute-force and constraint/SAT-based independent RA oracles (`RA-09`).
   - Exact graph coloring oracles (exhaustive canonical brute-force + Z3/PySAT coloring oracle).
4. Execute bounded exhaustive verification, differential verification across all implementations, property-based testing, adversarial fuzzing, and targeted mutation testing (`RA-10` through `RA-13`).
5. Develop and independently verify `src/register_allocator_verified.py` against the formalized specification and independent witness validator.
6. Verify Stage 1 & Stage 2 regression compatibility and Stage 2→Stage 3 integration (`RA-14`), and characterize robustness/performance (`RA-15`).

## 3. Audit Phases & Deliverables

- `RA-00`: `audit/00_source_and_architecture_audit.md`
- `RA-01`: `audit/01_formal_ra_specification.md`
- `RA-02`: `audit/02_or_preservation_correctness.md`
- `RA-03`: `audit/03_live_range_correctness.md`
- `RA-04`: `audit/04_periodic_overlap_correctness.md`
- `RA-05`: `audit/05_interference_graph_correctness.md`
- `RA-06`: `audit/06_graph_coloring_correctness.md`
- `RA-07`: `audit/07_register_assignment_correctness.md`
- `RA-08`: `audit/08_dynamic_execution_verification.md`
- `RA-09`: `audit/09_independent_ra_reference.md`
- `RA-10`: `audit/10_end_to_end_differential_verification.md`
- `RA-11`: `audit/11_property_based_verification.md`
- `RA-12`: `audit/12_adversarial_and_fuzz_testing.md`
- `RA-13`: `audit/13_test_suite_quality.md`
- `RA-14`: `audit/14_regression_and_integration.md`
- `RA-15`: `audit/15_robustness_and_performance.md`
- Consolidated docs: `VERIFIED_REGISTER_ALLOCATION.md`, `FINAL_AUDIT_REPORT.md`, `CLOSURE_REPORT.md`
- Counterexamples: `counterexamples/RA-CE-*.json` and `tests/register_allocation/test_counterexamples.py`
- Raw machine-readable evidence: `evidence/*.json`
