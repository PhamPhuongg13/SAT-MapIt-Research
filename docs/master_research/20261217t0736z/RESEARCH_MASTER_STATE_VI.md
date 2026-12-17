# RESEARCH MASTER STATE — SAT-MAPIT (`20261217t0736z`)

- **Repository:** `https://github.com/PhamPhuongg13/SAT-MapIt-Research`
- **Branch:** `agy/overnight-opt-20261215` | **Base SHA:** `12f877d09390dde583e3ca059df3a0e49124dd0f`
- **VM `cgra`:** `TERMINATED` (bật 1 lần 8m 58s ở chiến dịch trước; không tự bật nếu chưa có phê duyệt).

## 1. Trạng thái Khoa học theo Từng Hướng (Phân loại Nghiêm ngặt)

| Hướng / Thành phần | Trạng thái | Bằng chứng đã đối chiếu | Giới hạn / Điểm mở cần xử lý |
|---|---|---|---|
| **O6** (Threshold Preservation) | `VERIFIED` | `10/12` local (`results_wp15`), `5/7` Linux pilots (`linux_pilot_results.json`), 100% witness qua `stage6_validator.py` | Timeout trên `high_fanout-24` và `near_star-24` |
| **Direction A / A2** (LBBD + Adaptive Core) | `NEGATIVE_RESULT` (về tốc độ tổng quát) | `HIGH-02` đã sửa (`test_night_wp01_remediation.py`), 7/7 author kernels đúng II (`results_wp04_06.json`) | Chi phí trích xuất/lặp UNSAT core không vượt `O6` trên non-star |
| **Direction B / B2** (First-Overwrite Fanout) | `VERIFIED` (selective) / `NEGATIVE_RESULT` (unconditional) | `o6_b` giải `high_fanout-24` trong `0.0449s` Linux (`0.0366s` local); `o6_b2_sb` vô điều kiện timeout trên `SHA2`, `scale_24`, `long_preservation-24`, `sha11` | Xóa `0` literal trên 7 author kernels; chậm nặng nếu bật vô điều kiện |
| **B3-P** (Phase-Lifted Constructive) | `VERIFIED` (bounded) / `REPORTED_BUT_NOT_REPRODUCED` (lợi ích rộng) | Khớp `120+64` oracle cases (`results_b3p.json`); giải `high_fanout-24` (`0.268s` Linux) | Chậm hơn `O6` ~1.8×–2.0× trên `scale_24` và `long_preservation-24` |
| **Direction C / C2** (Certified Bounds) | `VERIFIED` (soundness) / `NEGATIVE_RESULT` (đột phá) | `HIGH-05` đã sửa; 0 false prune trên test suite | Chưa loại thêm nhiều II ngoài `ResMII`/`RecMII` chuẩn |
| **Direction D / E** (`cgra_direction_e.py`) | `VERIFIED` (local oracle) / `REPORTED_BUT_NOT_REPRODUCED` (Linux) | Khớp `7/7` oracle cases (`test_night_wp14_discovery.py`); giải `long_preservation-24` (`3.82s` local) | Chưa chạy trên Linux VM `cgra`; chưa giải `near_star-24` |
| **Direction F** (`SB-Twin` + `SB-Stab`) | `VERIFIED` (local 216 trials) / `UNKNOWN` (independent review & Linux) | `o6_sb_twin` & `o6_sb` giải `12/12` workload (`36/36` valid), gồm `near_star-24` ở `II=5` trong `0.310s` (`results_wp15_symmetry_breaking.json`), `128/128` oracle checks | **Cần sửa ngay:** causal diagnosis ở `WP16`, audit soundness `cgra_symmetry_breaking.py`, kiểm tra `independently_certified_minimum_ii` |
| **`sqrt` (`isqrt321`)** | `BLOCKED` (input contract) | `strict_ra_validator` từ chối vì source có duplicate ordered edges | Cần làm rõ chuẩn hóa multi-edge ở cấp hợp đồng |
| **`sparse_recurrence-24`** | `VERIFIED` (`II=24` ở bản lưu trữ) / `UNKNOWN` (fast path tổng quát) | Trong `WP11` đạt `SEARCH_LIMIT_REACHED` với `max_ii=12` | Cần Direction I (`I1`) fast path cho simple recurrence cycle |
| **Frozen V3 Holdout** | `BLOCKED` (chính sách bảo toàn) | Chưa từng mở | Chỉ mở theo giao thức đánh giá cuối nếu được phép |
