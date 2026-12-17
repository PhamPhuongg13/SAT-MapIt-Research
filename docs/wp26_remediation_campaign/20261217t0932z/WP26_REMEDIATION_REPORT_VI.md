# Báo cáo khắc phục WP26

## Phạm vi

Đã sửa các lỗi topology, ghi nhận lỗi runner, cấp phát thanh ghi, Direction I, profiling WP16 và phép đếm CNF của Direction H. Kết quả lịch sử `docs/master_research/20261217t0736z/results_wp22_23_generalization.json` được giữ nguyên.

## Các sửa đổi

- Runner nạp `architecture.connections`, giữ đủ `rows`, `cols`, `connections` trong `architecture.json`, và chuyển tệp kiến trúc cho bộ kiểm tra độc lập cả với topology tùy chỉnh.
- Băm topology chuẩn hóa được kiểm tra bằng SHA256 tính độc lập từ các kết nối đã nạp.
- Oracle xác nhận workload ngôi sao có II=3 trên topology 2×2 thực tế và II=2 trên lưới torus 4×4. Runner độc lập xác nhận II=3 trên JSON 2×2.
- Phân loại lại 44 lượt chạy topology sai thành `WRONG_TOPOLOGY`, và 24 lượt thoát lỗi nhanh bị gắn nhãn timeout thành `MISLABELED_RUNNER_ERROR_EXIT`; chi tiết nằm trong `GENERALIZATION_AMENDMENT_WP26.json`.
- Script ablation phân biệt lỗi thoát với timeout thật và giữ nguyên cấu hình R=0.
- Direction I tính horizon theo thời điểm tuyệt đối lớn nhất, tạo folded mapping từ horizon đó, rồi chạy lại register allocation trên mapping cuối cùng.
- WP16 chỉ thêm blocking clause khi bộ cấp phát chứng minh bất khả thi; trạng thái không xác định và timeout dừng lần thử với nhãn tương ứng.
- Direction H báo số biến phụ, clause và literal đúng với encoding ladder/pairwise được phát ra.

## Kiểm chứng

Đã chạy:

```text
python3 -m pytest -q -p no:cacheprovider tests/minimum_ii/test_mr_wp26_remediation.py tests/minimum_ii/test_mr_wp16_remediation.py tests/minimum_ii/test_mr_wp18_direction_h.py tests/minimum_ii/test_mr_wp19_direction_i.py tests/minimum_ii/test_exp_wp02_a1_runner.py
19 passed in 1.57s
```

Bộ kiểm tra bao gồm counterexample Direction I ở II=2 cùng xác nhận Stage6/register allocation; so sánh bộ đếm Direction H với clause thực tế; và 12 trường hợp đối chiếu pairwise với bounded oracle.

## Ghi chú

Lệnh `pytest` không có trên `PATH` trong môi trường này; cùng bộ lệnh được chạy thành công qua `python3 -m pytest`. Không chạy VM `cgra` và không đẩy thay đổi lên GitHub.
