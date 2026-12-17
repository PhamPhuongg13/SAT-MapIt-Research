# Rà soát khoa học độc lập WP26–WP30

## Verdict: `APPROVED_FOR_NEXT_RESEARCH_STAGE`

Rà soát trên commit được ghim `b00c4a39636893b9b97e3df0206fe8ec32292c01` (`mr/review-wp26-30-r2`). Hai phát hiện trong lần rà soát trước đã được khắc phục và xác minh lại.

## Xác minh các phát hiện đã khắc phục

1. **WP26 — dừng profiling khi RA chưa kết luận và không tính thời gian đó là UNSAT.** Trong `scripts/profile_wp16_causal.py`, trạng thái `RA_TIMEOUT` và `RA_UNKNOWN` thoát vòng SAT hiện tại; vòng II bên ngoài cũng dừng ở cả hai trạng thái. Phép tính `o6_lower_ii_unsat_s` chỉ cộng các trạng thái `LB_UNSAT`, `PRUNE_UNSAT`, `HALL_UNSAT` và `UNSAT`. Regression mới trong `tests/minimum_ii/test_mr_wp26_remediation.py` kiểm tra riêng cả RA timeout lẫn RA unknown, xác nhận chỉ có một II được xử lý và thời gian unresolved không bị cộng vào UNSAT. Đã kiểm tra dữ liệu `wp16_causal_profiling_remediated.json`: các hàng dừng ở trạng thái unresolved không xuất hiện II tiếp theo và các trạng thái đó không thuộc nhóm được cộng vào chỉ số lower-II UNSAT.

2. **WP30 — manifest có provenance và replay tái lập được.** `scripts/replay_wp30_witnesses.py` lấy variant từ cấu hình trial/solver hoặc tên thư mục, ghi input SHA, topology hash, đường dẫn và SHA256 witness, đường dẫn problem/input, lệnh validator từng trial cùng kết quả validator. Trong manifest, cả 135 trial có witness đều có variant khác null và đủ các trường được yêu cầu. Đối chiếu toàn bộ 135 bản ghi với `trial_record.json`/`_worker_result.json` cho thấy input SHA và topology hash khớp; SHA256 của từng witness trên đĩa cũng khớp. SHA256 của hai validator trong manifest khớp các tệp validator hiện tại. Đã chạy lại `scripts/replay_wp30_witnesses.py` trên commit ghim: **144** trial directories, **135** witness được replay, **135 passed**, **0 failed**, **9** lượt không có witness. Manifest được giữ nguyên sau lần chạy xác minh; khác biệt duy nhất khi script tái sinh là trường `git_head` cập nhật từ commit remediation trước sang commit đang ghim.

## Kiểm tra hồi quy

Đã chạy đúng lệnh được yêu cầu:

`/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest -q -p no:cacheprovider tests/minimum_ii/test_mr_*.py tests/minimum_ii/test_night_*.py tests/minimum_ii/test_exp_wp02_a1_runner.py`

**Kết quả: 65 passed trong 16.33 giây.**

Các phần WP26–WP29 đã đối chiếu trong lần rà soát trước vẫn được giữ nguyên: kiểm tra topology/hash và correctness, chứng minh cận dưới fanout, projection và chi phí encoding WP28, cùng phân loại/validator cho kết quả WP29. Không phát hiện vấn đề mới trong phạm vi rà soát này.
