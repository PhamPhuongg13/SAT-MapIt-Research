# BT-WP06/WP01 — Phụ lục khắc phục khoa học và khả năng tái lập

Ngày 2026-12-16 · checkout gốc `c99427910eee14599a2017d4b3b3fd64274856b9` · nhánh `bt6/wp01`

Phụ lục này bổ sung cách diễn giải và harness cho hồ sơ campaign đã đóng. Không sửa, ghi đè hoặc tái tạo bất kỳ raw evidence lịch sử nào trong `docs/official_experimental_campaign/20261216t0443z/`.

## Phân biệt kết quả solver và chứng nhận

`minimum_ii`/`solver_reported_minimum_ii` là giá trị solver báo cáo. Giá trị đó không tự nó chứng minh tối thiểu. `independently_certified_minimum_ii` chỉ có giá trị khi Stage6/`strict_ra_validator` chấp nhận witness độc lập; nếu không có witness được chấp nhận thì để `null`. `UNKNOWN`, `SEARCH_LIMIT_REACHED`, lỗi worker và timeout đều không phải UNSAT và không được nâng thành minimum-II đã chứng nhận. Runner mới ghi rõ cả hai trường để tránh nhập nhằng.

## Đối soát failure ledger

Trong 24 trial của `high_fanout-24`, raw JSONL cho thấy chính xác **4 UNKNOWN**, **19 wall timeout**, và **1 lease timeout**. Bốn UNKNOWN là kết quả solver hoàn tất có trạng thái UNKNOWN; 20 trial còn lại bị dừng bởi giới hạn chạy, không phải kết quả UNSAT. Trên toàn campaign 187 trial, thống kê độc lập trong báo cáo là **21 UNKNOWN**, 3 `SEARCH_LIMIT_REACHED`, 25 wall timeout, 2 lease timeout và 136 `PROVEN_FEASIBLE`; các nhóm toàn cục này không được suy ra từ riêng 24 dòng high-fanout.

Failure ledger được giữ như evidence bất biến. Các trial phát sinh từ nay ghi raw command, cấu hình, `canonical_topology_hash`, cờ `solver_seed_applied`, trạng thái timeout và lý do lỗi đầy đủ vào JSON/CSV. Với runner hiện tại, seed được chuyển qua CLI nhưng backend solver không sử dụng nó, do đó giá trị trung thực là `false`.

## Claim matrix C06, C09 và C13

- **C06 — phản bác.** Adaptive và `skip_aware` mỗi cấu hình chỉ hoàn thành 1/5 holdout, không phải toàn bộ holdout. 54 trial holdout chưa chạy vẫn là deferred, không gán kết quả.
- **C09 — hỗ trợ một phần.** Có trade-off phụ thuộc workload; dữ liệu không xác lập một Pareto winner toàn cục.
- **C13 — xác nhận trong phạm vi log.** Raw campaign ghi 187/187 trial có `cpu0_affinity=applied` và `cgroup_8g=applied`, gồm 15/15 holdout. Peak cgroup chỉ có ở 185/187 trial. Đây là xác nhận dựa trên artifact lịch sử, không phải truy vấn VM trực tiếp.

## Sửa mô tả topology của `_problem`

Helper `_problem` trong kiểm thử differential tạo đủ 16 PE và liên kết wraparound bốn hướng trên lưới 4×4: hàng/cột được modulo 4. Vì vậy topology mà helper dùng là torus 4×4, không phải lưới biên hở. Mô tả cũ về topology cần được đọc theo hiệu chỉnh này; helper và các artifact lịch sử không bị thay đổi.

Harness WP06 tính `canonical_topology_hash` từ số hàng, số cột và danh sách kề đã chuẩn hóa, độc lập với thứ tự phần tử trong mapping. Benchmark dùng các kernel tác giả `BitCount`, `GSM`, `ReverseBits`, `SHA1`, `SHA2`, `StringSearch`, `sqrt`, chạy từng trial ở subprocess riêng và lưu JSONL/CSV. Với nghiệm khả thi, runner dùng kiểm tra Stage6 độc lập; kiểm tra A1 bao gồm kiểm tra cấp phát thanh ghi của `strict_ra_validator`.

## Trạng thái khắc phục

| Finding | Kết quả trong WP06/WP01 |
|---|---|
| HIGH-02 | Tách số II solver báo cáo khỏi số II được validator độc lập chứng nhận; UNKNOWN/timeout không được coi là chứng minh. |
| HIGH-03 | Giữ nguyên evidence thất bại và ghi lệnh/cấu hình, hash topology, seed áp dụng, timeout và lý do lỗi ở từng trial mới. |
| MEDIUM-01 | Đối soát 24 trial high-fanout cùng phân bố UNKNOWN/timeout; ghi riêng tổng UNKNOWN 21 của toàn campaign và làm rõ C06/C09/C13. |
| MEDIUM-02 | Hiệu chỉnh mô tả topology của `_problem`; giữ các vấn đề regression chỉ chạy được trên Linux trong danh sách residual bên dưới. |

## Residual regression cần Linux

Chưa được đóng trên host macOS: các kiểm tra `ProvenanceTests` phụ thuộc `/proc`, cgroup v2 và workspace runner Linux; cùng hai mismatch test thuộc archived `g3` khi pinned upstream-lite checkout không có mặt. Những mục này tiếp tục là residual, không được tính là pass và không ảnh hưởng đến xác nhận witness độc lập của campaign.

## Tái lập cục bộ

`scripts/run_bt_wp06_benchmark.py` hỗ trợ benchmark kernel tác giả, factorial ablation ba yếu tố A/B/C, các subprocess giới hạn thời gian, cùng JSONL/CSV ledger. `--smoke` chạy fixture hai node để kiểm tra harness mà không chạy campaign lớn hoặc cloud VM. `o6_b` đi qua unified B-direction solver; các handler mở rộng có thể được thêm bằng `register_variant(name, handler)` trong runner.
