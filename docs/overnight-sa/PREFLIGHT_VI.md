# Preflight SAT-MapIt S/A — 15/12/2026 (ICT)

Đã kiểm đếm 115 mã duy nhất: 40 S và 75 A. 0 ứng viên đã review, 0 lượt benchmark chiến dịch. Workbook Stage 5 (28 tab) là nguồn tham chiếu lịch sử, bao gồm giao thức một vCPU và 8 GiB RAM. Dùng cùng mô hình cho so sánh II, đặc biệt không diễn giải chênh lệch bit-count1 Full-RA giữa mô hình trừu tượng Research và Original như thắng trên cùng mô hình vật lý.

## Các kiểm tra đã chạy

- GitHub đọc được commit hậu kiểm `e016b93a2d200defdc12b53c5ae47ad0cdd57fd0`; đã tạo nhánh riêng từ commit đó và đọc lại commit CSV `44f333e86d16a00466c45638537af2f89368c9ab`. Git CLI trong Work không phân giải được github.com; .git của checkout hiện tại không ghi được. Checkout chính có thay đổi từ trước.
- Codex CLI máy Mac 0.172.0, logged in using ChatGPT. Hai lần `codex exec --ephemeral` thất bại trước khi model nhận việc, lỗi `failed to initialize in-process app-server client: Operation not permitted`. Model và runner reviewer chưa xác minh. Trên VM không tìm thấy `codex` trong PATH.
- SSH từ shell Work bị chặn; SSH qua Google Cloud Console thành công. VM `cgra` (ID `3830561019432142323`) tại project `project-91efc1a9-daf9-4db1-89e`, zone `us-central1-b`. 8 vCPU, 15 GiB RAM khả dụng theo hệ điều hành, 0 swap, 32 GiB đĩa trống tại thời điểm kiểm tra.
- Lệnh giới hạn 8 GiB, ghim CPU 0 và timeout chạy được. Journal xác nhận timer systemd hệ thống chạy `/usr/bin/true` thành công. `gcloud compute instances describe` ngay trên VM thiếu authentication scopes.
- Stage 4 tại VM: `120fe154d80eab7caf987bde697bdff957aae1ff`, với đối chứng test của tác giả `82c30993b087fb1b836f7e5d485bcc6db04b6fe7`. Kết quả `255 passed, 1 skipped in 18.86s`, exit 0. Test cục bộ trên archive `e35462f`: 242 passed, 7 skipped, 7 failed do thiếu `SAT_MAPIT_OFFICIAL_DIR`. Đây là regression tests, không phải benchmark của một ứng viên mới.
- Log VM: `~/CGRA-Research/logs/overnight-sa-stage4-preflight-20261215.log`. Chạy: `SAT_MAPIT_OFFICIAL_DIR=~/CGRA-Research/references/SAT-MapIt systemd-run --user --scope -q -p MemoryMax=8G -p MemorySwapMax=0 taskset -c 0 timeout 180s ~/CGRA-Research/environment/research/bin/python -m pytest -q -p no:cacheprovider --tb=line`, từ checkout Stage 4.

## Đối chiếu sơ bộ hướng S

| Mã | Bằng chứng trong baseline |
|---|---|
| A05 | `src/minimum_ii_domain.py::_strong_components` duyệt DFS hai lượt bằng stack. Hàm `recurrence_cycles` đã giới hạn duyệt chu trình trong SCC. Bộ test có `test_scc_enumeration_matches_direct_cycle_enumeration`. |
| B05 | `compute_rec_ii` đã tính max tỉ số trên các chu trình đơn. Ứng viên cần thực sự thay thuật toán. Với latency đơn vị và không có chu trình tổng distance 0, có thể tìm II nguyên nhỏ nhất sao cho không có chu trình trọng số dương với trọng số cạnh `1 - II * distance`. Tập DFG nhỏ cần đối chiếu exhaustive với implementation hiện tại trước khi benchmark. |
| C03 | `offset_time_domains` đã tạo khoảng thời gian riêng theo nút. |
| G01 | Solver đã thêm blocking clause khi RA thất bại và tiếp tục thử cùng II. |

## NEEDS_OWNER_NOW

- Phiên Codex có `codex exec` chạy được và phiên review độc lập có thể đọc commit ứng viên. Chưa có lượt chạy mới được duyệt.
- Nếu tiếp tục trên VM, cần khởi tạo lại thủ công sau khi đã xác nhận phương thức shutdown và mở lại cửa sổ thực nghiệm. Campaign này chưa có kết quả benchmark để xếp hạng.
