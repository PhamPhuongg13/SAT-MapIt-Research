# C01 auxiliary IDs and O0 baseline

The investigation started at `38722f39` on `ovn/c01-auxid`. In §5.2, symmetry and AC retain the original placement IDs. The diagnostic then started its sequential C1 counter at `len(vi) + 1`, reusing primary IDs as SAT auxiliaries. At `med12_ii4`, Tight + Symmetry reused 105 IDs and Tight + S1 reused 89 in C1 alone. Starting at `max(vi, default=0) + 1` restored SAT for both. At `large20_ii6` the same two rows reused 75 and 680 IDs respectively. Both stayed UNSAT after the fix.

## Audit and verification

- Searched all of `src/` and `docs/` for count-derived auxiliary seeds, aliases of placement counts, dense ranges and literal-index assumptions. Sparse paths use dictionary lookups or model membership. The adapter and stream builder use count-and-insert only when constructing fresh dense primary tables. The production offset builder also reserved above the full dense table before filtering, and now expresses that bound with `max`.
- The affected diagnostics were §5.2, §5.5 and the old SHA11-scale phase runner. The focused script now also uses max-based seeds and auxiliary counts in its dense-only rows. The shared-cohort controls, C3 pilot and D12 support probe seed from fresh dense inputs. The D12 independent oracle deliberately assigns spaced IDs and uses their maximum.
- Merged the [V2 confirm checkpoint](../../../stage6/20261214t180608z/raw/v2-confirm/checkpoint.json) and [continuation checkpoint](../../../stage6/20261214t180608z/raw/v2-cont/checkpoint.json) by trial ID. Verified each final trial manifest hash and its pinned adapter and mapper source hashes. The archived revisions (`4a866422`, `7cbf0408` and `e35462f9`) use fresh dense IDs or max-based auxiliary starts on all seven production variants. **0 of 270** final trials were exposed to this collision. The archive contains 231 validated mappings and 39 OOM outcomes.
- Reran all 12 §5.2 rows. All 11 decided rows agreed with a dense primary-ID renumbering, including all four collision-bearing rows. The ablation also passed C03's half-open interval pairs to an API that expects individual times. Expanding those ranges restored SAT for the medium C03 row. The large C03 row reached the existing 500,000-clause cap and has no decision in the capped rerun.
- The sparse-ID regression checks that the hybrid sequential counter allocates exactly the expected auxiliary IDs and agrees with pairwise encoding under SAT and UNSAT assumptions.

## O0 profile

Single instrumented macOS run per case through the production input loader and `solve_v3_adaptive_min_ii` with `policy_override="always_eager"`, Glucose3 and A1 R=4. The native sha11 role files match the pinned original revision. The synthetic definitions come from the [R8 comparison runner](../../../stage6/20261214t180608z/scripts/run_v3_r8_cgra_compare.py).

| Case | Feasible II | Wall (s) | C3 timing/topology (s) | Preservation (s) | CNF load (s) | SAT solve (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| sha11 | 8 | 1.571 | 0.102 | 0.332 | 0.388 | 0.011 |
| long_pres_16 | 6 | 0.150 | 0.011 | 0.030 | 0.034 | 0.004 |
| scale_24 | 9 | 20.293 | 0.660 | 2.090 | 2.312 | 11.530 |

The [JSON evidence](../tables/c01_auxid_and_profile.json) contains all timings, input hashes, traces, collision counts and archived trial coverage. Timers measured generator work separately from solver loading and split C3 using its nested generators. The residual includes timing overhead, decoding, solver teardown and control flow. Certified bounds include their own internal preprocessing. These are instrumented local timings.
