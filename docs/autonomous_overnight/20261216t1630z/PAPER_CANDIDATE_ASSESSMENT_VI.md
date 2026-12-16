# PAPER CANDIDATE ASSESSMENT — ĐÁNH GIÁ TIỀM NĂNG BÀI BÁO

## 1. Xếp hạng Top 3 Finalists (trên bằng chứng thực nghiệm thực tế)

| Hạng | Finalist | Vai trò / Điểm mạnh đã chứng minh | Điểm yếu / Giới hạn | Trạng thái |
|---:|---|---|---|---|
| **1** | **`O6 + selective B2` (`o6_b`)** | Nhanh nhất hoặc ngang ngửa `O6` trên hầu hết workload (`sha11`: `0.968s`, `scale_24`: `3.904s`, `long_preservation-24`: `3.641s` Linux inner), **đồng thời giải `high_fanout-24` trong `0.0449s` inner (`31.30 MiB` cgroup)** nơi `O6` timeout `>15s`. 100% witness qua `independent_validation`. | Xóa `0` literal trên 7 author kernels; chưa giải được `near_star-24` (`II>=5`). | **Leading Practical Candidate** |
| **2** | **`O6 + B3-P` (`o6_b3p`)** | Giải được `high_fanout-24` (`0.268s` Linux), thắng `O6` trên `BitCount` (`0.111s` vs `0.130s`) và `StringSearch` (`0.135s` vs `0.255s`), vượt qua 120+64 oracle checks. | Chậm hơn `O6` ~1.8×–2.0× trên `scale_24` (`7.04s` vs `3.78s`) và `long_preservation-24` (`7.40s` vs `3.57s`) do overhead quay lui + fallback. | **Promising Constructive Hybrid** |
| **3** | **`Direction E` (`direction_e`)** | Loại bỏ hoàn toàn fallback tax của `B3-P` khi `|E| >= |V|`, giải `long_preservation-24` (`3.82s` local) nơi `night_unified` timeout `15s` Linux, khớp 7/7 differential oracle. | Chưa chạy trên VM Linux `cgra`; chưa giải được `near_star-24` (H1 unresolved). | **Conservative Routing Candidate** |

## 2. Đánh giá thẳng thắn về mức độ sẵn sàng viết bài báo (Publication Readiness)
- **Phán quyết hiện tại:** **`NOT_YET_READY`** (chưa đủ mạnh cho một bài báo đỉnh cao về *generalized exact CGRA mapping*, nhưng đã có nền tảng kỹ thuật sạch và một số đóng góp cục bộ rõ ràng).
- **Khoảng trống cần lấp đầy trước khi viết paper:**
  1. **Nút thắt `near_star-24` chưa được giải:** Cả 4 variants trên Linux (`15s`) và `Direction E` local (`8s`) đều timeout. Cần symmetry breaking có chứng minh cho các nút lá đẳng cấu (twin-leaf symmetry breaking) hoặc phân rã thành phần độc lập.
  2. **Tăng tốc non-star trên `O6`:** Trên `scale_24`, `long_preservation-24`, `sha11` và đa số author kernels, `O6` vẫn là encoder nhanh nhất; chưa có phương pháp mới nào đánh bại `O6` ổn định trên đồ thị tổng quát dày.
  3. **Trường hợp `isqrt321` (`sqrt`):** Bị `strict_ra_validator` từ chối do nguồn đầu vào có cạnh trùng thứ tự; cần làm rõ chuẩn hóa multi-edge ở mức hợp đồng dữ liệu trước khi báo cáo bộ author benchmark đầy đủ 7/7.
  4. **Xác nhận Linux quy mô đầy đủ & đa kiến trúc:** Mới chạy 84 lượt pilot trên A1 (`4x4 torus`, `R=4`); chưa chạy lại ma trận xác nhận đầy đủ kèm `direction_e`, chưa mở frozen V3 holdout (đúng quy định), và chưa kiểm chứng trên `A0` / kích thước CGRA khác (ví dụ `2x2`, `6x6`).
