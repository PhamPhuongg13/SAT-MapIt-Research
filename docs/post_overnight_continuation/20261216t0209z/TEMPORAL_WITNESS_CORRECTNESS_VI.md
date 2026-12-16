# Temporal witness correctness (CONT-WP01)

## Defect

The exact temporal solver decoded placements with the horizon returned by
`tight_offset_time_domains`, then passed the corresponding folded placements to
the register allocator. Its feasible result omitted that horizon. The isolated
confirmation worker consequently guessed `max(absolute_time) + 1`; this can
differ from the horizon used to create both the folded mapping and allocator
certificate. The independent A1 validator then sees evidence for different
lifetimes/interference than the reported witness.

## Change

Every feasible return from the exact temporal solver now carries the original
`horizon`, `folded_mapping`, and `register_allocation`. A0 records a `None`
allocation because it does not invoke the allocator. The empty-graph feasible
case has a canonical positive horizon and empty folded mapping. The existing
O6-Prog and O6 fallback solvers already return the same metadata; portfolio
fallback checks now assert its presence. The isolated confirmation worker and
`stage6_validator.py` were not changed.

## Reproduction and verification

`tests/minimum_ii/test_cont_wp01_temporal_witness.py` uses a small A1 case with
an actual live range. Its exact temporal result uses horizon 4 while the old
worker guess is 3. The test rebuilds the old guessed witness and confirms that
the independent validator rejects its allocator lifetime/interference evidence,
then submits the actual
exact-temporal witness and confirms `VALID_M_ABSTRACT_RA_WITNESS`. The witness
is produced by the exact temporal solver itself, with register allocation
proven feasible; it does not exercise portfolio fallback. A separate test
checks A0 metadata. Portfolio fallback tests check A0 and A1 result metadata.

The validator source remained unchanged. The requested four-file pytest
command passed: **22 passed**.
