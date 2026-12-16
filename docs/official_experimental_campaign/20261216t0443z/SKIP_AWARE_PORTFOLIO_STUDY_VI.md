# Đánh giá skip_aware, adaptive và O6

## Dev/ablation

Trong ablation, mỗi variant có bốn trial trên bốn input đã ghép SHA. `skip_aware`: 4/4 proven, II 8/6/3/9 theo `sha11`/`long_pres_16`/`high_fanout`/`scale_24`, thời gian 1.071/0.166/0.185/4.004s. `adaptive`: 4/4 proven, cùng II, 0.232/0.165/0.259/4.124s. O6: 4/4 proven, cùng II, 1.051/0.252/0.157/3.881s. Một lượt/cell không đủ để khẳng định thứ hạng ổn định: skip_aware/adaptive cải thiện runtime trên SHA11 so với O6 nhưng chậm hơn O6 trên scale_24; adaptive chậm hơn O6 trên high_fanout. Skip_aware cao hơn adaptive ở sha11, xấp xỉ trên long_pres_16, nhanh hơn ở high_fanout và scale_24.

## Holdout

15 trial = 5 input × 3 cấu hình. Skip_aware và O6 đều proven/validator 1/5; exact_temporal+O6 0/5. Cả ba cấu hình đều `SEARCH_LIMIT_REACHED` trên `sparse_recurrence-64`; O6 và skip_aware proven II=128 trên `sparse_recurrence-128` (0.708s, 0.789s). Dense dependency 64/96/128 trial-rows mostly hit wall limit; exact temporal returned UNKNOWN on dense-64 and dense-96, and wall timeout on dense-128. Skip_aware/O6 wall-timed out on dense-64/96; on dense-128 skip_aware had lease timeout and O6 wall timeout. The holdout is therefore inconclusive for broad superiority and exposes severe limitations on dense cases.

54 planned holdout trials were deferred (18 remaining holdout cases × 3 variants, consistent with 23 frozen cases less 5 attempted). No result is imputed for them. The holdout outcomes were not used to tune this report.

Nguồn: `MATCHED_BENCHMARK_RAW.jsonl`, `EXPERIMENT_INPUT_MANIFEST.json`, `MATCHED_BENCHMARK_RESULTS.csv`.
