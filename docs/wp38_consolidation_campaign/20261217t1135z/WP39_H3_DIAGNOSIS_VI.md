# WP39 — H3 END-TO-END DIAGNOSIS REPORT

- **Script:** `scripts/run_wp39_h3_diagnosis.py`
- **Dữ liệu gốc:** `docs/wp38_consolidation_campaign/20261217t1135z/results_wp39_h3_diagnosis.json`

## 1. Kết quả đo End-to-End (7 workloads × 4 variants, timeout 8s/10s)

| Workload | `o6` | `o6_sb_twin` | `o6_h2_anon` | `o6_h3_quotient` | Lazy C3 cuts (H3) |
|---|---:|---:|---:|---:|---:|
| `BitCount` | `0.0032s` (`II=3`) | `0.0035s` (`II=3`) | `0.0031s` (`II=3`) | `1.3833s` (`II=3`) | `33,247` |
| `famB_tiny_twin_chains_6` | `0.0013s` (`II=2`) | `0.0012s` (`II=2`) | `0.0012s` (`II=2`) | `0.0147s` (`II=2`) | `823` |
| `famC_small_random_nontwin_16` | `0.0013s` (`SEARCH_LIMIT`) | `0.0016s` (`SEARCH_LIMIT`) | `0.0013s` (`SEARCH_LIMIT`) | `0.0011s` (`SEARCH_LIMIT`) | `0` |
| `wp29_connected_near_star_24` | `WALL_TIMEOUT` | **`0.0509s` (`II=5`)** | `WALL_TIMEOUT` | `TIMEOUT` | `41,042` |
| `high_fanout-24` | `WALL_TIMEOUT` | **`0.6351s` (`II=6`)** | `WALL_TIMEOUT` | `TIMEOUT` | `75,682` |
| `famA_med_shared_consumer_24` | `WALL_TIMEOUT` | **`2.6226s` (`II=6`)** | `WALL_TIMEOUT` | `TIMEOUT` | `34,987` |
| `long_preservation-24` | `2.0675s` (`II=8`) | **`0.5557s` (`II=8`)** | `2.2852s` (`II=8`) | `TIMEOUT` | `24,124` |

## 2. Chẩn đoán nguyên nhân gốc
- **Điểm nghẽn chính của H3:** Do H3 chỉ đưa C1 (cardinality) và C2 (slot conflict) vào công thức SAT ban đầu và đẩy toàn bộ C3 (phụ thuộc cạnh, topology, OR preservation) sang vòng lặp **full-model lazy blocking clauses** (`[-lit for lit in selected]`), mỗi lần vi phạm C3 chỉ loại bỏ đúng 1 nghiệm toàn cục.
- Hệ quả thực nghiệm: Ngay cả trên `BitCount`, H3 phát sinh **`33,247` lazy C3 cuts** (`1.3833s` so với `0.0035s` của `o6_sb_twin`); trên 4 đồ thị 24 nút, H3 phát sinh **`24,124`–`75,682` cuts** trong `8s` và không tìm ra nghiệm, trong khi `o6_sb_twin` giải toàn bộ `4/4` ca 24 nút (`0.0509s`–`2.6226s`).
- Trên `famC_small_random_nontwin_16` (không có twin), `o6_h3_quotient` trả kết quả nhanh tương đương (`0.0011s`, `0` cuts) do bị loại ngay tại giới hạn tìm kiếm II.
