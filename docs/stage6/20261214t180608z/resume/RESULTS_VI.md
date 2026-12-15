# Stage 6 — kết quả sau khi tiếp tục

Chiến dịch kết thúc theo deadline 08:00 ICT ngày 15/12/2026. Checkpoint 517c788 là mốc chẩn đoán đầu tiên. Đợt tiếp tục bắt đầu lúc 01:25 ICT và đã chạy trên Linux thật. Production chưa được phát hành.

| Hạng mục | Căn cứ |
|---|---|
| Hạ tầng | VM xác nhận cgroup v2. Fixture trên ab5419c4 phân loại normal, crash, timeout, OOM cố ý ở 64 MiB, interrupt và mất dispatcher rồi resume. Cgroup thông thường áp 8 GiB, swap 0, pids 64 và CPU 0. |
| Release | Review phát hiện việc tái sử dụng log sai digest khi resume. Bản sửa 19a11e0 trên nhánh infra đạt 62 test portable phía triển khai và chờ review độc lập cùng replay Linux. Cả ba subagent báo giới hạn sử dụng trước khi đóng gate. |
| Factorial A1 | Đã khởi chạy batch chẩn đoán serial tại commit 3cd2fd0. Console quan sát kết quả terminal của 7 lượt đầu trên hai đồ thị dễ. Trạng thái và số đo của các lượt sau chưa được thu về máy điều phối. |
| C03 + D11/D12/D13 | Reviewer kiểm 1.200 ca A1, trong đó 860 witness qua mô phỏng thanh ghi độc lập. 20 ca retry tìm được nghiệm cùng II sau phép đặt sai. D13 chọn giữa các encoding tương đương theo chi phí biểu diễn dự báo. |
| C06/C07 | 94.061 phép gán so với oracle, 1.440 ca A1 đồng thuận, trong đó 1.080 witness qua mô phỏng thanh ghi độc lập. Tích hợp chạy cùng regression và supervisor portable đạt 323 test và 19 subtest. |
| B05 | Cận theo SCC và chứng chỉ chu trình được reviewer đối chiếu 262.405 đồ thị vét cạn, 10.000 đa đồ thị và 45 ca API minimum-II. Chu trình chứng minh cận dưới. Bellman–Ford chứng minh kiểm tra cận trên. |
| gsm1 | SMT độc lập dùng thời gian nguyên tuyệt đối xác nhận II=3 UNSAT và II=4 SAT theo A0. Bỏ bảo toàn dữ liệu cho phép II=3. Chu trình 1→9→10→1 loại II<3. A0 tối ưu II=4 trong mô hình đã kiểm. A1 có cận dưới II≥4. |
| Vật lý | Probe trên một fixture Original từ chối 5 lỗi trước đây và một hoán đổi toán hạng. Sửa hằng khởi tạo vẫn lọt qua. Giữ PHYSICAL_PARTIAL. |

## Bằng chứng VM và giới hạn

Linux fixture chạy thành công trong 5,842 giây. Log trên đĩa persistent có đường dẫn `~/CGRA-Research/staging/stage6-resume-infra.integration.log` và SHA-256 `e4c977462d4d5406f708a7b4d2e26b5f6900e6f23b3a6b16eae430e8433412fe`.

Batch chẩn đoán ghi tại `~/CGRA-Research/results/stage6-resume/a1-factorial-01/`, có log điều phối `a1-factorial-01.log`. Trước khi mất phiên Console đã thấy terminal RESULT của bit-count1 với cả 4 biến thể và reverse-bits1 với combined, D12, C03. RESULT cho biết adapter đã xuất JSON. Bản sao local chưa kiểm tra witness và số đo trong các JSON đó. Dữ liệu chưa thu hồi được giữ trên đĩa VM, và VM được giữ tắt sau deadline. Vì vậy chưa báo cáo hiệu ứng factorial hoặc kết luận OOM cho sha11 và stringsearch1.

C03 thay chính sách ngưỡng của A1. Adapter A0 production lịch sử đã dùng offset, nên A0 cần so sánh D12 trên miền chung. Việc chọn ngưỡng A0 theo thư viện Stage 2 là câu hỏi riêng.

Tổng đợt chốt có 10 hướng S ở trạng thái PARTIAL và 3 hướng S đã có trong V1. Còn 27 S và 75 A chưa bắt đầu. 0/40 S, 0/75 A hoàn thành đủ gate. Chưa có lượt production hoặc xếp hạng. K01 chưa có ứng viên đóng băng để đưa vào kết quả.
