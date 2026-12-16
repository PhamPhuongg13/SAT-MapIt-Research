# KẾ HOẠCH CHIẾN DỊCH LINUX VM `cgra` TIẾP THEO (CHỜ OWNER PHÊ DUYỆT)

## 1. Mục tiêu
Xác nhận trên cùng phần cứng Linux (`cgra`, `taskset -c 0`, `systemd-run --user --scope -p MemoryMax=8G`, randomized order) hiệu năng thực tế của `direction_e` so với `o6`, `o6_b`, `o6_b3p` và kiểm chứng phương án phá nút thắt `near_star-24` + `sparse_recurrence-24`.

## 2. Ma trận thực nghiệm đề xuất
- **Variants (4):** `o6`, `o6_b`, `o6_b3p`, `direction_e` (và ứng viên symmetry-breaking mới nếu được triển khai trước khi chạy).
- **Workloads (12):**
  - **6 Author kernels:** `BitCount`, `GSM`, `ReverseBits`, `SHA1`, `SHA2`, `StringSearch` (bổ sung `sqrt` chỉ sau khi chốt chuẩn hóa duplicate ordered edge).
  - **6 Structural / Challenge workloads:** `long_pres_16`, `high_fanout-24`, `scale_24`, `long_preservation-24`, `near_star-24` (`wall_timeout=60s`), `sparse_recurrence-24` (`max_ii=24`).
- **Repetitions:** 5 lượt / cặp (tổng `4 × 12 × 5 = 240` lượt), xáo trộn thứ tự bằng seed cố định.
- **Tài nguyên & Budget:**
  - `wall_timeout=30s` (riêng `near_star-24`: `60s`), `ra_timeout=5s`, `MemoryMax=8G`, `taskset -c 0`.
  - Dự kiến thời gian bật VM `cgra`: **35–55 phút** (giới hạn cứng **90 phút**, tự động dừng & xác minh `TERMINATED`).

## 3. Điều kiện trước khi khởi động VM
1. Triển khai & chứng minh symmetry breaking cho twin-leaves trên `near_star-24` (để không lãng phí budget VM cho 100% timeout).
2. Chạy toàn bộ pytest gate local đạt `100% PASS`.
3. Xin phê duyệt trực tiếp từ owner trước khi bật `cgra`.
