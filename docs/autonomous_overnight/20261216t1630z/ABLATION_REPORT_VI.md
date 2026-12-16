# Ablation and finalist decision

The correctness and timing evidence supports retaining the C2/B certified prefix and star constructor as low-cost filters. B3-P remains a bounded witness attempt; a miss does not establish infeasibility. Selective B2 is gated by `max_fanout > max_pe_degree`, as requested. Every fallback is exact at the current II.

The six valid author kernels were measured five times in fixed-II and minimum-II modes. All 240 solver trials returned independently validated witnesses. On SHA2, minimum-II median process wall time was 1.62 s for frozen O6, 1.69 s for O6+B, 2.14 s for O6+B3-P, and 2.16 s for `night_unified`. Fixed-II medians on SHA2/II=8 were approximately 0.26 s for O6 and O6+B, and 0.69 s for O6+B3-P and `night_unified`.

Two finalists are retained for further evaluation: frozen O6 as the reference and O6+B as a low-overhead certified-bound ablation. NIGHT-WP07 remains available as the exact adaptive implementation, but it is not a runtime finalist on these author workloads because B3-P fallback overhead dominated. No claim is made about the 24-node structural cohort or Challenge V3 dev/val generalization from this campaign.
