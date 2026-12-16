# Giao thức thí nghiệm Linux V2

## Mục tiêu và mã nguồn

Giao thức này chạy Challenge Suite V3 trên Linux để so sánh bộ giải CGRA có thể tái lập. Điểm xuất phát được ghim tại commit `f4bf7152a76d8b443bbeff2317b5ced824acd751`, nhánh `rec/wp20-22`. Mã thay đổi của gói công việc được lưu trong commit tiếp theo của nhánh này. Không chạy trên máy ảo đám mây.

## Chuẩn bị và xác minh

1. Dùng Linux x86_64, ghi lại bản phân phối/kernel, CPU, bộ nhớ, số lõi, Python, solver và phiên bản phụ thuộc.
2. Lấy đúng nhánh `rec/wp20-22`, xác nhận commit gốc khớp SHA đã ghim và ghi SHA commit thực nghiệm.
3. Giữ nguyên `CHALLENGE_SET_MANIFEST_V3.json`, `HOLDOUT_FREEZE_MANIFEST.json` và mã validator độc lập. Xác minh SHA-256 của tệp đầu vào trước mỗi đợt chạy.
4. Dùng môi trường ảo đã khóa phụ thuộc; lưu `pip freeze`, lệnh, biến môi trường liên quan, seed, mã nguồn bộ giải và log đầy đủ.
5. Chạy kiểm tra hẹp bằng `/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest -q -p no:cacheprovider tests/minimum_ii/test_recovery_wp20_22_challenge_v3.py` trên máy phát triển trước khi chuyển gói sang Linux. Trên Linux, dùng Python môi trường ảo tương đương.

## Chia tập và quy tắc chạy

- Chỉ dùng `dev` để phát triển và `val` để chọn cấu hình. Không mở kết quả `holdout` trong quá trình tinh chỉnh.
- Chạy từng case với seed trong manifest; ghi lệnh chính xác, timeout, giới hạn bộ nhớ, mã thoát, trạng thái SAT/UNSAT/UNKNOWN, II, thời gian tường, thời gian solver và peak RSS.
- Không diễn giải `UNKNOWN_UNSAT_CANDIDATE` là UNSAT. Kết quả UNSAT chỉ được nâng cấp khi có đúng bằng chứng theo nhãn: oracle độc lập, chứng chỉ, hoặc replay solver được lưu.
- Với mỗi nghiệm khả thi, lưu witness nguyên bản và kiểm tra độc lập bằng `strict_ra_validator` và `stage6_validator` trước khi tính kết quả.
- Chỉ sau khi cấu hình và báo cáo được khóa mới chạy holdout một lần. Lưu log riêng, checksum và phiên bản báo cáo; không dùng kết quả để quay lại chỉnh cấu hình của V3.

## Báo cáo và tái lập

Lưu dữ liệu thô bất biến theo `case_id`, split, solver, cấu hình và lần lặp. Báo cáo số lần chạy, timeout, lỗi, trạng thái chứng minh, phân bố II và thời gian; tách kết quả dev/val khỏi holdout. Đính kèm SHA của manifest, freeze manifest, validator, commit, môi trường và bundle. Không gộp timeout hoặc UNKNOWN vào UNSAT. Nếu đầu vào, validator hoặc cấu hình đổi, phát hành phiên bản thí nghiệm mới thay vì ghi đè dữ liệu cũ.
