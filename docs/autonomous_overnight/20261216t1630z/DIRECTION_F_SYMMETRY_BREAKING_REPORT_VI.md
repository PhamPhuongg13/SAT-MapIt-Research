# DIRECTION F — EXACT AUTOMORPHIC SYMMETRY BREAKING (`SB-TWIN` + `SB-STAB`)

**Work Package:** `NIGHT-WP15` | **Trạng thái:** `VERIFIED_LOCAL_PENDING_INDEPENDENT_REVIEW`

## 1. Động lực Khoa học từ Profiling
Profiling `O6` theo từng mức II cho thấy trên các workload khó, **84%–99.9%** thời gian chạy dùng để chứng minh các mức II thấp bất khả thi (`II < II*`) là UNSAT:
- `near_star-24`: `II=6` giải trong `0.095s`, nhưng `II=5` timeout (`>100s` local, `>15s` Linux). Đồ thị có nhóm nút song sinh kích thước `17` ($17!$ đối xứng).
- `long_preservation-24`: `II=8` giải trong `0.113s`, còn `II=2..7` tốn `1.91s` local (`3.57s` Linux); có 3 nhóm song sinh kích thước `[6, 12, 6]`.
- `high_fanout-24`: nhóm song sinh `[23]`. `sha11`: nhóm song sinh `[2, 2]`.

## 2. Cơ sở Toán học & Chứng minh Tính đúng đắn (`src/cgra_symmetry_breaking.py`)

### Định lý 1 — Soundness, Completeness & A1 Register-Allocation Invariance của `SB-Twin`
Cho nhóm nút song sinh cấu trúc $G = (v_0, v_1, \dots, v_{k-1})$ sao cho:
1. Không có cạnh trực tiếp giữa bất kỳ cặp $(v_i, v_j)$ nào trong $G$.
2. Mọi $v_i \in G$ có cùng multiset cạnh vào/ra chuẩn hóa (thay self-edge bằng `("SELF", d)`).
3. Tại mức $II$ đang xét, mọi $v_i \in G$ có cùng tập tọa độ ứng viên hợp lệ $\mathcal{C} = \{(p, c, \text{it})\}$, được sắp thứ tự toàn phần chuẩn tắc $c_0 < c_1 < \dots < c_{m-1}$ theo `(pe, iteration, cycle)`.

Với bất kỳ phép gán hợp lệ $(\pi, \text{RA})$ nào của bài toán $A1/A0$, hoán vị $\sigma$ sắp xếp lại các tọa độ $(\pi(v_0), \dots, \pi(v_{k-1}))$ theo thứ tự tăng dần trên $\mathcal{C}$ bảo toàn:
- **C1/C2 (Unique placement & PE-cycle occupancy):** Tập tọa độ chiếm dụng $\{(p, t \bmod II)\}$ bất biến dưới hoán vị trên $G$.
- **C3/C4 (Routing & Data preservation):** Mọi cạnh $(u, v_i, d)$ và $(v_i, w, d)$ có dạng đồng nhất với mọi $v_i \in G$, và không có cạnh nội bộ trong $G$, nên mọi bất đẳng thức $1 \le t_v + d\cdot II - t_u \le II$ và điều kiện lân cận CGRA được bảo toàn nguyên vẹn.
- **A1 Register Allocation:** Tại mỗi PE, tập live ranges $\{[t_u, \text{end}_u)\}$ chỉ phụ thuộc vào tọa độ $(p, t)$ và bậc/cạnh của nút sản xuất; do $G$ đẳng cấu cục bộ, đồ thị xung đột thanh ghi $G_{\text{int}}(p)$ đẳng cấu và số sắc số không đổi.

Mã hóa bậc thang $O(k \cdot m)$ dùng biến tiền tố $p_{i,j} \iff (\text{idx}(v_i) \le j)$:
- $[-x(v_i, c_j) \lor p_{i,j}]$, $[-x(v_i, c_j) \lor \neg p_{i,j-1}]$, $[\neg p_{i,j} \lor p_{i,j+1}]$, $[-x(v_{i+1}, c_j) \lor p_{i,j-1}]$, cùng tỉa đầu/đuôi $j < i$ hoặc $j > m - k + i$.
- Khi $m < k$, phát mệnh đề rỗng `[]` (pigeonhole UNSAT).

### Định lý 2 — Soundness & Orthogonality của `SB-Stab`
Khi `symmetry_anchor_candidates` ghim duy nhất một nút neo $u^*$ vào PE $p_0$, và mọi nút còn lại đều có miền `(cycle, iteration)` đồng nhất trên mọi PE, mọi tự đẳng cấu đồ thị kết nối CGRA $\phi \in \text{Stab}(p_0)$ (giữ cố định $p_0$ và bảo toàn kề có hướng) ánh xạ một nghiệm hợp lệ thành một nghiệm hợp lệ. Chọn duy nhất một nút láng giềng đơn lẻ $v^*$ (không thuộc bất kỳ nhóm twin nào có $|G| \ge 2$) và giữ lại đúng 1 đại diện cho mỗi quỹ đạo của $\text{Stab}(p_0)$ trên tập PE lân cận hợp lệ của $p_0$ là **trực giao hoàn toàn** với `SB-Twin` (vì $u^* \notin \text{twin\_set}$ sau khi miền $u^*$ bị thu hẹp về $\{p_0\}$ và $v^* \notin \text{twin\_set}$).

## 3. Lỗi Hệ thống Phát hiện & Sửa trong `src/cgra_a1_official_runner.py`
Khi kiểm chứng `sha11` với `o6_sb`, phát hiện dòng 65 của `src/cgra_a1_official_runner.py` dùng `sorted(neighbors, key=str)` cho danh sách kề trong `allocation["graphs"]`, khiến các nút số nguyên bị sort theo chuỗi (`[12, 13, 5]`), lệch với `sorted(conflicts)` (`[5, 12, 13]`) trong `stage6_validator.py`. Đã sửa thành `sorted(neighbors, key=lambda n: (0, n) if isinstance(n, int) else (1, str(n)))` và xác nhận `sha11`, `high_fanout-24`, `near_star-24` đều pass `stage6_validator.py`.

## 4. Kết quả Kiểm thử Đúng đắn (`tests/minimum_ii/test_night_wp15_symmetry_breaking.py`)
- **Differential oracle (`cgra_bounded_oracle.py`):** **32 trường hợp × 4 biến thể (`o6_sb_twin`, `o6_sb_stab`, `o6_sb`, `o6_b2_sb`) = 128/128 khớp tuyệt đối** minimum II trên cả `A0` và `A1` (`R=1..4`, self-edge, `II=1`, `HIGH-02/03/04/05`, topology có hướng bất đối xứng).
- **Adversarial & Validator:** `0` invalid witness.

## 5. Thực nghiệm Đối chứng & Ablation 216 Lượt (`results_wp15_symmetry_breaking.json`)
Cấu hình: `model=A1`, `R=4`, `max_ii=12`, `wall_timeout=10s`, `ra_timeout=2s`, `3 repetitions`, thứ tự ngẫu nhiên (`Random(20261217)`), tiến trình cô lập. Giá trị là median `inner_time_seconds` (hoặc `OUTER_TIMEOUT` nếu quá `10s`):

| Workload | II | `o6` (s) | `o6_b` (s) | `o6_sb_stab` (s) | `o6_sb_twin` (s) | `o6_sb` (s) | `o6_b2_sb` (s) | Valid |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `near_star-24` | **5** | TIMEOUT | TIMEOUT | TIMEOUT | **0.3098** | **0.3169** | 3.0631 | 3/3 |
| `high_fanout-24` | **6** | TIMEOUT | **0.0366** | TIMEOUT | **1.2236** | **1.2296** | 9.4109 | 3/3 |
| `long_preservation-24` | **8** | 3.9237 | 3.9454 | 4.4701 | **2.9174** | **2.9506** | TIMEOUT | 3/3 |
| `scale_24` | **9** | **5.4454** | 5.4680 | 5.6381 | 5.5062 | 5.6520 | TIMEOUT | 3/3 |
| `sha11` | **8** | 1.5564 | 1.5747 | 1.6805 | 1.5009 | **1.4379** | TIMEOUT | 3/3 |
| `long_pres_16` | **6** | **0.2224** | 0.2236 | 0.2334 | 0.2238 | 0.2361 | 1.4130 | 3/3 |
| `BitCount` | **3** | 0.0306 | 0.0309 | 0.0412 | **0.0289** | 0.0417 | 0.0761 | 3/3 |
| `GSM` | **4** | 0.2756 | 0.2811 | 0.2794 | **0.2748** | 0.2797 | 2.6772 | 3/3 |
| `ReverseBits` | **3** | 0.0667 | 0.0684 | 0.0784 | **0.0659** | 0.0774 | 0.2257 | 3/3 |
| `SHA1` | **3** | **0.1022** | 0.1057 | 0.1159 | 0.1039 | 0.1219 | 0.3136 | 3/3 |
| `SHA2` | **8** | 1.5015 | 1.5285 | 1.6368 | 1.4569 | **1.3929** | TIMEOUT | 3/3 |
| `StringSearch` | **2** | 0.1531 | 0.1538 | 0.1626 | **0.1529** | 0.1659 | 0.8587 | 3/3 |

## 6. Kết luận Khoa học
1. **Đột phá thực chất:** `o6_sb_twin` và `o6_sb` là **hai biến thể duy nhất giải thành công 12/12 workload (36/36 lượt hợp lệ, 0 timeout, 0 invalid witness)**, giải quyết dứt điểm `near_star-24` ở **`II=5` trong `0.310s–0.317s`** (từ mức timeout >10s–100s) và giảm thời gian `long_preservation-24` từ `3.92s` xuống **`2.92s`** (**1.35×**).
2. **Kết quả Ablation rõ ràng:** `SB-Twin` là động lực chính; `SB-Stab` đóng góp nhẹ trên `SHA2`/`sha11` nhưng không tự giải được `near_star-24`/`high_fanout-24`.
3. **Negative result minh bạch:** Chạy `B2` vô điều kiện cùng `SB` (`o6_b2_sb`) gây chậm nặng và timeout trên đồ thị dày (`SHA2`, `scale_24`, `long_preservation-24`, `sha11`). Vì vậy không bật `B2` mặc định cùng `o6_sb`.
