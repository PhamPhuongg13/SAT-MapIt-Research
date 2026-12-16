# Ablation temporal prepass: gain và chi phí dispatch

Thiết kế ablation có 4 workload (`sha11`, `long_pres_16`, `high_fanout`, `scale_24`) và một trial/cell cho `exact_temporal_only`, `exact_temporal_o6`, `exact_temporal_o6_prog`, O6, O6-Prog, adaptive, skip_aware. Các workload trong mỗi case có cùng `input_sha256`; đây là so sánh matched. Không có đủ lặp để ước lượng nhiễu.

| Workload | exact-temporal+O6 | exact-temporal only | O6 | adaptive | skip_aware |
|---|---|---|---|---|---|
| sha11 | proven II=8, 0.224s | proven II=8, 0.226s | II=8, 1.051s | II=8, 0.232s | II=8, 1.071s |
| long_pres_16 | II=6, 0.160s | II=6, 0.160s | II=6, 0.252s | II=6, 0.165s | II=6, 0.166s |
| high_fanout | UNKNOWN, 0.169s | UNKNOWN, 0.169s | II=3, 0.157s | II=3, 0.259s | II=3, 0.185s |
| scale_24 | UNKNOWN, 0.216s | UNKNOWN, 0.218s | II=9, 3.881s | II=9, 4.124s | II=9, 4.004s |

`exact_temporal_only` versus `exact_temporal_o6` changes the post-prepass path; observed deltas were 0.002s (sha11), approximately 0.000s (long_pres_16), 0.000s (high_fanout), and 0.002s (scale_24). These single-run differences do not isolate a reliable dispatch cost. `exact_temporal_o6_prog` was proven for all four, with 0.229/0.165/0.242/4.648 seconds respectively. It is a combined algorithm variant, not a pure prepass-only measurement.

Temporal prepass cases that completed matched II and were faster than direct O6 on sha11 and long_pres_16. On the two harder cases it returned UNKNOWN quickly while direct O6 completed. Thus the evidence supports workload-dependent speed potential and incomplete coverage. It does not establish a causal average gain or guarantee; the separation of prepass, dispatch, and fallback overhead is only partial because no internal timing decomposition was recorded in these raw trials.

Nguồn trực tiếp: `MATCHED_BENCHMARK_RAW.jsonl`, pha `ablation`; `MATCHED_BENCHMARK_RESULTS.csv`.
