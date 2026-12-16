# Giao thức thực nghiệm chính thức — EXP-WP03

## Phiên bản và mục tiêu

Giao thức được đóng băng tại checkout `exp/wp03`, commit `e5790e904c834f1fe1aaeaf8fdba0afbcc508d85`. Đầu vào chuẩn được lưu trong `inputs/` và kiểm tra bằng `EXPERIMENT_INPUT_MANIFEST.json`. Mọi lần chạy phải ghi commit, checksum đầu vào, cấu hình, seed, lệnh, trạng thái cô lập, mã thoát và đầu ra thô.

## Cấu hình cố định

- Mô hình: A1, 4×4 torus, 4 thanh ghi; mỗi lần chạy trong tiến trình mới.
- Biến thể: `o0`, `o6`, `o6_prog`, `o9`, `exact_temporal_o6`, `adaptive`.
- Giới hạn: 30 giây thời gian tường; RA tối đa 5 giây; temporal search tối đa 4 phép gán hoặc 2,0 giây; một worker.
- Máy Linux: ghim CPU 0 bằng `taskset -c 0` khi có; giới hạn cgroup 8 GiB bằng `systemd-run` khi có. Thiếu cơ chế nào phải ghi rõ vào `VM_ENVIRONMENT_MANIFEST.json`; không coi lần chạy thiếu giới hạn là đã cô lập hoàn toàn.
- Mỗi bộ ba (đầu vào, biến thể) có 3 lần lặp. Xáo trộn 126 trial chính bằng seed `20261216`; không thay đổi seed giữa các lần chạy.

## Các phép đo cần tách biệt

1. **Fixed-II**: khả thi tại II được chỉ định; không suy diễn tối ưu toàn cục.
2. **Minimum-II**: tìm II nhỏ nhất trong miền cấu hình đã đóng băng; lưu cận dưới, II đạt được và trạng thái chứng minh.
3. **Known-witness**: kiểm tra nghiệm đã biết bằng validator độc lập; lưu checksum witness và kết quả validator.
4. **UNSAT replay**: chạy lại đúng cấu hình/II có chứng cứ UNSAT; chỉ kết luận UNSAT khi replay hoặc chứng cứ độc lập xác nhận. `UNKNOWN`, timeout và lỗi không phải UNSAT.
5. **Scalability**: báo cáo theo kích thước DFG và kiến trúc, giữ nguyên giới hạn tài nguyên; không gộp timeout với thất bại chứng minh.

Các phép đo trên là nhóm báo cáo riêng, không được xem là cùng một endpoint chất lượng. Chỉ `main` tạo ma trận so sánh 126 trial; `holdout` chỉ chạy sau khi cấu hình và báo cáo được khóa.

## Dữ liệu và tính toàn vẹn

`dev` dùng cho kiểm tra triển khai; `val` dùng để chọn cấu hình; `holdout` bị khóa khỏi quá trình lựa chọn. Manifest Challenge Suite V3 và manifest đóng băng holdout được kiểm tra và checksum lưu trong manifest đầu vào của campaign. Không ghi đè đầu vào hoặc log; thay đổi dữ liệu/cấu hình cần một thư mục campaign phiên bản mới.

Mỗi trial ghi một dòng trong `MATCHED_BENCHMARK_RAW.jsonl`. CSV kết quả là bảng tiện dụng, không thay dữ liệu thô. Nghiệm khả thi phải có ledger xác thực witness; UNSAT/UNKNOWN, timeout, worker error và mọi trial lỗi phải được lưu trong `EXPERIMENT_FAILURE_LEDGER.csv`. Không xóa trial lỗi hoặc chỉ báo cáo trial thành công.
