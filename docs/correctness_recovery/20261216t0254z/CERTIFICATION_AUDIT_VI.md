# Kiểm toán provenance và chứng nhận không hồi quy — REC-WP04/WP05

**Mốc mã nguồn:** `c78eaf3789b1d79477367fc39b5cc01fedc229c6`, nhánh `rec/wp03-05`  
**Đối tượng:** các đường giải trong `src/cgra_portfolio_marathon.py` và kết quả kiểm thử WP03/WP04/WP05.

## Bản đồ thuật toán và tên gọi

| Tên trace/tuỳ chọn | Thuật toán thực thi | Ghi nhận |
|---|---|---|
| `exact_temporal` | Master thời gian chính xác; mỗi vector thời gian được kiểm bằng bài toán con không gian O6 | Nếu trả witness khả thi, `winning_algorithm = exact_temporal_o6_spatial`. Đây không phải O6 eager độc lập. |
| `o6` | O6 eager/compact (`solve_compact_min_ii`, variant O6) | `selected_algorithm = o6`; `winning_algorithm = o6_eager`. |
| `o6_prog` | O6-Prog (`solve_o6_progressive_min_ii`) | `winning_algorithm = o6_progressive`. |
| `o19_o6prog` | Tên dispatch tương thích; trước thử O9 progressive CEGAR (`solve_progressive_min_ii`, promotion `threshold`), có thể chuyển sang O6-Prog | O9 ghi là `o9_progressive_cegar`; O6-Prog là bước fallback riêng. Tên option không được báo như thể nó là O9 hoặc O6-Prog đơn lẻ. |
| `adaptive` | Tính đặc trưng cấu trúc để chọn `o19_o6prog`, `o6_prog` hoặc `o6`; lựa chọn chỉ được gọi nếu lượt exact temporal chưa trả kết quả kết thúc | `requested_algorithm = adaptive`, `selected_algorithm` ghi option được chọn. |

`winning_algorithm` chỉ tên bộ giải có kết quả cuối đang được trả về; nó không tự nâng trạng thái thành khả thi. `fallback_path` là chuỗi có thứ tự bắt đầu từ `exact_temporal`, ví dụ `exact_temporal->o9_progressive_cegar->o6_progressive`. `solver_status` là trạng thái nguyên gốc từ bộ giải cuối, `unresolved_ii` là II unresolved liên quan đến kết quả cuối, còn `temporal_unresolved_ii` lưu riêng II từ exact temporal. `stop_reason` lấy lý do chi tiết nếu có, nếu không dùng trạng thái bộ giải.

## Kiểm soát trạng thái và minimum-II

- Exact temporal gặp `UNKNOWN` hoặc timeout trả `minimum_ii = None` cùng `unresolved_ii`; portfolio có thể thử bộ giải đầy đủ tiếp theo nhưng không ghi nhận lượt unresolved thành chứng minh UNSAT.
- Miền thời gian `None` tại một II là mâu thuẫn cấu trúc ở II đó; vòng lặp tiếp tục ở II kế tiếp.
- Hết khoảng tìm kiếm mà chưa có witness trả `SEARCH_LIMIT_REACHED` và `minimum_ii = None`; trace không gọi đây là `UNSAT`.
- Minimum-II khả thi chỉ được trả khi có witness đã qua kiểm chứng. Trường hợp HIGH-04 kiểm tra II=1 rỗng, sau đó tìm witness II=2 và gửi witness qua stage6 validator độc lập.

## Không hồi quy HIGH-01/HIGH-02

Hai kiểm thử end-to-end hiện có chạy lại thành công:

- **HIGH-01:** đường DAG 1.005 node; recurrence traversal không tràn đệ quy, minimum-II 1.
- **HIGH-02:** recurrence distance `2**63`; miền tuyệt đối không cần vật chất hóa theo độ dài distance, minimum-II 1.

Kết quả chạy: **2 passed, 13 deselected** khi lọc `test_review_corrections.py` theo `high_01` và `high_02`.

## Kết quả kiểm thử Work Package

Lệnh yêu cầu:

```text
/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest -q -p no:cacheprovider tests/minimum_ii/test_recovery_wp03_adaptive_portfolio.py tests/minimum_ii/test_cont_wp01_temporal_witness.py tests/minimum_ii/test_cont_wp02_temporal_bounds.py tests/minimum_ii/test_cont_wp03_min_ii_audit.py tests/minimum_ii/test_cont_wp09_adaptive_portfolio.py
```

Kết quả: **25 passed**. Kiểm thử mới xác nhận dispatch trace phân biệt option `o19_o6prog`, O9 progressive CEGAR, và O6-Prog fallback; đồng thời xác nhận không phát sinh minimum-II giả cho khoảng tìm kiếm bất khả thi.
