# SAT-MapIt Stage 6

Các mục từ Kết quả và phạm vi đến Tái lập ghi checkpoint chẩn đoán cục bộ đầu tiên. Kết quả đợt tiếp tục trên Linux nằm ở phần cuối và trong resume/RESULTS_VI.md.

## Kết quả và phạm vi

Stage 6 xác nhận có thể giảm số mệnh đề trong hai thử nghiệm giữ nguyên II và giảm chi phí tính cận chu trình trên đồ thị dày. Ba hướng B05, D11, D12 đã qua review độc lập trong phạm vi thuật toán thành phần. Chưa có phép đo đạt chuẩn production, ma trận ALL18 hay xếp hạng tổng hợp.

| Bằng chứng | Kết quả |
|---|---|
| Danh mục nghiên cứu | 115 mã duy nhất, 40 S và 75 A |
| Hoàn thành theo đủ gate | S 0/40, A 0/75 |
| Regression V1 mặc định | 256/256 pass với revision tác giả mà test lịch sử yêu cầu |
| Kiểm tra hướng S | B05, C03, D11, D12 và nhóm L01–L03 |
| Production trên VM | 0 lượt |
| Trạng thái VM | TERMINATED, xác nhận qua Compute Engine |

## Bài toán và mô hình

Đồ thị luồng dữ liệu DFG mô tả các phép toán và giá trị truyền giữa chúng. Bộ ánh xạ chọn phần tử xử lý PE và thời điểm cho mỗi nút. II là khoảng cách tính theo chu kỳ giữa hai lần lặp liên tiếp. Với latency đơn vị và PE đồng nhất, cận đầu tiên là mII = max(1, ⌈N/PE⌉, RecMII).

**Sơ đồ 1.** DFG và CGRA → cận II → miền ứng viên → C1/C2/C3 → SAT → kiểm chứng witness → cấp phát thanh ghi nếu dùng A1.

C1 chọn đúng một ứng viên mỗi nút. C2 giới hạn chỗ trên từng cặp PE và pha modulo II. C3 kiểm tra độ trễ, kết nối có hướng và bảo toàn dữ liệu. Với cạnh u → v có distance d, độ trễ tuyệt đối là Δ = tᵥ − tᵤ + d·II. V1 yêu cầu 1 ≤ Δ ≤ II. Cạnh khác PE cần liên kết trực tiếp. Khi chờ qua nhiều chu kỳ, thao tác tại PE nguồn không được ghi đè ở các pha nghiêm ngặt giữa phát và nhận.

A0 dùng hợp đồng ánh xạ trừu tượng trước RA. A1 thêm bộ cấp phát M_abstract và thử lại ở cùng II khi một witness bị chứng minh bất khả thi về thanh ghi. Original có bộ kiểm tra và quy tắc phần cứng khác, bao gồm căn pha lệnh nhánh. Lite là đối chứng ngoài cho PreRA. Tài liệu chính trình bày luồng này ở Figure 4 và §§4.1–4.3, với công thức mII ở Eq. (2). [SAT-MapIt JETC](https://arxiv.org/html/2402.12834v2)

## B05 — Cận chu trình bằng thư giãn cạnh

Với II = k, gán trọng số 1 − k·d cho từng cạnh. Chu trình có tổng trọng số dương đồng nghĩa tổng latency yêu cầu vượt quá k lần tổng distance. Kiểm tra cập nhật bằng Bellman–Ford dạng cực đại rồi tìm nhị phân trong [0, N]. Mọi chu trình đơn có nhiều nhất N cạnh và tổng distance ít nhất 1 theo hợp đồng. Tính đơn điệu này áp dụng cho ràng buộc chu trình. Search ánh xạ vẫn thử II tuần tự. Độ phức tạp xấu nhất O(N·E·log N), với O(N + E) bộ nhớ.

Ví dụ chu trình ba cạnh có distance (0, 0, 1) cho tổng trọng số 3 − k. Khi k = 2 còn chu trình dương. Khi k = 3 tổng bằng 0 và cận được thỏa. Cách dùng tìm kiếm tham số với kiểm tra chu trình đã có trong tài liệu thuật toán. [EPFL §7.6](https://www.epfl.ch/labs/disopt/wp-content/uploads/2018/09/lecture.pdf#page=93)

| Đồ thị | Liệt kê µs | Thư giãn µs |
|---|---:|---:|
| bit-count1 | 12,46 | 11,29 |
| reverse-bits1 | 17,42 | 13,96 |
| gsm1 | 31,00 | 53,46 |
| stringsearch1 | 24,04 | 34,46 |
| sha-transform1 | 36,50 | 84,54 |
| sha11 | 96,33 | 135,54 |
| Có hướng đầy đủ, 9 nút | 128.730,50 | 88,25 |

Bảng ghi trung vị 9 lượt cặp luân phiên trên Mac, chỉ đo hàm tính RecMII. Cận khớp trên cả 9 đồ thị. Đồ thị dày làm số chu trình đơn tăng mạnh, trong khi phương pháp mới quét cạnh. Chi phí quét lại và tìm nhị phân có thể vượt chi phí liệt kê khi ít chu trình. Phép đo chưa bóc tách các nguồn chi phí đó. Review độc lập kiểm 19.768 đồ thị vét cạn, 1.000 đa đồ thị có seed và 45 ca đi qua API minimum-II. Ứng viên chưa trích xuất chứng chỉ chu trình và chưa có tối ưu quét theo SCC.

## C03 — Miền thời gian và ngưỡng V1

Ở II = 3, R = 4, torus 4×4, hai ca đều có nghiệm theo A1. V1 chọn legacy ở cả hai ca vì tích H·N·PE ≤ 20.000. Ép legacy tái tạo đúng số mệnh đề của mặc định. Ép offset thay đổi miền ứng viên, giữ encoder và bộ giải.

| Đồ thị | Horizon legacy → offset | Biến sơ cấp | Mệnh đề legacy → offset |
|---|---:|---:|---:|
| bit-count1 | 21 → 9 | 2.016 → 448 | 1.491.973 → 67.477 |
| reverse-bits1 | 31 → 12 | 4.464 → 880 | 6.909.247 → 255.471 |

Giảm tương ứng 95,5% và 96,3% mệnh đề. Đây là đối chiếu kích thước CNF chính xác cho hai cấu hình. Thời gian và RSS chỉ là số chẩn đoán một lượt trên Mac. Ép offset dùng primitive sẵn có. Kết luận về đổi chính sách mặc định cần ca khó, ca UNSAT, kiểm chứng độc lập và đo ghép cặp trên VM.

## D11 và D12 — Thay cách mã hóa C3

Với ứng viên nguồn x, D11 cấm từng cặp không hợp lệ bằng ¬x ∨ ¬y. D12 thay các cấm đó bằng một mệnh đề ¬x ∨ ⋁y hợp lệ. C1 bảo đảm đúng một y được chọn, nên hai cách biểu diễn cùng quan hệ ở mức biến sơ cấp. Cả hai giữ ràng buộc ba literal ¬x ∨ ¬y ∨ ¬w cho từng writer w làm hỏng dữ liệu ở giữa. D12 hai chiều bổ sung điều kiện ngược và đã được kiểm phép chiếu trên miền nhỏ.

| Đồ thị tại II = 3 | C3 V1 | C3 D11 | C3 D12 | Kết quả tại chỗ |
|---|---:|---:|---:|---|
| bit-count1 | 64.391 | 66.192 | 37.456 | 3 witness A0 hợp lệ |
| reverse-bits1 | 245.850 | 260.080 | 166.176 | 3 witness A0 hợp lệ |
| gsm1 | — | 1.931.520 | 1.421.184 | V1 timeout 25 s, D11 và D12 solver báo UNSAT |

So sánh C3 dùng cùng miền offset để cô lập encoding. D12 bỏ 6.048 và 13.120 biến phụ C3 trên hai ca dễ. D11 tăng số mệnh đề ở cả hai ca, dù bỏ cùng số biến phụ. Reviewer đối chiếu 55.152 phép gán và 37 trường hợp vi phạm chỉ do bảo toàn dữ liệu. Trong ca gsm1, timeout của V1 là quan sát cục bộ. Hai kết quả UNSAT là trạng thái solver ở fixed II, chưa có chứng chỉ UNSAT độc lập hoặc minh chứng thời gian trên VM.

## ISA và bằng chứng lịch sử

Probe đọc witness bit-count1 Original ở II = 4 và thay từng dòng. Validator chấp nhận cả năm biến thể gồm R999, bỏ lệnh nạp, sửa hằng thành 999, đổi nguồn ROUT sang ZERO, và đảo BNE thành BEQ. Điều này chứng minh validator hiện tại có thể chấp nhận các lỗi đích, nguồn và điều khiển. Hạ phạm vi sử dụng chứng nhận này xuống PHYSICAL_PARTIAL. Các log Stage 5 được giữ nguyên.

Ledger lịch sử ghi 215 dòng, 139 MAPPED, 6 OOM và 70 NOT_RUN. Đối chiếu lại 574 tham chiếu có đường dẫn và hash trong chỉ mục remediation, tất cả khớp. Cả 42 tệp vai trò native của sáu đồ thị trên Original khớp hash từ chỉ mục Lite. Kết quả này xác minh tệp đầu vào, chưa chứng minh hai mapper có cùng ngữ nghĩa. Chênh II 4 của Original với II 3 của Research ở bit-count1 FullRA thuộc hai hợp đồng khác nhau. Tỷ số thời gian lịch sử chưa đạt điều kiện dùng làm speedup cho Stage 6.

## Điều kiện trước benchmark chính thức

Runner Stage 5 có kiểm tra memory.max, swap, process cleanup và deadline. Hồ sơ runner cũng ghi chưa nghiệm thu production và chưa có cgroup subtree được delegate cho dispatcher. Phiên này chưa có release Stage 6 hoặc kiểm thử watchdog dừng VM độc lập thành công. VM không được khởi động. Stage 6 ghi trạng thái G0/G5 và giữ hàng đợi production rỗng. Các phép thử cục bộ không dùng cap cgroup 8 GiB.

Cách chấm đã ghi trong hồ sơ xếp hạng. Mọi hướng hiện UNRANKED. D12, C03 và B05 đủ bằng chứng để thiết kế thử nghiệm ghép cặp tiếp theo theo từng phạm vi. Chưa có dữ liệu ablation kết hợp, thang lớn hoặc novelty hệ thống.

## Tái lập và đọc dữ liệu

Mở START_HERE_VI.md để đi đến registry, từng hướng, bằng chứng và workbook. REPRODUCE.md ghi các revision và lệnh. Thời điểm xác nhận VM cùng ID nằm trong VM_SHUTDOWN_REPORT.md. SHA256SUMS liệt kê digest tại mốc lưu.

## Kết quả sau khi tiếp tục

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

Bằng chứng VM và giới hạn

Linux fixture chạy thành công trong 5,842 giây. Log trên đĩa persistent có đường dẫn `~/CGRA-Research/staging/stage6-resume-infra.integration.log` và SHA-256 `e4c977462d4d5406f708a7b4d2e26b5f6900e6f23b3a6b16eae430e8433412fe`.

Batch chẩn đoán ghi tại `~/CGRA-Research/results/stage6-resume/a1-factorial-01/`, có log điều phối `a1-factorial-01.log`. Trước khi mất phiên Console đã thấy terminal RESULT của bit-count1 với cả 4 biến thể và reverse-bits1 với combined, D12, C03. RESULT cho biết adapter đã xuất JSON. Bản sao local chưa kiểm tra witness và số đo trong các JSON đó. Dữ liệu chưa thu hồi được giữ trên đĩa VM, và VM được giữ tắt sau deadline. Vì vậy chưa báo cáo hiệu ứng factorial hoặc kết luận OOM cho sha11 và stringsearch1.

C03 thay chính sách ngưỡng của A1. Adapter A0 production lịch sử đã dùng offset, nên A0 cần so sánh D12 trên miền chung. Việc chọn ngưỡng A0 theo thư viện Stage 2 là câu hỏi riêng.

Tổng đợt chốt có 10 hướng S ở trạng thái PARTIAL và 3 hướng S đã có trong V1. Còn 27 S và 75 A chưa bắt đầu. 0/40 S, 0/75 A hoàn thành đủ gate. Chưa có lượt production hoặc xếp hạng. K01 chưa có ứng viên đóng băng để đưa vào kết quả.
