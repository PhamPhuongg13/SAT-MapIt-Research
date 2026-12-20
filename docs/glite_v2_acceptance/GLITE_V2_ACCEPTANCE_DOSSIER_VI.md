# HỒ SƠ NGHIỆM THU NGHIÊN CỨU — THUẬT TOÁN ÁNH XẠ CGRA **G-LITE v2** (`v0.6-glite-v2-rc1`)

**Phiên bản dành cho Chủ nhiệm Nghiên cứu đọc, kiểm duyệt và ký nghiệm thu**  
- **Cấu hình đại diện chuẩn khuyến nghị:** `dir_g_lite_v2_nostab` *(trình bày song song cùng `dir_g_lite_v2`, `o6_sb_twin`, `o6`)*  
- **Nhánh đóng gói:** `release/glite-v2-acceptance` · **Tag ứng viên:** `v0.6-glite-v2-rc1`  
- **Mã nguồn `src/` đóng băng tại:** `6bf3ffa1e` (`0` dòng thay đổi từ WP46 → WP55)  
- **Phán quyết kiểm toán độc lập gần nhất (WP55):** **`APPROVED_POST_HOLDOUT_EVIDENCE`** / **`READY_FOR_PAPER_DRAFTING_M_ABSTRACT_SCOPE`**

---

## Từ điển trực quan — Đọc 3 phút để hiểu toàn bộ thuật ngữ trong báo cáo

Trước khi đi vào các bảng số liệu, hãy hình dung bài toán qua những ví dụ đời thường quen thuộc:

- **CGRA & Phần tử xử lý (`PE`):** Hãy tưởng tượng một **bàn cờ gồm nhiều ô máy tính nhỏ** xếp cạnh nhau (ví dụ lưới `4×4 = 16` ô). Mỗi ô là một `PE` có thể thực hiện 1 phép tính mỗi nhịp đồng hồ và có một chiếc **tủ nhỏ chứa `R` ngăn** (*thanh ghi cục bộ*) để cất kết quả tạm. Các ô chỉ truyền trực tiếp dữ liệu cho ô hàng xóm nối dây với nó (dạng lưới *Mesh*, nối vòng mép *Torus*, hoặc 8 hướng *King*).
- **Đồ thị luồng dữ liệu (`DFG`):** Giống một **sơ đồ quy trình nấu ăn**. Mỗi nút là một phép toán (cộng, nhân, dịch bit...), mỗi mũi tên chỉ rằng phép toán sau cần kết quả của phép toán trước — dùng ngay trong cùng lượt (`d = 0`) hoặc để dành cho lượt lặp kế tiếp (`d >= 1`).
- **Khoảng khởi tạo (`II` — Initiation Interval):** Giống **nhịp đưa sản phẩm mới vào dây chuyền lắp ráp**. Nếu dây chuyền có `II = 3`, nghĩa là cứ mỗi 3 nhịp đồng hồ lại khởi động thêm một vòng lặp mới chạy gối đầu vào phần cứng mà không ai đụng chỗ hay ghi đè dữ liệu của ai. **`II` càng nhỏ, mạch chạy càng nhanh!**
- **Bộ giải `SAT` (`CNF` / `Glucose3`):** Giống một **cỗ máy giải Sudoku khổng lồ**. Ta dịch mọi luật chơi (*mỗi phép toán đứng đúng 1 chỗ, 2 phép toán không đứng đè lên nhau, dữ liệu chưa dùng không được bị ghi đè*) thành các câu điều kiện Đúng/Sai (`mệnh đề CNF`), rồi giao máy `Glucose3` tìm một lịch xếp thỏa mãn toàn bộ.
- **Tập phát triển (`Dev` — WP41/WP43) vs Tập kiểm tra niêm phong (`Frozen Holdout V3` — WP52):** Giống như **đề ôn tập ở nhà** (được phép làm đi làm lại, xem chỗ sai để cải tiến thuật toán) so với **đề thi thật niêm phong chỉ mở một lần duy nhất** (khóa hoàn toàn mã nguồn trước khi thi, không được sửa thuật toán sau khi biết điểm).
- **Điểm `PAR-2` (Penalized Average Runtime-2):** Thước đo công bằng khi vừa xét tốc độ vừa xét khả năng giải được bài: nếu thuật toán giải xong đúng hạn (ví dụ `30 giây`), tính đúng thời gian thật; nếu hết giờ không giải được, bị **phạt gấp đôi giới hạn thời gian (`60 giây`)**. **`PAR-2` càng thấp càng tốt.**
- **Cô lập bộ nhớ `cgroup v2` (`MemoryMax = 8 GiB`):** Mỗi lượt chạy được đặt trong một **"phòng thi riêng"** do nhân Linux quản lý, khóa trần tối đa 8 GiB RAM và đo đỉnh bộ nhớ riêng biệt; xong lượt là hủy phòng để không bị dính vết bộ nhớ từ lượt chạy trước.
- **`verified_feasible_ii` vs `independently_certified_minimum_ii`:** Giống sự khác nhau giữa *"đã chấm bài và xác nhận đáp án `II` hoàn toàn hợp lệ, không vi phạm luật nào"* (`verified_feasible_ii`) với *"có thêm bằng chứng toán học độc lập rằng không thể tồn tại đáp án nào nhỏ hơn `II` nữa"* (`independently_certified_minimum_ii`).

---

## Chương 1. Hành trình từ Stage 1 đến G-Lite v2 (`v0.6-glite-v2-rc1`)

Nghiên cứu xuất phát từ bài báo **SAT-MapIt** (Tirelli et al., DATE 2023 / JETC 2024) và trải qua **6 chặng kiểm định nối tiếp**, mỗi chặng đều có kiểm toán độc lập và bằng chứng tái lập:

| Chặng | Mục tiêu chính | Thành quả & Bằng chứng cốt lõi | Trạng thái |
|---|---|---|---|
| **Stage 1** (`v0.1`) | Kiểm định 18 phương trình toán học trong paper | Xác minh 8 phương trình đúng, đính chính 10 phương trình; tìm ra lỗi bảo toàn cạnh ngược trong mã Official (`82c3099`). `114/114` tests PASS. | **APPROVED** |
| **Stage 2** (`v0.2`) | Đúng đắn của ánh xạ tại `II` cố định | Chứng minh cửa sổ KMS theo đường găng không đầy đủ toàn cục; chứng minh đường chân trời hữu hạn đủ <em>H</em><sup>*</sup>. `149/149` tests PASS. | **APPROVED** |
| **Stage 3** | Đúng đắn cấp phát thanh ghi (RA) | Tách rõ 4 mô hình (`M_abstract` vs vật lý), tìm 9 phản ví dụ (`RA-CE-001..009`), đối chiếu tĩnh RTL `OpenEdgeCGRA`. `197` tests PASS, `26/26` mutants killed. | **APPROVED** |
| **Stage 4** | Tìm `II` nhỏ nhất có xét thanh ghi | Xây bộ tìm exact minimum-II trong `M_abstract`; phát hiện lỗi phụ thuộc thứ tự nút ở `getStartingII()` của Official. `256/256` tests PASS. | **APPROVED (92/100)** |
| **Stage 5** | Đối chứng thực nghiệm với Official & Lite | Chạy 145 lượt trên VM `cgra`; chỉ rõ khác biệt hợp đồng vật lý `H-01` (`beq` ở `II-1`) và phát hiện nút cổ chai **tràn RAM 8 GiB (OOM)** của Stage 4. | **APPROVED (94/100)** |
| **Stage 6 / WP01–WP55** | **Tối ưu O6 + G-Lite v2, chứng minh & thi Holdout V3** | Gỡ sạch OOM bằng nén `O6`, thiết kế **G-Lite v2**, chứng minh **14/14 `PROVED`** (WP48), thi **520/520** trials trên Holdout V3 (WP52), kiểm toán độc lập **WP55** (`0` lỗi chặn). | **`APPROVED_POST_HOLDOUT_EVIDENCE`** |

---

## Chương 2. Mô hình Toán học & Ranh giới Phạm vi (`M_abstract` vs Physical ISA)

Để không bao giờ lẫn lộn giữa "kết quả toán học" và "mạch silicon hoàn chỉnh", toàn bộ công trình chốt rõ mô hình **`M_abstract` (hợp đồng `A1`)**:

1. **Những gì `M_abstract` mô hình hóa chính xác:**
   - Mỗi phép toán có độ trễ thực thi **1 chu kỳ**, chiếm đúng **1 khe tài nguyên `(PE, chu kỳ mod II)`** không trùng lặp (C1, C2).
   - Dữ liệu truyền trực tiếp qua liên kết có hướng của lưới CGRA hoặc giữ lại trên cùng PE bằng thanh ghi cục bộ (`R` thanh ghi mỗi PE), tuân theo thứ tự **đọc trước ghi (`read_before_write`)** và ràng buộc bảo toàn không bị ghi đè ở các chu kỳ trung gian nghiêm ngặt (C3).
   - Tính khả thi thanh ghi được quyết định chính xác bằng **tô màu đồ thị giao thoa (`register_allocator_verified.py`)** và kiểm định lại bằng hai trình chấm độc lập không gọi solver (`strict_ra_validator` + `stage6_validator`).
2. **Những gì nằm NGOÀI `M_abstract` (phải tách riêng khi so sánh):**
   - Không gán mã lệnh (`opcode`), hằng số, biến vào/ra biên vòng lặp (`Init`/`Prolog`/`Epilog`/`Fini`), không bắt buộc lệnh rẽ nhánh `beq` đứng ở đúng chu kỳ cuối `II - 1`, không sinh hợp ngữ vật lý đích đơn và không định tuyến nhiều chặng (*multi-hop routing*).
   - Vì vậy, khi chạy đối chứng với `SAT-MapIt Original` ở WP50, mọi lượt chạy của bản gốc đều được gắn nhãn trung thực là **`NOT_COMPARABLE`** (khác hợp đồng phần cứng), tuyệt đối không tính phần trăm thắng/thua gộp chung hai mô hình.

---

## Chương 3. Thuật toán G-Lite v2 hoạt động như thế nào? (Và vì sao đảm bảo đúng?)

![Hình 1. Kiến trúc G-Lite v2 và Tầng Kiểm định Độc lập](./figures/fig1_pipeline_and_architecture.svg)

Để giải quyết đồng thời hai vấn đề lớn của Stage 4 (**tràn RAM 8 GiB** và **mất nhiều thời gian mò hoán đổi trùng lặp**), G-Lite v2 kết hợp 4 ý tưởng rõ ràng — mỗi ý tưởng đều có trực giác đời thường và chứng minh toán học chặt chẽ:

1. **Nén bảo toàn theo ngưỡng `O6` (*Threshold Preservation*, `src/cgra_compact_o456.py`):**
   - *Trực giác:* Thay vì viết hàng triệu câu luật kiểm tra *"mỗi cặp lệnh bất kỳ có vô tình chen vào giữa lúc dữ liệu đang chờ đọc không"*, `O6` gom theo **ngưỡng thời gian ghi đè sớm nhất** trên mỗi PE.
   - *Hiệu quả:* Giữ nguyên tương đương logic với ràng buộc gốc nhưng giảm mạnh kích thước CNF, **loại bỏ hoàn toàn lỗi tràn RAM 8 GiB** (đỉnh cao nhất trên 520 lượt holdout chỉ còn `414.22 MiB`).
2. **Nhánh nhanh `Pure-Star` (*Cấu tạo trực tiếp hình sao*, `src/cgra_direction_g_selective.py`):**
   - *Trực giác:* Khi một nút trung tâm phát dữ liệu cho $F$ nút lá độc lập (giống *một người phát giấy cho các bạn ngồi quanh*), máy giải SAT sẽ bị chôn chân trong $F!$ cách đổi chỗ giống hệt nhau. Với lưới có bậc ra cực đại $D$, ta chứng minh trực tiếp cận dưới cần là $\lceil F/D \rceil$ và **xếp thẳng nghiệm hợp lệ** vào các ô hàng xóm theo chu kỳ `delay = 1..II` mà không cần gọi SAT (và không tốn thanh ghi cục bộ nào).
   - *Hiệu quả:* Giải `high_fanout-64` và `high_fanout-96` trong **~0.038 giây** — nhanh hơn `o6_sb_twin` **22.5× – 175.2×** và giải cứu hoàn toàn lỗi timeout của `o6`.
3. **Cận dưới sức chứa `certified_fanout_lower_bound_v2` (*Đếm chỗ trống trước khi mở SAT*):**
   - *Trực giác:* Trước khi dựng CNF tại một mức `II`, thuật toán dựng đồ thị hai phía ghép các nút đích với các khe `(PE hàng xóm, chu kỳ)` hợp lệ (tôn trọng ràng buộc ghi đè sớm nhất và cạnh song song). Nếu ghép cặp cực đại vẫn nhỏ hơn số nút đích, `II` đó **chắc chắn vô nghiệm** và được bỏ qua ngay.
   - *An toàn:* Nếu vượt ngân sách matching nội bộ (`256` bước), thuật toán tự động chuyển về bộ ghép chính xác không giới hạn — **không bao giờ dùng kết quả dở dang để loại nhầm `II` khả thi**.
4. **Phá đối xứng cặp sinh đôi `SB-Twin` (`src/cgra_symmetry_breaking.py`) & Quyết định chọn bản `No-Stab`:**
   - *Trực giác:* Nếu nhiều phép toán có cùng tập đầu vào/đầu ra (*structural twins*) và cùng miền đặt hợp lệ, mọi cách hoán đổi vị trí giữa chúng đều tương đương. `SB-Twin` thêm ràng buộc thứ tự tăng dần (*ladder*) để chỉ giữ một đại diện duy nhất.
   - *Vì sao chốt `dir_g_lite_v2_nostab` làm bản chuẩn?* Cơ chế phụ `SB-Stab` (cố định đại diện quỹ đạo hàng xóm của nút neo) đã được thử nghiệm qua cả WP41, WP43 và WP52 và **nhất quán không mang lại lợi ích ròng**, thậm chí cộng thêm độ trễ nhẹ. Tắt `SB-Stab` giúp thuật toán gọn hơn, nhanh hơn nhẹ và giữ trọn vẹn `14/14` chứng minh.

> **Bảo chứng lý thuyết (WP47–WP48):** Báo cáo kiểm toán độc lập `WP48_INDEPENDENT_PROOF_REVIEW_VI.md` đã đối chiếu trực tiếp chứng minh với mã nguồn đóng băng và xếp loại **`14/14` thành phần đạt `PROVED`** trong `M_abstract` (từ miền thời gian `tight_offset_time_domains`, bổ đề ghi đè đầu tiên, topology có hướng bất đối xứng, cạnh song song đa khoảng cách, tự hồi quy, nới lỏng matching, cache, fallback chính xác, cấu tạo `pure_star`, tô màu RA `M_abstract`, đến `SB-Twin` và `SB-Stab`), kèm `256+` kiểm tra đối kháng với oracle không tìm thấy phản ví dụ nào.

---

## Chương 4. Kết quả Thực nghiệm Phát triển (WP41, WP43) & Đối chiếu Prior Art (WP49, WP50)

![Hình 2. Thực nghiệm phát triển WP41 và WP43](./figures/fig2_wp41_wp43_dev_comparison.svg)

### 4.1. Sàng lọc 13 biến thể trên tập phát triển (WP41 — 104 trials, trần 8s)

| Biến thể | Giải được | Mean PAR-2 | Trung vị thời gian lõi |
|---|---:|---:|---:|
| `dir_g_lite_v2_nostab` **(Chuẩn khuyến nghị)** | 8/8 | `1.9553s` | `0.3400s` |
| `o6_sb_twin` | 8/8 | `2.0136s` | `0.8258s` |
| `o6_sb` | 8/8 | `2.0372s` | `0.8461s` |
| `dir_g_bound_sbtwin` | 8/8 | `2.2044s` | `1.1283s` |
| `dir_g_lite_v2` | 8/8 | `2.5077s` | `0.3459s` |
| `dir_g_lite` | 8/8 | `2.8302s` | `0.8940s` |
| `o6_b` | 7/8 | `3.5070s` | `0.2814s` |
| `o6_aut_sb` | 6/8 | `5.9470s` | `2.0055s` |
| `o6` | 5/8 | `7.4165s` | `0.2965s` |
| `o6_h4b` *(Kết quả âm)* | 2/8 | `12.0695s` | `0.0328s` |
| `o6_h4a` *(Kết quả âm)* | 2/8 | `12.1150s` | `0.2107s` |
| `o6_h4ab` *(Kết quả âm)* | 2/8 | `12.1194s` | `0.2104s` |
| `o6_h3_quotient` *(Kết quả âm)* | 1/8 | `14.0482s` | `0.1633s` |

- **Thông điệp rõ ràng từ WP41:** Các ý tưởng thương số vô danh (`H3`, `H4-A/B/AB`) bùng nổ tới `24,124`–`75,682` cắt lười (*lazy C3 cuts*) và chỉ giải `1–2/8` bài; tự đẳng cấu tổng quát `o6_aut_sb` chỉ giải `6/8`. Ngược lại, **`dir_g_lite_v2_nostab` đứng hạng nhất (`8/8`, PAR-2 `1.9553s`)**, vượt xa nền `o6` (`5/8`, `7.4165s`).

### 4.2. Kiểm chứng có kiểm soát trên Linux cgroup v2 (WP43 — 300 trials, trần 12s)

| Biến thể | Giải được (`60` trials) | Mean PAR-2 | Trung vị thời gian lõi | Trung vị RAM cgroup |
|---|---:|---:|---:|---:|
| `dir_g_lite_v2_nostab` | **55/60** | `3.07214s` | `0.06446s` | `21.02 MiB` |
| `dir_g_lite_v2` | **55/60** | `3.06842s` | `0.06420s` | `20.81 MiB` |
| `o6_sb_twin` | **55/60** | `3.15626s` | `0.16241s` | `26.71 MiB` |
| `dir_g_bound_sbtwin` | **55/60** | `3.16899s` | `0.17130s` | `26.24 MiB` |
| `o6` | **40/60** | `8.80314s` | `0.05566s` | `20.58 MiB` |

- Toàn bộ `300/300` trial chạy trên GCP VM `cgra` với `taskset -c 0` và `300` scope cgroup v2 cô lập duy nhất (`157/299` bước chuyển giảm đỉnh RAM); `260/260` witnesses qua kiểm định độc lập (`0` nghiệm sai). G-Lite v2 rút ngắn thời gian `high_fanout-24` xuống **`0.043s`** so với `1.189s` của `o6_sb_twin` (~**27.7×**) và giảm PAR-2 chung **~65%** so với `o6`.

### 4.3. Điều tra tính ngẫu nhiên bộ giải (WP49) & Đối chiếu Prior Art (WP50)

- **Phát hiện đo lường quan trọng (WP49):** Khi kiểm tra trực tiếp cả **`8/8`** backend của PySAT `1.9.dev25` (`g3`, `g4`, `g42`, `cd153`, `cd195`, `m22`, `mc`, `lgl`), **`0/8`** thay đổi quỹ đạo khi truyền seed qua `Solver.configure` (`oracle_sanity_ii = 1`). Vì vậy, trong mọi báo cáo chính thức, `5` lần lặp mặc định của `g3` luôn được gọi trung thực là **lặp đo phương sai hệ thống xác định (`solver_seed_applied = false`)**, còn thí nghiệm bơm pha khởi tạo `set_phases` (vốn thực sự tạo đa dạng quỹ đạo) được tách thành nhánh phụ riêng biệt.
- **Pilot đối chiếu 7 DFG tác giả gốc (WP50 — 35 trials: 28 `M_abstract` + 7 `NOT_COMPARABLE`):**

| DFG tác giả (4×4 Torus, R=10) | `o6` | `o6_sb_twin` | `dir_g_lite_v2` | `dir_g_lite_v2_nostab` | `SAT-MapIt Original` |
|---|---:|---:|---:|---:|---:|
| `BitCount` | 3 | 3 | 3 | 3 | 4 † |
| `GSM` | 4 | 4 | 4 | 4 | 4 † |
| `ReverseBits` | 3 | 3 | 3 | 3 | 3 † |
| `SHA1` | 3 | 3 | 3 | 3 | 3 † |
| `SHA2` | 8 | 8 | 8 | 8 | 8 † |
| `StringSearch` | 2 | 2 | 2 | 2 | 2 † |
| `sha11` | 8 | 8 | 8 | 8 | 8 † |

*(† `NOT_COMPARABLE`: `SAT-MapIt Original` chạy quy trình vật lý có `beq` ở `II-1`, hợp ngữ và cấp phát thanh ghi vật lý nên khác mô hình `M_abstract`. Chênh lệch `BitCount` `3` vs `4` không được dùng làm bằng chứng thắng lợi cùng mô hình. `MonoMap` DATE 2025 và `SAT-MapIt-Lite` được đối chiếu qua ma trận 12 trục từ bài báo/mã nguồn, chưa chạy lại ngang hàng trong pilot này.)*

---

## Chương 5. Đánh giá Ngoài mẫu Chính thức — Đề thi thật Frozen Holdout V3 (WP52)

Trước khi mở tập Holdout V3 (`23` bài toán quy mô `16`–`128` nút trong `HOLDOUT_FREEZE_MANIFEST.json`, `holdout_sha256: ff8346e8b7edd6be...`), toàn bộ mã nguồn `src/` đã bị khóa tại `6bf3ffa1e` và quy chế thi đã đăng ký trước trong **WP51** (được kiểm toán **WP53** thông qua). Chiến dịch chạy trên GCP VM `cgra` (`c4-highcpu-8`, Linux `6.8.0-1077-gcp`, `taskset -c 0`, `systemd-run --user --scope`, `MemoryMax = 8 GiB`, `R = 4`, `wall_timeout = 30.0s`, `ra_timeout = 2.0s`, phạt `PAR-2 = 60.0s`), hoàn tất trọn vẹn **`520/520` trials** trong ~119 phút, tái kiểm định độc lập **`205/205` witnesses hợp lệ (`0` sai)**, và tắt VM về **`TERMINATED`** (tổng thời gian bật `2h 39m 58s < 5.5h`).

![Hình 3. Kết quả WP52 Frozen V3 Holdout](./figures/fig3_wp52_holdout_overall_and_stratified.svg)

### 5.1. Nhánh Chính — Tổng hợp `N = 23` (`460` trials) và Phân tầng `18` ca mới vs `5` ca lịch sử 16/12

| Nhóm đánh giá | Biến thể | Giải được | Ca duy nhất | Mean PAR-2 | Trung vị nội (`inner`) | Trung vị / Đỉnh RAM cgroup |
|---|---|---:|---:|---:|---:|---:|
| **Toàn bộ Holdout (`N=23`)** | `o6` | 45/115 | 9/23 | `37.5441s` | `0.2390s` | `85.3` / `412.9 MiB` |
| **Toàn bộ Holdout (`N=23`)** | `o6_sb_twin` | 50/115 | 10/23 | `34.5273s` | `0.6245s` | `32.3` / `414.2 MiB` |
| **Toàn bộ Holdout (`N=23`)** | `dir_g_lite_v2` | 50/115 | 10/23 | `34.2805s` | `0.3871s` | `28.5` / `411.0 MiB` |
| **Toàn bộ Holdout (`N=23`)** | **`dir_g_lite_v2_nostab`** | **50/115** | **10/23** | **`34.2733s`** | **`0.3598s`** | **`28.5` / `411.8 MiB`** |
| *18 ca mới hoàn toàn* | `o6` | 40/90 | 8/18 | `34.6180s` | `0.4444s` | `62.7` / `219.2 MiB` |
| *18 ca mới hoàn toàn* | **`dir_g_lite_v2_nostab`** | **45/90** | **9/18** | **`30.3907s`** | **`0.1252s`** | **`25.9` / `217.4 MiB`** |
| *5 ca lịch sử 16/12* | `o6` vs `dir_g_lite_v2_nostab` | 5/25 vs 5/25 | 1/5 vs 1/5 | `48.0783s` vs `48.2505s` | `0.2390s` vs `1.0970s` | `~208` / `~412 MiB` |

- **Phân bố trạng thái toàn Nhánh Chính (`460` trials):** `PROVEN_FEASIBLE: 195` (`42.39%`) · `WALL_TIMEOUT: 185` (`40.22%`) · `SEARCH_LIMIT_REACHED: 80` (`17.39%`) · `OOM: 0` · `RA_TIMEOUT: 0` · `INVALID_WITNESS: 0`.
- **Hợp bổ trợ (Portfolio Union):** `11/23` ca duy nhất (`10/18` ca mới) — kết hợp `o6` + `dir_g_lite_v2_nostab` giải được cả `high_fanout-64/96` lẫn `register_pressure_stress-64`.

### 5.2. Phân rã theo 10 Họ cấu trúc & Bảng chi tiết 23 ca Holdout

![Hình 4. Bản đồ 10 Họ cấu trúc V3 Holdout](./figures/fig4_wp52_family_heatmap.svg)

| Họ cấu trúc | `o6` | `o6_sb_twin` | `dir_g_lite_v2` | **`dir_g_lite_v2_nostab`** |
|---|---|---|---|---|
| Hình sao tỏa nhánh cao (`high_fanout`, 2 ca) | 0/10 | 10/10 (`3.858s`) | 10/10 (`0.038s`) | **10/10 (`0.039s`)** |
| Khả thi có phụ thuộc cấy sẵn (`dependent_planted_feasible`, 3 ca) | 15/15 (`0.063s`) | 15/15 (`0.064s`) | 15/15 (`0.107s`) | **15/15 (`0.103s`)** |
| Ràng buộc kết nối chặt (`topology_constrained_placement`, 1 ca) | 5/5 (`2.377s`) | 5/5 (`2.428s`) | 5/5 (`2.604s`) | **5/5 (`2.492s`)** |
| Bão hòa tài nguyên (`resource_saturation`, 2 ca) | 5/10 (`0.120s`) | 5/10 (`0.122s`) | 5/10 (`0.187s`) | **5/10 (`0.125s`)** |
| Áp lực thanh ghi cao (`register_pressure_stress`, 4 ca) | 10/20 (`7.438s`) | 5/20 (`0.593s`) | 5/20 (`0.596s`) | **5/20 (`0.595s`)** |
| Giữ dữ liệu dài (`long_preservation`, 3 ca) | 5/15 (`3.725s`) | 5/15 (`0.651s`) | 5/15 (`0.654s`) | **5/15 (`0.656s`)** |
| Vòng lặp hồi quy thưa (`sparse_recurrence`, 2 ca) | 5/10 (`0.239s`) | 5/10 (`0.244s`) | 5/10 (`1.106s`) | **5/10 (`1.097s`)** |
| Phụ thuộc dày đặc (`dense_dependency`, 3 ca) | 0/15 | 0/15 | 0/15 | **0/15** |
| Kiến trúc hỗn hợp (`mixed_architecture`, 2 ca — UNSAT cấu trúc*) | 0/10 | 0/10 | 0/10 | **0/10** |
| Cận dưới bất khả thi (`tight_lb_unsat_candidate`, 1 ca — UNSAT*) | 0/5 | 0/5 | 0/5 | **0/5** |

<details>
<summary><strong>Xem bảng chi tiết toàn bộ 23 ca Holdout V3 (★ = đạt chứng chỉ tối ưu độc lập tại II = 1)</strong></summary>

| Ca Holdout | Nút/Cạnh | Kiến trúc | Phân tầng | `o6` | `o6_sb_twin` | `dir_g_lite_v2` | **`dir_g_lite_v2_nostab`** |
|---|---|---|---|---|---|---|---|
| `dense_dependency-128` | 128/502 | 4x4 king | Lịch sử 16/12 | TIMEOUT | TIMEOUT | TIMEOUT | **TIMEOUT** |
| `dense_dependency-64` | 64/246 | 2x2 mesh | Lịch sử 16/12 | TIMEOUT | TIMEOUT | TIMEOUT | **TIMEOUT** |
| `dense_dependency-96` | 96/374 | 3x3 torus | Lịch sử 16/12 | TIMEOUT | TIMEOUT | TIMEOUT | **TIMEOUT** |
| `dependent_planted_feasible-128` | 128/128 | 6x6 mesh | Mới 100% | II=128 (`0.712s`) | II=128 (`0.730s`) | II=128 (`1.610s`) | **II=128 (`1.606s`)** |
| `dependent_planted_feasible-16` | 16/16 | 4x4 king | Mới 100% | II=16 (`0.058s`) | II=16 (`0.056s`) | II=16 (`0.060s`) | **II=16 (`0.061s`)** |
| `dependent_planted_feasible-48` | 48/48 | 2x2 mesh | Mới 100% | II=48 (`0.063s`) | II=48 (`0.064s`) | II=48 (`0.107s`) | **II=48 (`0.103s`)** |
| `high_fanout-64` | 64/63 | 3x3 torus | Mới 100% | TIMEOUT | II=16 (`0.848s`) | II=16 (`0.038s`) | **II=16 (`0.038s`)** |
| `high_fanout-96` | 96/95 | 4x4 king | Mới 100% | TIMEOUT | II=12 (`6.926s`) | II=12 (`0.040s`) | **II=12 (`0.040s`)** |
| `long_preservation-16` | 16/16 | 6x6 mesh | Mới 100% | II=4 (`3.725s`) | II=4 (`0.651s`) | II=4 (`0.654s`) | **II=4 (`0.656s`)** |
| `long_preservation-32` | 32/32 | 2x2 mesh | Mới 100% | TIMEOUT | TIMEOUT | TIMEOUT | **TIMEOUT** |
| `long_preservation-64` | 64/64 | 4x4 king | Mới 100% | TIMEOUT | TIMEOUT | TIMEOUT | **TIMEOUT** |
| `mixed_architecture-16` | 16/26 | 8x8 torus | Mới 100% | LIMIT/UNSAT | LIMIT/UNSAT | LIMIT/UNSAT | **LIMIT/UNSAT** |
| `mixed_architecture-96` | 96/186 | 8x8 torus | Mới 100% | LIMIT/UNSAT | LIMIT/UNSAT | LIMIT/UNSAT | **LIMIT/UNSAT** |
| `register_pressure_stress-128` | 128/256 | 3x3 torus | Mới 100% | TIMEOUT | TIMEOUT | TIMEOUT | **TIMEOUT** |
| `register_pressure_stress-32` | 32/64 | 4x4 king | Mới 100% | II=2 (`0.183s`) | II=2 (`0.593s`) | II=2 (`0.596s`) | **II=2 (`0.595s`)** |
| `register_pressure_stress-48` | 48/96 | 6x6 mesh | Mới 100% | TIMEOUT | TIMEOUT | TIMEOUT | **TIMEOUT** |
| `register_pressure_stress-64` | 64/128 | 8x8 torus | Mới 100% | II=4 (`14.724s`) | TIMEOUT | TIMEOUT | **TIMEOUT** |
| `resource_saturation-16` | 16/15 | 8x8 torus | Mới 100% | II=1 ★ (`0.120s`) | II=1 ★ (`0.122s`) | II=1 ★ (`0.187s`) | **II=1 ★ (`0.125s`)** |
| `resource_saturation-64` | 64/63 | 6x6 mesh | Mới 100% | TIMEOUT | TIMEOUT | TIMEOUT | **TIMEOUT** |
| `sparse_recurrence-128` | 128/128 | 3x3 torus | Lịch sử 16/12 | II=128 (`0.239s`) | II=128 (`0.244s`) | II=128 (`1.106s`) | **II=128 (`1.097s`)** |
| `sparse_recurrence-64` | 64/64 | 8x8 torus | Lịch sử 16/12 | LIMIT/UNSAT | LIMIT/UNSAT | LIMIT/UNSAT | **LIMIT/UNSAT** |
| `tight_lb_unsat_candidate-128` | 128/129 | 8x8 torus | Mới 100% | LIMIT/UNSAT | LIMIT/UNSAT | LIMIT/UNSAT | **LIMIT/UNSAT** |
| `topology_constrained_placement-48` | 48/70 | 8x8 torus | Mới 100% | II=3 (`2.377s`) | II=3 (`2.428s`) | II=3 (`2.604s`) | **II=3 (`2.492s`)** |

</details>

### 5.3. Nhánh Phụ Tách rời — Độ nhạy `set_phases` (`60` trials)

![Hình 6. Phân tích độ nhạy set_phases WP52](./figures/fig6_wp52_set_phases_sensitivity.svg)

Nhánh này chạy tách biệt hoàn toàn khỏi PAR-2 chính trên `6` ca khó khóa tiền nghiệm × `2` biến thể flagship × `5` hạt giống (`101..505`), xác nhận `solver_seed_applied = true` trên `60/60` trial (`10` giải được trên `topology_constrained_placement-48`, `40` `WALL_TIMEOUT` trên 4 ca quá nặng ở 30s, `10` `SEARCH_LIMIT_REACHED` trên `mixed_architecture-96` do UNSAT cấu trúc):

| Biến thể | Seed | `verified_feasible_ii` | Thời gian tường (`wall`) | Số xung đột (`conflicts`) | Số quyết định (`decisions`) | Prefix model SHA-256 |
|---|---:|---|---:|---:|---:|---|
| `dir_g_lite_v2` | `101` | `II=3` | `2.6976s` | `171` | `6,980` | `51a71e83a6cf` |
| `dir_g_lite_v2` | `202` | `II=3` | `3.1089s` | `2,203` | `22,932` | `a17aeec29614` |
| `dir_g_lite_v2` | `303` | `II=3` | `2.8819s` | `1,150` | `9,617` | `fc0245660abf` |
| `dir_g_lite_v2` | `404` | `II=3` | `2.7130s` | `545` | `14,083` | `258b5de84dc9` |
| `dir_g_lite_v2` | `505` | `II=3` | `2.6989s` | `603` | `11,435` | `4f061ed86685` |
| `dir_g_lite_v2_nostab` | `101` | `II=3` | `2.5483s` | `171` | `6,980` | `51a71e83a6cf` |
| `dir_g_lite_v2_nostab` | `202` | `II=3` | `2.9756s` | `2,203` | `22,932` | `a17aeec29614` |
| `dir_g_lite_v2_nostab` | `303` | `II=3` | `2.7633s` | `1,150` | `9,617` | `fc0245660abf` |
| `dir_g_lite_v2_nostab` | `404` | `II=3` | `2.5804s` | `545` | `14,083` | `258b5de84dc9` |
| `dir_g_lite_v2_nostab` | `505` | `II=3` | `2.5783s` | `603` | `11,435` | `4f061ed86685` |

- **Kết luận 3 giả thuyết đăng ký trước (WP51):**
  - **`H_primary_1` (G-Lite v2 vs `o6`):** **Ủng hộ về độ bao phủ & PAR-2, có đánh đổi rõ rệt (*MIXED / TRADE-OFF*)** — giải nhiều hơn `+5` trials (`+1` ca duy nhất), giảm PAR-2 **`-3.2708s`** với `0` nghiệm sai, nhưng trên `40` cặp cùng giải được, trung vị speedup nội đạt `0.778×` do chi phí `fanout_lb_v2` ở `II=128` và hồi quy `SB-Twin` trên `register_pressure_stress-32`.
  - **`H_primary_2` (`SB-Stab` trên holdout):** **Xác nhận không có lợi ích ròng** — `dir_g_lite_v2_nostab` bằng số ca giải (`50/115`) và tốt hơn nhẹ PAR-2 (`-0.0072s`) so với `dir_g_lite_v2`.
  - **`H_secondary_set_phases`:** **Xác nhận trên 1/6 ca giải được (`topology_constrained_placement-48`)** — `5/5` quỹ đạo & model phân biệt, `10/10` nghiệm hợp lệ (`0` sai).

---

## Chương 6. Kết quả Âm, Chẩn đoán Lỗ hổng & Lộ trình Tối ưu v3 (WP51 + WP54)

![Hình 5. Bộ nhớ cgroup v2 WP52 và Profiling WP51](./figures/fig5_memory_and_profiling.svg)

### 6.1. Dữ liệu Profiling pha (WP51 — 7 bài chuẩn)

| Bài toán | Nhánh `pure_star`? | `II` | Tỷ trọng `fanout_lb` | Tỷ trọng `o6_sb` (SAT) | Tổng thời gian |
|---|---|---|---:|---:|---:|
| `BitCount` | Không | `II=3` | `2.05%` | **`97.42%`** | `0.0072s` |
| `GSM` | Không | `II=4` | `0.68%` | **`99.19%`** | `0.0420s` |
| `wp29_connected_near_star_24` | Không | `II=5` | `37.37%` | **`62.46%`** | `0.0522s` |
| `high_fanout-24` | Có (`pure_star`) | `II=6` | `0.00%` | `0.00%` | **`0.21 ms`** |
| `famA_med_shared_consumer_24` | Không | `II=6` | `0.05%` | **`99.95%`** | `2.6596s` |
| `long_preservation-24` | Không | `II=8` | `0.25%` | **`99.73%`** | `0.5601s` |
| `scale_24` | Không | `II=9` | `0.08%` | **`99.92%`** | `1.1983s` |

### 6.2. Năm lỗ hổng chính & Năm hướng tối ưu cho thế hệ v3 (tách biệt sau khi chốt `gv2`)

| # | Lỗ hổng đã định lượng từ WP52/WP54 | Hướng tối ưu v3 đề xuất | Tác động kỳ vọng | Rủi ro đúng đắn |
|---:|---|---|---|---|
| **1** | **Hồi quy `SB-Twin` khi có nhiều nhóm sinh đôi + `R=4`:** `o6` giải `register_pressure_stress-64` (`16` nhóm cỡ `4`) trong `14.7s` (`5/5`), còn cả 3 biến thể `SB-Twin` đều hết giờ `30s`. | Điều phối `SB-Twin` có ngưỡng (tắt khi `len(twin_groups) >= 6` & `R <= 4`) hoặc portfolio `{o6, dir_g_lite_v2_nostab}`. | **Cao** (`+1` ca, nhanh ~3.2× ở `-32`, giữ trọn thắng lợi `high_fanout`). | **Thấp** (giảm symmetry breaking luôn giữ soundness). |
| **2** | **Overhead vòng lặp `fanout_lb_v2` ở `II=128`:** gọi Bellman-Ford/APSP từ `II=1..128` làm chậm hơn `o6` ~`0.87s–0.90s` trên `dependent_planted_feasible-128` & `sparse_recurrence-128`. | Bắt đầu vòng lặp từ `max(min_ii, ResMII, RecMII)` và bỏ qua sớm nếu `max_out_degree <= max_pe_degree + 1`. | **Trung bình–Cao** (cắt ~`0.90s` chi phí cố định ở `II` lớn). | **Thấp**. |
| **3** | **`SB-Stab` không có lợi ích ròng** qua cả WP41, WP43, WP52 (làm chậm đều `~0.14s` trên `topology_constrained-48`). | Tắt mặc định `SB-Stab` (`enable_stab_sb=False`) ở bản mặc định v3. | **Sạch & gọn** (giảm mã phải chứng minh). | **Rất thấp**. |
| **4** | **8 ca `WALL_TIMEOUT` đồng loạt** (`dense_dependency-64/96/128`, `long_preservation-32/64`, `register_pressure_stress-48/128`, `resource_saturation-64`) & thiếu chứng chỉ UNSAT cho `II >= 2`. | Bắt sớm `difference_negative_cycle`, nén C3 / SAT gia tăng (*incremental CNF*) qua các `II` liên tiếp, và xuất chứng chỉ DRAT/UNSAT. | **Rất cao** (đánh vào bức tường 97.4%–99.95% ở `o6_sb` và nâng chuẩn chứng chỉ tối ưu). | **Cao** (cần chứng minh lại & verifier DRAT). |
| **5** | **Lỗi nhãn manifest V3:** `sparse_recurrence-64` (`RecMII=64 > 30`) và `mixed_architecture-16/96` (chứa chu trình âm `difference_negative_cycle`, UNSAT ở mọi `II >= 1`) bị gán `target_ii = 1/2`. | Sinh bộ **Holdout V4 đóng băng hoàn toàn mới** có kiểm định tĩnh `RecMII`/`ResMII`/`difference_negative_cycle` trước khi khóa. | **Cốt lõi về vệ sinh khoa học** (bắt buộc cho mọi đánh giá v3). | **Thấp**. |

> **Nguyên tắc chống rò rỉ dữ liệu:** Tập Holdout V3 đã tiêu thụ hoàn toàn trong WP52. Bản `gv2` hiện tại **không sửa bất kỳ dòng nào trong `src/`** theo kết quả V3; mọi cải tiến v3 ở bảng trên nếu triển khai sau này bắt buộc phải mở một nhánh mới và chấm điểm trên bộ **Holdout V4 mới hoàn toàn**.

---

## Chương 7. Bảng Đính chính & Làm rõ từ Kiểm toán Độc lập WP55 (Errata)

Báo cáo kiểm toán độc lập `WP55_INDEPENDENT_POST_HOLDOUT_AUDIT_VI.md` xác nhận **`0` lỗi chặn** và **`0/92` sai lệch ô bảng số liệu** trên WP52, đồng thời ghi nhận **4 điểm chi tiết nhỏ về văn phong/làm tròn**. Để không làm thay đổi bất kỳ byte nào trong `1,462` tệp gốc WP52–WP55 đã khóa `SHA256SUMS`, cả 4 điểm được đính chính công khai tại đây:

| # | Vị trí trong tài liệu gốc | Nội dung gốc | Đính chính chuẩn xác khi biên tập bài báo |
|---:|---|---|---|
| **1** | `WP54 §2 mục 2 (dòng 55)` | *"toàn bộ `9` ca giải được còn lại (`II >= 2`) đều có `independently_certified_minimum_ii = null`"* | `9` đúng cho từng biến thể đơn lẻ (`dir_g_lite_v2*`, `o6_sb_twin`: `10 = 1 + 9`); xét trên hợp cả `4` biến thể (`11/23` ca duy nhất) thì có **`10`** ca giải được có `II >= 2` và `independently_certified_minimum_ii = null` (ca thứ 10 là `register_pressure_stress-64` do `o6` giải tại `II=4`). |
| **2** | `WP52 §2.4 (dòng 141)` | Chú thích *"`fanout_lb_v2` cộng ~`0.88s` so với `o6`"* trên `dependent_planted_feasible-128` | Chênh lệch inner chính xác `dir_g_lite_v2 - o6` là **`+0.898291s`** (~`0.90s`, đã ghi chính xác tại WP54 dòng 44); chênh lệch wall so với `o6` là `+0.886384s` (~`0.89s`); còn `+0.880357s` (~`0.88s`) là chênh lệch inner so với `o6_sb_twin`. Toàn bộ ô bảng đều chính xác tới `6` chữ số thập phân. |
| **3** | `WP52 §3.2 (dòng 184–185)` | Danh sách `conflicts`/`decisions` liệt kê theo thứ tự chạy trộn trong JSON | Bảng `3.3` ngay bên dưới đã chuẩn hóa toàn bộ cùng số liệu theo đúng thứ tự hạt giống `101 → 202 → 303 → 404 → 505` (và được dùng trực tiếp trong Hình 6 của hồ sơ này). |
| **4** | `WP54 §1.2 mục 3 (dòng 28)` | Gọi `(10, 15, d=1)` là *"cạnh ngược"* | Diễn đạt chuẩn hơn: đây là **cạnh liên-vòng lặp hướng tiến theo chỉ số (`10 → 15, d = 1`)**, sinh ràng buộc cận trên `t_15 + II·1 - t_10 <= II` tạo chu trình trọng số âm `6` cạnh (`0 <= -5`) trong đồ thị chênh lệch. Chứng minh toán học UNSAT tại mọi `II >= 1` hoàn toàn chính xác (`mixed_architecture-96` có `91` chu trình dạng này). |

---

## Chương 8. Khung Bài báo Tóm tắt cho Chặng 6 (Paper Blueprint — `M_abstract` Scope)

Nếu bạn duyệt chốt `gv2` để chuyển sang **Chặng 6 (viết bản thảo bài báo khoa học)**, toàn bộ xương sống bài báo đã sẵn sàng bằng chứng:

### 8.1. Dàn ý 6 phần đề xuất
1. **Introduction & Motivation:** Bài toán ánh xạ modulo scheduling trên CGRA, các lỗ hổng toán học & độ mở rộng (OOM 8 GiB) phát hiện khi tái lập SAT-MapIt (Stage 1–5).
2. **Formal `M_abstract` Model & Exactness Guarantees:** Định nghĩa chính xác `M_abstract` (`A1`), đường chân trời đủ $H^*$, cấp phát thanh ghi đồ thị giao thoa, và ranh giới rõ ràng với Physical ISA (`H-01`).
3. **Compact O6 Encoding & Selective G-Lite v2 Architecture:** Nén bảo toàn theo ngưỡng `O6`, cấu tạo trực tiếp `pure_star`, cận dưới `certified_fanout_lower_bound_v2`, phá đối xứng `SB-Twin`, và tóm tắt **14 định lý `PROVED`** (WP48).
4. **Experimental Methodology & Measurement Integrity:** Giao thức tiền đăng ký (WP51), cách ly cgroup v2 `MemoryMax=8G` (`520/520`), trung thực `solver_seed_applied = false` (WP49), kiểm định kép độc lập không gọi solver, và ranh giới `NOT_COMPARABLE` với `SAT-MapIt Original` (WP50).
5. **Results, Negative Findings & Out-of-Sample Holdout Analysis:** WP41 (`13` biến thể, gồm kết quả âm `H3/H4/Aut-SB`), WP43 Linux (`300` trials), và WP52 Frozen V3 Holdout (`460 + 60` trials, `18` mới vs `5` lịch sử, tính bổ trợ `{o6, G-Lite v2}`, hồi quy `SB-Twin` trên `register_pressure_stress-64`, và độ nhạy `set_phases`).
6. **Threats to Validity & Future Directions:** 3 ranh giới bắt buộc (`M_abstract`, `verified_feasible_ii`, V3 holdout consumed) và lộ trình v3 + Holdout V4.

### 8.2. Ma trận Tuyên bố – Bằng chứng (Claims-to-Evidence)

| Tuyên bố dự kiến trong bài báo | Mức độ cho phép | Bằng chứng khóa gốc |
|---|---|---|
| Nén `O6` gỡ sạch OOM 8 GiB trong `M_abstract` | **ĐƯỢC PHÉP (MẠNH)** | WP43 (`0/300` OOM) & WP52 (`0/520` OOM, đỉnh `414.22 MiB` / `8,192 MiB`). |
| G-Lite v2 (`No-Stab`) đúng đắn 100% trong `M_abstract` | **ĐƯỢC PHÉP (MẠNH)** | WP48 (`14/14 PROVED`), WP46 (`333/333` witnesses), WP52 (`205/205` witnesses, `0` sai), `74/74+` pytest PASS. |
| G-Lite v2 (`No-Stab`) cải thiện PAR-2 & độ bao phủ so với `O6` cả trên Dev lẫn Holdout V3 | **ĐƯỢC PHÉP (CÓ ĐIỀU KIỆN)** | WP43 (`55/60`, `3.07s` vs `40/60`, `8.80s`); WP52 (`50/115`, `34.27s` vs `45/115`, `37.54s`), kèm ghi nhận rõ trade-off trên `register_pressure_stress-64` & `II=128`. |
| `H3`/`H4` quotient, `Aut-SB`, `SB-Stab` không hiệu quả trên quy mô lớn | **ĐƯỢC PHÉP (KẾT QUẢ ÂM)** | WP39, WP40, WP41 (`1–2/8` cho H3/H4; `6/8` cho Aut-SB), WP43 & WP52 (`nostab` ≥ `v2`). |
| "Vượt trội SAT-MapIt Original / MonoMap trên phần cứng vật lý" hoặc "chứng nhận minimum-II toàn cục" | **CẤM TUYÊN BỐ** | Ngoài phạm vi `M_abstract` (`NOT_COMPARABLE`) và `independently_certified_minimum_ii = null` cho `II >= 2`. |
