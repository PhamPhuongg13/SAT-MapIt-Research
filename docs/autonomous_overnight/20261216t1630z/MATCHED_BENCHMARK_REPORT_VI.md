# Matched local benchmark report

The campaign used the requested virtualenv and a local copy of the author benchmark inputs at `/private/tmp/stage6-sat-mapit-original/benchmarks`. It ran five randomized-order repetitions for each of six valid author kernels (BitCount, GSM, ReverseBits, SHA1, SHA2/sha11, StringSearch), across frozen O6, O6+B, O6+B3-P, and `night_unified`. Fixed-II checks used the known target II per kernel; minimum-II runs used the official runner with A1/R=4, max II=30, and 4 s outer timeout. The runner retained trial records and witness files under `/tmp/wp07_author_*`.

All 120 minimum-II trials and all 120 fixed-II trials produced feasible results; every result passed independent validation. SHA2 is the most demanding of the six. Its minimum-II medians were 1.62 s (O6), 1.69 s (O6+B), 2.14 s (O6+B3-P), and 2.16 s (`night_unified`). Its fixed-II=8 medians were 0.26 s, 0.26 s, 0.69 s, and 0.69 s respectively. The new exact dispatcher therefore adds measurable overhead on this sample and did not improve the known answer.

`isqrt321` was not included among the six valid kernels: its source has duplicate ordered edges, so the strict input reader's deduplicating benchmark loader would change the fixture. This matches the prior campaign note. No frozen V3 holdout was opened.

Scope limitation: this completed campaign covers the six author kernels and SHA2, with both timing modes separated. It does not include the requested near-star, connected near-star, high-fanout-24, scale-24, long-preservation-24, or Challenge V3 dev/val subset. Those cases remain needed before making a generalization claim. Results and trial paths are recorded in `results_wp07_09.json`.
