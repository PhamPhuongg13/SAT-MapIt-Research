# NEGATIVE RESULTS & LIMITATIONS — CHIẾN DỊCH NGHIÊN CỨU CHÍNH

1. **Direction H — Pairwise vs Ladder & H2–H4:**
   - `dir_h_pairwise` làm tăng mạnh số mệnh đề (`1.84×` trên `high_fanout-24`, `1.86×` trên `long_preservation-24`) và tăng xung đột SAT (`1,680` vs `118` trên `long_preservation-24`; `1,017` vs `334` trên `sha11`) so với `sb_twin_ladder` (`WP22-23` H1 probe).
   - `H2` (anonymous twin-group quotient), `H3` (beyond exact twins), và `H4` (joint spatial-temporal symmetry) chưa có chứng minh bảo toàn A1 RA & C3 vượt trội `SB-Twin`, được ghi nhận là exploratory negative results trong `DIRECTION_H_ADVANCED_SYMMETRY_VI.md`.
2. **Unconditional B2 (`o6_b2_sb`):**
   - Trong `WP15`, bật `B2` vô điều kiện cùng `SB` gây timeout `>10s` trên `SHA2`, `long_preservation-24`, `scale_24`, và `sha11`.
   - Trong `WP23`, `dir_g` (có chọn lọc) giải `100%` (`39/39`) nhưng chạy `B2` trên `near_star-24` khiến chậm hơn `o6_sb_twin` (`2.735s` vs `0.316s`).
3. **Direction I (`dir_i`) trên `scale_24` và `near_star-24`:**
   - Giải đúng `sparse_recurrence-24` (`II=24`, `0.1422s`), nhưng chậm hơn `O6` trên `scale_24` (`7.128s` vs `5.441s`) và vẫn timeout trên `near_star-24` vì không có `SB-Twin`.
4. **Non-twin Dense Graphs (`scale_24`):**
   - Trên đồ thị dày không có nút song sinh (`scale_24`), không có biến thể nào vượt `O6` (`5.44s`); thời gian dựng CNF (`~1.06s` ở `II=9`) là nút thắt mới sau khi đối xứng được giải quyết.
5. **Tác giả `sqrt` (`isqrt321`) & Một số ca `WP20` `2x2_torus`:**
   - `sqrt` tiếp tục bị `strict_ra_validator` từ chối do đầu vào chứa duplicate ordered edges; 6 ca `2x2_torus`/`3x3_mesh` trong `WP20` dừng sớm ở runner `4x4` mặc định.
