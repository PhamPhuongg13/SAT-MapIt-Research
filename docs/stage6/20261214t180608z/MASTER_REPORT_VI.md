# BÁO CÁO TỔNG HỢP NGHIÊN CỨU SAT-MAPIT STAGE 6 & RESEARCH V3

- **Nhánh Git tích hợp:** `agy/stage6-20261215` (cập nhật đầy đủ mã nguồn, kiểm thử, raw evidence và tài liệu kiểm toán).
- **Tổng số hướng nghiên cứu:** **115 hướng S/A** (`40` nhóm S + `75` nhóm A; `40` mã B/C được giữ ở trạng thái hoãn theo đúng phạm vi).
- **Trạng thái VM `cgra`:** **`TERMINATED`** (Instance `3830561019432142323`, xác minh dừng sạch tại `2026-12-15T02:47:57.348-08:00`).
- **Kết quả kiểm thử tự động cục bộ:** `260 passed, 38 subtests passed` sau bản sửa `P2-1` và `REV-01`; thêm kiểm thử hồi quy `CODEX-P0-01` (`83 passed` trong bộ A-Wave 1–4).
- **Phân loại mã nguồn 115 mã:** `{'EXISTING_BASELINE': 4, 'REAL_IMPL': 106, 'FALLBACK_Z3': 2, 'PHYSICAL_PARTIAL': 3}`.
- **Trạng thái registry 115 mã:** `{'ALREADY_IMPLEMENTED': 3, 'APPROVED_FOR_BENCHMARK': 82, 'PARTIAL_PRODUCTION': 30}`.

## 1. Kiến trúc tổng thể và hợp đồng mô hình

Hệ thống duy trì đúng hai hợp đồng lập lịch mô-đun trên CGRA để mọi phép so sánh đều công bằng:
- **`A0` (Pre-RA):** Tìm `(pe, t)` cho từng nút DFG ở `II` nhỏ nhất sao cho không đụng độ khe `(pe, t mod II)` (`C2`) và mọi cạnh phụ thuộc `(u, v, d)` thỏa độ trễ thời gian, kết nối PE và quy tắc bảo toàn dữ liệu (`C3`).
- **`A1` (Full-RA `M_abstract`):** Mọi ánh xạ hợp lệ từ SAT đều được kiểm tra thêm phân bổ thanh ghi tuần hoàn với `R` thanh ghi trên mỗi PE (`R in {4, 10}`). Chỉ các ánh xạ qua được validator độc lập (`VALID_PRE_RA_WITNESS` hoặc `VALID_M_ABSTRACT_RA_WITNESS`) mới được ghi nhận `MAPPED`.

```mermaid
flowchart LR
    DFG["DFG + Hardware Spec"] --> S1["S1: Recurrence Bounds B02/B05 + Tight Domains C01/C02/C04 + AC C06/C07 + Symmetry C10"]
    S1 -->|INFEASIBLE| NextII["Tăng II (hoặc LB chứng chỉ)"]
    S1 -->|FEASIBLE| K10K10 Policy Selector
    K10 -->|Eager chuẩn| S2E["S2: D14+D21 Factorized occ[pe,cycle] + K01 Streaming CNF"]
    K10 -->|Low-Memory| S2C["CEGAR: D17/I08 Lazy C3 Refinement"]
    S2E --> SAT["Glucose3 SAT Solver"]
    S2C --> SAT
    SAT -->|UNSAT| NextII
    SAT -->|SAT A0| VAL["Independent Witness Validator"]
    SAT -->|SAT A1| RA["M_abstract Register Allocator"]
    RA -->|PROVEN_INFEASIBLE| G05["G05 Localized RA Conflict Cut"]
    G05 --> SAT
    RA -->|PROVEN_FEASIBLE| VAL
```

## 2. Cơ sở toán học và ví dụ minh họa của hai kỹ thuật lõi

### 2.1. Nhân tử hóa bảo toàn dữ liệu `D14 + D21` (`occ[pe, cycle]`)

Trong SAT-MapIt gốc, với mỗi cạnh khác PE $e = (u, v, d)$ có thời gian truyền $\Delta(u,v) > 1$, việc bảo vệ giá trị tại các chu kỳ trung gian $c \in \text{intervening}(t_u, t_v + d \cdot II)$ đòi hỏi phát trực tiếp bộ ba:
$$\neg x_{u, p_u, t_u} \lor \neg x_{v, p_v, t_v} \lor \neg x_{w, p_u, t_w}$$
trên mọi ứng viên ghi đè $w$ ở khe $(p_u, c)$, gây bùng nổ $O(|E| \cdot |L|^3)$ mệnh đề.

Bằng cách đưa vào một biến phụ cho mỗi khe thời gian thực trên từng PE, $occ_{p, c}$:
1. Với mọi nút $w$ có khả năng chiếm khe $(p, c)$: $\neg x_{w, p, t_w} \lor occ_{p, c}$.
2. Với mỗi cặp cạnh $(a, b)$ cần giữ khe $(p_u, c)$ trống: $\neg x_{a} \lor \neg x_{b} \lor \neg occ_{p_u, c}$.

- **Tính tương đương logic (`CODEX_P2.md`):** Biến $occ_{p, c}$ chỉ mang cực dương trong mệnh đề định nghĩa và cực âm trong mệnh đề bảo toàn; khi có bất kỳ $w$ nào được chọn ở $(p, c)$, $occ_{p, c}$ bị ép bằng True và cấm cặp $(a, b)$ chọn đồng thời; khi khe trống, đặt $occ_{p, c} = \text{False}$ thỏa mãn mọi mệnh đề bảo toàn. Độ phức tạp giảm tuyến tính theo $O(|PE| \cdot II)$ biến phụ cộng tổng số cạnh có bảo toàn.
- **Ví dụ minh họa (`sha11`, `II=8`):** Thay vì dựng hàng chục triệu mệnh đề 4-literal làm tràn RAM 8 GiB, `D14+D21` chỉ thêm đúng **`128` biến `occ`** (`16 PE x 8 cycles`) và phát thẳng **`719,247` mệnh đề** (khi ghép với `S1`) vào Glucose3 chỉ tốn **`56.2 MiB`** RAM.

### 2.2. Cắt xung đột phân bổ thanh ghi cục bộ `G05`

Khi `M_abstract` chứng minh `PE = p*` không đủ $R$ thanh ghi (`STATUS_PROVEN_INFEASIBLE` với `proven_infeasible == True`), `extract_ra_conflict_clause` chỉ gom tập nút gây ra đồ thị giao nhau ở `p*`:
- Các nút $u$ có live-range `IR` trên `p*`.
- Các nút tiêu thụ cùng PE tạo cạnh nội bộ trên `p*`.
- Các nút ghi đè xen giữa xác định khoảng sống trên `p*`.

Cấm đồng thời nhóm literal nhỏ này bảo toàn tính đúng đắn tuyệt đối (vì mọi ánh xạ chứa nhóm này đều tái tạo đúng đồ thị con không thể tô $R$ màu tại `p*`), và tuyệt đối không phát cut khi `RA` trả `TIMEOUT` hay `UNKNOWN`.

## 3. Thực nghiệm trên Linux cgroup v2 (`cgra`: Screen-R1 và V2-Confirm)

Môi trường chuẩn: VM `cgra`, cgroup v2 giới hạn cứng `8192 MiB`, `memory.swap.max = 0`, `pids.max = 64`, `CPU 0`.

- **Screen-R1 (`60/60` lượt hoàn tất):** `41 MAPPED` (`41/41` qua validator: `9 A0` + `32 A1`), `3 TIMEOUT`, `16 OOM`. Cho thấy `c03+d12` giải được `gsm1` (`14.3s`, `1106 MiB`) và `stringsearch1` (`0.91s`, `114 MiB`) nhưng vẫn `10/10 OOM` trên `sha11`.
- **V2-Confirm (`113/270` lượt Round-1 single-repeat screening thu hoạch trước khi dừng VM):** Gồm trọn vẹn **16/18 khối khớp Round 1** (`7 x 16 = 112` lượt, trong đó có đủ **`sha11 A1` ở `R=4` và `R=10`** với `8 MAPPED` trên `s2_only, v2_all, v2_cd19, v2_cegar` và `6 OOM` trên `v1, c03_d12, s1_only`) cộng `s6v2-a0-sha11-r0-v1-01` (`WATCHDOG_LOST` khi VM tắt ở `07:13:30Z`). Còn `157 NOT_RUN` (`a0-sha11` 6 lượt + `a1-bit-count1-r10` 7 lượt + toàn bộ Round 2–3) chờ batch nối tiếp. Do mới chạy 1 vòng, các số liệu V2 dưới đây là **Round-1 screening**; toàn bộ `100/100` lượt `MAPPED` đều qua validator (`33 VALID_PRE_RA_WITNESS + 67 VALID_M_ABSTRACT_RA_WITNESS`), còn `13/113` lượt lỗi/tràn RAM (`12 OOM + 1 WATCHDOG_LOST`) là `NOT_EVALUATED`. Xem bảng tách thành phần `ResMII`, `RecMII`, `mII`, `validated_ii` tại [tables/v2_mii_components.csv](tables/v2_mii_components.csv).

### Bảng tổng hợp 7 biến thể trên 16 khối khớp (Round 1 V2)

| Variant | Giải được / 16 | OOM (8192 MiB) | Median wall (s) | Median Peak (MiB) | Max wall (s) | Max Peak (MiB) | Nhận xét chính |
|---|---:|---:|---:|---:|---:|---:|---|
| `v1` (Gốc) | 8/16 | 8 | 8.927 | 711.82 | 15.546 | 1607.65 | Tràn RAM ở `gsm1`, `stringsearch1`, `sha11` |
| `c03_d12` | 14/16 | 2 | 1.011 | 114.98 | 14.693 | 1108.06 | Hết OOM ở `gsm1` nhưng vẫn OOM `sha11` |
| `s1_only` | 14/16 | 2 | 0.310 | 35.18 | 3.315 | 198.43 | Hẹp miền nhưng không nhân tử hóa vẫn OOM `sha11` |
| `s2_only` | **16/16** | **0** | 0.210 | 19.64 | 3.067 | 166.25 | Hết OOM 100%, giải `sha11` trong 3.02–3.07s |
| `v2_all` | **16/16** | **0** | **0.163** | 17.52 | **0.967** | 56.34 | **Nhanh nhất:** giải `sha11` dưới 1 giây (`10.08x` vs `c03_d12`) |
| `v2_cd19` | **16/16** | **0** | 0.160 | 18.34 | 1.815 | 160.39 | Chậm và tốn RAM hơn `v2_all` trên đồ thị lớn |
| `v2_cegar` | **16/16** | **0** | 0.187 | **17.04** | 3.470 | **31.25** | **Tiết kiệm RAM nhất:** `sha11` chỉ 31.1–31.3 MiB |

## 4. Điểm nhấn `sha11` (A1, R=4 và R=10)

Trên `sha11` (`II = 8`), các biến thể `v1`, `c03_d12`, `s1_only` đều `OOM` ở `8192 MiB`. Ngược lại:
- `s2_only`: `3.02–3.07s`, `166.0–166.3 MiB` (`2,550,165` mệnh đề, `H=88`).
- `v2_all`: **`0.960–0.967s`**, **`56.2–56.3 MiB`** (`719,247` mệnh đề, `H=35`, solve SAT chỉ `0.011s`).
- `v2_cegar`: `3.42–3.47s`, **`31.1–31.3 MiB`** (`56,298` mệnh đề).

## 5. Kết quả Holdout & Mở rộng quy mô (`LOCAL_MAC_DIAGNOSTIC`)

Chạy độc lập trên 20 lượt thử nghiệm UNSAT (5 đồ thị `12–40` nút) và 30 lượt thử nghiệm SAT khả thi (3 đồ thị `12–28` nút) trên torus `3x3` đến `5x5`:
- Toàn bộ witness khả thi đều pass `validate_mapping`.
- Trên lưới `40` nút `5x5`, `v2_all` giải nhanh và gọn hơn rõ rệt so với tham chiếu không nhân tử hóa (`c03_d12_ref`). Chi tiết đầy đủ trong [HOLDOUT_PROTOCOL.md](HOLDOUT_PROTOCOL.md).

## 6. Kiểm toán khoa học độc lập (Codex CLI High)

- **`CODEX_P2.md`:** Xác nhận tính đúng đắn toán học của `G05`, `D14+D21` (`occ[pe, cycle]`), `K01` streaming và CEGAR qua 111 test + 102 kiểm chứng projection/oracle/RA. Phát hiện 1 lỗi trạng thái `P2-1` (CEGAR trả `False` thay vì `None` khi solver bị ngắt); **đã sửa và kiểm chứng hồi quy**.
- **`CODEX_P0.md`:** Tái kiểm định 55 mã `A-Wave 1/3/4` (gồm `AW-H01/H02/M01/L01` và `REV-01`), đạt `0 Critical`, `0 High`, 1 Medium `CODEX-P0-01` (`solve_multicycle_ops` ánh xạ `z3.unknown` thành `PROVEN_INFEASIBLE`); **đã sửa và xác minh `83 passed`**.

## 7. Hạn chế và bước tiếp theo (Threats to Validity)

1. Batch V2 trên `cgra` mới hoàn thành `113/270` lượt trước khi VM dừng; cần chạy batch nối tiếp cho `158` lượt còn lại (`a0-sha11` và Round 2–3) để khóa trung vị 3 vòng lặp.
2. Nhóm `L01–L03` dừng ở mức `PHYSICAL_PARTIAL` (kiểm định validator từ chối 7/7 đột biến, chưa nối trình biên dịch vật lý đầu cuối).
3. Nhóm `I02, I03` chạy ở chế độ `FALLBACK_Z3` (`Z3_MILP_FALLBACK` và `Z3_PB_CP_FALLBACK`) do môi trường thiếu `scipy` và `ortools` (`I04` dùng `PYSAT_CARDENC`).

Tất cả hồ sơ 115 hướng được lưu riêng tại thư mục [experiments/](experiments/), kèm bảng xếp hạng [EXPERIMENT_RANKING.md](EXPERIMENT_RANKING.md), ma trận bao phủ [COVERAGE_MATRIX_VI.md](COVERAGE_MATRIX_VI.md) và sổ dữ liệu [EXPERIMENT_WORKBOOK.xlsx](EXPERIMENT_WORKBOOK.xlsx).
