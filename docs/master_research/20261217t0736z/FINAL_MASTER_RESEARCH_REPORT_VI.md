# BÁO CÁO TỔNG KẾT CHIẾN DỊCH NGHIÊN CỨU CHÍNH (`20261217t0736z`)

**Phán quyết Kiểm toán Độc lập:** **`APPROVED_FOR_NEXT_RESEARCH_STAGE`** ([FINAL_INDEPENDENT_REVIEW_VI.md](FINAL_INDEPENDENT_REVIEW_VI.md))
**Mức sẵn sàng bài báo:** **`NOT_YET_READY`** ([PAPER_READINESS_ASSESSMENT_VI.md](PAPER_READINESS_ASSESSMENT_VI.md))
**Branch:** `agy/overnight-opt-20261215` | **VM `cgra`:** `TERMINATED` (không bật trong chiến dịch này)

---

## Trả lời 20 Câu hỏi Tổng kết (Dựa trên Bằng chứng Kiểm toán)

1. **Đã sửa những independent review findings nào?**
   - `WP16-AUDIT` (`f4af7dea`): Tách bạch `solver_reported_minimum_ii`, `verified_feasible_ii` và `independently_certified_minimum_ii` trong `src/cgra_a1_official_runner.py` (không dùng scalar `certified_lb` để tự gắn nhãn certified; chỉ chứng nhận `II=1` khi validator xác nhận `II=1` với `positive_ii_lb`). Kiểm toán soundness `src/cgra_symmetry_breaking.py` trên 512 đồ thị có hướng, fail-open budget, và twin edge multiplicity — **0 counterexample**. Đính chính causal profiling tại `PROFILING_REPORT_VI.md`. Đã sửa fixture mock validator trong `test_night_wp01_remediation.py` ở commit cuối.

2. **Bottleneck chính xác hiện nay là gì?**
   - Theo `wp16_causal_profiling.json`:
     - `near_star-24` & `high_fanout-24`: `O6` bùng nổ tìm kiếm SAT ngay tại `II=4` (`4.156s` SAT) và `II=3` (`4.020s` SAT) do đối xứng $17!$ / $23!$ nút lá (`lower_ii` chỉ chiếm `0.20%` và `26.52%`).
     - `long_preservation-24`: `81.50%` thời gian `O6` (`3.914s / 4.802s`) là chứng minh `II=2..7` UNSAT.
     - `sha11` & `SHA2`: `tight_offset_time_domains` loại `II=1..7` trong `0.001–0.002s` (`0.13–0.16%`); `SB-Twin` cắt SAT ở `II=8` đi `12×–13×` (`0.395s → 0.034s`), để lại nút thắt dựng CNF (`~0.31–0.32s`).
     - `scale_24` (0 twins): `55.76%` ở `II=4..8` và dựng CNF tới `1.06s` ở `II=9`.

3. **Direction F đã được xác minh như thế nào?**
   - Đã kiểm toán bởi `WP16-AUDIT` (512 đồ thị có hướng, 0 counterexample), 128 kiểm tra differential oracle (`test_night_wp15_symmetry_breaking.py`), và **39/39 lượt** `PROVEN_FEASIBLE` + `independent_validation=True` trong `WP22-23`.

4. **Direction G có cải thiện gì?**
   - `src/cgra_direction_g_selective.py` (`dir_g`) kết hợp có chọn lọc lower bound + pure-star construction + selective B2 (chỉ khi fanout vượt bậc PE) + `O6` + `SB-Twin`. Đạt **39/39 solved (100%, 0 invalid witness, PAR-2 = `1.3977s`)**, nhanh nhất trên `high_fanout-24` (`0.0319s`) và `SHA2` (`1.3932s`), nhưng chạy B2 trên `near_star-24` khiến chậm hơn `o6_sb_twin` (`2.7352s` vs `0.3156s`).

5. **Direction H có tìm được symmetry quotient tốt hơn không?**
   - **Không (negative result có bằng chứng).** `H1 CNF probe` chứng minh `sb_twin_ladder` (`O(k·m)`) giảm `near_star-24` `II=5` từ `1,000.03s` (`11.47M` conflicts) xuống **`0.00104s` (`4` conflicts)** chỉ với `+0.3%` số mệnh đề, trong khi `dir_h_pairwise` làm phình mệnh đề `1.84×–1.86×` trên `high_fanout-24` và `long_preservation-24`. Các hướng `H2–H4` ghi nhận là exploratory negative results.

6. **Direction I có hiệu quả trên nonstar không?**
   - **Hiệu quả đặc thù cho recurrence cycle:** `dir_i` giải `sparse_recurrence-24` tại `II=24` (`0.1422s`, qua `stage6_validator.py`) nhờ cận chu trình `ceil(L / D)` + constructive placement, nhưng chậm hơn `O6` trên `scale_24` (`7.128s` vs `5.441s`) và timeout trên `near_star-24`.

7. **Phương pháp nào cải thiện author kernels?**
   - Trên 6 author kernels (`BitCount`, `GSM`, `ReverseBits`, `SHA1`, `SHA2`, `StringSearch`): `o6_sb_twin` đạt `18/18` hợp lệ, nhanh hơn nhẹ hoặc ngang `O6` trên cả 6 kernel (`SHA2`: `1.462s` vs `1.507s`); `dir_g` nhanh nhất trên `SHA2` (`1.393s`). `sqrt` (`isqrt321`) vẫn bị từ chối ở cấp input contract do duplicate ordered edges.

8. **Phương pháp nào cải thiện difficult synthetic workloads?**
   - `o6_sb_twin` giải `near_star-24` (`II=5`, `0.3156s` vs `O6` timeout), `long_preservation-24` (`2.972s` vs `3.921s`), `high_fanout-24` (`1.243s` vs `O6` timeout), và là **biến thể duy nhất** giải `famA_med_shared_consumer_24` (`II=6`, `3.437s`) trong `WP20`. `dir_g` giải `high_fanout-24` nhanh nhất (`0.0319s`).

9. **Phương pháp nào có khả năng mở rộng?**
   - `o6_sb_twin` giải tốt tới 24–28 nút trên `4x4` torus, `4x4` king (`famB_med_king_twins_28`, `0.386s`), và `4x4` directed asymmetric (`famB_med_asym_arch_24`, `0.462s`). Với `64` nút (`famA_large_multi_hub_64`, `6x6` torus), cả 4 biến thể đều vượt giới hạn `8s`.

10. **Có cải thiện memory không?**
    - **Có:** Trên `long_preservation-24`, `o6_sb_twin` giảm median worker RSS từ `83.41 MiB` (`o6`) xuống **`62.05 MiB`**; trên `sha11` từ `57.50 MiB` xuống **`49.86 MiB`**; trên `near_star-24` xuống **`34.16 MiB`**; `dir_g` trên `high_fanout-24` chỉ dùng **`29.42 MiB`**.

11. **Có bảo toàn exact minimum II không?**
    - **Có** trên toàn bộ các lượt đã kiểm chứng và giải được (`0` sai lệch II so với `O6` hoặc oracle trong `WP16`–`WP23`).

12. **Có false prune hoặc invalid witness không?**
    - **0 false prune**, **0 invalid witness** trên toàn bộ `165` lượt ablation, `64` lượt `WP20`, và tất cả kiểm tra oracle (`WP16`–`WP19`).

13. **Kết quả ablation là gì?**
    - `o6_sb_twin`: **39/39 (100%)**, `mean PAR-2 = 1.2845s`, `GM speedup vs O6 = 1.0444×` (trên 11 ca matched, cộng giải thêm `near_star-24` & `high_fanout-24`).
    - `dir_g`: **39/39 (100%)**, `mean PAR-2 = 1.3977s`.
    - `o6_b`: `36/39`, `mean PAR-2 = 2.7748s`.
    - `o6`: `33/39`, `mean PAR-2 = 4.2821s`.

14. **Những negative results quan trọng là gì?**
    - `dir_h_pairwise` phình mệnh đề `1.86×`; `H2–H4` chưa có chứng minh vượt `SB-Twin`; bật `B2` vô điều kiện (`o6_b2_sb`) gây timeout trên đồ thị dày; `dir_i` không giúp `scale_24` hay `near_star-24`; chưa có đột phá trên `scale_24` (0 twins).

15. **Top 3 finalists là gì?**
    1. **`o6_sb_twin` (`O6 + SB-Twin` ladder)** — Ứng viên chính mạnh nhất (`39/39`, `PAR-2 = 1.2845s`, `7/16` `WP20`).
    2. **`dir_g` (Selective B + O6 + SB-Twin)** — Ứng viên lai ghép mạnh cho fanout cực đoan (`39/39`, `high_fanout-24 = 0.0319s`).
    3. **`o6_b` (`O6 + selective B2`)** — Baseline mạnh cho pure/extreme fanout (`36/39`).

16. **Novelty thực sự so với literature là gì?**
    - Theo `NOVELTY_MATRIX_V2_VI.md`: đóng góp có thể bảo vệ là **đặc tả & chứng minh `SB-Twin` tuyến tính $O(k \cdot m)$ cho bài toán CGRA modulo scheduling bảo toàn C1–C4 và A1 register-allocation interference**, kết hợp chọn lọc với first-overwrite fanout bound (`Direction G`) và exact recurrence cycle bound (`Direction I`). Generic SAT symmetry breaking, LBBD và modulo scheduling là prior art.

17. **Kết quả Linux có xác nhận local results không?**
    - Linux pilots trước đó (`c7c30e2d`, 84 lượt) xác nhận `o6_b` trên `high_fanout-24` (`0.0449s`) và bottleneck `near_star-24` của `O6`. Riêng `o6_sb_twin`, `dir_g`, `dir_i` **chưa chạy trên Linux VM `cgra`** (đang chờ owner phê duyệt theo §14–15).

18. **Bài báo đã đủ bằng chứng chưa?**
    - **Chưa (`NOT_YET_READY`).** Cần: (1) xác nhận Linux VM `cgra` cho `o6_sb_twin` & `dir_g`, (2) bổ sung chứng minh cận fanout của `Direction G` (Medium finding), (3) giải quyết hoặc phân tách rõ nút thắt dựng CNF trên non-twin `scale_24`, (4) sửa nhãn lỗi setup 6 ca `2x2`/`3x3` và làm rõ `sqrt`.

19. **Model usage, quota, VM uptime và các giới hạn có được tuân thủ không?**
    - **Tuân thủ 100%:** Toàn bộ 6 work packages Codex chạy **`gpt-6-luna high`** (`582,209` tokens, 0 downgrade), VM `cgra` giữ nguyên **`TERMINATED`** (`0` phút bật thêm), historical `docs/` và frozen V3 holdout nguyên vẹn.

20. **Exact SHA, artifacts, unresolved issues và kế hoạch nghiên cứu tiếp theo là gì?**
    - Xem `CHECKPOINT.md` và SHA cuối cùng trong báo cáo giao tiếp.
    - **Đề xuất pilot Linux VM `cgra` chờ phê duyệt:** `144` lượt (`o6`, `o6_b`, `o6_sb_twin`, `dir_g` × `12` workloads × `3` reps, `wall_timeout=10s`, `taskset -c 0`, `MemoryMax=8G`, dự kiến ~15–25 phút VM, giới hạn cứng 60 phút, tự động tắt & xác minh `TERMINATED`).
