# Báo cáo nghiên cứu cuối — CONT-WP18-20

## Phạm vi và provenance

Báo cáo này tổng hợp đúng các hồ sơ trong thư mục continuation `20261216t0209z` và campaign `20261215t165621z`. Checkout hiện tại là `e3e287991149494b3ba32c2d94dce64518eb870d`, nhánh `cont/wp18-20`. Báo cáo remediation và oracle ghi SHA `3ed725e50ee6004586b3d5a70539e6e01a411377`; audit WP03 ghi `26c37659e786593f01fe92df20bf7fcd0fade868`; các benchmark overnight là các cohort/checkout khác và checkpoint campaign ghi `4b5c97774bc0a794ab2da6b1d12e24c8e00ca6d3`. Đây là các provenance riêng, không phải bằng chứng tất cả số liệu chạy trên checkout hiện hành.

## Các sửa lỗi correctness

- **HIGH-01:** remediation mô tả sửa traversal SCC/recurrence theo hướng lặp để tránh lỗi recursion trên DAG 1.005 node. Regression sẵn có kiểm tra đường minimum-II và xử lý chu trình; liệt kê chu trình đơn trên SCC dày vẫn có thể tốn kém.
- **HIGH-02:** miền thời gian offset tránh tạo `range(H)` khi khoảng cách recurrence rất lớn. Regression mô tả kiểm tra `2^63` và `2^72`, đồng thời xác nhận temporal constraints và witnesses.
- **CONT-WP03:** `UNKNOWN` được phân biệt khỏi UNSAT trong chứng chỉ, temporal và spatial search. Khi chưa giải quyết, không tăng II và không khẳng định minimum. Audit ghi test `test_cont_wp03_min_ii_audit.py` đã chạy.
- **CONT-WP01:** exact temporal solver trả về horizon gốc, folded mapping và allocation dùng để tạo witness. Reproducer A1 có horizon 4 trong khi cách đoán cũ cho 3; validator độc lập từ chối witness cũ và chấp nhận witness đúng với `VALID_M_ABSTRACT_RA_WITNESS`.
- **CONT-WP02:** reducer temporal bỏ bound tuần tự trên tập đang giữ lại. Tài liệu đưa chứng minh quy nạp về bảo toàn miền nghiệm nguyên, cùng kiểm thử counterexample, chuỗi mở rộng, cạnh trùng, chu trình trọng số 0, negative cycle và vét cạn hệ nhỏ.
- **CONT-WP04/05:** hồ sơ ghi oracle bounded độc lập bao phủ A0/A1, recurrence self-edge dương, fanout và số thanh ghi 0/1/2/4. Zero-distance bị loại khỏi WP06 do khác biệt giữa time window của oracle và witness thời gian tuyệt đối.

## Oracle và kiểm thử

`DIFFERENTIAL_ORACLE_RESULTS.json` ghi **28 đồ thị × 5 cấu hình = 140 instances**, seed `20261216`, **0 mismatch**. Các cấu hình là O0 eager, O6, O9, O6-Prog và portfolio exact-temporal đã triển khai tới O6-Prog. Mapping được kiểm tra bằng `validate_mapping`, gồm time shifts đồng đều và PE-swap automorphism. O19 được ghi unavailable vì không có implementation path ở SHA trong artifact; không giả làm solver khác.

Hồ sơ WP01 và WP02 cùng ghi regression command bốn file đạt **22 passed**. Đây là tổng của lượt kết hợp, không phải 22 lượt cho từng WP và cũng không phải số `215/215`. Không tìm thấy thống kê **215/215 independent validations** trong hai thư mục bằng chứng được phép dùng; vì vậy con số đó chưa thể được xác nhận ở đây.

Full suite được chạy bằng interpreter yêu cầu với lệnh:

```sh
/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest -q --ignore=tests/minimum_ii/test_marathon_wp24_scaling.py
```

Kết quả ghi trong remediation: **1.167 passed, 84 failed, 7 skipped, 0 xfailed, 98 subtests passed** trong 70,21 giây. WP24 marathon suite bị loại có chủ đích. Chín lỗi environment runner gồm `/proc/self/cgroup` và checkout `CGRA-Research` không tồn tại; hai lỗi archived `docs/overnight/g3`; các nhóm còn lại gồm ordering, O7/O11, O8, backend reporting và RA counterexamples. Hồ sơ không gán nguyên nhân cho các lỗi chưa xác định; cần triage trong môi trường đích. Đây là báo cáo **1.167 passed + 84 failed**, không phải “1.167/84” như một tỷ lệ.

## Hiệu năng, CNF và bộ nhớ

Kết quả local WP09 là mỗi cấu trúc một lượt, không phải benchmark lặp hoặc phép đo peak memory. Portfolio cho `sha11` (25/33) báo feasible II=8 sau temporal pass ở 0,026 s; `long_pres_16` (16/20) II=6 ở 0,006 s; `scale_24` (24/45) II=9 ở 1,200 s sau hai temporal checks và O6 fallback. `high_fanout_40` (40/39) bị ngắt thủ công sau cửa sổ 30 giây; đây không phải solver timeout và không suy ra UNSAT. CNF trong bảng là **proxy** để dispatch, không phải số clause đã encode.

WP08 mô tả O0/O6 có trường hợp xấu nhất bậc hai theo placement do AMO pairwise và compatibility theo cạnh. Chia sẻ `occ[PE,cycle]` giảm lặp tại slot nhiều writer từ `Q·W` clause xuống `W+Q`, nhưng không loại bỏ thành phần compatibility bậc hai. Streaming giảm danh sách clause ở Python chứ không loại bỏ clause solver hoặc trạng thái nội bộ solver; vì vậy clause count không thay thế peak RAM.

Pareto của cohort Linux `sha11` A1/R4 ghi:

| Candidate | Runtime | Peak RSS | Validator |
|---|---:|---:|---|
| O0 | 1,762245 s | 73,535 MiB | `VALID_M_ABSTRACT_RA_WITNESS` |
| O6 | 0,644873 s | 49,285 MiB | `VALID_M_ABSTRACT_RA_WITNESS` |
| O6-Prog | 0,633989 s | 86,113 MiB | `VALID_M_ABSTRACT_RA_WITNESS` |
| O9 | 1,217473 s | 49,035 MiB | `VALID_M_ABSTRACT_RA_WITNESS` |
| O19→O6-Prog | không có hàng A1 hợp lệ | không có | worker error; validator từ chối allocation evidence |

Đây là một cohort đơn, không phải phân bố thống kê. O6 là điểm cân bằng runtime/RSS/witness cho workload này. O6-Prog nhanh hơn O6 khoảng 0,011 giây nhưng RSS cao hơn; O9 RSS thấp hơn O6 0,250 MiB nhưng runtime lâu hơn. Trên `scale_24`, portfolio exact-temporal→O6-Prog ghi 1,583 s so với O6 1,241 s ở dossier WP15–16; không có RSS cùng bảng. Ở WP24 không có candidate nào đưa ra witness được validator chấp nhận cho scale_24. Không khẳng định Pareto phổ quát.

## Kết quả âm và câu hỏi mở

- Ngưỡng dispatch WP09 chưa được tối ưu bằng matched tuning. `high_fanout_40` cho thấy guard theo node-count không giải quyết được mọi cấu trúc.
- G05 và đối chứng R9 đều đạt `SEARCH_LIMIT_REACHED` trên `5nodes_fanout_1x2_r0`, mỗi nhánh 244 RA calls và 244 cuts; runtime 0,010491/0,010934 s. Không kết luận nhánh nào nhanh hơn.
- Incremental SAT có hàm so sánh trong source được nêu, nhưng dossier không có timing matched theo ID. Fallback DPLL đệ quy exponential không phù hợp công thức lớn.
- O19 không có implementation độc lập tại SHA trong artifact oracle; hàng `o19_o6prog` trong benchmark overnight không được tính là O19 đúng nghĩa. A1/R4 của hàng đó bị validator từ chối.
- Full suite còn 84 lỗi chưa được phân loại hoàn toàn. Cần chạy trên Linux/checkout phù hợp trước khi quy lỗi thành source regression.
- Zero-distance edge chưa thuộc phạm vi oracle WP06; WP24 multi-minute suite bị bỏ khỏi lệnh regression đã ghi.
- Không có bằng chứng cho con số 215/215 trong thư mục nguồn.

## Trạng thái VM và bước tiếp theo

Campaign record ghi VM `TERMINATED`; `VM_SHUTDOWN_REPORT.md` làm rõ artifact Linux không có lifecycle event, timestamp shutdown hoặc xác nhận cloud trực tiếp. Vì vậy đây là trạng thái được campaign ghi, không phải xác nhận độc lập từ cloud. Không có VM được khởi chạy hoặc truy cập trong công việc này.

Ưu tiên tiếp theo: khóa lại provenance từng lượt; triage 84 lỗi suite; chạy focused regression trên môi trường Linux dự kiến; tái lập cohort matched có validator độc lập và lặp nhiều lần; thu runtime, RSS, CNF và phân loại timeout/UNKNOWN; mở rộng oracle cho zero-distance; và giữ holdout riêng theo protocol. Claim-by-claim status nằm trong [ma trận bằng chứng](SCIENTIFIC_CLAIM_EVIDENCE_MATRIX.csv).
