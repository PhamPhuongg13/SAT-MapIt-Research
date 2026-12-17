# WP44 — PAPER EVIDENCE PACKAGE (CONSOLIDATED SCIENTIFIC DOSSIER)

## 1. Mô hình Toán học (`M_abstract` vs Physical ISA)
- **Đồ thị DFG:** $G_D = (V, E)$, mỗi cạnh $(u, v, d) \in E$ có khoảng cách vòng lặp $d \in \mathbb{Z}_{\ge 0}$.
- **Kiến trúc CGRA:** $G_A = (P, L)$ với tập kết nối có hướng $L(p) \subseteq P$ bảo toàn trung thực qua `canonical_topology_hash`.
- **Biến đặt lịch:** Ánh xạ $u \mapsto (p_u, t_u)$ với modulo phase $c_u = t_u \bmod \text{II}$ và iteration $k_u$, thỏa mãn:
  - C1 (Unique assignment), C2 (Resource exclusivity: không hai thao tác cùng chiếm $(p, t \bmod \text{II})$),
  - C3 (Dependency & preservation: $\Delta = t_v + d \cdot \text{II} - t_u \in [1, \text{II}]$ khi $p_u \neq p_v$ và $p_v \in L(p_u)$; hoặc $p_u = p_v$ với lưu trữ thanh ghi nội bộ `IR` khi bị ghi đè).
- **Phân tách mô hình:** Kết quả chiến dịch chứng minh trên **`M_abstract`** (bộ cấp phát thanh ghi trừu tượng $R \in \mathbb{Z}_{\ge 0}$, kiểm chứng qua `strict_ra_validator` + `stage6_validator.check_allocation`), **không** đồng nhất với physical ISA/assembly routing/RF port constraints.
- **Ngữ nghĩa Minimum-II:** Toàn bộ nghiệm qua validator được ghi nhận là **`verified_feasible_ii`**; trường **`independently_certified_minimum_ii`** giữ `null` khi chưa có chứng chỉ độc lập loại toàn bộ các `II` nhỏ hơn.

## 2. Định lý & Chứng minh cốt lõi
1. **O6 Threshold Preservation** (`src/cgra_compact_o456.py`): Biểu diễn điều kiện ghi đè theo ngưỡng thời gian thay vì liệt kê từng cặp vị trí, bảo toàn tương đương logic với C3 gốc và cho phép streaming CNF.
2. **Certified Fanout Lower Bound & Pure-Star Construction** (`src/cgra_direction_g_selective.py`): Với mọi nút nguồn $u$ có tập đích phân biệt $C(u)$, sức chứa tối đa trên một PE là $(|L(p)| + 1)\cdot \text{II} - 1$. `certified_fanout_lower_bound_v2` kết hợp bộ lọc phân tích, cache view đẳng cấu an toàn và fallback chính xác khi hết ngân sách matching (không bao giờ loại `II` khi chưa chứng minh).
3. **Structural Twin Symmetry Breaking (`SB-Twin`)** (`src/cgra_symmetry_breaking.py`): Các nút có cùng $(N^-_{\text{dist}}, N^+_{\text{dist}})$ và cùng miền tọa độ hợp lệ được phá đối xứng bằng thứ tự từ điển (ladder/pairwise), bảo toàn tính khả thi `M_abstract` RA.
4. **Quotient H3/H4 & Exact Automorphic SB (`Aut-SB`)** (`src/cgra_direction_h3_quotient.py`, `src/cgra_direction_h4_quotient.py`, `src/cgra_direction_aut_sb.py`): Đã triển khai và kiểm thử vi phân trên các ca nêu rõ (kèm lập luận soundness trong `M_abstract` cho nhóm twin cùng miền tọa độ và song ánh automorphism có kiểm chứng); chứng minh tổng quát đầy đủ còn thiếu, đồng thời ghi nhận giới hạn mở rộng trên đồ thị 24 nút.

## 3. Pseudocode thuật toán chính (`dir_g_lite_v2` / `dir_g_lite_v2_nostab`)
```text
Input: DFG (V, E), Architecture (P, L), Registers R >= 0, [min_ii, max_ii]
1. Extract structural_features(V, E, L)  // pure_star, max_out_degree, twin_groups
2. If pure_star:
     Try direct constructive fanout-aware solver (solve_fanout_aware_min_ii)
     If feasible (and RA proven_feasible): return witness
3. Compute fanout_lb = certified_fanout_lower_bound_v2(V, E, L, min_ii, max_ii)
   - Analytical upper bound filter -> Bottleneck producers only -> Equivalence cache -> Budgeted matching + exact fallback
4. Run O6 + SB-Twin (with SB-Stab off in nostab, or selective in v2) from II = max(min_ii, fanout_lb) .. max_ii
5. Validate placement + M_abstract RA witness independently.
```

## 4. Ma trận Novelty (Tóm tắt từ WP42)
Chi tiết đầy đủ tại [WP42_PRIOR_ART_NOVELTY_MATRIX_VI.md](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/overnight-opt/docs/wp38_consolidation_campaign/20261217t1135z/WP42_PRIOR_ART_NOVELTY_MATRIX_VI.md).
- **Có thể tuyên bố:** Tinh chỉnh formulation O6 threshold preservation giảm mạnh kích thước CNF; kết hợp selective pure-star construction + analytical/matching fanout bound + structural twin SB (`dir_g_lite_v2` / `dir_g_lite_v2_nostab`) cải thiện rõ rệt khả năng giải và PAR-2 trên các workload kết nối/fanout cao trong `M_abstract`.
- **Không được tuyên bố:** "First-ever", physical ISA readiness, hay ưu thế tổng quát của H3/H4/Aut-SB trên đồ thị 24 nút.

## 5. Bằng chứng Correctness, Ablation, Runtime/Memory & Negative Results
- **Correctness:** `90/90` unit & differential tests pass (`tests/minimum_ii/test_mr_*.py`, `test_night_*.py`, `test_exp_wp02_a1_runner.py`); `100/100` WP32 witnesses (`R=0,1,2,4,10`, mesh/king/torus/directed) và `260/260` WP43 Linux witnesses hợp lệ qua validator độc lập (`0` invalid witness).
- **Memory isolation (WP38 & WP43):** Sửa lỗi cgroup dùng chung của WP36; trên Linux `cgra` (chạy tại commit `8bb2ed2982473e49f6676580f3932145e7546edf` và thu hoạch về `6fcf31c37`), `300/300` trial WP43 chạy trong `systemd-run --user --scope` riêng biệt với `157/299` bước chuyển giảm peak (`11.65`–`82.53 MiB`).
- **Ablation (WP41, 104 trials):** `dir_g_lite_v2_nostab` (`8/8`, PAR-2 `1.9553s`) > `o6_sb_twin` (`8/8`, `2.0136s`) > `o6_sb` (`8/8`, `2.0372s`) > `dir_g_bound_sbtwin` (`8/8`, `2.2044s`) > `dir_g_lite_v2` (`8/8`, `2.5077s`) > `dir_g_lite` (`8/8`, `2.8302s`) > `o6` (`5/8`, `7.4165s`).
- **Linux Development Campaign (WP43, 300 trials, `taskset -c 0`):** `dir_g_lite_v2` (`55/60`, PAR-2 `3.06842s`, median `0.06420s`) và `dir_g_lite_v2_nostab` (`55/60`, PAR-2 `3.07214s`, median `0.06446s`) vượt `o6` (`40/60`, PAR-2 `8.80314s`) và rút ngắn `high_fanout-24` xuống `0.0426s`–`0.0429s` so với `1.1891s` của `o6_sb_twin` (~`27.7x`).
- **Negative Results:**
  - `o6_h3_quotient` (`1/8` WP41) và `o6_h4a/b/ab` (`2/8` WP41) bùng nổ lazy C3 cuts (`24,124`–`75,682` cuts) và timeout trên đồ thị 24 nút.
  - `o6_aut_sb` (`6/8` WP41; `35/50` WP36) chậm hơn `o6_sb_twin` khi chưa kết hợp twin SB trên đồ thị 24 nút.
  - `SB-Stab` không đem lại lợi ích ròng trên tập workload phát triển (`o6_sb` chậm nhẹ hơn `o6_sb_twin`, `dir_g_lite_v2_nostab` tốt hơn `dir_g_lite_v2` ở WP41 và ngang nhau ở WP43).

## 6. Threats to Validity, Reproduction & Paper Outline
- **Threats to Validity:** (1) `solver_seed_applied = false` trên `300/300` trial WP43 (Glucose3 deterministic, nên 5 lần lặp chỉ đo phương sai hệ thống chứ không phải đa seed ngẫu nhiên); (2) đánh giá trên `M_abstract`, chưa phải physical ISA; (3) frozen V3 holdout chưa được mở trong giai đoạn phát triển này.
- **Tái lập:** Checkout `8bb2ed2982473e49f6676580f3932145e7546edf`, chạy `pytest -q -p no:cacheprovider tests/minimum_ii/test_mr_*.py`, và chạy `scripts/run_wp41_factorial_ablation.py` (local) / `scripts/run_wp43_linux_campaign.py` (Linux systemd user scope).
- **Proposed Paper Outline:** (1) Introduction & `M_abstract` Modulo Scheduling; (2) Threshold-Preservation Compact SAT Encoding (O6); (3) Selective Architecture: Pure-Star Construction, Certified Fanout Bounds & Structural Twin SB (`dir_g_lite_v2`); (4) Quotient & Automorphic Formulations: Exactness & Negative Scaling Results (H3/H4/Aut-SB); (5) Experimental Evaluation & Threats to Validity.

## 7. Claims-to-Evidence Matrix

| Claim | Status | Primary Evidence |
|---|---|---|
| Runner hỗ trợ `A1` `R>=0` & phân loại đúng timeout/search-limit | `VERIFIED` | `tests/minimum_ii/test_mr_wp31_remediation.py`, `WP29_AMENDMENT_WP31.json` |
| Cgroup v2 cách ly từng trial không kế thừa peak từ trial trước | `VERIFIED` | `tests/minimum_ii/test_mr_wp38_memory_isolation.py`, `wp43_linux_cgroup_proof.json`, `results_wp43_linux.json` (`300/300` isolated) |
| `dir_g_lite_v2` / `dir_g_lite_v2_nostab` vượt `o6` về solved count & PAR-2 trên dev cohort | `VERIFIED` | `results_wp41_ablation.json` (`8/8` vs `5/8`), `results_wp43_linux.json` (`55/60` vs `40/60`, PAR-2 `3.07s` vs `8.80s`) |
| H3/H4/Aut-SB exact trên tiny oracle nhưng chưa scale 24-node | `VERIFIED` (Negative Result) | `results_wp39_h3_diagnosis.json`, `results_wp40_h4.json`, `results_wp41_ablation.json` |
| Khả năng tổng quát trên frozen holdout & physical ISA | `UNRESOLVED` | Chưa mở V3 holdout; mô hình hiện tại là `M_abstract` |
