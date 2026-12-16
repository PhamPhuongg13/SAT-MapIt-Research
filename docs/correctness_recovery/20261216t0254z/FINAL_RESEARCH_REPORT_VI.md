# Báo cáo nghiên cứu cuối — REC-WP23-27

## 20 điểm chính

1. **Mốc mã:** Thí nghiệm và tài liệu mới gắn với nhánh `rec/wp23-27`, commit `0c3c1ae0b7a2cadbc5d76f201948a4e859ac197f`.
2. **Giới hạn tác động:** Nội dung mới được đặt trong `docs/correctness_recovery/20261216t0254z/`; hai thư mục bị cấm không được sửa.
3. **Phạm vi phương pháp:** So sánh O0, O6, O6-Prog, O9, exact-temporal+O6, và adaptive trên cùng input trong từng case (42 lượt).
4. **Giới hạn mỗi lượt:** Hard wall timeout 12 giây, RA timeout 5 giây, temporal budget 4 assignment hoặc 2 giây, `max_ii=30`.
5. **Tập input:** Bảy graph: SHA11, `long_pres_16`, `high_fanout`, `scale_24` matched local, cộng ba case dev V3.
6. **Nguồn SHA11:** Các file `sha11_nodes` và `sha11_edges` trong `/private/tmp/stage6-sat-mapit-original/benchmarks/SHA2`; hash từng file được ghi trong `ABLATION_INPUTS.json`.
7. **Phân loại split:** Chỉ ba case V3 được gắn `dev`; `sha11` là local original và `scale_24` là local synthetic.
8. **Baseline O0:** O0 chạm giới hạn ở `long_preservation-24`, `high_fanout-24`, `scale_24`; bốn case còn lại hoàn tất.
9. **O6 trên SHA11:** O6 trả `PROVEN_FEASIBLE`, II=8 trong 0.258107 giây ở một lượt.
10. **Temporal trên SHA11:** Exact-temporal+O6 trả II=8 trong 0.025683 giây; adaptive trả II=8 trong 0.026345 giây. Một cặp thời gian chưa định lượng lợi ích nhân quả ổn định.
11. **O6 trên long_pres_16:** O6 trả II=6 trong 0.024705 giây; O6-Prog trả II=6 trong 0.018045 giây.
12. **Giới hạn temporal trên long_pres_16:** Exact-temporal+O6 trả II=6 trong 0.007807 giây; adaptive trả II=6 trong 0.007826 giây.
13. **High fanout:** Fixture local 12 nút cho II=3 với O0/O6/O6-Prog/O9/adaptive; temporal+O6 trả UNKNOWN. Dev high_fanout-24 chạm cap ở eager/fallback. Không kết quả nào chứng minh UNSAT.
14. **Sparse recurrence-24:** Sáu cấu hình đều trả II=24; thời gian O0/O6/O6-Prog/O9/exact/adaptive là 0.004708/0.005698/0.004817/0.005112/0.009041/0.009472 giây.
15. **Scale-24:** O6/O6-Prog/O9/adaptive trả II=9 trong 1.190681/1.434417/7.568855/1.232710 giây; temporal+O6 UNKNOWN và O0 timeout.
16. **Adaptive overhead:** Chênh lệch đơn lượt adaptive so với exact-temporal+O6 là 0.000662 giây trên SHA11, 0.000019 trên long_pres_16 và 0.000431 trên sparse-24. Các delta này chịu nhiễu và không phải ước lượng overhead tổng quát.
17. **16-node profile:** Exact temporal+O6 trả II=16; profile ghi 0.010863 giây wall time, peak `tracemalloc` 0.089981 MiB, C3 generation 0.002371 giây/192 clauses, RA 0.000141 giây.
18. **Bottleneck:** Trong case 16 nút, C3 generation là thành phần lớn nhất được instrument riêng; điều đó chỉ là gợi ý đo tiếp, không xác định bottleneck cho graph lớn.
19. **Chất lượng bằng chứng:** Một lượt mỗi cấu hình, không có warm-up, randomized order, repeat statistics, hay kiểm thử pytest mới. Kết quả đều bị giới hạn bởi local host và timeout.
20. **Kết luận vận hành:** Giữ O6 làm finalist tham chiếu; chưa có matched evidence để gọi adaptive là tối ưu. VM được ghi `TERMINATED` read-only lúc `2026-12-16T02:54:54Z` theo yêu cầu; không có cloud VM nào được khởi chạy.

## Kết luận khoa học

Ablation xác nhận các thuật toán có thể trả cùng II nhưng khác nhau đáng kể về khả năng kết luận trong ngân sách. Temporal search rất nhanh trên sparse recurrence-24 và SHA11, nhưng không phải lúc nào cũng kết luận trong giới hạn (long-preservation). O6 có kết quả rõ trên nhiều workload và tiếp tục làm reference cho các lượt đo sau. High fanout-24 vẫn là ca khó ở giới hạn đặt ra; high_fanout local 12 nút hoàn tất. Adaptive có thể fallback thành công, nhưng không có bằng chứng chọn lựa tối ưu; trên long preservation nó chậm hơn direct O6. Không đưa ra claim phổ quát về runtime, memory hay optimality.

## Chứng cứ tái lập

Dữ liệu cụ thể: `CONTROLLED_ABLATION_RESULTS.csv`, `CONTROLLED_ABLATION_RAW.jsonl`, `SPARSE16_PROFILE.json`, `ABLATION_INPUTS.json`. Hashes được lập trong `SHA256SUMS`. Các báo cáo lịch sử về oracle/hồi quy giữ nguyên provenance SHA bên trong file; xem `CORRECTNESS_RECOVERY_REPORT_VI.md` và `SCIENTIFIC_CLAIM_EVIDENCE_MATRIX.csv`.
