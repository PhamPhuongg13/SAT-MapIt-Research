# Kết quả thu hoạch Stage 6 V2 (`s6-v2-confirm-20261215` — Round-1 Single-Repeat Screening)

- **Release SHA-256**: `68f335d244e792ca2e88f51d92f87f8be24821ab6fa7ebe2b0b8f68387876d7d`
- **Mismatched result SHAs**: `0`
- **Tổng số lượt trong queue**: `270` (thiết kế chuẩn: Round 1 = `126` lượt [`18` cấu hình x `7` biến thể], Round 2 = `72` lượt [`18` x `4` core], Round 3 = `72` lượt [`18` x `4` core]); **phạm vi đã thực thi thực tế:** `113/270` lượt trong Round 1 (`16/18` khối hoàn chỉnh cả 7 variant + `a0-sha11` mới chạy `v1 WATCHDOG_LOST`), còn `157 NOT_RUN` (gồm Round 2–3 và `a1-bit-count1-r10`). Do mới hoàn tất 1 vòng lặp, đây là kết quả **Round-1 screening**, chưa phải trung vị 3 vòng lặp.
- **Phân tích trạng thái 113 lượt đã chạy:** `100 MAPPED`, `12 OOM` (ở mức 8192 MiB), `1 WATCHDOG_LOST` (`s6v2-a0-sha11-r0-v1-01`).
- **Đối chiếu Validator trên toàn bộ 113 lượt đã chạy:** `100/100` lượt `MAPPED` pass validator (`VALID_PRE_RA_WITNESS: 33`, `VALID_M_ABSTRACT_RA_WITNESS: 67`); riêng `13/113` lượt không `MAPPED` (`12 OOM + 1 WATCHDOG_LOST`) có trạng thái `NOT_EVALUATED`.
- **Điểm nhấn `sha11` (chỉ mới chạy ở `A1 R=4` và `A1 R=10`, Round 1):** `8/8` lượt thuộc `s2_only, v2_all, v2_cd19, v2_cegar` đều `MAPPED` tại `II=8` (`VALID_M_ABSTRACT_RA_WITNESS`), trong khi `6/6` lượt `sha11 A1` thuộc `v1, c03_d12, s1_only` đều `OOM` (`8192 MiB`). Còn `a0-sha11` mới chạy 1 lượt `v1` (`WATCHDOG_LOST`), 6 lượt còn lại của `a0-sha11` đang `NOT_RUN`.

## Bảng đối chiếu cận dưới `ResMII`, `RecMII`, `mII` và `validated_ii` (nguồn `raw/b05-bound-local.csv` + `adapter-result.json`)

| Model | Benchmark | R | Nodes | Edges | ResMII | RecMII | mII | Examined II | `validated_ii` | Proof Claim |
|---|---|---:|---:|---:|---:|---:|---:|---|---:|---|
| `a0` | `bit-count1` | 0 | 6 | 7 | 1 | 3 | 3 | `3` | 3 | `EXACT_MINIMUM_II_BY_REVIEWED_SEARCH` |
| `a0` | `gsm1` | 0 | 14 | 20 | 1 | 3 | 3 | `3/4` | 4 | `EXACT_MINIMUM_II_BY_REVIEWED_SEARCH` |
| `a0` | `reverse-bits1` | 0 | 9 | 10 | 1 | 3 | 3 | `3` | 3 | `EXACT_MINIMUM_II_BY_REVIEWED_SEARCH` |
| `a0` | `sha-transform1` | 0 | 25 | 29 | 2 | 2 | 2 | `2/3` | 3 | `EXACT_MINIMUM_II_BY_REVIEWED_SEARCH` |
| `a0` | `stringsearch1` | 0 | 15 | 17 | 1 | 2 | 2 | `2` | 2 | `EXACT_MINIMUM_II_BY_REVIEWED_SEARCH` |
| `a1` | `bit-count1` | 4 | 6 | 7 | 1 | 3 | 3 | `3` | 3 | `EXACT_MINIMUM_II_BY_REVIEWED_SEARCH` |
| `a1` | `gsm1` | 10 | 14 | 20 | 1 | 3 | 3 | `3/4` | 4 | `EXACT_MINIMUM_II_BY_REVIEWED_SEARCH` |
| `a1` | `gsm1` | 4 | 14 | 20 | 1 | 3 | 3 | `3/4` | 4 | `EXACT_MINIMUM_II_BY_REVIEWED_SEARCH` |
| `a1` | `reverse-bits1` | 10 | 9 | 10 | 1 | 3 | 3 | `3` | 3 | `EXACT_MINIMUM_II_BY_REVIEWED_SEARCH` |
| `a1` | `reverse-bits1` | 4 | 9 | 10 | 1 | 3 | 3 | `3` | 3 | `EXACT_MINIMUM_II_BY_REVIEWED_SEARCH` |
| `a1` | `sha-transform1` | 10 | 25 | 29 | 2 | 2 | 2 | `2/3` | 3 | `EXACT_MINIMUM_II_BY_REVIEWED_SEARCH` |
| `a1` | `sha-transform1` | 4 | 25 | 29 | 2 | 2 | 2 | `2/3` | 3 | `EXACT_MINIMUM_II_BY_REVIEWED_SEARCH` |
| `a1` | `sha11` | 10 | 25 | 33 | 2 | 8 | 8 | `8` | 8 | `EXACT_MINIMUM_II_BY_REVIEWED_SEARCH` |
| `a1` | `sha11` | 4 | 25 | 33 | 2 | 8 | 8 | `8` | 8 | `EXACT_MINIMUM_II_BY_REVIEWED_SEARCH` |
| `a1` | `stringsearch1` | 10 | 15 | 17 | 1 | 2 | 2 | `2` | 2 | `EXACT_MINIMUM_II_BY_REVIEWED_SEARCH` |
| `a1` | `stringsearch1` | 4 | 15 | 17 | 1 | 2 | 2 | `2` | 2 | `EXACT_MINIMUM_II_BY_REVIEWED_SEARCH` |

## Tổng hợp theo variant (giữ nguyên OOM/WATCHDOG_LOST/NOT_RUN trong mẫu số)

| Variant | Tổng | Đã chạy | MAPPED | OOM | WATCHDOG_LOST | NOT_RUN | Median wall_s (MAPPED) | Median peak_MiB (MAPPED) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `c03_d12` | 54 | 16 | 14 | 2 | 0 | 38 | 1.011 | 115.0 |
| `s1_only` | 18 | 16 | 14 | 2 | 0 | 2 | 0.310 | 35.2 |
| `s2_only` | 54 | 16 | 16 | 0 | 0 | 38 | 0.210 | 19.6 |
| `v1` | 54 | 17 | 8 | 8 | 1 | 37 | 8.927 | 711.8 |
| `v2_all` | 54 | 16 | 16 | 0 | 0 | 38 | 0.163 | 17.5 |
| `v2_cd19` | 18 | 16 | 16 | 0 | 0 | 2 | 0.160 | 18.3 |
| `v2_cegar` | 18 | 16 | 16 | 0 | 0 | 2 | 0.187 | 17.0 |

## Chi tiết Round 1 (90 cấu hình, gồm lượt đã chạy và NOT_RUN)

| Model | Benchmark | R | Variant | Trạng thái | II | wall_s | peak_MiB | Validation / Ghi chú |
|---|---|---:|---|---|---:|---:|---:|---|
| `a0` | `bit-count1` | 0 | `c03_d12` | `MAPPED` | 3 | 0.2112 | 23.05 | VALID_PRE_RA_WITNESS |
| `a0` | `bit-count1` | 0 | `s1_only` | `MAPPED` | 3 | 0.1583 | 18.21 | VALID_PRE_RA_WITNESS |
| `a0` | `bit-count1` | 0 | `s2_only` | `MAPPED` | 3 | 0.1592 | 14.8 | VALID_PRE_RA_WITNESS |
| `a0` | `bit-count1` | 0 | `v1` | `MAPPED` | 3 | 3.2656 | 355.86 | VALID_PRE_RA_WITNESS |
| `a0` | `bit-count1` | 0 | `v2_all` | `MAPPED` | 3 | 0.1591 | 16.71 | VALID_PRE_RA_WITNESS |
| `a0` | `bit-count1` | 0 | `v2_cd19` | `MAPPED` | 3 | 0.1589 | 16.46 | VALID_PRE_RA_WITNESS |
| `a0` | `bit-count1` | 0 | `v2_cegar` | `MAPPED` | 3 | 0.1086 | 14.8 | VALID_PRE_RA_WITNESS |
| `a0` | `gsm1` | 0 | `c03_d12` | `MAPPED` | 4 | 14.693 | 1107.65 | VALID_PRE_RA_WITNESS |
| `a0` | `gsm1` | 0 | `s1_only` | `MAPPED` | 4 | 3.2656 | 198.34 | VALID_PRE_RA_WITNESS |
| `a0` | `gsm1` | 0 | `s2_only` | `MAPPED` | 4 | 1.8123 | 26.13 | VALID_PRE_RA_WITNESS |
| `a0` | `gsm1` | 0 | `v1` | `OOM` | - | 80.349 | 8192.0 | NOT_EVALUATED |
| `a0` | `gsm1` | 0 | `v2_all` | `MAPPED` | 4 | 0.2629 | 17.55 | VALID_PRE_RA_WITNESS |
| `a0` | `gsm1` | 0 | `v2_cd19` | `MAPPED` | 4 | 0.3084 | 20.74 | VALID_PRE_RA_WITNESS |
| `a0` | `gsm1` | 0 | `v2_cegar` | `MAPPED` | 4 | 0.4096 | 15.21 | VALID_PRE_RA_WITNESS |
| `a0` | `reverse-bits1` | 0 | `c03_d12` | `MAPPED` | 3 | 0.5103 | 54.52 | VALID_PRE_RA_WITNESS |
| `a0` | `reverse-bits1` | 0 | `s1_only` | `MAPPED` | 3 | 0.2583 | 28.12 | VALID_PRE_RA_WITNESS |
| `a0` | `reverse-bits1` | 0 | `s2_only` | `MAPPED` | 3 | 0.1594 | 15.79 | VALID_PRE_RA_WITNESS |
| `a0` | `reverse-bits1` | 0 | `v1` | `MAPPED` | 3 | 15.5459 | 1607.65 | VALID_PRE_RA_WITNESS |
| `a0` | `reverse-bits1` | 0 | `v2_all` | `MAPPED` | 3 | 0.1658 | 17.29 | VALID_PRE_RA_WITNESS |
| `a0` | `reverse-bits1` | 0 | `v2_cd19` | `MAPPED` | 3 | 0.1591 | 17.54 | VALID_PRE_RA_WITNESS |
| `a0` | `reverse-bits1` | 0 | `v2_cegar` | `MAPPED` | 3 | 0.1581 | 14.88 | VALID_PRE_RA_WITNESS |
| `a0` | `sha-transform1` | 0 | `c03_d12` | `MAPPED` | 3 | 5.7709 | 568.11 | VALID_PRE_RA_WITNESS |
| `a0` | `sha-transform1` | 0 | `s1_only` | `MAPPED` | 3 | 0.3086 | 34.98 | VALID_PRE_RA_WITNESS |
| `a0` | `sha-transform1` | 0 | `s2_only` | `MAPPED` | 3 | 0.2676 | 21.0 | VALID_PRE_RA_WITNESS |
| `a0` | `sha-transform1` | 0 | `v1` | `MAPPED` | 3 | 8.9287 | 711.76 | VALID_PRE_RA_WITNESS |
| `a0` | `sha-transform1` | 0 | `v2_all` | `MAPPED` | 3 | 0.16 | 17.38 | VALID_PRE_RA_WITNESS |
| `a0` | `sha-transform1` | 0 | `v2_cd19` | `MAPPED` | 3 | 0.1664 | 18.36 | VALID_PRE_RA_WITNESS |
| `a0` | `sha-transform1` | 0 | `v2_cegar` | `MAPPED` | 3 | 0.2244 | 14.88 | VALID_PRE_RA_WITNESS |
| `a0` | `sha11` | 0 | `c03_d12` | `NOT_RUN` | - | - | - | - |
| `a0` | `sha11` | 0 | `s1_only` | `NOT_RUN` | - | - | - | - |
| `a0` | `sha11` | 0 | `s2_only` | `NOT_RUN` | - | - | - | - |
| `a0` | `sha11` | 0 | `v1` | `WATCHDOG_LOST` | - | 36.1741 | 3346.79 | NOT_EVALUATED |
| `a0` | `sha11` | 0 | `v2_all` | `NOT_RUN` | - | - | - | - |
| `a0` | `sha11` | 0 | `v2_cd19` | `NOT_RUN` | - | - | - | - |
| `a0` | `sha11` | 0 | `v2_cegar` | `NOT_RUN` | - | - | - | - |
| `a0` | `stringsearch1` | 0 | `c03_d12` | `MAPPED` | 2 | 1.0102 | 114.88 | VALID_PRE_RA_WITNESS |
| `a0` | `stringsearch1` | 0 | `s1_only` | `MAPPED` | 2 | 0.4601 | 51.29 | VALID_PRE_RA_WITNESS |
| `a0` | `stringsearch1` | 0 | `s2_only` | `MAPPED` | 2 | 0.1594 | 16.22 | VALID_PRE_RA_WITNESS |
| `a0` | `stringsearch1` | 0 | `v1` | `OOM` | - | 75.654 | 8192.0 | NOT_EVALUATED |
| `a0` | `stringsearch1` | 0 | `v2_all` | `MAPPED` | 2 | 0.1585 | 17.99 | VALID_PRE_RA_WITNESS |
| `a0` | `stringsearch1` | 0 | `v2_cd19` | `MAPPED` | 2 | 0.1587 | 18.47 | VALID_PRE_RA_WITNESS |
| `a0` | `stringsearch1` | 0 | `v2_cegar` | `MAPPED` | 2 | 0.1591 | 14.8 | VALID_PRE_RA_WITNESS |
| `a1` | `bit-count1` | 10 | `c03_d12` | `NOT_RUN` | - | - | - | - |
| `a1` | `bit-count1` | 10 | `s1_only` | `NOT_RUN` | - | - | - | - |
| `a1` | `bit-count1` | 10 | `s2_only` | `NOT_RUN` | - | - | - | - |
| `a1` | `bit-count1` | 10 | `v1` | `NOT_RUN` | - | - | - | - |
| `a1` | `bit-count1` | 10 | `v2_all` | `NOT_RUN` | - | - | - | - |
| `a1` | `bit-count1` | 10 | `v2_cd19` | `NOT_RUN` | - | - | - | - |
| `a1` | `bit-count1` | 10 | `v2_cegar` | `NOT_RUN` | - | - | - | - |
| `a1` | `bit-count1` | 4 | `c03_d12` | `MAPPED` | 3 | 0.217 | 23.26 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `bit-count1` | 4 | `s1_only` | `MAPPED` | 3 | 0.1589 | 18.24 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `bit-count1` | 4 | `s2_only` | `MAPPED` | 3 | 0.1583 | 17.25 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `bit-count1` | 4 | `v1` | `MAPPED` | 3 | 3.2151 | 356.12 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `bit-count1` | 4 | `v2_all` | `MAPPED` | 3 | 0.1668 | 16.74 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `bit-count1` | 4 | `v2_cd19` | `MAPPED` | 3 | 0.1614 | 16.74 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `bit-count1` | 4 | `v2_cegar` | `MAPPED` | 3 | 0.1583 | 16.74 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `gsm1` | 10 | `c03_d12` | `MAPPED` | 4 | 14.6373 | 1108.06 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `gsm1` | 10 | `s1_only` | `MAPPED` | 4 | 3.2718 | 198.43 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `gsm1` | 10 | `s2_only` | `MAPPED` | 4 | 1.8122 | 24.93 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `gsm1` | 10 | `v1` | `OOM` | - | 80.849 | 8192.0 | NOT_EVALUATED |
| `a1` | `gsm1` | 10 | `v2_all` | `MAPPED` | 4 | 0.2604 | 17.82 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `gsm1` | 10 | `v2_cd19` | `MAPPED` | 4 | 0.3099 | 20.93 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `gsm1` | 10 | `v2_cegar` | `MAPPED` | 4 | 0.4094 | 17.36 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `gsm1` | 4 | `c03_d12` | `MAPPED` | 4 | 14.6851 | 1107.32 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `gsm1` | 4 | `s1_only` | `MAPPED` | 4 | 3.3151 | 198.13 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `gsm1` | 4 | `s2_only` | `MAPPED` | 4 | 1.8121 | 24.84 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `gsm1` | 4 | `v1` | `OOM` | - | 80.7047 | 8192.0 | NOT_EVALUATED |
| `a1` | `gsm1` | 4 | `v2_all` | `MAPPED` | 4 | 0.2586 | 17.79 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `gsm1` | 4 | `v2_cd19` | `MAPPED` | 4 | 0.3098 | 20.87 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `gsm1` | 4 | `v2_cegar` | `MAPPED` | 4 | 0.41 | 17.54 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `reverse-bits1` | 10 | `c03_d12` | `MAPPED` | 3 | 0.5098 | 54.44 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `reverse-bits1` | 10 | `s1_only` | `MAPPED` | 3 | 0.2585 | 28.13 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `reverse-bits1` | 10 | `s2_only` | `MAPPED` | 3 | 0.1598 | 18.12 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `reverse-bits1` | 10 | `v1` | `MAPPED` | 3 | 15.4873 | 1607.64 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `reverse-bits1` | 10 | `v2_all` | `MAPPED` | 3 | 0.17 | 17.29 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `reverse-bits1` | 10 | `v2_cd19` | `MAPPED` | 3 | 0.1586 | 17.54 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `reverse-bits1` | 10 | `v2_cegar` | `MAPPED` | 3 | 0.1657 | 17.04 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `reverse-bits1` | 4 | `c03_d12` | `MAPPED` | 3 | 0.5095 | 54.19 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `reverse-bits1` | 4 | `s1_only` | `MAPPED` | 3 | 0.268 | 27.89 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `reverse-bits1` | 4 | `s2_only` | `MAPPED` | 3 | 0.1607 | 18.13 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `reverse-bits1` | 4 | `v1` | `MAPPED` | 3 | 15.4356 | 1607.54 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `reverse-bits1` | 4 | `v2_all` | `MAPPED` | 3 | 0.1583 | 17.29 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `reverse-bits1` | 4 | `v2_cd19` | `MAPPED` | 3 | 0.1592 | 17.54 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `reverse-bits1` | 4 | `v2_cegar` | `MAPPED` | 3 | 0.1596 | 17.04 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `sha-transform1` | 10 | `c03_d12` | `MAPPED` | 3 | 5.7716 | 568.28 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `sha-transform1` | 10 | `s1_only` | `MAPPED` | 3 | 0.3086 | 35.18 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `sha-transform1` | 10 | `s2_only` | `MAPPED` | 3 | 0.2589 | 20.55 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `sha-transform1` | 10 | `v1` | `MAPPED` | 3 | 8.8808 | 711.7 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `sha-transform1` | 10 | `v2_all` | `MAPPED` | 3 | 0.1588 | 17.56 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `sha-transform1` | 10 | `v2_cd19` | `MAPPED` | 3 | 0.159 | 18.31 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `sha-transform1` | 10 | `v2_cegar` | `MAPPED` | 3 | 0.209 | 16.99 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `sha-transform1` | 4 | `c03_d12` | `MAPPED` | 3 | 5.7763 | 568.08 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `sha-transform1` | 4 | `s1_only` | `MAPPED` | 3 | 0.3114 | 35.18 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `sha-transform1` | 4 | `s2_only` | `MAPPED` | 3 | 0.2605 | 20.8 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `sha-transform1` | 4 | `v1` | `MAPPED` | 3 | 8.9258 | 711.88 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `sha-transform1` | 4 | `v2_all` | `MAPPED` | 3 | 0.1603 | 17.32 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `sha-transform1` | 4 | `v2_cd19` | `MAPPED` | 3 | 0.1607 | 18.07 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `sha-transform1` | 4 | `v2_cegar` | `MAPPED` | 3 | 0.209 | 17.37 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `sha11` | 10 | `c03_d12` | `OOM` | - | 79.847 | 8192.0 | NOT_EVALUATED |
| `a1` | `sha11` | 10 | `s1_only` | `OOM` | - | 80.497 | 8192.0 | NOT_EVALUATED |
| `a1` | `sha11` | 10 | `s2_only` | `MAPPED` | 8 | 3.0667 | 166.03 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `sha11` | 10 | `v1` | `OOM` | - | 82.5644 | 8192.0 | NOT_EVALUATED |
| `a1` | `sha11` | 10 | `v2_all` | `MAPPED` | 8 | 0.9666 | 56.15 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `sha11` | 10 | `v2_cd19` | `MAPPED` | 8 | 1.8147 | 160.39 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `sha11` | 10 | `v2_cegar` | `MAPPED` | 8 | 3.4181 | 31.08 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `sha11` | 4 | `c03_d12` | `OOM` | - | 79.7763 | 8192.0 | NOT_EVALUATED |
| `a1` | `sha11` | 4 | `s1_only` | `OOM` | - | 75.1129 | 8192.0 | NOT_EVALUATED |
| `a1` | `sha11` | 4 | `s2_only` | `MAPPED` | 8 | 3.0159 | 166.25 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `sha11` | 4 | `v1` | `OOM` | - | 82.6266 | 8192.0 | NOT_EVALUATED |
| `a1` | `sha11` | 4 | `v2_all` | `MAPPED` | 8 | 0.9604 | 56.34 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `sha11` | 4 | `v2_cd19` | `MAPPED` | 8 | 1.812 | 160.32 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `sha11` | 4 | `v2_cegar` | `MAPPED` | 8 | 3.47 | 31.25 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `stringsearch1` | 10 | `c03_d12` | `MAPPED` | 2 | 1.01 | 115.08 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `stringsearch1` | 10 | `s1_only` | `MAPPED` | 2 | 0.4588 | 51.3 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `stringsearch1` | 10 | `s2_only` | `MAPPED` | 2 | 0.1587 | 18.74 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `stringsearch1` | 10 | `v1` | `OOM` | - | 75.594 | 8192.0 | NOT_EVALUATED |
| `a1` | `stringsearch1` | 10 | `v2_all` | `MAPPED` | 2 | 0.159 | 17.74 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `stringsearch1` | 10 | `v2_cd19` | `MAPPED` | 2 | 0.1593 | 18.55 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `stringsearch1` | 10 | `v2_cegar` | `MAPPED` | 2 | 0.1592 | 17.73 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `stringsearch1` | 4 | `c03_d12` | `MAPPED` | 2 | 1.0109 | 114.71 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `stringsearch1` | 4 | `s1_only` | `MAPPED` | 2 | 0.4593 | 51.05 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `stringsearch1` | 4 | `s2_only` | `MAPPED` | 2 | 0.1588 | 18.49 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `stringsearch1` | 4 | `v1` | `OOM` | - | 76.0912 | 8192.0 | NOT_EVALUATED |
| `a1` | `stringsearch1` | 4 | `v2_all` | `MAPPED` | 2 | 0.1587 | 17.49 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `stringsearch1` | 4 | `v2_cd19` | `MAPPED` | 2 | 0.1588 | 18.23 | VALID_M_ABSTRACT_RA_WITNESS |
| `a1` | `stringsearch1` | 4 | `v2_cegar` | `MAPPED` | 2 | 0.1588 | 17.48 | VALID_M_ABSTRACT_RA_WITNESS |
