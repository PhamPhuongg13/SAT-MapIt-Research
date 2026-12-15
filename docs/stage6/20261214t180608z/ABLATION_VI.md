# Báo cáo Ablation V2 theo từng thành phần (`ABLATION_VI`)

- **Phạm vi đối chứng khớp khối (Matched Block):** `16` tổ hợp `(model, benchmark, R)` trong Round 1 đã chạy đủ cả 7 variant (`v1, c03_d12, s1_only, s2_only, v2_all, v2_cd19, v2_cegar`), không gồm `a1-bit-count1-r10` (`NOT_RUN` toàn khối) và `a0-sha11` (mới chạy `v1` trước khi VM dừng). Tổng 112 lượt (`7 x 16`).
- **Release SHA-256:** `68f335d244e792ca2e88f51d92f87f8be24821ab6fa7ebe2b0b8f68387876d7d`. Toàn bộ kết quả `MAPPED` đều qua validator (`VALID_PRE_RA_WITNESS` hoặc `VALID_M_ABSTRACT_RA_WITNESS`), cùng `II` tối ưu trên mọi biến thể giải được.

## 1. Tổng hợp trên 16 tổ hợp khớp khối (giữ OOM trong mẫu số)

| Variant | Đã giải (`MAPPED`) / 16 | `OOM` (8192 MiB) | Median wall_s (MAPPED) | Median peak_MiB (MAPPED) | Max wall_s (MAPPED) | Max peak_MiB (MAPPED) | So sánh vai trò |
|---|---:|---:|---:|---:|---:|---:|---|
| `v1` | 8/16 | 8 | 8.927 | 711.82 | 15.546 | 1607.65 | Baseline Stage 4 (OOM nặng trên gsm1, stringsearch1, sha11) |
| `c03_d12` | 14/16 | 2 | 1.011 | 114.98 | 14.693 | 1108.06 | Screen-R1 (offset + support tường minh; giải được gsm1, stringsearch1, vẫn OOM trên sha11) |
| `s1_only` | 14/16 | 2 | 0.310 | 35.18 | 3.315 | 198.43 | Cô lập S1 (miền chặt + AC + đối xứng; nhanh hơn c03_d12 nhưng vẫn OOM trên sha11) |
| `s2_only` | 16/16 | 0 | 0.210 | 19.64 | 3.067 | 166.25 | Cô lập S2 (D14+D21 factorized occ + K01 streaming; hết OOM 16/16) |
| `v2_all` | 16/16 | 0 | 0.163 | 17.52 | 0.967 | 56.34 | Tổ hợp đầy đủ S1+S2+S3 (Glucose3); nhanh nhất trên toàn khối |
| `v2_cd19` | 16/16 | 0 | 0.160 | 18.34 | 1.815 | 160.39 | Giống v2_all nhưng đổi SAT backend sang CaDiCaL 1.9.5 (E01) |
| `v2_cegar` | 16/16 | 0 | 0.187 | 17.04 | 3.470 | 31.25 | Giống v2_all nhưng thay bảo toàn eager bằng Lazy C3 CEGAR (D17+I08); RAM thấp nhất |

## 2. Đóng góp tách biệt theo cặp (Geometric mean trên các khối cùng giải được)

- **Cộng thêm `S1 + S3` vào `S2` (`v2_all / s2_only`, 16/16 khối):** thời gian wall trung bình nhân = **`0.553x`** (tức nhanh hơn `1.81x`), peak RAM = **`0.794x`**.
- **Nâng cấp từ Screen-R1 lên V2 (`v2_all / c03_d12`, 14/14 khối giải chung, chưa kể 2 khối `sha11` mà `c03_d12` bị OOM):** thời gian wall trung bình nhân = **`0.099x`** (nhanh hơn `10.08x`), peak RAM = **`0.098x`** (giảm `10.23x`).
- **Thay đổi SAT backend (`v2_cd19 / v2_all`, 16/16 khối):** `CaDiCaL 1.9.5` có wall = **`1.111x`** và peak RAM = **`1.196x`** so với `Glucose3` (`g3` thắng rõ trên mọi đồ thị lớn như `sha11`, `gsm1`).
- **Thay đổi bảo toàn eager sang Lazy CEGAR (`v2_cegar / v2_all`, 16/16 khối):** wall = **`1.307x`** (chậm hơn nhẹ trên `gsm1`/`sha11`), nhưng peak RAM = **`0.880x`** (rất lợi khi bộ nhớ cực hạn).

## 3. Kết luận lựa chọn hạt nhân cho Research V3

- **Nhân chính (`Default Exact Engine`):** `S1` (bounds + AC + đối xứng `C01,C02,C04,C06,C07,C10,C12`) + `S2` (`D09` hybrid AMO + `D10` indexing + `D14+D21` factorized `occ[pe, cycle]` + `K01/K03` streaming CNF) + `S3` (`G05` localized RA conflict cuts) chạy trên `Glucose3` (`v2_all`). Tổ hợp này đạt **16/16 MAPPED**, đỉnh thời gian dưới **1.0s** và peak RAM tối đa **56.3 MiB**.
- **Chế độ dự phòng siêu nhẹ RAM (`Low-Memory Policy`):** Kích hoạt `D17/I08` Lazy C3 CEGAR (`v2_cegar`) qua bộ chọn `K10` khi ước lượng mệnh đề bảo toàn vượt ngưỡng bộ nhớ cực lớn (giảm thêm peak RAM `sha11` từ `56.3 MiB` xuống `31.1 MiB`).
