# BÁO CÁO TỔNG KẾT CHIẾN DỊCH NGHIÊN CỨU XUYÊN ĐÊM (`20261216t1630z`)

**Trạng thái:** `PENDING_INDEPENDENT_SCIENTIFIC_REVIEW` | **Branch:** `agy/overnight-opt-20261215` | **VM `cgra`:** `TERMINATED` (`8m 58s` / `90m`)

---

## Trả lời 20 Câu hỏi Buổi sáng (Dựa trên Bằng chứng Thực tế)

1. **Chiến dịch đã hoàn thành những gì so với baseline `a95cb823`?**
   - **Wave 0 (`NIGHT-WP01`, `32fc98fc`):** Sửa toàn bộ 6 lỗi `HIGH-01..HIGH-06` từ kiểm toán độc lập trước đó (`132 passed`).
   - **Wave 1B (`NIGHT-WP04+05+06`, `fdc0dec5`):** Đánh giá lại B2 (`HIGH-04` fixed), A2 adaptive (`HIGH-02` fixed), và C2 (`HIGH-05` fixed) trên 7 author kernels (`results_wp04_06.json`).
   - **Wave 1 (`NIGHT-WP02+03`, `b1c0b7a1`):** Thiết kế, chứng minh và triển khai **B3-P** (`src/cgra_b3p_phase_lifted.py`) với weighted potential DSU, Floyd-Warshall temporal closure, và exact O6 fallback (`results_b3p.json`).
   - **Wave 2–3 (`NIGHT-WP07+08+09`, `dbf8ed65`):** Tích hợp `src/cgra_night_unified.py`, chạy 6 author kernels × 5 reps (240 validated witnesses) và 24-node structural cohort (60 trials, 30 validated, 0 invalid) (`results_wp07_09.json`, `160 passed`).
   - **Wave 4 (`NIGHT-WP11`, `c7c30e2d`):** Chạy 84 isolated pilots trên Linux VM `cgra` (`51/51` `PROVEN_FEASIBLE` hợp lệ, `0` invalid witness), sửa lỗi hardcode đường dẫn macOS trong `test_night_wp01_remediation.py:213`, tắt & xác minh `cgra` `TERMINATED`.
   - **Wave 6 (`NIGHT-WP14`, `27d135d2`):** Chẩn đoán `near_star-24` & `long_preservation-24`, triển khai **Direction E** (`src/cgra_direction_e.py`) (`results_wp14_discovery.json`).
   - **Wave 5 (`NIGHT-WP12+13`):** Hoàn thiện registry, novelty matrix, paper assessment, kế hoạch Linux tiếp theo, báo cáo tổng kết và `SHA256SUMS`.

2. **Tất cả 6 lỗi `HIGH-01..HIGH-06` đã được khắc phục triệt để chưa?**
   - Đã sửa và khóa bằng regression tests trong `tests/minimum_ii/test_night_wp01_remediation.py` (`14 passed`), báo cáo chi tiết tại `INDEPENDENT_REVIEW_REMEDIATION_VI.md`.

3. **Tính đúng đắn có được bảo toàn 100% không?**
   - **Có** trên toàn bộ các lượt đã kiểm chứng: `0` invalid witness trên 240 lượt author kernels (`results_wp07_09.json`), `0` invalid witness trên 30 lượt structural validated (`results_wp07_09.json`), `0` invalid witness trên 51 lượt `PROVEN_FEASIBLE` Linux pilots (`linux_pilot_results.json`), `120` fixed-II + `64` min-II oracle cases cho B3-P, và `7/7` differential oracle cases cho Direction E.

4. **Lớp đồ thị author kernels hoạt động ra sao?**
   - `BitCount`, `GSM`, `ReverseBits`, `SHA1`, `SHA2`, `StringSearch` (6/7 kernels) đều đạt `PROVEN_FEASIBLE` và qua `strict_ra_validator` (`R=4, A1, 4x4 torus`). Riêng `isqrt321` (`sqrt`) bị `strict_ra_validator` từ chối ở cấp đầu vào vì chứa cạnh trùng thứ tự (`duplicate ordered edges`).

5. **B2 (First-Overwrite-Aware Domain Propagation) sau khi sửa `HIGH-04` có hiệu quả không?**
   - **Có chọn lọc:** Trên `high_fanout-24`, `o6_b` giải trong **`0.0449s` inner (`0.2384s` outer, `31.30 MiB` cgroup)** trên Linux trong khi `o6` timeout `>15s`. Tuy nhiên, trên cả 7 author kernels, `B2` xóa **0 literal** và làm chậm hơn `O6` (ví dụ `SHA2`: `2.808s` vs `0.321s` khi bật vô điều kiện trong `results_wp04_06.json`). Do đó chỉ nên kích hoạt B2 có chọn lọc.

6. **B3-P (Phase-Lifted Constructive Search) mang lại giá trị gì?**
   - Kết hợp difference-logic closure (Floyd-Warshall) và phase-lifted constructive search với **exact O6 fallback ở cùng II**. Giải được `high_fanout-24` (`0.268s` Linux), nhanh hơn `O6` trên `BitCount` (`0.111s` vs `0.130s`) và `StringSearch` (`0.135s` vs `0.255s`). Nhưng chậm hơn `O6` ~1.8×–2.0× trên `scale_24` (`7.04s` vs `3.78s`) và `long_preservation-24` (`7.40s` vs `3.57s`).

7. **A2 (Conflict-Driven Decomposition) và C2 (Certified Bounds) cho kết quả thế nào?**
   - Sau khi sửa `HIGH-02` và `HIGH-05`, cả A2 và C2 đều bảo toàn exact minimum II (`7/7` author kernels giải đúng), nhưng không tạo ra bước nhảy tốc độ vượt `O6` trên các đồ thị non-star lớn (`A2_RESEARCH_REPORT_VI.md`, `CERTIFIED_BOUNDS_REPORT_VI.md`).

8. **Kết quả thực tế trên Linux VM `cgra` (Wave 4) là gì?**
   - Đã chạy `84/84` lượt cô lập (`taskset -c 0`, `MemoryMax=8G`, `wall_timeout=15s`).
   - `sha11` (II=8): `o6` `0.940s` inner (`46.41 MiB`), `o6_b` `0.968s`, `o6_b3p` `1.454s`, `night_unified` `1.460s`.
   - `long_pres_16` (II=6): `o6` `0.153s` inner, `o6_b` `0.160s`, `o6_b3p` `0.657s`, `night_unified` `0.657s`.
   - `high_fanout-24` (II=6): `o6` **TIMEOUT >15s**, **`o6_b` `0.0449s` inner (`31.30 MiB`)**, `o6_b3p` `0.268s`, `night_unified` `0.268s`.
   - `scale_24` (II=9): `o6` `3.784s` inner, `o6_b` `3.904s`, `o6_b3p` `7.041s`, `night_unified` `7.043s`.
   - `long_preservation-24` (II=8): `o6` `3.571s` inner, `o6_b` `3.641s`, `o6_b3p` `7.399s`, `night_unified` **TIMEOUT >15s**.
   - `near_star-24`: Cả 4 variants **TIMEOUT >15s**.
   - `sparse_recurrence-24`: Cả 4 variants đạt `SEARCH_LIMIT_REACHED` (`max_ii=12`) trong `~0.045s` inner.

9. **Tại sao `night_unified` timeout trên `long_preservation-24`?**
   - Do chạy tuần tự `B2` + `B3-P` trước khi fallback về `O6`, cộng dồn chi phí tìm kiếm thất bại của `B3-P` trên nhiều mức II, vượt ngưỡng `15s`.

10. **Direction E (`NIGHT-WP14`) đã phát hiện và giải quyết được gì?**
    - **H2 (loại bỏ fallback tax):** Direction E bỏ `B3-P`, định tuyến `|E| >= |V| → O6` và đồ thị thưa `→ B2 + O6`. Giải `long_preservation-24` II=8 trong `3.817s` local và `scale_24` II=9 trong `5.112s` local (cả hai qua independent validator).
    - **H1 (`near_star-24`, negative result trung thực):** Profiling chỉ ra `near_star-24` (24 nút, 22 cạnh, 1 hub fanout 17, 1 chuỗi 6 nút, 1 nút cô lập) bị `B2` loại nhanh ở `II=1..4` (`16` literal/II, `0.003–0.097s`), nhưng từ `II>=5` `B2` xóa `0` literal và `O6` vẫn timeout `8s` local (`15s` Linux).

11. **Bottleneck thực sự của mapper hiện tại là gì?**
    - (1) Với `high_fanout` thuần/fanout vượt bậc PE: tắc nghẽn miền không gian mà `B2` giải quyết triệt để.
    - (2) Với `near_star-24` (`II>=5`): bùng nổ đối xứng/tìm kiếm SAT trong `O6` khi nhiều lá đẳng cấu không bị phá đối xứng.
    - (3) Với đồ thị dày tổng quát (`scale_24`, `long_preservation-24`): `O6` vẫn là encoder nhanh nhất; các bộ tìm kiếm kiến tạo bên ngoài (`B3-P`) chỉ tạo thêm overhead nếu không thành công sớm.

12. **Top 3 finalists hiện tại là gì?**
    1. **`O6 + selective B2` (`o6_b`)** — Ứng viên thực dụng mạnh nhất.
    2. **`O6 + B3-P` (`o6_b3p`)** — Ứng viên lai ghép kiến tạo chính xác.
    3. **`Direction E` (`direction_e`)** — Bộ định tuyến bảo thủ tránh fallback tax.

13. **Có thuật toán nào vượt `O6` trên mọi workload không?**
    - **Chưa.** `o6_b` vượt `O6` ngoạn mục trên `high_fanout-24` (`0.0449s` vs timeout `>15s`) và ngang ngửa `O6` trên các workload còn lại; nhưng trên `scale_24` và `long_preservation-24` chưa có phương pháp nào nhanh hơn `O6` đáng kể.

14. **Đóng góp khoa học nào có tiềm năng viết paper?**
    - Khai thác **First-Overwrite-Aware B2 Pruning** cho bottleneck fanout + **Phase-Lifted B3-P với Exact O6 Fallback**. Tuy nhiên, mức độ sẵn sàng hiện tại là **`NOT_YET_READY`** (chi tiết tại `PAPER_CANDIDATE_ASSESSMENT_VI.md`).

15. **Còn những khoảng trống (gaps) và kết quả âm (negative results) nào?**
    - `near_star-24` chưa giải được (`II>=5`); `sparse_recurrence-24` cần `max_ii > 12`; `isqrt321` bị từ chối bởi `strict_ra_validator`; `direction_e` chưa chạy trên Linux VM `cgra`; `B2` không xóa literal nào trên 7 author kernels.

16. **Chi tiết tuân thủ chính sách Model & Quota?**
    - Toàn bộ Codex tasks dùng **`gpt-6-luna` với `reasoning_effort=high`** (Waves 0, 1B, 1, 2–3, 6). Không bao giờ hạ model xuống Sol Light/Medium/Low.
    - Cuối `NIGHT-WP14` (`17:47Z`), Codex `gpt-6-luna` chạm usage limit (`try again at 4:44 AM`). Theo quy tắc re-plan, AGY đã cứu hộ và commit `NIGHT-WP14` (`27d135d2`) và trực tiếp hoàn tất phần tổng hợp tài liệu `NIGHT-WP12+13`.

17. **Chi tiết an toàn VM `cgra`?**
    - Khởi động: `2026-12-16T17:25:07.547Z` | Dừng: `2026-12-16T17:34:05.326Z` (**8m 58s** / giới hạn 90m).
    - Trạng thái xác minh từ Google Cloud control plane: **`TERMINATED`**.

18. **Dữ liệu lịch sử và frozen V3 holdout có bị xâm phạm không?**
    - **Không.** Trong `NIGHT-WP14`, `pytest tests/minimum_ii` từng làm thay đổi 3 file trong `docs/overnight_optimization/`, nhưng đã được `git checkout -- docs/overnight_optimization/` khôi phục hoàn toàn trước khi commit. Frozen V3 holdout không bị mở.

19. **Kiểm chứng cuối cùng (Pytest & SHA256SUMS) đạt kết quả gì?**
    - Xem kết quả chạy trực tiếp tại `CHECKPOINT.md` và phần báo cáo cuối phiên.

20. **Bước tiếp theo đề xuất cho owner?**
    - Independent review cho `B3-P`, `night_unified`, `Direction E`; sau đó triển khai twin-leaf symmetry breaking cho `near_star-24` và phê duyệt chiến dịch Linux `cgra` 240 lượt theo `LINUX_VM_NEXT_CAMPAIGN_PLAN_VI.md`.
