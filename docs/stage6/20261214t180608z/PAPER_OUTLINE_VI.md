# Đề cương bài báo khoa học dự kiến (`PAPER_OUTLINE_VI`)

## Tên đề tài dự kiến
**Factorized Data-Preservation and Localized Register-Conflict Refinement for Exact SAT-Based CGRA Modulo Scheduling**

## 1. Tóm tắt đóng góp chính (Abstract & Contributions)
1. **Phát hiện nút thắt bộ nhớ trong SAT-MapIt:** Chứng minh thực nghiệm trên cgroup v2 (`8 GiB`) rằng nguyên nhân gây tràn bộ nhớ ở các đồ thị lớn (`sha11`, `gsm1`, `stringsearch1`) nằm ở biểu diễn tường minh điều kiện bảo toàn dữ liệu xuyên chu kỳ (hàng triệu mệnh đề 4-literal được dựng trong RAM trước khi nạp vào SAT solver).
2. **Mã hóa nhân tử hóa `occ[pe, cycle]` kết hợp phát trực tiếp (`D14 + D21 + K01`):** Thay cụm mệnh đề cặp-writer tường minh bằng định nghĩa hướng xuôi `[-writer, occ[pe, cycle]]` và mệnh đề phủ định `[-src, -dst, -occ[pe, cycle]]`, chứng minh tương đương thỏa mãn trên biến chính (`CODEX_P2.md`) và loại bỏ hoàn toàn OOM trên `sha11`.
3. **Cắt xung đột phân bổ thanh ghi cục bộ (`G05`):** Rút gọn clause chặn từ toàn bộ ánh xạ xuống đúng tập producer cần thanh ghi trung gian, consumer cùng PE và writer xen giữa trên PE thất bại `pe*`, bảo toàn tính đúng đắn tuyệt đối dưới hợp đồng `M_abstract`.
4. **Cộng hưởng thu hẹp miền có tính hồi quy (`S1`) và chính sách thích nghi CEGAR (`D17/I08 + K10`):** Giảm horizon `sha11` từ `88` xuống `35`, rút thời gian giải `sha11` xuống dưới `1.0s` (`56.2 MiB`) hoặc chọn chế độ CEGAR để đạt đỉnh RAM `31.1 MiB`.

## 2. Cấu trúc bài báo theo chuẩn DAC / ICCAD / ACM TACO
1. **Section I — Introduction:** Bài toán CGRA modulo scheduling, giới hạn của SAT-MapIt gốc khi mở rộng đồ thị lớn (`OOM > 8 GiB`), tóm tắt 4 đóng góp và bảng kết quả nổi bật trên `sha11`/`gsm1`.
2. **Section II — Background & Problem Contract:** Định nghĩa chính thức mô hình Pre-RA (`A0`) và Full-RA (`A1` theo `M_abstract`), phép gấp thời gian `(pe, cycle, iteration)` và quy tắc bảo toàn dữ liệu Fig. 6.
3. **Section III — Exact Domain Tightening & Symmetry Reduction (S1):**
   - Công thức Bellman-Ford chu trình hồi quy `B05` và lan truyền khoảng thời gian khả dĩ `C01/C02/C04`.
   - Theorem 1 (Tính đầy đủ của horizon rút gọn và bất biến neo đối xứng torus `C10`).
4. **Section IV — Factorized Data-Preservation & Streaming CNF (S2):**
   - Theorem 2 (Equisatisfiability của `occ[pe, cycle]` một chiều trong miền chính, bao gồm trường hợp nhiều writer và `II=1`).
   - Chiến lược Hybrid AMO (`D09`), Lazy C3 CEGAR (`D17/I08`) và Streaming CNF (`K01`).
5. **Section V — Localized RA Conflict Refinement & Solver Coupling (S3):**
   - Theorem 3 (Tính đúng đắn của localized cut `G05` dưới đồ thị xung đột `M_abstract` và quy tắc không phát cut khi `TIMEOUT`/`UNKNOWN`).
   - Thuật toán tìm `II` tối ưu kết hợp giữ trạng thái solver (`G04`) và chứng chỉ cận dưới (`B02`).
6. **Section VI — Experimental Evaluation:**
   - Thiết lập môi trường cô lập Linux cgroup v2 (`8 GiB`, `swap=0`, `CPU 0`), đối chiếu chéo bởi validator độc lập (`VALID_PRE_RA_WITNESS`, `VALID_M_ABSTRACT_RA_WITNESS`).
   - Kết quả Screen-R1 (60 lượt) và V2-Confirm (113 lượt hoàn tất Round 1 trước dừng VM, cộng batch nối tiếp hoàn chỉnh 3 vòng).
   - Phân tích nút thắt `sha11`, Ablation 7 biến thể trên 16 khối khớp, và thực nghiệm mở rộng holdout/cohort (`R`, `H`, `I/J`, `M`).
7. **Section VII — Physical Extensions & Threats to Validity:** Mô hình phần cứng cụ thể `L01–L03` (`PHYSICAL_PARTIAL`), giới hạn chuyển giao sang assembly thực, và các điểm cần hoàn thiện ở Stage 7.
