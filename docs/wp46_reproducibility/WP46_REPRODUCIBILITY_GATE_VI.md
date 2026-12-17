# WP46 — Kiểm toán bổ sung sau WP45

**Base được kiểm toán:** `4a325273d575ef49cb3b48071f82ee31eadc31f4` (`agy/overnight-opt-20261215`, GitHub HEAD trùng khớp). WP45 review thực tế ghim `e21d70c9d03b2ca15f328ee1a7b46600c1576c9b`, không phải commit cuối. Không tự nâng kết luận WP45 thành paper-ready; không mở frozen V3 holdout, không chạy VM, không merge main.

## Findings và remediation

| ID | Mức | Kết quả xác minh | Remediation |
|---|---|---|---|
| WP46-01 | HIGH (reproducibility) | Clean Git tree của base: 2,081/2,741 hash đúng, 660 tệp manifest vắng mặt, toàn bộ ở `wp41_ablation/trials`. AGY worktree: 2,741/2,741 hash đúng. | Khôi phục chính xác 660 tệp đã có, không tái sinh trial, không thay manifest hoặc aggregate. |
| WP46-02 | HIGH (variant identity) | SHA thực thi `8bb2ed298` dispatch `o6_b` trực tiếp qua `solve_fanout_aware_min_ii`; commit cuối đổi tên direct route thành `o6_b_pure_star`, còn WP41 CLI cũ vẫn gọi `o6_b`. Raw WP41 high_fanout-24 có `star_constructed=true`. | Tên lịch sử `o6_b` giữ nguyên trong bằng chứng; rerun WP41 dùng `o6_b_pure_star`. Canonical `o6_b` vẫn đi qua unified B. Regression kiểm cả hai. |
| WP46-03 | MEDIUM (immutable evidence) | WP41/WP43 hardcode đường dẫn lịch sử và tái sử dụng thư mục trial. | Cả hai yêu cầu `--output-dir` là thư mục chưa tồn tại; từ chối ghi đè; aggregate đặt trong output mới, ghi SHA thực thi lúc bắt đầu. |

## Bằng chứng kiểm chứng độc lập

Chạy `python scripts/audit_wp46_evidence.py` trên source snapshot base và raw WP41 đã phục hồi. Tool chỉ đọc: xác minh 2,741 SHA256; kiểm tra từng input hash, topology hash, witness hash; đối chiếu aggregate/raw WP43; **re-run** `strict_ra_validator.validate_abstract_placement` và `stage6_validator.check_allocation` từ nguồn graph, không gọi solver đang được đánh giá. Kiểm lại PAR-2 mean từ ledger.

- WP41: 104/104 trial; **73/73** witness khả thi xác minh lại độc lập, 31 timeout. Không có certified minimum II trong aggregate.
- WP43: 300/300 trial; **260/260** witness khả thi xác minh lại độc lập, 25 SEARCH_LIMIT_REACHED, 15 WALL_TIMEOUT. 300 scope riêng, 157 bước giảm peak sau khi sắp theo timestamp, `solver_seed_applied` 0/300. Không có certified minimum II trong aggregate.
- Không chạy lại benchmark thời gian hoặc Linux cgroup; các lần kiểm tra này xác nhận nội dung/consistency và witness, không xác nhận thực nghiệm mới.

## Test trên máy Mac trong sandbox

- Base: 215 pass, 2 fail ở snapshot archive ban đầu; một fail do thiếu Git metadata đã được giải quyết khi gắn GIT_DIR đọc-only đến SHA base. Hai test targeted còn lại pass; test RSS high-then-low vẫn không đo được bởi `ps` bị sandbox chặn (`operation not permitted`).
- Remediation: 9/9 focused tests pass; bộ đầy đủ sau sửa WP46 **219 passed, 1 failed** (RSS test nói trên). Không bỏ test hoặc sửa expectation để tạo PASS giả. Linux cgroup cần tái kiểm chứng khi VM được phép chạy; kết quả Linux WP43 lịch sử được giữ nguyên.

## Cách rerun không làm hỏng corpus

```
python scripts/audit_wp46_evidence.py
python scripts/run_wp41_factorial_ablation.py --output-dir /tmp/wp41-new-run
python scripts/run_wp43_linux_campaign.py --output-dir /tmp/wp43-new-run
```

Hai lệnh cuối là ví dụ chạy mới, chưa thực thi campaign trong WP46. WP43 chỉ dùng làm evidence Linux nếu điều kiện cgroup/CPU đạt yêu cầu. Khi so sánh lịch sử WP41, đọc `o6_b` của SHA 8bb2ed298 là implementation direct pure-star, không phải dispatch unified B hiện tại.

**Kết luận:** remediation WP46 giải quyết thiếu raw artifacts và sai lệch tên rerun. Đây là gate về reproducibility, chưa phải độc lập review lại toàn bộ solver, chưa thay phán quyết WP45. WP47 tiếp theo: proof review G-Lite v2, matched baseline, randomized solver (nếu thật sự áp dụng seed), rồi preregister protocol trước holdout.
