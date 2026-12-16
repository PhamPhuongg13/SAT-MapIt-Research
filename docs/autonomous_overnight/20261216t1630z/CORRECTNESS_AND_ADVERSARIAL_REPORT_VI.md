# Correctness and adversarial verification

The new suite covers directed dependencies with multiple recurrence distances, a temporal recurrence contradiction, disconnected components, non-contiguous operation IDs, isolated PEs, nonuniform PE degree, shared consumers, A0/A1 register budgets, and deadline exhaustion. Every returned B3-P witness is checked with `validate_mapping`; minimum-II cases are cross-checked against the independent bounded A0/A1 oracle. Unsupported or timed-out searches remain unresolved.

Verification run (requested project virtualenv):

```text
python -m pytest -q tests/minimum_ii/test_night_wp07_unified.py tests/minimum_ii/test_night_b3p_phase_lifted.py tests/minimum_ii/test_night_wp04_b2_a2_c2.py
16 passed
```

The explicit RA-coloring-failure case confirms that an A0 feasible graph can remain A1 infeasible at zero registers, and the unified solver does not return a witness. Four official-runner regression tests also passed. An end-to-end A1 smoke case with non-contiguous node IDs produced II=1 and passed independent Stage6/M-abstract allocation validation. The full repository suite and randomized fuzz matrix were not run.
