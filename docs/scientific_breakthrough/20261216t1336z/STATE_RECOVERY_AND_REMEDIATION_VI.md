# BT-WP01 — Khôi phục trạng thái và hiệu chỉnh tính đúng đắn

Nhánh `bt/wp01` bắt đầu từ `8c0a7d9d5413c94923a905285be4183356a4a37e`. Trên hai fixture 24 nút, witness A1 với bốn thanh ghi đã qua kiểm tra độc lập và O6 loại trừ toàn bộ II thấp hơn. Minimum II theo mô hình đã kiểm định là **8** cho `long_preservation-24` và **9** cho `scale_24`.

## Trạng thái Stage 1–6

| Giai đoạn | Kết quả đã ghi nhận và phạm vi |
| --- | --- |
| 1 | Kiểm toán 18 phương trình, miền ASAP/ALAP/MS/KMS, ràng buộc thời gian, kết nối và bảo toàn dữ liệu. Hồ sơ closure có đính chính Eq. (18). [Stage 1](../../01_mathematical_correctness/CLOSURE_REPORT.md) |
| 2 | Mapper fixed-II kiểm định tính đầy đủ của miền ứng viên, mã hóa SAT, giải mã và kiểm tra mapping độc lập. Closure đạt 149/149. [Stage 2](../../02_mapping_correctness/CLOSURE_REPORT.md) |
| 3 | Bộ cấp phát thanh ghi chính xác cho kernel steady-state theo `M_abstract`, gồm ngữ nghĩa OR đọc trước ghi. [Stage 3](../../03_register_allocation/CLOSURE_REPORT.md) |
| 4 | Tìm minimum II bằng loại trừ II thấp hơn rồi kiểm tra witness. II chưa giải quyết dừng quá trình chứng nhận. Checkpoint `004336d2bdc4ef18011577fa86837024e236ab54` được duyệt, re-review 92/100. Phạm vi gồm PE đồng nhất, độ trễ đơn vị, kết nối trực tiếp và ngân sách thanh ghi hữu hạn. Assembly đầy đủ, định tuyến nhiều hop và RTL nằm ngoài hợp đồng. [Stage 4](../../04_minimum_ii_correctness/VERIFIED_MINIMUM_II.md) |
| 5 | 5A kiểm toán nguồn benchmark và ghi nhận chưa xác minh danh tính đầu vào DATE 2023. 5B xây dựng runner và validator. 5C đánh giá độc lập các nhóm pre-RA và full-RA đủ điều kiện, với kết quả hòa, thắng hoặc OOM theo workload. [5A](../../05_paper_reproduction/STAGE5A_CLOSURE_REPORT.md), [5B](../../overnight/RUNNER_INDEPENDENT_REVIEW.md), [5C](../../overnight/results/RESULT_ANALYSIS.md) |
| 6 | V2 hoàn tất 270 lượt, gồm 231 mapping đều qua validator và 39 OOM. V3 hoàn tất 51 lượt thuộc suite lưu trữ. Mẫu chuẩn V3 Adaptive có 18/18 witness hợp lệ. V3 dùng miền chặt, Hall filtering và lựa chọn eager factorized hoặc lazy CEGAR theo ước lượng kích thước. Kết quả G05/R9 về tốc độ vẫn bất phân định. Giai đoạn ghi `PARTIAL_COMPLETION` vì còn giới hạn đánh giá và xếp hạng. [V2](../../stage6/20261214t180608z/V2_RESULTS_VI.md), [V3](../../stage6/20261214t180608z/V3_RESULTS_VI.md), [Handoff](../../stage6/20261214t180608z/START_HERE_VI.md) |

## O0–O35

Các nhãn dưới đây theo registry lịch sử. Oracle continuation từng chạy O0, O6 và O9 trong bộ 140 instance và ghi 0 mismatch trong phạm vi bounded. BT-WP01 bổ sung kiểm tra O6 trên hai fixture và kiểm tra đường dispatch của A1 runner. [Research registry](../../correctness_recovery/20261216t0254z/RESEARCH_REGISTRY.csv)

| ID | Trạng thái hoặc kết luận lịch sử |
| --- | --- |
| O0 | V3 eager đóng băng, kèm V2 All làm mốc tham chiếu. |
| O1–O3, O16 | Kết quả âm. |
| O4–O5 | Bị phương án khác trội hơn. |
| O6, O17 | Cải thiện đã kiểm chứng trong phép đo lịch sử. O6 là đối chứng chính của probe này. |
| O7, O10–O11, O24 | Triển vọng trong phạm vi đã khảo sát. |
| O8–O9, O27 | Chế độ tùy chọn. |
| O12–O13 | Hoãn do ngân sách, có đường dẫn triển khai trong registry. |
| O14–O15 | Tốt hơn O0, bị O6 trội hơn. |
| O18, O20–O23, O25–O26, O30–O35 | Hoãn do ngân sách, chưa tái kiểm định. |
| O19 | Hoãn do ngân sách, registry ghi thiếu đường dẫn triển khai của hạng mục gốc. Đường exact temporal hiện chạy trong marathon runner có bằng chứng riêng, với phạm vi theo cấu hình và fixture. |
| O28–O29 | Oracle và challenge set đã kiểm chứng trong phạm vi lịch sử tương ứng. |

## Hiệu chỉnh và hồi quy

- Loader của REC-WP12–15 đăng ký `sys.modules[spec.name]` trước `exec_module`. Đây là điều kiện để Python 3.10 phân giải annotation kiểu chuỗi khi tạo dataclass. Test fuzz ghi JSON vào `tmp_path` để bảo toàn bản lưu trữ.
- `exact_temporal_only` dùng SAT master thời gian, gán PE cố định theo thứ tự node và danh sách PE tăng dần, kiểm tra mapping và chạy allocator khi dùng A1. Hết ngân sách hoặc cạn vector sau khi loại các placement cố định trả `UNKNOWN` tại II hiện tại. `exact_temporal_o6` giữ phép tìm kiếm không gian O6 đầy đủ cho mỗi vector. Fixture đường nối một chiều kiểm tra sự khác biệt, còn CLI kiểm tra witness A1 xuất từ temporal-only.
- Ba tệp pytest được yêu cầu đạt **8 passed** trên macOS với Python **3.15.2** tại đường dẫn venv đã chỉ định. Kết quả này kiểm tra đăng ký module và đường chạy hiện tại. Python 3.10 và hồi quy Linux đầy đủ chưa được chạy lại trong BT-WP01.
- Snapshot Linux `a4939765f023bff1c69df8c6eeb477e229b8eec5` ghi 1.287 passed, 10 failed, 8 skipped và 98 subtests passed. Hai lỗi `ProvenanceTests` liên quan đến startup hook giả mạo pytest và binary bị sửa. Hai lỗi archived g3 thuộc `ContractTests::test_inputs_and_archived_witness` và `OriginalRAContractTests::test_all_42_legacy_artifacts_and_scope_checks`. Lỗi schema v2/v1 còn lại là kỳ vọng trường RSS bằng `None` khi Linux đo được RSS. Bốn ca A1 runner và một ca differential đã pass cục bộ. Lượt focused Linux lỗi đường dẫn glob và WP24 hết 60 giây, do đó hai lượt đó chưa cung cấp kết quả kiểm thử hoàn tất. [Linux regression](../../official_experimental_campaign/20261216t0443z/LINUX_REGRESSION_RESULTS.json)

## Chứng nhận lower II

| Fixture | Kiến trúc | Witness A1 R=4 qua Stage 6 | O6 loại trừ | Oracle độc lập | Minimum II |
| --- | --- | ---: | --- | --- | ---: |
| `long_preservation-24` | Torus 8×8 | 8 | 1–7 | 1–7 unresolved | 8 |
| `scale_24` | Torus 4×4 | 9 | 1–8 | 1–3 UNSAT, 4–8 unresolved | 9 |

Probe gọi `solve_compact_min_ii(..., variant="O6", min_ii=ii, max_ii=ii, ra_timeout_seconds=2)` và `fixed_ii_witness(..., model="A1", registers=4, search_budget=250000, wall_clock_budget=2)` trên cùng đầu vào runner cho từng II. Mỗi subprocess có giới hạn 32 giây. Với lần gọi O6 chỉ chứa một II, `SEARCH_LIMIT_REACHED` kèm `certified_lb > ii` ghi nhận việc loại trừ II bằng cận được chứng nhận hoặc bằng tìm kiếm đã kết thúc. Trace cho thấy không có lần gọi allocator ở các II thấp hơn. Oracle hết ngân sách ở 12/15 II. Chứng nhận kết hợp loại trừ dựa trên O6 với witness lịch sử đã đối chiếu SHA-256 và kiểm tra lại bằng `validate_abstract_placement` cùng `check_allocation`. JSON lưu kết quả từng phương pháp, kết quả replay và witness riêng với trường minimum II. Phạm vi là hai input và kiến trúc tương ứng, mô hình A1 R=4. Bằng chứng UNSAT thuộc mức solver và mô hình, chưa có proof log SAT để kiểm tra độc lập. [Bằng chứng lower II](LOWER_II_EVIDENCE.json)

## Đối soát claim và provenance

| Claim | Kết luận từ bằng chứng |
| --- | --- |
| C01–C02 | 136 witness toàn campaign và 99/126 ở pha chính đã qua validator. Kết quả minimum II mới giới hạn ở hai fixture có bảng lower II đầy đủ. |
| C03–C04 | Hai quan sát nhanh hơn của exact-temporal+O6 so với O6 vẫn thuộc ablation một lượt mỗi ô. Ở campaign lịch sử, hai nhãn `exact_temporal_only` và `exact_temporal_o6` gọi cùng implementation. So sánh giữa hai nhãn đó thiếu can thiệp không gian độc lập. Lợi ích runtime tổng quát vẫn là giả thuyết, và BT-WP01 chưa đo lại ablation. |
| C05–C07 | Hiệu quả của adaptive và skip-aware phụ thuộc workload. Mỗi phương án hoàn tất 1/5 holdout được chạy. 54 lượt hoãn chưa có kết quả. |
| C08–C10 | RSS worker, peak của cây tiến trình, peak cgroup và tracemalloc đo các phạm vi khác nhau. Pareto phụ thuộc workload. Hai fixture 24 nút chỉ cho phép kết luận trong phạm vi đã quan sát. |
| C11–C12 | Chưa xác lập SHA11 của Original bằng provenance đã lưu. `UNKNOWN` và hết giới hạn tìm kiếm nói chung chưa đủ để kết luận UNSAT. Probe chỉ dùng bound đã chứng nhận cùng cấu hình fixed-II và trace cụ thể để diễn giải trạng thái O6. |
| C13–C14 | 187 lượt lịch sử ghi áp dụng cgroup 8 GiB và CPU 0. Snapshot Linux có 10 lỗi. Bằng chứng local BT-WP01 được ghi theo môi trường riêng. |

Checkpoint tách implementation `bffb62952a1fd276ebdf9ac1b4eff886d7e099de`, benchmark `e270b152db74217e38e37c61386dcf8382931a7b` có `src/` tương đương ở thời điểm kiểm toán, và regression `a4939765f023bff1c69df8c6eeb477e229b8eec5`. Independent review ghi `CONDITIONAL PASS` 92/100. BT-WP01 dùng bản pin riêng và chỉ chạy trên máy cục bộ. [Checkpoint](../../official_experimental_campaign/20261216t0443z/FINAL_CHECKPOINT.md), [Claim matrix](../../official_experimental_campaign/20261216t0443z/SCIENTIFIC_CLAIM_EVIDENCE_MATRIX.csv)
